import os
from datetime import datetime, timezone
from uuid import uuid4

from bson import ObjectId
from flask import Flask, jsonify, render_template, request
from pymongo import MongoClient, ReturnDocument
from pymongo.errors import PyMongoError, ServerSelectionTimeoutError


DEPARTMENTS = ["Emergency", "Cardiology", "Neurology", "Orthopedics", "Pediatrics", "General Medicine", "Dermatology"]
APPOINTMENT_STATUSES = ["Scheduled", "Checked In", "Completed", "Cancelled"]

DEFAULT_PATIENTS = [
    {"patientId": "PAT-1001", "name": "Ravi Kumar", "age": 42, "gender": "Male", "phone": "9876543210", "bloodGroup": "O+", "condition": "Chest pain follow-up", "department": "Cardiology", "status": "Admitted"},
    {"patientId": "PAT-1002", "name": "Anusha Reddy", "age": 29, "gender": "Female", "phone": "9876543211", "bloodGroup": "B+", "condition": "Migraine evaluation", "department": "Neurology", "status": "Out Patient"},
    {"patientId": "PAT-1003", "name": "Sanjay Varma", "age": 11, "gender": "Male", "phone": "9876543212", "bloodGroup": "A+", "condition": "Fever and cough", "department": "Pediatrics", "status": "Observation"},
]

DEFAULT_DOCTORS = [
    {"doctorId": "DOC-CARD-01", "name": "Dr. Priya Sharma", "department": "Cardiology", "qualification": "MD Cardiology", "phone": "9123456780", "email": "priya@kcdshospital.com", "room": "C-204", "availability": "Available"},
    {"doctorId": "DOC-NEUR-02", "name": "Dr. Arjun Rao", "department": "Neurology", "qualification": "DM Neurology", "phone": "9123456781", "email": "arjun@kcdshospital.com", "room": "N-112", "availability": "In Surgery"},
    {"doctorId": "DOC-PED-03", "name": "Dr. Meena Joseph", "department": "Pediatrics", "qualification": "MD Pediatrics", "phone": "9123456782", "email": "meena@kcdshospital.com", "room": "P-018", "availability": "Available"},
]

DEFAULT_APPOINTMENTS = [
    {"appointmentNo": "APT-5001", "patientName": "Ravi Kumar", "doctorName": "Dr. Priya Sharma", "department": "Cardiology", "date": "2026-07-02", "time": "10:30", "reason": "ECG review", "status": "Scheduled"},
    {"appointmentNo": "APT-5002", "patientName": "Anusha Reddy", "doctorName": "Dr. Arjun Rao", "department": "Neurology", "date": "2026-07-02", "time": "11:15", "reason": "Headache consultation", "status": "Checked In"},
]


def utc_now():
    return datetime.now(timezone.utc)


def clean(value, max_length=500):
    return str(value or "").strip()[:max_length]


def digits(value):
    return "".join(char for char in str(value or "") if char.isdigit())


def integer(value, minimum, maximum, field_name):
    try:
        parsed = int(float(value))
    except (TypeError, ValueError):
        raise ValueError(f"{field_name} must be a number")
    if parsed < minimum or parsed > maximum:
        raise ValueError(f"{field_name} must be between {minimum:g} and {maximum:g}")
    return parsed


def serialize(document):
    item = dict(document)
    if "_id" in item:
        item["id"] = str(item.pop("_id"))
    for key in ("createdAt", "updatedAt"):
        if isinstance(item.get(key), datetime):
            item[key] = item[key].isoformat()
    return item


class HospitalStore:
    def __init__(self):
        self.client = None
        self.db = None
        self.mode = "memory"
        self.error = ""
        self.memory_patients = []
        self.memory_doctors = []
        self.memory_appointments = []

        mongo_uri = os.getenv("MONGO_URI") or os.getenv("MONGODB_URI")
        db_name = os.getenv("MONGO_DB_NAME", "hospital_management_system")
        if mongo_uri:
            try:
                self.client = MongoClient(mongo_uri, serverSelectionTimeoutMS=2500)
                self.client.admin.command("ping")
                self.db = self.client[db_name]
                self.mode = "mongodb"
                self.ensure_seed_data()
                return
            except (PyMongoError, ServerSelectionTimeoutError) as exc:
                self.error = str(exc)
        self.ensure_memory_seed_data()

    @property
    def patients(self):
        return self.db["patients"] if self.db is not None else None

    @property
    def doctors(self):
        return self.db["doctors"] if self.db is not None else None

    @property
    def appointments(self):
        return self.db["appointments"] if self.db is not None else None

    def ensure_seed_data(self):
        now = utc_now()
        seeds = [(self.patients, DEFAULT_PATIENTS), (self.doctors, DEFAULT_DOCTORS), (self.appointments, DEFAULT_APPOINTMENTS)]
        for collection, records in seeds:
            if collection.count_documents({}) == 0:
                collection.insert_many([{**record, "createdAt": now, "updatedAt": now} for record in records])

    def ensure_memory_seed_data(self):
        now = utc_now()
        self.memory_patients = [{**item, "id": str(uuid4()), "createdAt": now, "updatedAt": now} for item in DEFAULT_PATIENTS]
        self.memory_doctors = [{**item, "id": str(uuid4()), "createdAt": now, "updatedAt": now} for item in DEFAULT_DOCTORS]
        self.memory_appointments = [{**item, "id": str(uuid4()), "createdAt": now, "updatedAt": now} for item in DEFAULT_APPOINTMENTS]

    def list_patients(self):
        if self.mode == "mongodb":
            return [serialize(item) for item in self.patients.find({}).sort("patientId", 1)]
        return [serialize(item) for item in sorted(self.memory_patients, key=lambda item: item["patientId"])]

    def list_doctors(self):
        if self.mode == "mongodb":
            return [serialize(item) for item in self.doctors.find({}).sort("doctorId", 1)]
        return [serialize(item) for item in sorted(self.memory_doctors, key=lambda item: item["doctorId"])]

    def list_appointments(self):
        if self.mode == "mongodb":
            return [serialize(item) for item in self.appointments.find({}).sort([("date", 1), ("time", 1)])]
        return [serialize(item) for item in sorted(self.memory_appointments, key=lambda item: (item["date"], item["time"]))]

    def create_patient(self, payload):
        now = utc_now()
        document = {
            "patientId": clean(payload.get("patientId"), 30).upper(),
            "name": clean(payload.get("name"), 80),
            "age": integer(payload.get("age"), 0, 120, "Age"),
            "gender": clean(payload.get("gender"), 20),
            "phone": digits(payload.get("phone"))[:10],
            "bloodGroup": clean(payload.get("bloodGroup"), 10),
            "condition": clean(payload.get("condition"), 300),
            "department": clean(payload.get("department"), 40),
            "status": clean(payload.get("status"), 40) or "Out Patient",
            "createdAt": now,
            "updatedAt": now,
        }
        validate_patient(document)
        if self.mode == "mongodb":
            inserted = self.patients.insert_one(document)
            document["_id"] = inserted.inserted_id
        else:
            document["id"] = str(uuid4())
            self.memory_patients.append(document)
        return serialize(document)

    def create_doctor(self, payload):
        now = utc_now()
        document = {
            "doctorId": clean(payload.get("doctorId"), 30).upper(),
            "name": clean(payload.get("name"), 80),
            "department": clean(payload.get("department"), 40),
            "qualification": clean(payload.get("qualification"), 120),
            "phone": digits(payload.get("phone"))[:10],
            "email": clean(payload.get("email"), 120),
            "room": clean(payload.get("room"), 40),
            "availability": clean(payload.get("availability"), 40) or "Available",
            "createdAt": now,
            "updatedAt": now,
        }
        validate_doctor(document)
        if self.mode == "mongodb":
            inserted = self.doctors.insert_one(document)
            document["_id"] = inserted.inserted_id
        else:
            document["id"] = str(uuid4())
            self.memory_doctors.append(document)
        return serialize(document)

    def create_appointment(self, payload):
        now = utc_now()
        document = {
            "appointmentNo": clean(payload.get("appointmentNo"), 30).upper() or f"APT-{uuid4().hex[:6].upper()}",
            "patientName": clean(payload.get("patientName"), 80),
            "doctorName": clean(payload.get("doctorName"), 80),
            "department": clean(payload.get("department"), 40),
            "date": clean(payload.get("date"), 20),
            "time": clean(payload.get("time"), 20),
            "reason": clean(payload.get("reason"), 300),
            "status": clean(payload.get("status"), 30) or "Scheduled",
            "createdAt": now,
            "updatedAt": now,
        }
        validate_appointment(document)
        if self.mode == "mongodb":
            inserted = self.appointments.insert_one(document)
            document["_id"] = inserted.inserted_id
        else:
            document["id"] = str(uuid4())
            self.memory_appointments.append(document)
        return serialize(document)

    def update_appointment_status(self, appointment_id, status):
        next_status = clean(status, 30)
        if next_status not in APPOINTMENT_STATUSES:
            raise ValueError("Invalid appointment status")
        if self.mode == "mongodb":
            if not ObjectId.is_valid(appointment_id):
                raise LookupError("Appointment not found")
            result = self.appointments.find_one_and_update(
                {"_id": ObjectId(appointment_id)},
                {"$set": {"status": next_status, "updatedAt": utc_now()}},
                return_document=ReturnDocument.AFTER,
            )
            if not result:
                raise LookupError("Appointment not found")
            return serialize(result)
        for item in self.memory_appointments:
            if item["id"] == appointment_id:
                item["status"] = next_status
                item["updatedAt"] = utc_now()
                return serialize(item)
        raise LookupError("Appointment not found")

    def stats(self):
        patients = self.list_patients()
        doctors = self.list_doctors()
        appointments = self.list_appointments()
        admitted = len([item for item in patients if item["status"] == "Admitted"])
        available_doctors = len([item for item in doctors if item["availability"] == "Available"])
        scheduled = len([item for item in appointments if item["status"] in {"Scheduled", "Checked In"}])
        return {
            "patientCount": len(patients),
            "doctorCount": len(doctors),
            "appointmentCount": len(appointments),
            "admittedPatients": admitted,
            "availableDoctors": available_doctors,
            "activeAppointments": scheduled,
            "departments": DEPARTMENTS,
            "statuses": APPOINTMENT_STATUSES,
            "databaseReady": self.mode == "mongodb",
            "mode": self.mode,
            "databaseError": self.error,
        }


def validate_patient(document):
    required = ["patientId", "name", "gender", "phone", "bloodGroup", "condition", "department"]
    missing = [field for field in required if not document.get(field)]
    if missing:
        raise ValueError(f"Missing required fields: {', '.join(missing)}")
    if document["department"] not in DEPARTMENTS:
        raise ValueError("Invalid department")
    if len(document["phone"]) != 10:
        raise ValueError("Phone number must contain 10 digits")


def validate_doctor(document):
    required = ["doctorId", "name", "department", "qualification", "phone", "email", "room"]
    missing = [field for field in required if not document.get(field)]
    if missing:
        raise ValueError(f"Missing required fields: {', '.join(missing)}")
    if document["department"] not in DEPARTMENTS:
        raise ValueError("Invalid department")
    if len(document["phone"]) != 10:
        raise ValueError("Phone number must contain 10 digits")


def validate_appointment(document):
    required = ["patientName", "doctorName", "department", "date", "time", "reason"]
    missing = [field for field in required if not document.get(field)]
    if missing:
        raise ValueError(f"Missing required fields: {', '.join(missing)}")
    if document["department"] not in DEPARTMENTS:
        raise ValueError("Invalid department")
    if document["status"] not in APPOINTMENT_STATUSES:
        raise ValueError("Invalid appointment status")


def create_app():
    app = Flask(__name__)
    app.config["JSON_SORT_KEYS"] = False
    store = HospitalStore()

    @app.get("/")
    def home():
        return render_template("index.html", departments=DEPARTMENTS, appointment_statuses=APPOINTMENT_STATUSES)

    @app.get("/api/health")
    def health():
        return jsonify({"success": True, "status": "ok", "storeMode": store.mode})

    @app.get("/api/stats")
    def stats():
        return jsonify({"success": True, "stats": store.stats()})

    @app.get("/api/patients")
    def patients():
        return jsonify({"success": True, "patients": store.list_patients()})

    @app.post("/api/patients")
    def patients_create():
        try:
            created = store.create_patient(request.get_json(silent=True) or {})
            return jsonify({"success": True, "patient": created}), 201
        except ValueError as exc:
            return jsonify({"success": False, "message": str(exc)}), 400
        except PyMongoError as exc:
            return jsonify({"success": False, "message": f"Database error: {exc}"}), 502

    @app.get("/api/doctors")
    def doctors():
        return jsonify({"success": True, "doctors": store.list_doctors()})

    @app.post("/api/doctors")
    def doctors_create():
        try:
            created = store.create_doctor(request.get_json(silent=True) or {})
            return jsonify({"success": True, "doctor": created}), 201
        except ValueError as exc:
            return jsonify({"success": False, "message": str(exc)}), 400
        except PyMongoError as exc:
            return jsonify({"success": False, "message": f"Database error: {exc}"}), 502

    @app.get("/api/appointments")
    def appointments():
        return jsonify({"success": True, "appointments": store.list_appointments()})

    @app.post("/api/appointments")
    def appointments_create():
        try:
            created = store.create_appointment(request.get_json(silent=True) or {})
            return jsonify({"success": True, "appointment": created}), 201
        except ValueError as exc:
            return jsonify({"success": False, "message": str(exc)}), 400
        except PyMongoError as exc:
            return jsonify({"success": False, "message": f"Database error: {exc}"}), 502

    @app.patch("/api/appointments/<appointment_id>/status")
    def appointments_status(appointment_id):
        try:
            updated = store.update_appointment_status(appointment_id, (request.get_json(silent=True) or {}).get("status"))
            return jsonify({"success": True, "appointment": updated})
        except ValueError as exc:
            return jsonify({"success": False, "message": str(exc)}), 400
        except LookupError as exc:
            return jsonify({"success": False, "message": str(exc)}), 404

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")), debug=os.getenv("FLASK_DEBUG") == "1")
