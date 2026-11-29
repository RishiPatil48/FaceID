import os, re, json, hashlib, hmac, datetime as dt
import jwt
from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Form, Response
from fastapi.security import HTTPBearer
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError
from .models import *
from . import ai
SECRET = os.getenv("SECRET_KEY", "dev-secret-change-me"); EDIT_MIN = 60
MAX_ATTACHMENT_BYTES = 5 * 1024 * 1024
MAX_FACE_PHOTO_BYTES = 5 * 1024 * 1024
MAX_FACE_ENROLLMENT_PHOTOS = 3
MAX_CLASS_PHOTO_BYTES = 20 * 1024 * 1024
MAX_CLASS_PHOTO_FILES = 10
ATTACHMENT_TYPES = {".pdf": "application/pdf", ".png": "image/png", ".jpg": "image/jpeg",
                    ".jpeg": "image/jpeg", ".txt": "text/plain"}
app = FastAPI(title="Face ID"); bearer = HTTPBearer(); Base.metadata.create_all(engine)
def ensure_storage_columns():
    column_types = {
        "grievances": {"attachment_name": String().compile(dialect=engine.dialect),
                       "attachment_type": String().compile(dialect=engine.dialect),
                       "attachment_data": LargeBinary().compile(dialect=engine.dialect)},
        "lecture_feedback": {"attachment_name": String().compile(dialect=engine.dialect),
                             "attachment_type": String().compile(dialect=engine.dialect),
                             "attachment_data": LargeBinary().compile(dialect=engine.dialect)},
        "students": {"face_photo": LargeBinary().compile(dialect=engine.dialect)}
    }
    with engine.begin() as connection:
        for table_name, columns in column_types.items():
            existing = {column["name"] for column in inspect(engine).get_columns(table_name)}
            for column_name, column_type in columns.items():
                if column_name not in existing:
                    connection.execute(text(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_type}"))
ensure_storage_columns()
def hp(p, salt=b"faceid-salt"): return hashlib.pbkdf2_hmac("sha256", p.encode(), salt, 200_000).hex()
def db():
    d = SessionLocal()
    try: yield d
    finally: d.close()
def user(tok=Depends(bearer), d=Depends(db)):
    try: u = d.get(User, jwt.decode(tok.credentials, SECRET, algorithms=["HS256"])["uid"])
    except Exception: raise HTTPException(401, "Session expired. Please log in again.")
    if not u or not u.active: raise HTTPException(403, "Account disabled")
    return u
def admin(u=Depends(user)):
    if u.role != "admin": raise HTTPException(403, "Admin only")
    return u
def log(d, u, action, detail="", sid=None): d.add(Audit(user_id=u.id, role=u.role, action=action, detail=detail, session_id=sid)); d.commit()
@app.on_event("startup")
def seed():
    d = SessionLocal()
    if not d.query(User).first():
        d.add_all([User(username="admin", name="Admin", pw=hp("admin123"), role="admin"),
                   User(username="lecturer", name="Demo Lecturer", pw=hp("lecturer123"), role="lecturer", classes="CSE-A,CSE-B")])
        for i, n in enumerate(["Asha", "Bharath", "Chitra", "Deepak", "Esha", "Farhan"], 1): d.add(Student(usn=f"1AB23CS00{i}", name=n, class_name="CSE-A", consent=True))
        d.commit()
    demo_lecturer = d.query(User).filter_by(username="lecturer", role="lecturer").first()
    if demo_lecturer:
        sections = [section.strip() for section in (demo_lecturer.classes or "").split(",") if section.strip()]
        if "CSE-B" not in sections:
            demo_lecturer.classes = ",".join(sections + ["CSE-B"])
            d.commit()
    demo_student = d.query(Student).filter_by(usn="1AB23CS001").first()
    if demo_student and not d.query(User).filter_by(username=demo_student.usn).first():
        d.add(User(username=demo_student.usn, name=demo_student.name, pw=hp("student123"),
                   role="student", classes=demo_student.class_name))
        d.commit()
    for usn, name in (("1AB23CS007", "Gagan"), ("1AB23CS008", "Harini"), ("1AB23CS009", "Ishaan")):
        if not d.query(Student).filter_by(usn=usn).first():
            d.add(Student(usn=usn, name=name, class_name="CSE-B"))
    d.commit()
    d.close()
class Login(BaseModel): username: str; password: str; remember: bool = False; portal: str = "staff"
@app.post("/api/auth/login")
def login(b: Login, d=Depends(db)):
    if b.portal not in ("student", "staff"): raise HTTPException(400, "Invalid account type")
    username = b.username.strip().upper() if b.portal == "student" else b.username.strip()
    u = d.query(User).filter_by(username=username).first()
    if not u or not hmac.compare_digest(u.pw, hp(b.password)): raise HTTPException(401, "Wrong username or password")
    if not u.active: raise HTTPException(403, "Account is disabled")
    if (b.portal == "student") != (u.role == "student"): raise HTTPException(401, "Wrong username or password")
    exp = dt.datetime.utcnow() + dt.timedelta(days=7 if b.remember else 1); log(d, u, "login")
    return {"token": jwt.encode({"uid": u.id, "exp": exp}, SECRET, "HS256"), "role": u.role, "name": u.name}
class StudentSignup(BaseModel): usn: str; password: str = Field(min_length=8, max_length=128)
@app.post("/api/auth/student-signup")
def student_signup(b: StudentSignup, d=Depends(db)):
    usn = b.usn.strip().upper()
    student = d.query(Student).filter_by(usn=usn).first()
    if not student: raise HTTPException(400, "USN not found. Ask your college to add you first.")
    if d.query(User).filter_by(username=usn).first(): raise HTTPException(409, "An account already exists for this USN.")
    u = User(username=usn, name=student.name, pw=hp(b.password), role="student", classes=student.class_name)
    d.add(u)
    try: d.commit()
    except IntegrityError:
        d.rollback()
        raise HTTPException(409, "An account already exists for this USN.")
    log(d, u, "student_signup", usn)
    exp = dt.datetime.utcnow() + dt.timedelta(days=1)
    return {"token": jwt.encode({"uid": u.id, "exp": exp}, SECRET, "HS256"), "role": u.role, "name": u.name}
@app.get("/api/auth/me")
def me(u=Depends(user)): return {"id": u.id, "name": u.name, "role": u.role, "classes": u.classes.split(",") if u.classes else [], "ai_mode": "real" if ai.REAL else "demo"}
def allowed(u, cls): return u.role == "admin" or (u.role != "student" and cls in u.classes.split(","))
def can_enroll_student(u, student):
    return u.role == "admin" or (
        u.role == "lecturer" and student.class_name in (u.classes or "").split(",")
    )
def sdict(s, d):
    embeddings = [embedding for embedding in json.loads(s.embeddings or "[]")
                  if len(embedding) == ai.EMBEDDING_DIM]
    return {"id": s.id, "usn": s.usn, "name": s.name, "class_name": s.class_name, "consent": s.consent,
            "enrolled": len(embeddings) > 0, "samples": len(embeddings), "photo_saved": s.face_photo is not None}
@app.get("/api/students")
def students(q: str = "", class_name: str = "", u=Depends(user), d=Depends(db)):
    qs = d.query(Student)
    if class_name: qs = qs.filter_by(class_name=class_name)
    return [sdict(s, d) for s in qs.all() if allowed(u, s.class_name) and q.lower() in (s.name + s.usn).lower()]
@app.get("/api/students/{sid}/photo")
def student_photo(sid: int, u=Depends(user), d=Depends(db)):
    student = d.get(Student, sid)
    if not student: raise HTTPException(404, "Student not found")
    if not can_enroll_student(u, student) and not (u.role == "student" and u.username == student.usn):
        raise HTTPException(404, "Not found")
    photo = d.query(FacePhoto).filter_by(student_id=sid).order_by(FacePhoto.id).first()
    if photo:
        return Response(content=photo.photo_data, media_type=photo.content_type,
                        headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "no-store"})
    if student.face_photo:
        media_type = "image/png" if student.face_photo.startswith(b"\x89PNG\r\n\x1a\n") else "image/jpeg"
        return Response(content=student.face_photo, media_type=media_type,
                        headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "no-store"})
    raise HTTPException(404, "Student photo not found")
class StudentIn(BaseModel): usn: str; name: str; class_name: str; consent: bool = False
@app.post("/api/students")
def add_student(b: StudentIn, u=Depends(admin), d=Depends(db)):
    if d.query(Student).filter_by(usn=b.usn).first(): raise HTTPException(400, "USN already exists")
    s = Student(**b.dict()); d.add(s); d.commit(); log(d, u, "student_create", b.usn); return sdict(s, d)
@app.delete("/api/students/{sid}")
def del_student(sid: int, u=Depends(admin), d=Depends(db)):
    s = d.get(Student, sid)
    d.query(FacePhoto).filter_by(student_id=sid).delete()
    d.delete(s); d.commit(); log(d, u, "student_delete", s.usn); return {"ok": True}
@app.get("/api/classes")
def classes(u=Depends(user), d=Depends(db)): return sorted({s.class_name for s in d.query(Student).all() if allowed(u, s.class_name)})
@app.post("/api/faces/enroll/{sid}")
async def enroll(sid: int, files: list[UploadFile] = File(...), u=Depends(user), d=Depends(db)):
    s = d.get(Student, sid)
    if not s: raise HTTPException(404, "Student not found")
    if not can_enroll_student(u, s):
        raise HTTPException(403, "Only admins or the student's assigned lecturer can enroll photos.")
    if not s.consent: raise HTTPException(400, "Written consent is required before face enrollment")
    if not 1 <= len(files) <= MAX_FACE_ENROLLMENT_PHOTOS:
        raise HTTPException(400, f"Enroll with one to {MAX_FACE_ENROLLMENT_PHOTOS} student photos.")
    images = []
    for f in files:
        if f.content_type not in ("image/jpeg", "image/png"):
            raise HTTPException(400, "Enrollment photos must be JPG or PNG images.")
        image_data = await f.read(MAX_FACE_PHOTO_BYTES + 1)
        if not image_data: raise HTTPException(400, "An enrollment photo is empty.")
        if len(image_data) > MAX_FACE_PHOTO_BYTES:
            raise HTTPException(413, "Each enrollment photo must be 5 MB or smaller.")
        image = ai.decode(image_data)
        if image is None:
            raise HTTPException(400, "Each enrollment photo must be a readable JPG or PNG image.")
        images.append((image_data, image, f.content_type))
    embs = []
    accepted_photos = images
    if ai.REAL:
        embs = []
        for image_data, image, _ in images:
            embedding = ai.embed_single(image)
            if not embedding:
                raise HTTPException(400, "Each enrollment photo must contain exactly one clear face. Retake the unclear photo.")
            embs.append(embedding)
    s.face_photo = accepted_photos[0][0]
    s.embeddings = json.dumps(embs)
    d.query(FacePhoto).filter_by(student_id=s.id).delete()
    d.add_all(FacePhoto(student_id=s.id, content_type=content_type, photo_data=image_data)
              for image_data, _, content_type in accepted_photos)
    d.commit()
    log(d, u, "face_enroll", f"{s.usn}: {len(accepted_photos)} photos; {len(embs)} face templates saved")
    return sdict(s, d)
@app.post("/api/faces/rebuild/{sid}")
def rebuild_face_template(sid: int, u=Depends(user), d=Depends(db)):
    s = d.get(Student, sid)
    if not s: raise HTTPException(404, "Student not found")
    if not can_enroll_student(u, s):
        raise HTTPException(403, "Only admins or the student's assigned lecturer can build face templates.")
    if not s.consent: raise HTTPException(400, "Written consent is required before face enrollment")
    saved_photos = d.query(FacePhoto).filter_by(student_id=sid).order_by(FacePhoto.id).all()
    photo_data = [photo.photo_data for photo in saved_photos] or ([s.face_photo] if s.face_photo else [])
    if not photo_data: raise HTTPException(404, "No saved student photo to process")
    if not ai.REAL:
        raise HTTPException(503, "Face recognition is unavailable. Check the OpenCV YuNet/SFace models and restart the server.")
    embeddings = []
    for data in photo_data:
        image = ai.decode(data)
        if image is None: raise HTTPException(400, "A saved enrollment photo cannot be decoded. Capture the photos again.")
        embedding = ai.embed_single(image)
        if not embedding: raise HTTPException(400, "Each saved photo must contain exactly one clear face. Capture the photos again.")
        embeddings.append(embedding)
    s.embeddings = json.dumps(embeddings)
    d.commit()
    log(d, u, "face_template_rebuild", f"{s.usn}: {len(embeddings)} saved photos processed")
    return sdict(s, d)
@app.post("/api/attendance/process")
async def process(class_name: str = Form(...), subject: str = Form(...), files: list[UploadFile] = File(...), u=Depends(user), d=Depends(db)):
    if not allowed(u, class_name): raise HTTPException(403, "Not your class")
    if not ai.REAL:
        raise HTTPException(503, "Face recognition is unavailable. Check the OpenCV YuNet/SFace models and restart the server.")
    if len(files) > MAX_CLASS_PHOTO_FILES:
        raise HTTPException(400, f"Upload no more than {MAX_CLASS_PHOTO_FILES} class photos at a time.")
    roster = d.query(Student).filter_by(class_name=class_name).all()
    rmap = {}
    for student in roster:
        embeddings = [embedding for embedding in json.loads(student.embeddings or "[]")
                      if len(embedding) == ai.EMBEDDING_DIM]
        if embeddings: rmap[student.id] = embeddings
    if not rmap: raise HTTPException(409, "No students in this class have enrolled face templates.")
    issues, flags, hits, nfaces, small = [], [], {}, 0, 0
    accepted_photos = []
    if len(rmap) < len(roster):
        flags.append(f"{len(roster) - len(rmap)} student(s) have no face template and will need manual review.")
    for f in files:
        if f.content_type not in ("image/jpeg", "image/png"):
            issues.append("Class photos must be JPG or PNG images.")
            continue
        image_data = await f.read(MAX_CLASS_PHOTO_BYTES + 1)
        if len(image_data) > MAX_CLASS_PHOTO_BYTES:
            issues.append("Each class photo must be 20 MB or smaller.")
            continue
        img = ai.decode(image_data); q = ai.quality(img)
        if q: issues += q; continue
        accepted_photos.append((f.content_type, image_data))
        fs = ai.detect(img); nfaces += len(fs)
        for m in ai.match(fs, rmap):
            small += m["small"]
            if m["student_id"] is None: flags.append("Unknown face detected"); continue
            if m["student_id"] in hits: flags.append("Duplicate match: same student matched twice")
            if m["student_id"] not in hits or m["similarity"] > hits[m["student_id"]]["similarity"]: hits[m["student_id"]] = m
    if issues: raise HTTPException(422, " ".join(dict.fromkeys(issues)) + " Please retake or upload row-wise photos.")
    if not nfaces: raise HTTPException(422, "No faces were detected. Retake the class photo and try again.")
    if small: flags.append(f"{small} face(s) under 60 px - too small to trust")
    if len(hits) != nfaces: flags.append(f"Count mismatch: {nfaces} faces, {len(hits)} students matched")
    confs = [h["confidence"] for h in hits.values()]; overall = min(confs) if confs and None not in confs else None
    if overall is None and hits: flags.append("Similarity is not a calibrated probability. Review each match before confirmation.")
    if issues: raise HTTPException(422, " ".join(dict.fromkeys(issues)) + " Please retake or upload row-wise photos.")
    if overall is not None and overall < 0.95: flags.append("Confidence below 95%: upload row-wise photos")
    sess = AttSession(class_name=class_name, subject=subject, user_id=u.id, faces=nfaces, confidence=overall, flags=json.dumps(list(dict.fromkeys(flags))), demo=not ai.REAL)
    d.add(sess); d.flush()
    for content_type, photo_data in accepted_photos:
        d.add(AttendancePhoto(session_id=sess.id, content_type=content_type, photo_data=photo_data))
    for s in roster:
        h = hits.get(s.id); d.add(Record(session_id=sess.id, student_id=s.id, status="present" if h else "absent", similarity=h and h["similarity"], confidence=h and h["confidence"]))
    d.commit(); log(d, u, "attendance_create", f"{class_name}/{subject}", sess.id); return view(sess.id, u, d)
def deadline(s): return s.created + dt.timedelta(minutes=EDIT_MIN)
def view(sid, u, d):
    s = d.get(AttSession, sid)
    if not s or not allowed(u, s.class_name): raise HTTPException(404, "Not found")
    rows = d.query(Record, Student).join(Student, Student.id == Record.student_id).filter(Record.session_id == sid).all()
    left = max(0, int((deadline(s) - dt.datetime.utcnow()).total_seconds()))
    return {"id": s.id, "class_name": s.class_name, "subject": s.subject, "faces": s.faces, "confidence": s.confidence, "demo": s.demo, "confirmed": s.confirmed,
            "photos": [{"id": photo.id, "content_type": photo.content_type}
                       for photo in d.query(AttendancePhoto).filter_by(session_id=sid).order_by(AttendancePhoto.id).all()],
            "flags": json.loads(s.flags), "seconds_left": left, "locked": left == 0,
            "records": [{"student_id": st.id, "usn": st.usn, "name": st.name, "status": r.status, "similarity": r.similarity, "confidence": r.confidence, "photo_saved": st.face_photo is not None} for r, st in rows]}
@app.get("/api/attendance/{sid}")
def get_session(sid: int, u=Depends(user), d=Depends(db)): return view(sid, u, d)
@app.get("/api/attendance/{sid}/photos/{photo_id}")
def download_attendance_photo(sid: int, photo_id: int, u=Depends(user), d=Depends(db)):
    session = d.get(AttSession, sid)
    if not session or not allowed(u, session.class_name): raise HTTPException(404, "Not found")
    photo = d.query(AttendancePhoto).filter_by(id=photo_id, session_id=sid).first()
    if not photo: raise HTTPException(404, "Photo not found")
    extension = "png" if photo.content_type == "image/png" else "jpg"
    return attachment_response(photo.photo_data, f"attendance-{sid}-{photo.id}.{extension}", photo.content_type)
@app.get("/api/attendance")
def history(u=Depends(user), d=Depends(db)):
    return [{"id": s.id, "class_name": s.class_name, "subject": s.subject, "created": s.created.isoformat(), "locked": dt.datetime.utcnow() > deadline(s),
             "present": d.query(Record).filter_by(session_id=s.id, status="present").count(), "total": d.query(Record).filter_by(session_id=s.id).count()}
            for s in d.query(AttSession).order_by(AttSession.id.desc()).all() if allowed(u, s.class_name)]
@app.get("/api/student/attendance")
def student_attendance(u=Depends(user), d=Depends(db)):
    if u.role != "student": raise HTTPException(403, "Student account required")
    student = d.query(Student).filter_by(usn=u.username).first()
    if not student: raise HTTPException(404, "Student record not found")
    rows = d.query(Record, AttSession).join(AttSession, AttSession.id == Record.session_id).filter(
        Record.student_id == student.id
    ).order_by(AttSession.id.desc()).all()
    return {
        "name": student.name,
        "usn": student.usn,
        "class_name": student.class_name,
        "present": sum(record.status == "present" for record, _ in rows),
        "total": len(rows),
        "records": [
            {"class_name": session.class_name, "subject": session.subject, "created": session.created.isoformat(), "status": record.status}
            for record, session in rows
        ]
    }
class Edit(BaseModel): student_id: int; status: str; reason: str = ""
def current_student(u, d):
    if u.role != "student": raise HTTPException(403, "Student account required")
    student = d.query(Student).filter_by(usn=u.username).first()
    if not student: raise HTTPException(404, "Student record not found")
    return student
async def read_attachment(file):
    if file is None: return {}
    original_name = (file.filename or "").replace("\\", "/").rsplit("/", 1)[-1]
    extension = os.path.splitext(original_name)[1].lower()
    media_type = ATTACHMENT_TYPES.get(extension)
    if not media_type: raise HTTPException(400, "Attach a PDF, PNG, JPG, JPEG, or TXT file.")
    content = await file.read(MAX_ATTACHMENT_BYTES + 1)
    if not content: raise HTTPException(400, "The attachment is empty.")
    if len(content) > MAX_ATTACHMENT_BYTES: raise HTTPException(413, "Attachments must be 5 MB or smaller.")
    safe_name = re.sub(r"[^A-Za-z0-9._ -]", "_", original_name).strip(" .")
    return {"attachment_name": safe_name or "attachment" + extension,
            "attachment_type": media_type, "attachment_data": content}
def attachment_response(data, filename, media_type):
    safe_name = re.sub(r"[^A-Za-z0-9._ -]", "_", filename or "attachment").strip(" .") or "attachment"
    return Response(content=data, media_type=media_type or "application/octet-stream",
                    headers={"Content-Disposition": f'attachment; filename="{safe_name}"',
                             "X-Content-Type-Options": "nosniff", "Cache-Control": "no-store"})
def check_attachment_access(u, student_id, d):
    if u.role == "student":
        if current_student(u, d).id != student_id: raise HTTPException(404, "Attachment not found")
    elif u.role != "admin":
        raise HTTPException(403, "Admin access required")
@app.post("/api/grievances")
async def submit_grievance(category: str = Form(...), subject: str = Form(...), details: str = Form(...),
                           file: UploadFile = File(None), u=Depends(user), d=Depends(db)):
    category, subject, details = category.strip(), subject.strip(), details.strip()
    if not 2 <= len(category) <= 60 or not 3 <= len(subject) <= 120 or not 10 <= len(details) <= 2000:
        raise HTTPException(422, "Category, subject, or details are outside the allowed length.")
    student = current_student(u, d)
    item = Grievance(student_id=student.id, category=category, subject=subject, details=details, **(await read_attachment(file)))
    d.add(item); d.commit(); d.refresh(item); log(d, u, "grievance_submit", f"#{item.id}")
    return {"id": item.id, "category": item.category, "subject": item.subject, "details": item.details, "status": item.status,
            "attachment_name": item.attachment_name, "created": item.created.isoformat()}
@app.get("/api/grievances")
def get_grievances(u=Depends(user), d=Depends(db)):
    query = d.query(Grievance, Student).join(Student, Student.id == Grievance.student_id)
    if u.role == "student":
        student = current_student(u, d)
        query = query.filter(Grievance.student_id == student.id)
    elif u.role != "admin":
        raise HTTPException(403, "Admin access required")
    return [{"id": item.id, "usn": student.usn, "name": student.name, "category": item.category, "subject": item.subject,
             "details": item.details, "status": item.status, "attachment_name": item.attachment_name, "created": item.created.isoformat()}
            for item, student in query.order_by(Grievance.id.desc()).all()]
@app.get("/api/grievances/{grievance_id}/attachment")
def grievance_attachment(grievance_id: int, u=Depends(user), d=Depends(db)):
    item = d.get(Grievance, grievance_id)
    if not item or not item.attachment_data: raise HTTPException(404, "Attachment not found")
    check_attachment_access(u, item.student_id, d)
    return attachment_response(item.attachment_data, item.attachment_name, item.attachment_type)
class GrievanceStatus(BaseModel):
    status: str
@app.patch("/api/grievances/{grievance_id}")
def update_grievance(grievance_id: int, b: GrievanceStatus, u=Depends(admin), d=Depends(db)):
    if b.status not in ("Received", "In review", "Resolved"): raise HTTPException(400, "Invalid grievance status")
    item = d.get(Grievance, grievance_id)
    if not item: raise HTTPException(404, "Grievance not found")
    item.status = b.status; d.commit(); log(d, u, "grievance_status", f"#{item.id}: {item.status}")
    return {"id": item.id, "status": item.status}
@app.post("/api/lecture-feedback")
async def submit_lecture_feedback(subject: str = Form(...), lecturer: str = Form(...), rating: int = Form(...),
                                  comments: str = Form(...), file: UploadFile = File(None),
                                  u=Depends(user), d=Depends(db)):
    subject, lecturer, comments = subject.strip(), lecturer.strip(), comments.strip()
    if not 2 <= len(subject) <= 80 or not 2 <= len(lecturer) <= 100 or not 5 <= len(comments) <= 1500:
        raise HTTPException(422, "Subject, lecturer, or comments are outside the allowed length.")
    if not 1 <= rating <= 5: raise HTTPException(422, "Rating must be between 1 and 5.")
    student = current_student(u, d)
    item = LectureFeedback(student_id=student.id, subject=subject, lecturer=lecturer,
                           rating=rating, comments=comments, **(await read_attachment(file)))
    d.add(item); d.commit(); d.refresh(item); log(d, u, "lecture_feedback_submit", f"#{item.id}")
    return {"id": item.id, "subject": item.subject, "lecturer": item.lecturer, "rating": item.rating,
            "comments": item.comments, "attachment_name": item.attachment_name, "created": item.created.isoformat()}
@app.get("/api/lecture-feedback")
def get_lecture_feedback(u=Depends(user), d=Depends(db)):
    query = d.query(LectureFeedback, Student).join(Student, Student.id == LectureFeedback.student_id)
    if u.role == "student":
        student = current_student(u, d)
        query = query.filter(LectureFeedback.student_id == student.id)
    elif u.role != "admin":
        raise HTTPException(403, "Admin access required")
    return [{"id": item.id, "usn": student.usn, "name": student.name, "subject": item.subject, "lecturer": item.lecturer,
             "rating": item.rating, "comments": item.comments, "attachment_name": item.attachment_name,
             "created": item.created.isoformat()}
            for item, student in query.order_by(LectureFeedback.id.desc()).all()]
@app.get("/api/lecture-feedback/{feedback_id}/attachment")
def lecture_feedback_attachment(feedback_id: int, u=Depends(user), d=Depends(db)):
    item = d.get(LectureFeedback, feedback_id)
    if not item or not item.attachment_data: raise HTTPException(404, "Attachment not found")
    check_attachment_access(u, item.student_id, d)
    return attachment_response(item.attachment_data, item.attachment_name, item.attachment_type)
@app.put("/api/attendance/{sid}/records")
def edit(sid: int, b: Edit, u=Depends(user), d=Depends(db)):
    s = d.get(AttSession, sid); view(sid, u, d)
    if b.status not in ("present", "absent"): raise HTTPException(400, "Invalid status")
    locked = dt.datetime.utcnow() > deadline(s)  # enforced on the backend
    if locked and u.role != "admin": raise HTTPException(403, "Edit window closed. Ask admin for a correction.")
    if locked and not b.reason.strip(): raise HTTPException(400, "A reason is required for corrections after lock")
    r = d.query(Record).filter_by(session_id=sid, student_id=b.student_id).first(); old = r.status; r.status = b.status; d.commit()
    log(d, u, "attendance_edit" if not locked else "admin_correction", f"student {b.student_id}: {old}->{b.status}. {b.reason}", sid); return {"ok": True}
@app.post("/api/attendance/{sid}/confirm")
def confirm(sid: int, u=Depends(user), d=Depends(db)):
    view(sid, u, d); s = d.get(AttSession, sid); s.confirmed = True; d.commit(); log(d, u, "attendance_confirm", "", sid); return {"ok": True}
@app.get("/api/reports/class/{cls}")
def report(cls: str, u=Depends(user), d=Depends(db)):
    if not allowed(u, cls): raise HTTPException(403, "Not your class")
    ids = [s.id for s in d.query(AttSession).filter_by(class_name=cls)]; out = []
    for st in d.query(Student).filter_by(class_name=cls):
        t = d.query(Record).filter(Record.session_id.in_(ids), Record.student_id == st.id).count() if ids else 0
        p = d.query(Record).filter(Record.session_id.in_(ids), Record.student_id == st.id, Record.status == "present").count() if ids else 0
        out.append({"usn": st.usn, "name": st.name, "present": p, "total": t, "percent": round(100 * p / t, 1) if t else None})
    return out
@app.get("/api/stats")
def stats(u=Depends(user), d=Depends(db)):
    return {"students": len(students("", "", u, d)), "sessions": len(history(u, d)), "ai_mode": "real" if ai.REAL else "demo"}
@app.get("/api/audit-logs")
def audit(u=Depends(admin), d=Depends(db)): return [{"ts": a.ts.isoformat(), "role": a.role, "user": a.user_id, "action": a.action, "detail": a.detail, "session": a.session_id} for a in d.query(Audit).order_by(Audit.id.desc()).limit(200)]
app.mount("/", StaticFiles(directory=os.path.join(os.path.dirname(__file__), "../../frontend"), html=True), name="ui")
