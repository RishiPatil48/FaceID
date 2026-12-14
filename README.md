<div align="center">

# Face ID Attendance Management System

**AI-powered classroom attendance using facial recognition, with portals for Admins, Lecturers and Students.**

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688?logo=fastapi&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-YuNet%20%2B%20SFace-5C3EE8?logo=opencv&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-frontend-F7DF1E?logo=javascript&logoColor=black)

[Features](#features) · [Architecture](#architecture) · [Quick start](#quick-start) · [Privacy](#privacy-and-security) · [Roadmap](#roadmap)

</div>

---

## Overview

Face ID Attendance Management System is a web application that automates classroom attendance. Lecturers capture or upload a class photo, the system matches faces against the class roster, and an attendance draft is produced for review. Admins manage students and grievances, while students track their attendance and submit feedback.

## Features

| Area | Capabilities |
|---|---|
| **Authentication** | Role-based login and dashboards for Admin, Lecturer and Student |
| **Face recognition** | Detection, roster-based matching and multi-angle enrollment |
| **Attendance** | Webcam capture or photo upload, automated identification, draft review |
| **Reports** | Subject-wise percentages, bar charts, 75% attendance target |
| **Student services** | Timetable, facilities directory, hostel floor and bed map |
| **Feedback** | Grievances, lecture feedback, attachments and admin status updates |

### User roles

| Role | Responsibilities |
|---|---|
| **Admin** | Manage students and system information, enroll photos, review grievances |
| **Lecturer / Staff** | Scan class photos, review attendance drafts, enroll student photos |
| **Student** | View attendance, timetable and services, submit feedback and grievances |

## Architecture

```mermaid
flowchart LR
    U(["Admin, Lecturer, Student"]) --> UI["Web frontend<br/>HTML, CSS, JavaScript"]
    UI --> API["FastAPI backend"]
    API --> DET["YuNet<br/>face detection"]
    DET --> REC["SFace<br/>feature matching"]
    API --> DATA[("Student records, photos<br/>and attendance")]
    REC --> EMB[("Face embeddings<br/>stored separately")]
```

### Attendance workflow

```mermaid
sequenceDiagram
    actor L as Lecturer
    participant UI as Browser
    participant API as FastAPI
    participant CV as YuNet and SFace

    L->>UI: Capture or upload class photo
    UI->>API: Send photo for scanning
    API->>CV: Detect faces
    CV->>CV: Match against class roster
    CV-->>API: Matched students
    API-->>UI: Attendance draft
    L->>UI: Review the draft
```

### Enrollment pipeline

```mermaid
flowchart LR
    A["Record written consent"] --> B["Capture or upload<br/>1 to 3 photos"]
    B --> C["Create face templates"]
    C --> D[("Store embeddings separately")]
```

## Tech stack

| Layer | Technology |
|---|---|
| Frontend | HTML5, CSS3, JavaScript |
| Backend | Python, FastAPI |
| Server | Uvicorn |
| Computer vision | OpenCV, YuNet, SFace (CPU-based) |

## Quick start

### Prerequisites

- Python 3.10 or later (compatible with your dependencies)
- Git
- A modern web browser
- A webcam for live capture

### Installation

```bash
git clone https://github.com/RishiPatil48/FaceID.git
cd FaceID/backend
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate

pip install -r requirements.txt
```

### Run

```bash
uvicorn main:app --reload
```

Open **http://127.0.0.1:8000/login.html**.

### Demo credentials

| Role | Username / USN | Password |
|---|---|---|
| Admin | `admin` | `admin123` |
| Lecturer | `lecturer` | `lecturer123` |
| Student | `1AB23CS001` | `student123` |

> [!WARNING]
> These accounts are for local testing only. Change or disable them before any real deployment.

## Project structure

```text
FaceID/
├── backend/
│   ├── main.py
│   ├── requirements.txt
│   └── models/          # YuNet and SFace models
├── frontend/
├── screenshots/
└── README.md
```

## Usage notes

### Enrollment

- One photo is enough; up to three improve the template.
- Recommended angles are front-facing, slightly upward and slightly downward.

### Image quality

Images are not rejected for low pixel count alone. Retake photos that are blurry, dark, poorly framed or show unclear faces.

### Attendance reports

Percentages are based on sessions recorded by lecturers. Subjects without sessions show **Not Recorded**.

### Attachments

Grievance and feedback uploads accept `PDF`, `PNG`, `JPG`, `JPEG` and `TXT`, up to **5 MB**.

### Camera access

The browser camera works on `localhost` or over HTTPS. It may not work on a remote HTTP site.

## Privacy and security

- Written consent is required before face enrollment.
- Student photos are stored with the student record, and face embeddings are stored separately.
- Class photos are saved with attendance drafts after successful scans.
- Only admins and staff authorized for the class can download class photos from the review screen.
- Student and class photos remain stored until manually deleted.

> [!IMPORTANT]
> This project is a demonstration. Before real-world use, add secure authentication, HTTPS, access controls, secure storage, data retention rules, and consent withdrawal and deletion.

## Limitations

- Recognition accuracy depends on lighting, camera position, image and enrollment quality.
- Matches can be wrong, so staff should verify every draft.
- Timetable, facilities, hostel and vacancy details are illustrative demo data, not live information. In the sample timetable, Saturday classes end at 12:00 PM.

## Roadmap

- [ ] Secure authentication and password hashing
- [ ] Improved privacy controls and data retention
- [ ] Better face matching and confidence handling
- [ ] Cloud deployment
- [ ] Real-time attendance dashboard
- [ ] Automated notifications
- [ ] Excel and PDF export
- [ ] Student mobile app
- [ ] Advanced analytics

## Author

**Rishi Patil**, Computer Science & Engineering student
[FaceID repository](https://github.com/RishiPatil48/FaceID)

---

<div align="center">

Built with Python, FastAPI, JavaScript and OpenCV

</div>
