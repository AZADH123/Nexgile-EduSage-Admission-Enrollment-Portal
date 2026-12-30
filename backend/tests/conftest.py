"""Pytest fixtures using an isolated in-memory/temp SQLite database."""

from collections.abc import Generator
from pathlib import Path
import tempfile

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings
from app.core.database import Base, get_db
from app.core.security import hash_password
from app.main import app
from app.models.academic import AdmissionCycle, Department, Institution, Program, Student
from app.models.auth import Role, User, UserRole
from app.models.base import RoleName
from app.models.engagement import KnowledgeDocument
from app.models.financial import Scholarship
from app.models.review import AdmissionRubric, Reviewer
from datetime import date


@pytest.fixture()
def test_db(tmp_path: Path) -> Generator[Session, None, None]:
    db_file = tmp_path / "test_edusage.db"
    test_engine = create_engine(
        f"sqlite:///{db_file.as_posix()}",
        connect_args={"check_same_thread": False},
        future=True,
    )

    @event.listens_for(test_engine, "connect")
    def _fk_on(dbapi_connection, _conn_record):  # noqa: ANN001
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(bind=test_engine)
    TestingSession = sessionmaker(bind=test_engine, autocommit=False, autoflush=False, expire_on_commit=False)
    session = TestingSession()

    # Seed minimal reference records for tests
    roles = {}
    for rn in RoleName:
        r = Role(name=rn.value, description=rn.value, permissions=[])
        session.add(r)
        roles[rn.value] = r
    session.flush()

    pw = hash_password("TestPass123!")

    def add_user(email: str, first: str, last: str, role_name: str) -> User:
        u = User(email=email, password_hash=pw, first_name=first, last_name=last, is_active=True, is_verified=True)
        session.add(u)
        session.flush()
        session.add(UserRole(user_id=u.id, role_id=roles[role_name].id))
        return u

    admin = add_user("admin@test.edu", "Admin", "User", RoleName.INSTITUTION_ADMIN.value)
    reviewer_user = add_user("rev@test.edu", "Dr", "Reviewer", RoleName.REVIEWER.value)
    counselor = add_user("counselor@test.edu", "Lead", "Counselor", RoleName.COUNSELOR.value)
    finaid = add_user("finaid@test.edu", "Aid", "Officer", RoleName.FINANCIAL_AID_OFFICER.value)
    recruiter = add_user("recruiter@test.edu", "Recruit", "Mgr", RoleName.RECRUITMENT_MANAGER.value)
    student_user = add_user("student@test.edu", "Jane", "Doe", RoleName.STUDENT.value)
    other_student_user = add_user("other@test.edu", "John", "Smith", RoleName.STUDENT.value)

    st1 = Student(user_id=student_user.id, student_number="EDU-T-001", calculated_gpa=3.8)
    st2 = Student(user_id=other_student_user.id, student_number="EDU-T-002", calculated_gpa=3.4)
    session.add_all([st1, st2])

    inst = Institution(name="Test University", code="TU", country="US")
    session.add(inst)
    session.flush()
    dept = Department(institution_id=inst.id, name="Computer Science", code="CS")
    session.add(dept)
    session.flush()
    prog = Program(
        department_id=dept.id,
        name="M.S. AI",
        code="MSAI",
        degree_level="Graduate",
        tuition_fee=40000.0,
        application_fee=75.0,
        deposit_amount=500.0,
        capacity=50,
        min_gpa=3.2,
        required_documents=["TRANSCRIPT", "STATEMENT_OF_PURPOSE"],
    )
    cycle = AdmissionCycle(
        institution_id=inst.id,
        name="Fall 2027",
        code="F27",
        start_date=date(2026, 9, 1),
        application_deadline=date(2027, 3, 15),
        decision_date=date(2027, 4, 30),
    )
    session.add_all([prog, cycle])
    session.flush()

    session.add(Reviewer(user_id=reviewer_user.id, department_id=dept.id, title="Chair", is_committee_member=True))
    session.add(
        AdmissionRubric(
            name="Default Rubric",
            criteria=[{"key": "academics", "label": "Academics", "weight": 50, "max_score": 10}, {"key": "fit", "label": "Fit", "weight": 50, "max_score": 10}],
        )
    )
    session.add(
        Scholarship(name="Merit Award", code="MERIT1", category="MERIT", amount=10000.0, total_budget=100000.0, min_gpa=3.5)
    )
    session.add(
        KnowledgeDocument(
            title="Fall 2027 Deadline Info",
            category="DEADLINE",
            source_reference="handbook://deadlines",
            tags=["deadline", "fall 2027"],
            content="The Fall 2027 application deadline is March 15, 2027.",
        )
    )
    session.commit()

    # Keep references handy
    settings.upload_dir = str(tmp_path / "uploads")
    yield session
    session.close()
    test_engine.dispose()


@pytest.fixture()
def client(test_db: Session) -> Generator[TestClient, None, None]:
    def _override_get_db():
        try:
            yield test_db
        finally:
            pass

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as tc:
        yield tc
    app.dependency_overrides.clear()


def auth_header(client: TestClient, email: str, password: str = "TestPass123!") -> dict[str, str]:
    resp = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
