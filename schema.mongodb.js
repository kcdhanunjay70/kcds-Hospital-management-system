use("hospital_management_system");

db.patients.createIndex({ patientId: 1 }, { unique: true });
db.patients.createIndex({ department: 1, status: 1 });
db.doctors.createIndex({ doctorId: 1 }, { unique: true });
db.doctors.createIndex({ department: 1, availability: 1 });
db.appointments.createIndex({ date: 1, time: 1 });
db.appointments.createIndex({ appointmentNo: 1 }, { unique: true });

db.patients.insertOne({
  patientId: "PAT-1001",
  name: "Demo Patient",
  age: 42,
  gender: "Male",
  phone: "9999999999",
  bloodGroup: "O+",
  condition: "General medicine follow-up",
  department: "General Medicine",
  status: "Out Patient",
  createdAt: new Date(),
  updatedAt: new Date()
});
