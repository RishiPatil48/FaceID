# Face ID – setup (VS Code terminal)
cd backend
python -m venv venv
venv\Scripts\activate        # Windows  (Mac/Linux: source venv/bin/activate)
pip install -r requirements.txt
uvicorn main:app --reload
Open http://127.0.0.1:8000/login.html. Select **Admin / Staff** to use the demo accounts (`admin` / `admin123`, `lecturer` / `lecturer123`), or **Student** to sign in as Asha (`1AB23CS001` / `student123`). Students can also create their own account with a rostered USN.

The demo portal includes a sample seven-day timetable and campus facilities directory. Saturday classes end at 12:00 PM in the sample timetable. Students can submit grievances and lecture feedback with an optional PDF, PNG, JPG, JPEG, or TXT attachment (up to 5 MB); admins can review submissions and update grievance status. Sample timetable, facilities and student service cards are for demonstration only and should be replaced with verified campus information.

The app welcome area rotates through three supplied images every five seconds, with a reduced-motion-friendly static presentation. The demo roster includes both CSE-A and CSE-B sections; the demo lecturer and admins can take attendance for either section.
Reports include an attendance bar chart, and the Hostel rooms page shows an illustrative floor-by-floor bed map. Hostel vacancy figures are demo data and are not a live reservation feed.

Admins can add students, and lecturers can capture or upload one to three admission photos (front-facing, slightly up, and slightly down) for students in their assigned classes after written consent is recorded. One photo is enough to enroll; additional angles improve the face template. The photos are stored with the student record, and face embeddings used for matching are stored separately. If AI is installed later, an admin or the student's assigned lecturer can build templates from all saved photos. Staff can capture a class photo with the browser camera or upload one for attendance; low pixel count alone does not reject a photo, but blurry or dark images still require retaking. Class photos are stored with the attendance draft after a successful scan. Only admins and staff authorized for that class can download them from the review screen. Photos remain in the database until manually deleted.

The Student services dashboard also displays the demo student sign-in (`1AB23CS001` / `student123`) for local demonstrations.

Student dashboards show personal attendance percentages by class and subject, with six demo subject categories and a 75% target. Percentages use only attendance actually recorded by lecturers; subjects without sessions are marked as not recorded.

CPU face detection and matching use OpenCV YuNet and SFace models included under `backend/models`. Install the Python dependencies with `pip install -r requirements.txt`; model initialization is checked at server startup. Student templates are generated from consented photos, and class scans are matched only against that class roster. Attendance remains a draft for staff review. Run the app over HTTPS (or localhost during development) to use the browser camera. Model sources and licenses are documented in `backend/models/README.md`.
