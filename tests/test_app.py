from app import app


def test_health_endpoint():
    client = app.test_client()
    response = client.get("/api/health")
    payload = response.get_json()
    assert response.status_code == 200
    assert payload["success"] is True


def test_seeded_hospital_modules():
    client = app.test_client()
    assert client.get("/api/patients").get_json()["patients"]
    assert client.get("/api/doctors").get_json()["doctors"]
    assert client.get("/api/appointments").get_json()["appointments"]


def test_create_patient_and_stats():
    client = app.test_client()
    response = client.post(
        "/api/patients",
        json={
            "patientId": "PAT-2001",
            "name": "Test Patient",
            "age": 33,
            "gender": "Female",
            "phone": "9999999999",
            "bloodGroup": "A+",
            "condition": "General checkup",
            "department": "General Medicine",
            "status": "Out Patient",
        },
    )
    payload = response.get_json()
    assert response.status_code == 201
    assert payload["patient"]["patientId"] == "PAT-2001"
    stats = client.get("/api/stats").get_json()["stats"]
    assert stats["patientCount"] >= 4


def test_create_doctor_validation():
    client = app.test_client()
    response = client.post("/api/doctors", json={})
    assert response.status_code == 400
    assert response.get_json()["success"] is False


def test_create_appointment():
    client = app.test_client()
    response = client.post(
        "/api/appointments",
        json={
            "appointmentNo": "APT-9001",
            "patientName": "Test Patient",
            "doctorName": "Dr. Priya Sharma",
            "department": "Cardiology",
            "date": "2026-07-03",
            "time": "12:00",
            "reason": "Review",
            "status": "Scheduled",
        },
    )
    assert response.status_code == 201
    assert response.get_json()["appointment"]["status"] == "Scheduled"
