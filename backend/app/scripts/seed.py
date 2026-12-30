"""Idempotent comprehensive seed script for Nexgile-EduSage.

Populates all 8 roles, demo accounts (using password: DemoPassword123!),
institutions, departments, programs with dynamic form schemas, admission cycles,
students, transcripts, applications across lifecycle stages, documents,
rubrics, reviewers, assignments, scores, comments, decisions, enrollments,
campaigns, leads, communications, appointments, events, registrations,
scholarships, applications, awards, notifications, RAG knowledge documents,
chat conversation, and audit logs.
"""

from datetime import date, datetime, timedelta, timezone
import logging

from app.core.config import settings
from app.core.database import Base, SessionLocal, engine
from app.core.security import hash_password
from app.models.academic import AdmissionCycle, Department, Institution, Program, Student, Transcript
from app.models.application import Application, ApplicationAnswer, Document
from app.models.auth import AuditLog, Role, User, UserRole
from app.models.base import (
    ApplicationStatus,
    AppointmentStatus,
    CommunicationChannel,
    DecisionType,
    DepositStatus,
    DocumentType,
    EventType,
    FeeStatus,
    LeadStatus,
    RecommendationType,
    ReviewAssignmentStatus,
    RoleName,
    ScholarshipApplicationStatus,
    VerificationStatus,
)
from app.models.crm import Appointment, Campaign, Communication, Event, EventRegistration, Lead
from app.models.engagement import ChatConversation, ChatMessage, KnowledgeDocument, Notification
from app.models.financial import FinancialAidAward, Scholarship, ScholarshipApplication
from app.models.review import (
    AdmissionDecision,
    AdmissionRubric,
    EnrollmentRecord,
    ReviewAssignment,
    ReviewComment,
    Reviewer,
    ReviewScore,
)

logger = logging.getLogger(__name__)
DEMO_PASSWORD = "DemoPassword123!"


def seed_database() -> None:
    Base.metadata.create_all(bind=engine)
    settings.upload_path.mkdir(parents=True, exist_ok=True)
    db = SessionLocal()
    try:
        if db.query(User).filter(User.email == "admin@edusage.edu").first():
            print("Seed data already present. Skipping duplicate seeding.")
            return

        now = datetime.now(timezone.utc)
        pw_hash = hash_password(DEMO_PASSWORD)

        # 1. Roles
        role_objs: dict[str, Role] = {}
        role_descs = {
            RoleName.SUPER_ADMIN.value: "Full platform administration",
            RoleName.INSTITUTION_ADMIN.value: "Institution settings, users, and oversight",
            RoleName.ADMISSION_OFFICER.value: "Manage applications, verifications, decisions",
            RoleName.REVIEWER.value: "Evaluate assigned applications with rubrics",
            RoleName.COUNSELOR.value: "Manage prospective leads, appointments, escalated chats",
            RoleName.FINANCIAL_AID_OFFICER.value: "Verify need, manage scholarships and awards",
            RoleName.RECRUITMENT_MANAGER.value: "Manage campaigns, landing pages, events",
            RoleName.STUDENT.value: "Submit applications, upload documents, view aid",
        }
        for rname, desc in role_descs.items():
            r = Role(name=rname, description=desc, permissions=["*"] if rname == RoleName.SUPER_ADMIN.value else [])
            db.add(r)
            role_objs[rname] = r
        db.flush()

        def make_user(email: str, first: str, last: str, role_list: list[str], phone: str = "+1-555-0100") -> User:
            u = User(
                email=email,
                password_hash=pw_hash,
                first_name=first,
                last_name=last,
                phone=phone,
                is_active=True,
                is_verified=True,
            )
            db.add(u)
            db.flush()
            for r in role_list:
                db.add(UserRole(user_id=u.id, role_id=role_objs[r].id))
            return u

        # 2. Demo Users across all 8 roles
        super_admin = make_user("superadmin@edusage.edu", "Evelyn", "Mercer", [RoleName.SUPER_ADMIN.value], "+1-555-0101")
        admin = make_user("admin@edusage.edu", "Arthur", "Pendleton", [RoleName.INSTITUTION_ADMIN.value, RoleName.ADMISSION_OFFICER.value], "+1-555-0102")
        officer = make_user("officer@edusage.edu", "Maya", "Lin", [RoleName.ADMISSION_OFFICER.value], "+1-555-0103")
        reviewer_u1 = make_user("reviewer@edusage.edu", "Dr. Julian", "Vance", [RoleName.REVIEWER.value], "+1-555-0104")
        reviewer_u2 = make_user("reviewer2@edusage.edu", "Prof. Nadia", "Okafor", [RoleName.REVIEWER.value], "+1-555-0105")
        counselor = make_user("counselor@edusage.edu", "Elena", "Rostova", [RoleName.COUNSELOR.value], "+1-555-0106")
        finaid = make_user("finaid@edusage.edu", "Marcus", "Sterling", [RoleName.FINANCIAL_AID_OFFICER.value], "+1-555-0107")
        recruiter = make_user("recruiter@edusage.edu", "Chloe", "Bennett", [RoleName.RECRUITMENT_MANAGER.value], "+1-555-0108")

        s_user1 = make_user("student@edusage.edu", "Aarav", "Sharma", [RoleName.STUDENT.value], "+1-555-0201")
        s_user2 = make_user("priya.patel@edusage.edu", "Priya", "Patel", [RoleName.STUDENT.value], "+1-555-0202")
        s_user3 = make_user("lucas.meyer@edusage.edu", "Lucas", "Meyer", [RoleName.STUDENT.value], "+1-555-0203")
        s_user4 = make_user("sofia.chen@edusage.edu", "Sofia", "Chen", [RoleName.STUDENT.value], "+1-555-0204")
        s_user5 = make_user("daniel.kim@edusage.edu", "Daniel", "Kim", [RoleName.STUDENT.value], "+1-555-0205")
        s_user6 = make_user("amara.jones@edusage.edu", "Amara", "Jones", [RoleName.STUDENT.value], "+1-555-0206")

        # 3. Institution, Departments, Admission Cycles
        inst = Institution(
            name="Nexgile-EduSage University",
            code="NEU",
            country="United States",
            city="Boston",
            website="https://nexgile-edusage.edu",
            contact_email="admissions@nexgile-edusage.edu",
            description="A premier AI-forward research institution committed to accessible, holistic higher education.",
        )
        db.add(inst)
        db.flush()

        dept_cs = Department(institution_id=inst.id, name="Computer Science & AI", code="CSAI", head_name="Dr. Julian Vance")
        dept_bus = Department(institution_id=inst.id, name="School of Business", code="BUS", head_name="Dr. Henrik Lindqvist")
        dept_eng = Department(institution_id=inst.id, name="Engineering & Robotics", code="ENG", head_name="Prof. Nadia Okafor")
        dept_hs = Department(institution_id=inst.id, name="Health Sciences", code="HLTH", head_name="Dr. Clara Morales")
        db.add_all([dept_cs, dept_bus, dept_eng, dept_hs])
        db.flush()

        cycle_fall = AdmissionCycle(
            institution_id=inst.id,
            name="Fall 2027 Intake",
            code="FALL-2027",
            start_date=date(2026, 9, 1),
            application_deadline=date(2027, 3, 15),
            decision_date=date(2027, 4, 30),
            enrollment_deadline=date(2027, 5, 31),
            is_active=True,
        )
        cycle_spring = AdmissionCycle(
            institution_id=inst.id,
            name="Spring 2027 Intake",
            code="SPR-2027",
            start_date=date(2026, 5, 1),
            application_deadline=date(2027, 1, 15),
            decision_date=date(2027, 2, 10),
            enrollment_deadline=date(2027, 2, 28),
            is_active=True,
        )
        db.add_all([cycle_fall, cycle_spring])
        db.flush()

        # 4. Programs with dynamic forms
        prog_msai = Program(
            department_id=dept_cs.id,
            name="M.S. in Artificial Intelligence",
            code="MS-AI",
            degree_level="Graduate",
            duration_months=24,
            tuition_fee=42000.0,
            application_fee=85.0,
            deposit_amount=500.0,
            capacity=80,
            min_gpa=3.2,
            description="Advanced graduate program covering machine learning, LLMs, computer vision, and responsible AI.",
            required_documents=["TRANSCRIPT", "RECOMMENDATION_LETTER", "STATEMENT_OF_PURPOSE", "RESUME", "IDENTITY_PROOF"],
            dynamic_form_schema=[
                {"key": "research_track", "label": "Preferred Research Track", "type": "select", "required": True, "options": ["Machine Learning", "NLP & LLMs", "Robotics Vision", "Responsible AI"]},
                {"key": "github_url", "label": "GitHub / Portfolio URL", "type": "text", "required": False, "placeholder": "https://github.com/username"},
                {"key": "programming_exp", "label": "Years of Python/ML Experience", "type": "number", "required": True},
            ],
            eligibility_criteria={"min_gpa": 3.2, "gre_recommended": 315, "toefl_min": 95},
        )
        prog_bscs = Program(
            department_id=dept_cs.id,
            name="B.S. in Computer Science",
            code="BS-CS",
            degree_level="Undergraduate",
            duration_months=48,
            tuition_fee=28000.0,
            application_fee=65.0,
            deposit_amount=400.0,
            capacity=160,
            min_gpa=3.0,
            description="Comprehensive undergraduate CS curriculum with hands-on software engineering and AI foundations.",
            required_documents=["TRANSCRIPT", "IDENTITY_PROOF", "STATEMENT_OF_PURPOSE"],
            dynamic_form_schema=[
                {"key": "capstone_interest", "label": "Area of Interest", "type": "select", "required": True, "options": ["Software Engineering", "AI & Data Science", "Cybersecurity", "Cloud Systems"]},
            ],
            eligibility_criteria={"min_gpa": 3.0, "sat_recommended": 1250},
        )
        prog_mba = Program(
            department_id=dept_bus.id,
            name="Executive MBA in Analytics",
            code="EMBA-AN",
            degree_level="Graduate",
            duration_months=18,
            tuition_fee=54000.0,
            application_fee=100.0,
            deposit_amount=1000.0,
            capacity=60,
            min_gpa=3.0,
            description="Leadership program blending corporate strategy, finance, and enterprise data analytics.",
            required_documents=["TRANSCRIPT", "RESUME", "RECOMMENDATION_LETTER", "STATEMENT_OF_PURPOSE"],
            dynamic_form_schema=[
                {"key": "work_years", "label": "Years of Work Experience", "type": "number", "required": True},
                {"key": "current_role", "label": "Current Job Title", "type": "text", "required": False},
            ],
            eligibility_criteria={"min_gpa": 3.0, "work_experience_years": 2},
        )
        prog_rob = Program(
            department_id=dept_eng.id,
            name="M.S. in Robotics Engineering",
            code="MS-ROB",
            degree_level="Graduate",
            duration_months=24,
            tuition_fee=40000.0,
            application_fee=80.0,
            deposit_amount=500.0,
            capacity=50,
            min_gpa=3.1,
            description="Interdisciplinary degree in autonomous systems, control theory, and embedded intelligence.",
            required_documents=["TRANSCRIPT", "STATEMENT_OF_PURPOSE", "RESUME", "IDENTITY_PROOF"],
            dynamic_form_schema=[
                {"key": "hardware_lab", "label": "Lab Focus", "type": "select", "required": True, "options": ["Autonomous Drones", "Surgical Robotics", "Industrial Automation"]},
            ],
            eligibility_criteria={"min_gpa": 3.1},
        )
        prog_biomed = Program(
            department_id=dept_hs.id,
            name="B.S. in Health Informatics",
            code="BS-HI",
            degree_level="Undergraduate",
            duration_months=48,
            tuition_fee=26500.0,
            application_fee=60.0,
            deposit_amount=350.0,
            capacity=90,
            min_gpa=2.8,
            description="Bridging clinical care, digital health records, and predictive population health analytics.",
            required_documents=["TRANSCRIPT", "IDENTITY_PROOF", "STATEMENT_OF_PURPOSE"],
            dynamic_form_schema=[],
            eligibility_criteria={"min_gpa": 2.8},
        )
        db.add_all([prog_msai, prog_bscs, prog_mba, prog_rob, prog_biomed])
        db.flush()

        # 5. Reviewers & Rubrics
        rev1 = Reviewer(
            user_id=reviewer_u1.id,
            department_id=dept_cs.id,
            title="Associate Professor & Admissions Chair",
            expertise=["AI", "Machine Learning", "Computer Science"],
            max_capacity=25,
            is_committee_member=True,
        )
        rev2 = Reviewer(
            user_id=reviewer_u2.id,
            department_id=dept_eng.id,
            title="Professor of Robotics",
            expertise=["Robotics", "Control Systems", "Engineering"],
            max_capacity=20,
            is_committee_member=True,
        )
        db.add_all([rev1, rev2])

        rubric_grad = AdmissionRubric(
            program_id=None,
            name="Standard Holistic Admissions Rubric",
            description="Weighted evaluation across academics, research/experience, essay, and recommendations.",
            criteria=[
                {"key": "academics", "label": "Academic Excellence & GPA", "weight": 35, "max_score": 10},
                {"key": "sop", "label": "Statement of Purpose & Fit", "weight": 25, "max_score": 10},
                {"key": "experience", "label": "Projects / Research / Work Experience", "weight": 25, "max_score": 10},
                {"key": "recommendations", "label": "Letters of Recommendation", "weight": 15, "max_score": 10},
            ],
        )
        db.add(rubric_grad)
        db.flush()

        # 6. Students & Transcripts
        def make_student(u: User, num: str, nat: str, gpa: float, dob: date, first_gen: bool = False, gre: int | None = None, sat: int | None = None) -> Student:
            st = Student(
                user_id=u.id,
                student_number=num,
                date_of_birth=dob,
                nationality=nat,
                country=nat,
                city="Boston",
                address="120 University Way",
                guardian_name=f"Guardian of {u.first_name}",
                guardian_email=f"parent.{u.first_name.lower()}@example.com",
                previous_institution="Global Institute of Technology",
                graduation_year=2026,
                calculated_gpa=gpa,
                test_score_gre=gre,
                test_score_sat=sat,
                first_generation=first_gen,
                bio=f"Passionate prospective scholar interested in interdisciplinary innovation.",
            )
            db.add(st)
            db.flush()
            return st

        st1 = make_student(s_user1, "EDU-2026-1001", "India", 3.85, date(2002, 5, 14), first_gen=False, gre=326)
        st2 = make_student(s_user2, "EDU-2026-1002", "India", 3.72, date(2001, 11, 22), first_gen=True, gre=318)
        st3 = make_student(s_user3, "EDU-2026-1003", "Germany", 3.45, date(2003, 2, 9), first_gen=False, sat=1390)
        st4 = make_student(s_user4, "EDU-2026-1004", "United States", 3.92, date(2002, 8, 3), first_gen=True, gre=330)
        st5 = make_student(s_user5, "EDU-2026-1005", "South Korea", 3.25, date(2004, 1, 19), first_gen=False, sat=1310)
        st6 = make_student(s_user6, "EDU-2026-1006", "United Kingdom", 2.65, date(2003, 6, 30), first_gen=True, sat=1180)

        db.add_all([
            Transcript(student_id=st1.id, institution_name="IIT Bombay", term="Fall 2025", course_name="Machine Learning Foundations", course_code="CS401", credits=4.0, grade_letter="A", grade_points=4.0, is_verified=True),
            Transcript(student_id=st1.id, institution_name="IIT Bombay", term="Fall 2025", course_name="Algorithms & Complexity", course_code="CS302", credits=4.0, grade_letter="A-", grade_points=3.7, is_verified=True),
            Transcript(student_id=st1.id, institution_name="IIT Bombay", term="Spring 2026", course_name="Deep Learning Systems", course_code="CS418", credits=3.0, grade_letter="A", grade_points=4.0, is_verified=False),
            Transcript(student_id=st2.id, institution_name="NIT Surathkal", term="Fall 2025", course_name="Embedded Robotics", course_code="ME310", credits=4.0, grade_letter="A-", grade_points=3.7, is_verified=True),
        ])

        # 7. Applications across lifecycle states
        def make_app(num: str, st: Student, prog: Program, status_val: ApplicationStatus, fee: FeeStatus, channel: str, statement: str) -> Application:
            a = Application(
                application_number=num,
                student_id=st.id,
                program_id=prog.id,
                cycle_id=cycle_fall.id,
                status=status_val,
                personal_statement=statement,
                gpa_snapshot=st.calculated_gpa,
                fee_status=fee,
                fee_paid_at=now - timedelta(days=10) if fee == FeeStatus.PAID else None,
                submitted_at=None if status_val == ApplicationStatus.DRAFT else now - timedelta(days=14),
                source_channel=channel,
                status_history=[
                    {"from": None, "to": "DRAFT", "at": (now - timedelta(days=20)).isoformat(), "by": st.user_id, "reason": "Draft started"},
                    *([{"from": "DRAFT", "to": status_val.value, "at": (now - timedelta(days=5)).isoformat(), "by": officer.id, "reason": "Workflow progressed"}] if status_val != ApplicationStatus.DRAFT else []),
                ],
            )
            db.add(a)
            db.flush()
            return a

        app1 = make_app("APP-2026-A101", st1, prog_msai, ApplicationStatus.UNDER_REVIEW, FeeStatus.PAID, "Search Campaign", "I aspire to build trustworthy, interpretable AI systems for healthcare and education at Nexgile-EduSage.")
        app2 = make_app("APP-2026-A102", st2, prog_rob, ApplicationStatus.ACCEPTED, FeeStatus.PAID, "University Fair", "My robotics capstone focused on autonomous navigation in dynamic hospital corridors.")
        app3 = make_app("APP-2026-A103", st3, prog_bscs, ApplicationStatus.SUBMITTED, FeeStatus.PAID, "Social Media", "Combining software architecture with human-centered design motivates my pursuit of computer science.")
        app4 = make_app("APP-2026-A104", st4, prog_mba, ApplicationStatus.ENROLLED, FeeStatus.PAID, "Alumni Referral", "After four years leading analytics teams, I am ready to accelerate enterprise strategy through the EMBA.")
        app5 = make_app("APP-2026-A105", st5, prog_msai, ApplicationStatus.WAITLISTED, FeeStatus.PAID, "Webinar", "Passionate about multilingual NLP models and low-resource language translation.")
        app6 = make_app("APP-2026-A106", st6, prog_biomed, ApplicationStatus.DOCUMENT_VERIFICATION, FeeStatus.UNPAID, "Direct Portal", "I want to use digital health informatics to improve rural patient care access.")
        app7 = make_app("APP-2026-A107", st1, prog_mba, ApplicationStatus.DRAFT, FeeStatus.UNPAID, "Direct Portal", "Exploring the intersection of AI product leadership and business strategy.")

        db.add(ApplicationAnswer(application_id=app1.id, field_key="research_track", field_label="Preferred Research Track", answer_value="Responsible AI"))
        db.add(ApplicationAnswer(application_id=app1.id, field_key="programming_exp", field_label="Years of Python/ML Experience", answer_value="3"))

        # Sample documents (persisted placeholder text files so downloads work!)
        sample_dir = settings.upload_path / f"app_{app1.id}"
        sample_dir.mkdir(parents=True, exist_ok=True)
        transcript_file = sample_dir / "seed_transcript_aarav.txt"
        transcript_file.write_text("Official Transcript Summary — Aarav Sharma | GPA: 3.85/4.00 | IIT Bombay", encoding="utf-8")
        sop_file = sample_dir / "seed_sop_aarav.txt"
        sop_file.write_text("Statement of Purpose — Aarav Sharma | Research Focus: Responsible AI", encoding="utf-8")

        db.add_all([
            Document(
                application_id=app1.id, uploaded_by_id=s_user1.id, document_type=DocumentType.TRANSCRIPT,
                original_filename="official_transcript_aarav.txt", stored_path=f"app_{app1.id}/seed_transcript_aarav.txt",
                mime_type="text/plain", file_size_bytes=transcript_file.stat().st_size,
                verification_status=VerificationStatus.VERIFIED, ocr_extracted_text="GPA: 3.85/4.00 IIT Bombay",
            ),
            Document(
                application_id=app1.id, uploaded_by_id=s_user1.id, document_type=DocumentType.STATEMENT_OF_PURPOSE,
                original_filename="statement_of_purpose_aarav.txt", stored_path=f"app_{app1.id}/seed_sop_aarav.txt",
                mime_type="text/plain", file_size_bytes=sop_file.stat().st_size,
                verification_status=VerificationStatus.PENDING, ocr_extracted_text="Research Focus: Responsible AI",
            ),
            Document(
                application_id=app6.id, uploaded_by_id=s_user6.id, document_type=DocumentType.IDENTITY_PROOF,
                original_filename="passport_scan.txt", stored_path=f"app_{app1.id}/seed_transcript_aarav.txt",
                mime_type="text/plain", file_size_bytes=64,
                verification_status=VerificationStatus.PENDING, ocr_extracted_text="[OCR-Basic Mode] Identity proof awaiting verification.",
            ),
        ])

        # 8. Review Assignments, Scores & Comments
        ra1 = ReviewAssignment(
            application_id=app1.id, reviewer_id=rev1.id, rubric_id=rubric_grad.id,
            assigned_by_id=officer.id, status=ReviewAssignmentStatus.IN_PROGRESS,
            due_date=now + timedelta(days=7),
        )
        ra2 = ReviewAssignment(
            application_id=app2.id, reviewer_id=rev2.id, rubric_id=rubric_grad.id,
            assigned_by_id=officer.id, status=ReviewAssignmentStatus.COMPLETED,
            recommendation=RecommendationType.STRONG_ADMIT, weighted_total_score=91.5,
            completed_at=now - timedelta(days=3),
        )
        ra3 = ReviewAssignment(
            application_id=app5.id, reviewer_id=rev1.id, rubric_id=rubric_grad.id,
            assigned_by_id=officer.id, status=ReviewAssignmentStatus.COMPLETED,
            recommendation=RecommendationType.WAITLIST, weighted_total_score=74.0,
            completed_at=now - timedelta(days=2),
        )
        db.add_all([ra1, ra2, ra3])
        db.flush()

        db.add_all([
            ReviewScore(assignment_id=ra2.id, criterion_key="academics", criterion_label="Academic Excellence & GPA", score=9.2, max_score=10, weight=35),
            ReviewScore(assignment_id=ra2.id, criterion_key="sop", criterion_label="Statement of Purpose & Fit", score=9.0, max_score=10, weight=25),
            ReviewScore(assignment_id=ra2.id, criterion_key="experience", criterion_label="Projects / Research / Work Experience", score=9.3, max_score=10, weight=25),
            ReviewScore(assignment_id=ra2.id, criterion_key="recommendations", criterion_label="Letters of Recommendation", score=9.0, max_score=10, weight=15),
            ReviewComment(assignment_id=ra2.id, author_id=reviewer_u2.id, content="Outstanding robotics portfolio and strong faculty endorsements.", is_internal=True),
            ReviewComment(assignment_id=ra3.id, author_id=reviewer_u1.id, content="Promising NLP interests; recommend active waitlist placement.", is_internal=True),
        ])

        # 9. Admission Decisions & Enrollment
        dec_acc = AdmissionDecision(
            application_id=app2.id, decision=DecisionType.ACCEPTED, decided_by_id=officer.id,
            human_approved=True, decision_date=now - timedelta(days=2),
            rationale="Unanimous committee support with high robotics rubric evaluation.",
            admission_letter_content="Dear Priya Patel,\n\nCongratulations! We are thrilled to offer you admission to the M.S. in Robotics Engineering for Fall 2027.",
        )
        dec_enr = AdmissionDecision(
            application_id=app4.id, decision=DecisionType.ACCEPTED, decided_by_id=admin.id,
            human_approved=True, decision_date=now - timedelta(days=12),
            rationale="Exemplary leadership trajectory and analytics portfolio.",
            admission_letter_content="Dear Sofia Chen,\n\nWelcome to the Executive MBA in Analytics cohort at Nexgile-EduSage University!",
            offer_accepted=True, offer_responded_at=now - timedelta(days=8),
        )
        dec_wl = AdmissionDecision(
            application_id=app5.id, decision=DecisionType.WAITLISTED, decided_by_id=officer.id,
            human_approved=True, decision_date=now - timedelta(days=1), waitlist_rank=3,
            rationale="Strong applicant placed on active waitlist pending seat availability.",
            admission_letter_content="Dear Daniel Kim,\n\nYour application has been placed on our active waitlist (Rank #3).",
        )
        db.add_all([dec_acc, dec_enr, dec_wl])

        enr4 = EnrollmentRecord(
            application_id=app4.id, enrollment_number="ENR-2026-4001",
            deposit_amount=1000.0, deposit_status=DepositStatus.PAID, deposit_paid_at=now - timedelta(days=6),
            enrolled_at=now - timedelta(days=6), tuition_total=54000.0, scholarship_offset=15000.0, net_tuition_due=39000.0,
            orientation_completed=True, registration_status="ENROLLED",
        )
        db.add(enr4)

        # 10. Campaigns, Leads, Communications, Appointments, Events
        camp1 = Campaign(
            name="Global AI Scholars 2027", slug="global-ai-scholars-2027", channel="Search",
            description="Digital recruitment campaign targeting top AI & CS graduates globally.",
            landing_page_headline="Launch Your Career in Responsible AI at Nexgile-EduSage",
            landing_page_content="Join our world-class faculty, cutting-edge GPU labs, and generous merit fellowships for Fall 2027.",
            budget=45000.0, spent=28400.0, start_date=date(2026, 9, 1), end_date=date(2027, 3, 1),
            target_leads=250, program_id=prog_msai.id,
        )
        camp2 = Campaign(
            name="Campus Open House Series", slug="campus-open-house-2027", channel="Fair",
            description="Hybrid campus tours, faculty Q&A panels, and live portfolio reviews.",
            landing_page_headline="Experience Campus Life & Meet Admissions Advisors",
            landing_page_content="Reserve your seat for an interactive campus tour or virtual livestream session.",
            budget=18000.0, spent=9200.0, start_date=date(2026, 10, 1), end_date=date(2027, 2, 20),
            target_leads=120,
        )
        db.add_all([camp1, camp2])
        db.flush()

        lead1 = Lead(first_name="Meera", last_name="Nair", email="meera.nair@example.com", phone="+1-555-0301", source="Search", campaign_id=camp1.id, interested_program_id=prog_msai.id, assigned_counselor_id=counselor.id, status=LeadStatus.QUALIFIED, lead_score=86.0, engagement_count=5, gpa_estimate=3.8, country="India", inquiry_message="Interested in AI fellowships and GRE waiver eligibility.")
        lead2 = Lead(first_name="Liam", last_name="O'Connor", email="liam.oconnor@example.com", phone="+1-555-0302", source="Webinar", campaign_id=camp2.id, interested_program_id=prog_bscs.id, assigned_counselor_id=counselor.id, status=LeadStatus.CONTACTED, lead_score=72.0, engagement_count=3, gpa_estimate=3.5, country="Ireland", inquiry_message="Would love to schedule a virtual campus tour.")
        lead3 = Lead(first_name="Fatima", last_name="Al-Sayed", email="fatima.alsayed@example.com", phone="+1-555-0303", source="Referral", campaign_id=camp1.id, interested_program_id=prog_mba.id, assigned_counselor_id=counselor.id, status=LeadStatus.APPLIED, lead_score=91.0, engagement_count=6, gpa_estimate=3.7, country="UAE")
        lead4 = Lead(first_name="Noah", last_name="Schmidt", email="noah.schmidt@example.com", source="Social", campaign_id=camp2.id, interested_program_id=prog_rob.id, assigned_counselor_id=counselor.id, status=LeadStatus.NEW, lead_score=54.0, engagement_count=1, gpa_estimate=3.2, country="Germany")
        lead5 = Lead(first_name="Isabella", last_name="Rossi", email="isabella.rossi@example.com", source="Fair", campaign_id=camp2.id, interested_program_id=prog_biomed.id, assigned_counselor_id=counselor.id, status=LeadStatus.ENROLLED, lead_score=95.0, engagement_count=8, gpa_estimate=3.9, country="Italy")
        db.add_all([lead1, lead2, lead3, lead4, lead5])
        db.flush()

        db.add_all([
            Communication(lead_id=lead1.id, sender_id=counselor.id, channel=CommunicationChannel.EMAIL, recipient_email=lead1.email, recipient_type="LEAD", subject="Welcome to Nexgile-EduSage MS-AI", body="Hi Meera, thank you for your inquiry! Here is our Fall 2027 fellowship guide.", sent_at=now - timedelta(days=3)),
            Communication(student_user_id=s_user1.id, sender_id=counselor.id, channel=CommunicationChannel.EMAIL, recipient_email=s_user1.email, recipient_type="STUDENT", subject="Document Verification Reminder", body="Hi Aarav, please upload your recommendation letters to complete your MS-AI dossier.", sent_at=now - timedelta(days=1)),
        ])

        db.add_all([
            Appointment(student_user_id=s_user1.id, counselor_id=counselor.id, title="MS-AI Portfolio & Scholarship Advising", appointment_type="ADVISING", scheduled_at=now + timedelta(days=2), duration_minutes=30, meeting_link="https://meet.nexgile-edusage.edu/advising-101", status=AppointmentStatus.CONFIRMED),
            Appointment(lead_id=lead2.id, counselor_id=counselor.id, title="Prospective Student Intro Call", appointment_type="ADVISING", scheduled_at=now + timedelta(days=4), duration_minutes=30, meeting_link="https://meet.nexgile-edusage.edu/intro-202", status=AppointmentStatus.SCHEDULED),
        ])

        ev1 = Event(title="Fall 2027 Virtual AI Open House", description="Meet faculty, explore GPU research labs, and get live Q&A on admissions & scholarships.", event_type=EventType.VIRTUAL, program_id=prog_msai.id, campaign_id=camp1.id, start_time=now + timedelta(days=10), end_time=now + timedelta(days=10, hours=2), virtual_link="https://events.nexgile-edusage.edu/ai-open-house", capacity=250)
        ev2 = Event(title="Boston Campus Discovery Day", description="Guided campus tour, residence hall visit, and 1-on-1 counselor clinics.", event_type=EventType.CAMPUS, campaign_id=camp2.id, start_time=now + timedelta(days=21), end_time=now + timedelta(days=21, hours=4), location="Innovation Hall, 120 University Way, Boston", capacity=120)
        db.add_all([ev1, ev2])
        db.flush()

        db.add_all([
            EventRegistration(event_id=ev1.id, user_id=s_user1.id, attendee_name=s_user1.full_name, attendee_email=s_user1.email, qr_code_token="QR-1-AARAV101", checked_in=True, checked_in_at=now - timedelta(hours=2)),
            EventRegistration(event_id=ev1.id, lead_id=lead1.id, attendee_name="Meera Nair", attendee_email=lead1.email, qr_code_token="QR-1-MEERA202", checked_in=False),
            EventRegistration(event_id=ev2.id, user_id=s_user2.id, attendee_name=s_user2.full_name, attendee_email=s_user2.email, qr_code_token="QR-2-PRIYA303", checked_in=False),
        ])

        # 11. Scholarships & Financial Aid Awards
        schol_merit = Scholarship(name="Chancellor's Merit Fellowship", code="SCH-MERIT-27", category="MERIT", description="Awarded to exceptional applicants demonstrating outstanding academic achievement.", amount=15000.0, total_budget=300000.0, max_awards=20, min_gpa=3.6, deadline=date(2027, 3, 1))
        schol_firstgen = Scholarship(name="First-Generation Trailblazer Grant", code="SCH-FGEN-27", category="DIVERSITY", description="Supports first-generation university scholars pursuing STEM and health degrees.", amount=10000.0, total_budget=150000.0, max_awards=15, min_gpa=3.0, deadline=date(2027, 3, 15))
        schol_need = Scholarship(name="EduSage Need-Based Tuition Aid", code="SCH-NEED-27", category="NEED", description="Financial-need grant requiring income verification.", amount=12000.0, total_budget=240000.0, max_awards=20, min_gpa=2.7, deadline=date(2027, 4, 1))
        db.add_all([schol_merit, schol_firstgen, schol_need])
        db.flush()

        sa1 = ScholarshipApplication(scholarship_id=schol_merit.id, student_id=st4.id, admission_application_id=app4.id, essay="Committed to advancing equitable analytics leadership.", household_income=62000.0, financial_need_verified=True, status=ScholarshipApplicationStatus.APPROVED, submitted_at=now - timedelta(days=11), verified_by_id=finaid.id)
        sa2 = ScholarshipApplication(scholarship_id=schol_merit.id, student_id=st1.id, admission_application_id=app1.id, essay="Researching interpretable AI for accessible education.", household_income=48000.0, financial_need_verified=False, status=ScholarshipApplicationStatus.UNDER_VERIFICATION, submitted_at=now - timedelta(days=5))
        sa3 = ScholarshipApplication(scholarship_id=schol_firstgen.id, student_id=st2.id, admission_application_id=app2.id, essay="As the first engineer in my family, I aim to mentor future builders.", household_income=36000.0, financial_need_verified=True, status=ScholarshipApplicationStatus.SUBMITTED, submitted_at=now - timedelta(days=3))
        db.add_all([sa1, sa2, sa3])
        db.flush()

        db.add(
            FinancialAidAward(
                scholarship_application_id=sa1.id, awarded_amount=15000.0, award_type="SCHOLARSHIP",
                awarded_by_id=finaid.id, awarded_at=now - timedelta(days=7), status="ACCEPTED",
                disbursement_term="Fall 2027", notes="Applied directly to Executive MBA tuition balance.",
            )
        )

        # 12. RAG Knowledge Base Documents
        db.add_all([
            KnowledgeDocument(
                title="Application Deadlines & Admission Cycles",
                category="DEADLINE",
                source_reference="handbook://admissions/cycles-2027",
                tags=["deadline", "fall 2027", "spring 2027", "intake", "apply"],
                content="Fall 2027 priority deadline is March 15, 2027 with decisions released by April 30, 2027 and enrollment deposit due May 31, 2027. Spring 2027 applications close January 15, 2027.",
            ),
            KnowledgeDocument(
                title="Required Application Documents",
                category="DOCUMENT",
                source_reference="handbook://admissions/documents",
                tags=["documents", "transcript", "sop", "recommendation", "resume", "passport"],
                content="Graduate programs require official academic transcripts, a Statement of Purpose (500–1000 words), two recommendation letters, a current resume/CV, and government ID/passport proof. Undergraduate programs require transcripts, personal statement, and ID proof.",
            ),
            KnowledgeDocument(
                title="Eligibility & GPA Requirements",
                category="ELIGIBILITY",
                source_reference="handbook://admissions/eligibility",
                tags=["eligibility", "gpa", "gre", "sat", "toefl", "international"],
                content="Minimum GPA is 3.2 for M.S. in AI, 3.1 for M.S. Robotics, 3.0 for B.S. CS and Executive MBA, and 2.8 for Health Informatics. International applicants are encouraged to submit TOEFL (95+ recommended for graduate) or equivalent English proficiency scores.",
            ),
            KnowledgeDocument(
                title="Scholarships & Financial Aid Guide",
                category="SCHOLARSHIP",
                source_reference="handbook://financial-aid/scholarships",
                tags=["scholarship", "financial aid", "grant", "merit", "need", "funding"],
                content="Nexgile-EduSage offers the Chancellor's Merit Fellowship ($15,000, min GPA 3.6), First-Generation Trailblazer Grant ($10,000, min GPA 3.0), and Need-Based Tuition Aid ($12,000, min GPA 2.7, income verification required). Scholarships stack directly against net tuition upon enrollment.",
            ),
            KnowledgeDocument(
                title="Application Review & Decision Policy",
                category="FAQ",
                source_reference="handbook://admissions/review-policy",
                tags=["decision", "review", "committee", "ai", "appeal", "waitlist"],
                content="Every application receives a holistic human evaluation using weighted academic rubrics. Automated ML scores are strictly advisory—final admission decisions always require authorized human committee approval. Rejected or waitlisted applicants may submit a formal appeal via the Student Portal.",
            ),
            KnowledgeDocument(
                title="Enrollment Deposit & Orientation",
                category="FAQ",
                source_reference="handbook://enrollment/deposit",
                tags=["deposit", "enrollment", "orientation", "tuition", "offer"],
                content="Accepted students confirm their seat by accepting the offer letter and paying the program enrollment deposit ($350–$1,000 depending on degree). Deposits are credited toward first-semester tuition.",
            ),
        ])

        # 13. Notifications, Sample AI Chat, and Audit Logs
        db.add_all([
            Notification(user_id=s_user1.id, title="Welcome to Nexgile-EduSage!", message="Complete your remaining MS-AI document uploads before March 15, 2027.", category="APPLICATION", link="/student/applications"),
            Notification(user_id=s_user1.id, title="Upcoming Advising Session", message="MS-AI Portfolio & Scholarship Advising confirmed with Elena Rostova.", category="APPOINTMENT", link="/student/events"),
            Notification(user_id=reviewer_u1.id, title="Pending Application Review", message="APP-2026-A101 (Aarav Sharma — M.S. in AI) is awaiting your rubric score.", category="REVIEW", link="/reviewer"),
            Notification(user_id=admin.id, title="Executive Cycle Active", message="Fall 2027 intake is open with 7 active applications across 5 programs.", category="SYSTEM", link="/admin"),
        ])

        conv = ChatConversation(user_id=s_user1.id, title="Fall 2027 deadlines & scholarships", status="OPEN")
        db.add(conv)
        db.flush()
        db.add_all([
            ChatMessage(conversation_id=conv.id, sender_role="user", content="What are the Fall 2027 deadlines and scholarships?"),
            ChatMessage(
                conversation_id=conv.id,
                sender_role="assistant",
                content="Fall 2027 priority deadline is **March 15, 2027** (decisions by April 30, 2027). Scholarships include the **Chancellor's Merit Fellowship ($15,000)**, **First-Generation Trailblazer Grant ($10,000)**, and **Need-Based Tuition Aid ($12,000)**.",
                sources=[{"title": "Application Deadlines & Admission Cycles", "reference": "handbook://admissions/cycles-2027"}],
                confidence_score=0.89,
                provider="rag-fallback",
            ),
        ])

        db.add(AuditLog(actor_id=super_admin.id, action="SEED_INITIALIZED", entity_type="System", entity_id="1", details={"note": "Initial institutional dataset loaded"}))
        db.commit()
        print("Seed data created successfully! Demo password for all accounts:", DEMO_PASSWORD)
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
