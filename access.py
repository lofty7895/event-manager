
from sqlalchemy import func
import database_schema as ds
from database_connector import session as SessionLocal

def role_for(db, email):
    email = (email or "").strip().lower()
    if not email:
        return None, None
    organiser = (
        db.query(ds.organisers)
        .filter(func.lower(ds.organisers.email_id) == email)
        .first()
    )
    if db.query(ds.admins).filter(func.lower(ds.admins.email_id) == email).first():
        return "admin", organiser
    if organiser:
        return "organiser", organiser
    if db.query(ds.students).filter(func.lower(ds.students.email_id) == email).first():
        return "student", None
    return None, None


def role_of_email(email):
    db = SessionLocal()
    try:
        return role_for(db, email)[0]
    finally:
        db.close()