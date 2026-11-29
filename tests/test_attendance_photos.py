import asyncio
import io
import json
import unittest
from contextlib import ExitStack
from unittest import mock

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from starlette.datastructures import Headers, UploadFile

from app import main
from app.models import AttendancePhoto, AttSession, Base, FacePhoto, Record, Student, User


class AttendancePhotoTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        self.db = sessionmaker(bind=self.engine)()
        self.staff = User(username="lecturer-test", name="Test Lecturer", pw="x",
                          role="lecturer", classes="CSE-A")
        self.student = Student(usn="TEST001", name="Test Student", class_name="CSE-A",
                               consent=True,
                               embeddings=json.dumps([[0.0] * main.ai.EMBEDDING_DIM]))
        self.db.add_all([self.staff, self.student])
        self.db.commit()

    def tearDown(self):
        self.db.close()
        self.engine.dispose()

    def _upload(self):
        return UploadFile(filename="class.jpg", file=io.BytesIO(b"validated-photo"),
                          headers=Headers({"content-type": "image/jpeg"}))

    def _enrollment_uploads(self):
        return [
            UploadFile(filename=f"student-angle-{index}.jpg",
                       file=io.BytesIO(f"enrollment-photo-{index}".encode()),
                       headers=Headers({"content-type": "image/jpeg"}))
            for index in range(1, 4)
        ]

    def _ai_mocks(self, quality_result=None):
        return (
            mock.patch.object(main.ai, "REAL", True),
            mock.patch.object(main.ai, "decode", return_value=object()),
            mock.patch.object(main.ai, "quality", return_value=quality_result or []),
            mock.patch.object(main.ai, "detect", return_value=[object()]),
            mock.patch.object(
                main.ai, "match",
                return_value=[{"small": 0, "student_id": self.student.id,
                               "similarity": 0.91, "confidence": None}],
            ),
        )

    def test_successful_scan_stores_photo_and_restricts_download(self):
        with ExitStack() as stack:
            for patcher in self._ai_mocks():
                stack.enter_context(patcher)
            result = asyncio.run(main.process(
                class_name="CSE-A", subject="Test", files=[self._upload()],
                u=self.staff, d=self.db,
            ))

        self.assertEqual(len(result["photos"]), 1)
        photo = self.db.query(AttendancePhoto).filter_by(
            id=result["photos"][0]["id"], session_id=result["id"],
        ).one()
        self.assertEqual(photo.photo_data, b"validated-photo")
        response = main.download_attendance_photo(result["id"], photo.id, self.staff, self.db)
        self.assertEqual(response.body, b"validated-photo")

        student_user = User(username="TEST001", name="Test Student", pw="x",
                            role="student", classes="CSE-A")
        with self.assertRaises(HTTPException) as error:
            main.download_attendance_photo(result["id"], photo.id, student_user, self.db)
        self.assertEqual(error.exception.status_code, 404)

    def test_rejected_scan_does_not_store_photo(self):
        with ExitStack() as stack:
            for patcher in self._ai_mocks(["Image is too blurry."]):
                stack.enter_context(patcher)
            with self.assertRaises(HTTPException) as error:
                asyncio.run(main.process(
                    class_name="CSE-A", subject="Test", files=[self._upload()],
                    u=self.staff, d=self.db,
                ))

        self.assertEqual(error.exception.status_code, 422)
        self.assertEqual(self.db.query(AttSession).count(), 0)
        self.assertEqual(self.db.query(AttendancePhoto).count(), 0)

    def test_low_resolution_class_photo_is_not_rejected_by_pixel_count(self):
        image = main.ai.np.full((480, 640, 3), 128, dtype=main.ai.np.uint8)
        laplacian = mock.Mock()
        laplacian.var.return_value = 100

        with mock.patch.object(main.ai.cv2, "Laplacian", return_value=laplacian):
            self.assertEqual(main.ai.quality(image), [])

    def test_assigned_lecturer_can_enroll_consented_student(self):
        with mock.patch.object(main.ai, "REAL", False), \
                mock.patch.object(main.ai, "decode", return_value=object()):
            result = asyncio.run(main.enroll(
                self.student.id, self._enrollment_uploads(), self.staff, self.db,
            ))

        self.assertTrue(result["photo_saved"])
        photos = self.db.query(FacePhoto).filter_by(student_id=self.student.id).order_by(FacePhoto.id).all()
        self.assertEqual([photo.photo_data for photo in photos], [
            b"enrollment-photo-1", b"enrollment-photo-2", b"enrollment-photo-3",
        ])

    def test_student_photo_is_visible_only_to_assigned_staff_or_student(self):
        photo = FacePhoto(student_id=self.student.id, content_type="image/png",
                          photo_data=b"student-photo")
        self.db.add(photo)
        self.db.commit()

        response = main.student_photo(self.student.id, self.staff, self.db)

        self.assertEqual(response.body, b"student-photo")
        self.assertEqual(response.media_type, "image/png")
        student_user = User(username=self.student.usn, name=self.student.name, pw="x",
                            role="student", classes="CSE-A")
        self.assertEqual(main.student_photo(self.student.id, student_user, self.db).body,
                         b"student-photo")
        other_lecturer = User(username="lecturer-other", name="Other Lecturer", pw="x",
                              role="lecturer", classes="CSE-B")
        with self.assertRaises(HTTPException) as error:
            main.student_photo(self.student.id, other_lecturer, self.db)
        self.assertEqual(error.exception.status_code, 404)

    def test_legacy_student_photo_uses_its_image_type(self):
        self.student.face_photo = b"\x89PNG\r\n\x1a\nlegacy-photo"
        self.db.commit()

        response = main.student_photo(self.student.id, self.staff, self.db)

        self.assertEqual(response.body, b"\x89PNG\r\n\x1a\nlegacy-photo")
        self.assertEqual(response.media_type, "image/png")

    def test_enrollment_accepts_one_photo_for_attendance(self):
        with mock.patch.object(main.ai, "REAL", True), \
                mock.patch.object(main.ai, "decode", return_value=object()), \
                mock.patch.object(main.ai, "embed_single",
                                  return_value=[0.0] * main.ai.EMBEDDING_DIM):
            result = asyncio.run(main.enroll(
                self.student.id, self._enrollment_uploads()[:1], self.staff, self.db,
            ))

        self.assertTrue(result["photo_saved"])
        self.assertTrue(result["enrolled"])
        self.assertEqual(result["samples"], 1)
        self.assertEqual(self.db.query(FacePhoto).filter_by(student_id=self.student.id).count(), 1)

    def test_enrollment_rejects_more_than_three_photos(self):
        uploads = self._enrollment_uploads() + [self._enrollment_uploads()[0]]
        with self.assertRaises(HTTPException) as error:
            asyncio.run(main.enroll(self.student.id, uploads, self.staff, self.db))

        self.assertEqual(error.exception.status_code, 400)
        self.assertEqual(self.db.query(FacePhoto).count(), 0)

    def test_rebuild_uses_all_saved_enrollment_photos(self):
        with mock.patch.object(main.ai, "REAL", False), \
                mock.patch.object(main.ai, "decode", return_value=object()):
            asyncio.run(main.enroll(
                self.student.id, self._enrollment_uploads(), self.staff, self.db,
            ))
        embeddings = [[float(index)] * main.ai.EMBEDDING_DIM for index in range(3)]
        with mock.patch.object(main.ai, "REAL", True), \
                mock.patch.object(main.ai, "decode", return_value=object()), \
                mock.patch.object(main.ai, "embed_single", side_effect=embeddings) as embed:
            result = main.rebuild_face_template(self.student.id, self.staff, self.db)

        self.assertEqual(result["samples"], 3)
        self.assertEqual(embed.call_count, 3)

    def test_student_attendance_includes_class_and_lecture_records(self):
        student_user = User(username=self.student.usn, name=self.student.name, pw="x",
                            role="student", classes="CSE-A")
        session = AttSession(class_name="CSE-A", subject="DSA", user_id=self.staff.id)
        self.db.add_all([student_user, session])
        self.db.flush()
        self.db.add(Record(session_id=session.id, student_id=self.student.id, status="present"))
        self.db.commit()

        result = main.student_attendance(student_user, self.db)

        self.assertEqual(result["class_name"], "CSE-A")
        self.assertEqual(result["present"], 1)
        self.assertEqual(result["total"], 1)
        self.assertEqual(result["records"][0]["subject"], "DSA")
        self.assertEqual(result["records"][0]["status"], "present")

    def test_lecturer_cannot_enroll_student_outside_assigned_class(self):
        self.student.class_name = "CSE-B"
        self.db.commit()

        with self.assertRaises(HTTPException) as error:
            asyncio.run(main.enroll(
                self.student.id, self._enrollment_uploads(), self.staff, self.db,
            ))

        self.assertEqual(error.exception.status_code, 403)


if __name__ == "__main__":
    unittest.main()
