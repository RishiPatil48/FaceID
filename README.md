# 🎓 Face ID Attendance Management System

<p align="center">

**An intelligent, AI-powered attendance management platform using facial recognition**

Automate classroom attendance with face detection, student management, attendance analytics, and a dedicated portal for Admins, Lecturers, and Students.

</p>

---

## 🖼️ Project Preview

<!-- Add your website screenshots inside a folder named screenshots -->

<p align="center">
  <img src="screenshots/dashboard.png" alt="Face ID Attendance Dashboard" width="850"/>
</p>

> 📸 *Replace the image above with your actual website dashboard screenshot.*

---

## 🚀 About the Project

**Face ID Attendance Management System** is a web-based application designed to simplify classroom attendance using facial recognition technology.

The system enables lecturers to capture or upload classroom images, identify students using AI-powered face matching, and generate attendance records. Admins can manage students and staff, while students can monitor their attendance, access campus services, and submit feedback or grievances.

The system is built with a modern web frontend and a Python-based backend, using OpenCV for face detection and recognition.

---

## ✨ Key Features

<table>
<tr>
<td width="50%">

### 🔐 Authentication & Roles
- Admin, Lecturer and Student login
- Role-based dashboards
- Demo accounts for testing

</td>
<td width="50%">

### 🧑‍💻 Face Recognition
- AI-based face detection
- Student face matching
- Admission photo enrollment
- Multiple face angles support

</td>
</tr>

<tr>
<td width="50%">

### 📸 Smart Attendance
- Capture photos using a webcam
- Upload classroom photos
- Automated student identification
- Attendance draft review

</td>
<td width="50%">

### 📊 Reports & Analytics
- Attendance percentage tracking
- Subject-wise reports
- Attendance bar charts
- 75% attendance target

</td>
</tr>

<tr>
<td width="50%">

### 🏫 Student Services
- Timetable dashboard
- Campus facilities directory
- Hostel floor & bed map
- Student service cards

</td>
<td width="50%">

### 📝 Student Feedback
- Submit grievances
- Provide lecture feedback
- Attach supporting documents
- Admin status management

</td>
</tr>
</table>

---

## 👥 User Roles

| Role | Features |
|---|---|
| 🛡️ Admin | Manage students, review grievances, manage system information |
| 👨‍🏫 Lecturer / Staff | Take attendance, scan class photos, review attendance drafts, enroll student photos |
| 🎓 Student | View personal attendance, timetable, services, submit feedback and grievances |

---

## 🧠 Face Recognition Technology

The attendance system uses CPU-based facial recognition models:

- **OpenCV YuNet** – Face detection
- **OpenCV SFace** – Face feature extraction and matching
- **Face Embeddings** – Facial representations used for matching students
- **Roster-Based Matching** – Faces are matched only against students in the relevant class roster

### Face Enrollment Process

1. Admin or assigned lecturer enrolls a student.
2. One or more admission photos are captured or uploaded.
3. Written consent is recorded before photo enrollment.
4. The system creates facial templates from enrolled photos.
5. Face embeddings are stored separately from the original photos.
6. During classroom attendance scanning, detected faces are compared with the relevant class roster.
7. Attendance is generated as a draft for lecturer review.

---

## 🔄 System Workflow

```mermaid
flowchart TD
    A[User Login] --> B{User Role}
    B --> C[Admin Dashboard]
    B --> D[Lecturer Dashboard]
    B --> E[Student Dashboard]
    C --> F[Student Management]
    D --> G[Capture / Upload Class Photo]
    G --> H[Face Detection - YuNet]
    H --> I[Face Matching - SFace]
    I --> J[Attendance Draft]
    J --> K[Lecturer Review]
    K --> L[Attendance Report]
    E --> M[View Personal Attendance]
```

---

## 🛠️ Tech Stack

| Technology | Purpose |
|---|---|
| HTML5 | Frontend structure |
| CSS3 | Styling and responsive UI |
| JavaScript | Frontend interactions |
| Python | Backend programming |
| FastAPI | Backend API framework |
| Uvicorn | Development server |
| OpenCV | Face detection and recognition |
| YuNet | Face detection model |
| SFace | Face recognition / feature matching |

---

## 📂 Project Structure

```text
FaceID/
│
├── backend/
│   ├── main.py
│   ├── requirements.txt
│   ├── models/
│   │   ├── YuNet model
│   │   ├── SFace model
│   │   └── README.md
│   ├── venv/
│   └── ...
│
├── screenshots/
│   ├── dashboard.png
│   ├── login.png
│   ├── attendance.png
│   └── student_dashboard.png
│
├── frontend/
│   └── ...
│
└── README.md
```

> 📌 *The structure above is illustrative. Update it to match your actual repository folders.*

---

## ⚙️ Installation & Setup

### Prerequisites

Install the following before running the project:

- Python 3.10+ (use the version compatible with your dependencies)
- Git
- VS Code / VS Code Insiders
- Webcam (for live face capture)
- Modern web browser

### 1️⃣ Clone the Repository

```bash
git clone https://github.com/RishiPatil48/FaceID.git
```

### 2️⃣ Navigate to the Project Folder

```bash
cd FaceID
```

### 3️⃣ Navigate to the Backend

```bash
cd backend
```

### 4️⃣ Create a Virtual Environment

```bash
python -m venv venv
```

### 5️⃣ Activate the Virtual Environment

**Windows:**

```bash
venv\Scripts\activate
```

**macOS / Linux:**

```bash
source venv/bin/activate
```

### 6️⃣ Install Dependencies

```bash
pip install -r requirements.txt
```

### 7️⃣ Start the Server

```bash
uvicorn main:app --reload
```

### 8️⃣ Open the Application

Visit the login page in your browser:

**http://127.0.0.1:8000/login.html**

---

## 🔑 Demo Login Credentials

Use the following credentials to test the application locally.

| Role | Username / USN | Password |
|---|---|---|
| 🛡️ Admin | `admin` | `admin123` |
| 👨‍🏫 Lecturer | `lecturer` | `lecturer123` |
| 🎓 Student | `1AB23CS001` | `student123` |

The Student Services dashboard also displays the demo student login for local demonstrations.

> ⚠️ **Demo credentials only:** These credentials are intended for local testing. Change or disable demo accounts before any real deployment.

---

## 📸 Attendance Capture

Lecturers can:

- Capture class photos using the browser camera.
- Upload classroom photos for attendance scanning.
- Detect faces using OpenCV YuNet.
- Match detected faces using SFace.
- Generate attendance drafts for review.

### Image Quality

The application does not reject an image solely because of low pixel count. However, images that are blurry, dark, poorly framed, or contain unclear faces may need to be retaken.

For better results:

- Ensure sufficient lighting.
- Keep faces visible.
- Avoid excessive blur.
- Use front-facing images where possible.

---

## 👤 Student Face Enrollment

Admins and authorized lecturers can enroll students using admission photos.

- Upload or capture **1 to 3 photos**.
- Recommended angles: front-facing, slightly upward, slightly downward.
- One photo is sufficient for enrollment.
- Additional angles can improve the face template.
- Written consent must be recorded before enrollment.

The student photos are stored with the student record, while face embeddings are stored separately.

---

## 📊 Attendance & Reports

The system provides:

- Student-specific attendance percentages.
- Subject-wise attendance tracking.
- Attendance reports with bar charts.
- A target attendance percentage of **75%**.
- Attendance based on sessions recorded by lecturers.

Subjects with no recorded sessions are displayed as **Not Recorded**.

---

## 🏫 Campus Services

The demonstration portal also includes:

- 📅 Sample seven-day timetable
- 🏢 Campus facilities directory
- 🛏️ Hostel floor-by-floor bed map
- 📈 Student attendance cards
- 📝 Student grievances and lecture feedback

**Timetable note:** Saturday classes end at 12:00 PM in the sample timetable.

> ⚠️ Timetable, facilities, hostel rooms, and vacancy information are illustrative demo data. They are not verified campus information or a live hostel reservation system.

---

## 📝 Grievance & Feedback System

Students can submit:

- General grievances
- Lecture feedback
- Supporting attachments

### Supported File Types

`PDF` · `PNG` · `JPG` · `JPEG` · `TXT`

<badge>Maximum file size: 5 MB</badge>

Admins can review submissions and update grievance statuses.

---

## 🔒 Privacy & Security

Privacy is an important part of face recognition attendance.

- Written consent is required before face enrollment.
- Student photos are stored with the student record.
- Face embeddings are stored separately.
- Class photos are stored with attendance drafts after successful scans.
- Only admins and staff authorized for the relevant class can download class photos from the review screen.
- Student photos and class photos remain stored until manually deleted.

For real-world deployment, implement secure authentication, HTTPS, appropriate access controls, data retention rules, secure storage, and a consent withdrawal and deletion process.

---

## 🌐 Camera Access

The browser camera works in secure contexts:

- `localhost` during development
- HTTPS during deployment

Camera access may not work on a regular HTTP website hosted remotely.

---

## 📷 Screenshots

<!-- Add actual screenshots here when available -->

### 🔐 Login Page
![Login Page](screenshots/login.png)

### 📊 Admin Dashboard
![Admin Dashboard](screenshots/dashboard.png)

### 📸 Face Attendance
![Face Attendance](screenshots/attendance.png)

### 🎓 Student Dashboard
![Student Dashboard](screenshots/student_dashboard.png)

---

## 📌 Limitations

- Campus information is demonstration data.
- Hostel vacancy information is not live.
- Face recognition accuracy depends on image quality, lighting, camera position, and enrollment quality.
- Attendance is generated as a draft and requires staff review.
- Demo accounts are not intended for production use.
- Facial recognition should not be treated as infallible; staff should verify uncertain matches.

---

## 🔮 Future Enhancements

- [ ] Cloud deployment
- [ ] Secure authentication and password hashing
- [ ] Real-time attendance dashboard
- [ ] Improved face matching and confidence handling
- [ ] Automated notification system
- [ ] Export attendance to Excel and PDF
- [ ] Student mobile application
- [ ] Advanced analytics
- [ ] Improved privacy controls and data retention management

---

## 👨‍💻 Developer

**Rishi Patil**

Computer Science & Engineering Student

### GitHub Repository

🔗 [FaceID – GitHub Repository](https://github.com/RishiPatil48/FaceID)

---

<p align="center">

**Built with ❤️ using Python, FastAPI, JavaScript & OpenCV**

</p>
