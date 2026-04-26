# EduProctor — Web Version Setup Guide

## Project Structure
```
ccnew/
├── app.py              ← Flask backend + SQLite auto-setup
├── exam_system.db      ← Auto-created local database
├── index (1).html      ← Full SPA frontend
├── requirements.txt    ← Python dependencies
└── README_SETUP.md     ← This file
```

## Quick Start

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Start the Flask server
The app creates a local SQLite database automatically on first run, so no MySQL setup is required.

### 3. Run the Flask server
```bash
cd ccnew
python app.py
```

### 4. Open in browser
Visit: http://localhost:5000

---

## Demo Login Credentials
| Role    | Username | Password |
|---------|----------|----------|
| Teacher | mike     | testing  |
| Student | aman     | testing  |
| Student | ram      | testing  |
| Student | sita     | testing  |

---

## Features

### Teacher Dashboard
- **Dashboard** — stats overview (total questions, students, avg score)
- **Questions** — Add / Edit / Delete questions with live search
- **Students** — Add / Remove students, view their scores
- **Results** — Leaderboard with all student scores + performance bars

### Student Dashboard
- **Dashboard** — personal score history
- **Take Quiz** — proctored exam with:
  - Webcam face monitoring (3-strike system)
  - 15-second per-question timer with auto-advance
  - Question navigation dots
  - Real-time strike counter
- **My Results** — view all past attempts
- **Profile** — change password

---

## API Endpoints
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | /api/login | Authenticate user |
| POST | /api/logout | End session |
| GET | /api/me | Get current user |
| GET | /api/questions | All questions (teacher) |
| POST | /api/questions | Add question |
| PUT | /api/questions/:id | Update question |
| DELETE | /api/questions/:id | Delete question |
| GET | /api/students | All students + scores |
| POST | /api/students | Add student |
| DELETE | /api/students/:id | Remove student |
| GET | /api/results/all | All results (teacher) |
| GET | /api/results/my | My results (student) |
| POST | /api/quiz/submit | Submit quiz answers |
| PUT | /api/profile/password | Change password |
