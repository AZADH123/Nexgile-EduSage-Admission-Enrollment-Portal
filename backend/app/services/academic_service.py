"""Academic domain services: GPA calculation, profile completion, programs, and institutions."""

from sqlalchemy.orm import Session

from app.models.academic import Student, Transcript

GRADE_POINT_MAP = {
    "A+": 4.0,
    "A": 4.0,
    "A-": 3.7,
    "B+": 3.3,
    "B": 3.0,
    "B-": 2.7,
    "C+": 2.3,
    "C": 2.0,
    "C-": 1.7,
    "D+": 1.3,
    "D": 1.0,
    "D-": 0.7,
    "F": 0.0,
}


def letter_to_grade_points(grade_letter: str) -> float:
    """Convert standard letter grade to 4.0 GPA scale."""
    normalized = grade_letter.strip().upper()
    if normalized not in GRADE_POINT_MAP:
        raise ValueError(f"Unsupported grade letter '{grade_letter}'. Valid: {sorted(GRADE_POINT_MAP.keys())}")
    return GRADE_POINT_MAP[normalized]


def recalculate_student_gpa(db: Session, student: Student) -> float | None:
    """Compute weighted GPA across all student transcripts and persist it."""
    rows = db.query(Transcript).filter(Transcript.student_id == student.id).all()
    if not rows:
        return student.calculated_gpa
    total_credits = sum(r.credits for r in rows if r.credits > 0)
    if total_credits <= 0:
        return None
    weighted_sum = sum(r.grade_points * r.credits for r in rows if r.credits > 0)
    gpa = round(weighted_sum / total_credits, 2)
    student.calculated_gpa = gpa
    db.flush()
    return gpa


def calculate_profile_completion(student: Student) -> int:
    """Calculate percentage completion of a student's admission profile."""
    fields = [
        student.date_of_birth,
        student.gender,
        student.nationality,
        student.address,
        student.city,
        student.country,
        student.guardian_name,
        student.guardian_email,
        student.high_school_name or student.previous_institution,
        student.graduation_year,
        student.calculated_gpa,
        student.bio,
    ]
    filled = sum(1 for val in fields if val is not None and val != "")
    return int(round((filled / len(fields)) * 100))
