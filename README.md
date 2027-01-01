
# ScholarSpot
### AI-Powered Scholarship Recommendation and Verification System

## About the Project

ScholarSpot is a web-based scholarship recommendation and verification system designed to help students discover scholarships based on their eligibility.

The system analyzes student information and recommends suitable scholarship opportunities based on various eligibility criteria.

## Objectives

- Recommend scholarships according to student eligibility.
- Analyze student academic and financial information.
- Display eligible and non-eligible conditions.
- Provide scholarship details and official application links.
- Help students track scholarship deadlines.
- Send scholarship deadline reminders.

## Technology Stack

### Frontend
- React.js
- HTML
- CSS
- JavaScript

### Backend
- Python
- FastAPI

### Database
- MySQL

### Tools
- Visual Studio Code
- Git and GitHub
- Figma

## Main Modules

1. Student Registration and Login
2. Student Profile Management
3. Scholarship Management
4. Scholarship Eligibility Analysis
5. Scholarship Recommendation
6. Document Verification
7. Scholarship Deadline Reminder
8. Admin Management

## Project Structure

```text
Scholarship_Recommendation_System/
    frontend/
    backend/
    docs/
    .github/
    README.md
    .gitignore
```

## Installation and Setup

### 1. Clone Repository

```bash
git clone https://github.com/tejashreekhade140-arch/Scholarship_Recommendation_and_Verification_System
```

### 2. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

### 3. Backend Setup

Open another terminal:

```bash
cd backend
python -m venv venv
```

Activate environment on Windows:

```bash
venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Start backend:

```bash
uvicorn main:app --reload
```

## Database

The project uses MySQL as its database.

Configure your database credentials using the `.env` file.

Refer to `.env.example` for the required environment variables.

## Contributors

- Tejasree Khade
- Purva Badgujar

## Project Status

Under Development.

