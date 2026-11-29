import os, datetime as dt
from sqlalchemy import create_engine, Column, Integer, String, Text, Boolean, Float, DateTime, ForeignKey, LargeBinary
from sqlalchemy.orm import declarative_base, sessionmaker
engine = create_engine(os.getenv("DATABASE_URL", "sqlite:///./faceid.db"), connect_args={"check_same_thread": False} if "sqlite" in os.getenv("DATABASE_URL", "sqlite") else {})
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()
now = lambda: dt.datetime.utcnow()
class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True); username = Column(String, unique=True, index=True)
    name = Column(String); pw = Column(String); role = Column(String); classes = Column(String, default=""); active = Column(Boolean, default=True)
class Student(Base):
    __tablename__ = "students"
    id = Column(Integer, primary_key=True); usn = Column(String, unique=True, index=True); name = Column(String)
    class_name = Column(String, index=True); consent = Column(Boolean, default=False); embeddings = Column(Text, default="[]")
    face_photo = Column(LargeBinary, nullable=True)
class FacePhoto(Base):
    __tablename__ = "face_photos"
    id = Column(Integer, primary_key=True); student_id = Column(Integer, ForeignKey("students.id"), index=True)
    content_type = Column(String, nullable=False); photo_data = Column(LargeBinary, nullable=False)
class AttSession(Base):
    __tablename__ = "sessions"
    id = Column(Integer, primary_key=True); class_name = Column(String); subject = Column(String); user_id = Column(Integer, ForeignKey("users.id"))
    created = Column(DateTime, default=now); confirmed = Column(Boolean, default=False); faces = Column(Integer, default=0)
    confidence = Column(Float, nullable=True); flags = Column(Text, default="[]"); demo = Column(Boolean, default=False)
class AttendancePhoto(Base):
    __tablename__ = "attendance_photos"
    id = Column(Integer, primary_key=True); session_id = Column(Integer, ForeignKey("sessions.id"), index=True)
    content_type = Column(String, nullable=False); photo_data = Column(LargeBinary, nullable=False)
class Record(Base):
    __tablename__ = "records"
    id = Column(Integer, primary_key=True); session_id = Column(Integer, ForeignKey("sessions.id"), index=True)
    student_id = Column(Integer, ForeignKey("students.id")); status = Column(String); similarity = Column(Float, nullable=True); confidence = Column(Float, nullable=True)
class Audit(Base):
    __tablename__ = "audit"
    id = Column(Integer, primary_key=True); user_id = Column(Integer); role = Column(String); action = Column(String)
    detail = Column(Text); session_id = Column(Integer, nullable=True); ts = Column(DateTime, default=now)
class Grievance(Base):
    __tablename__ = "grievances"
    id = Column(Integer, primary_key=True); student_id = Column(Integer, ForeignKey("students.id"), index=True)
    category = Column(String); subject = Column(String); details = Column(Text); status = Column(String, default="Received")
    created = Column(DateTime, default=now)
    attachment_name = Column(String, nullable=True); attachment_type = Column(String, nullable=True)
    attachment_data = Column(LargeBinary, nullable=True)
class LectureFeedback(Base):
    __tablename__ = "lecture_feedback"
    id = Column(Integer, primary_key=True); student_id = Column(Integer, ForeignKey("students.id"), index=True)
    subject = Column(String); lecturer = Column(String); rating = Column(Integer); comments = Column(Text)
    created = Column(DateTime, default=now)
    attachment_name = Column(String, nullable=True); attachment_type = Column(String, nullable=True)
    attachment_data = Column(LargeBinary, nullable=True)
