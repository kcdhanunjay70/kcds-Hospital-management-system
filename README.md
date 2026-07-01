# KCDS Hospital Management System

High quality hospital management portal built with HTML, CSS, JavaScript, Python Flask and MongoDB.

## Features

- Role-based dashboard for Admin, Doctor and Reception views.
- Patient registration and patient records.
- Doctor management with department, room and availability tracking.
- Appointment booking and live appointment queue.
- Hospital stats for patients, doctors, appointments and admitted count.
- Flask REST API with validation.
- MongoDB persistence using `MONGO_URI`.
- In-memory fallback when MongoDB is not configured.
- Render deployment configuration and GitHub Actions CI.

## Local Setup

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Open `http://localhost:5000`.

## Environment Variables

- `MONGO_URI`: MongoDB Atlas or local MongoDB connection string.
- `MONGO_DB_NAME`: database name, default `hospital_management_system`.
- `PORT`: server port, provided automatically by Render.

## API Endpoints

- `GET /api/health`
- `GET /api/stats`
- `GET /api/patients`
- `POST /api/patients`
- `GET /api/doctors`
- `POST /api/doctors`
- `GET /api/appointments`
- `POST /api/appointments`
- `PATCH /api/appointments/<id>/status`

## Deploy on Render

Use `render.yaml`, connect this GitHub repository, and set `MONGO_URI` in Render environment variables.

## Tests

```bash
pytest -q
```
