"""Helpers used ONLY inside the assignment module."""


def describe_assignment(action: str, assignment_id: int, patient_id: int, doctor_id: int) -> str:
    """One-line summary used by service log entries."""
    return f"{action} | assignment_id={assignment_id} patient_id={patient_id} doctor_id={doctor_id}"
