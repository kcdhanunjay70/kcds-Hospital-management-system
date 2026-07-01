const state = {
  patients: [],
  doctors: [],
  appointments: [],
  stats: {},
  patientQuery: "",
  doctorQuery: "",
  role: "Admin",
};

const statsEl = document.getElementById("stats");
const dbMode = document.getElementById("dbMode");
const patientRows = document.getElementById("patientRows");
const doctorGrid = document.getElementById("doctorGrid");
const appointmentList = document.getElementById("appointmentList");
const patientForm = document.getElementById("patientForm");
const doctorForm = document.getElementById("doctorForm");
const appointmentForm = document.getElementById("appointmentForm");
const patientMessage = document.getElementById("patientMessage");
const doctorMessage = document.getElementById("doctorMessage");
const appointmentMessage = document.getElementById("appointmentMessage");
const patientSearch = document.getElementById("patientSearch");
const doctorSearch = document.getElementById("doctorSearch");
const roleLabel = document.getElementById("roleLabel");
const roleTitle = document.getElementById("roleTitle");
const roleDescription = document.getElementById("roleDescription");

const roleCopy = {
  Admin: ["Admin Dashboard", "Hospital command center", "Manage patients, doctors, departments, appointments and operational metrics."],
  Doctor: ["Doctor Dashboard", "Clinical workflow", "Focus on appointments, admitted patients and department queues."],
  Reception: ["Reception Dashboard", "Front desk control", "Register patients, book appointments and check doctor availability quickly."],
};

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

async function api(path, options = {}) {
  const response = await fetch(path, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok || data.success === false) {
    throw new Error(data.message || "Request failed");
  }
  return data;
}

function renderRole() {
  const [label, title, description] = roleCopy[state.role];
  roleLabel.textContent = label;
  roleTitle.textContent = title;
  roleDescription.textContent = description;
  document.querySelectorAll("[data-role]").forEach((button) => {
    button.classList.toggle("active", button.dataset.role === state.role);
  });
}

function renderStats() {
  const cards = [
    ["Patients", state.stats.patientCount || 0],
    ["Doctors", state.stats.doctorCount || 0],
    ["Appointments", state.stats.appointmentCount || 0],
    ["Admitted", state.stats.admittedPatients || 0],
    ["Available Doctors", state.stats.availableDoctors || 0],
  ];
  statsEl.innerHTML = cards.map(([label, value]) => `
    <article class="stat"><strong>${escapeHtml(value)}</strong><span>${escapeHtml(label)}</span></article>
  `).join("");
  dbMode.textContent = state.stats.databaseReady ? "MongoDB" : "Memory";
}

function renderPatients() {
  const query = state.patientQuery.toLowerCase();
  const rows = state.patients.filter((item) => {
    const text = [item.patientId, item.name, item.phone, item.department, item.condition, item.status].join(" ").toLowerCase();
    return !query || text.includes(query);
  });
  patientRows.innerHTML = rows.map((item) => `
    <tr>
      <td><strong>${escapeHtml(item.name)}</strong><br>${escapeHtml(item.patientId)} | ${escapeHtml(item.age)} yrs | ${escapeHtml(item.gender)}<br>${escapeHtml(item.phone)}</td>
      <td>${escapeHtml(item.condition)}</td>
      <td>${escapeHtml(item.department)}</td>
      <td><span class="blood">${escapeHtml(item.bloodGroup)}</span></td>
      <td><span class="status">${escapeHtml(item.status)}</span></td>
    </tr>
  `).join("") || `<tr><td colspan="5">No patients found.</td></tr>`;
}

function renderDoctors() {
  const query = state.doctorQuery.toLowerCase();
  const items = state.doctors.filter((item) => {
    const text = [item.doctorId, item.name, item.department, item.qualification, item.availability].join(" ").toLowerCase();
    return !query || text.includes(query);
  });
  doctorGrid.innerHTML = items.map((item) => `
    <article class="doctor-card">
      <span>${escapeHtml(item.department)}</span>
      <strong>${escapeHtml(item.name)}</strong>
      <p>${escapeHtml(item.qualification)} | ${escapeHtml(item.doctorId)}</p>
      <div class="doctor-meta">
        <b>${escapeHtml(item.room)}</b>
        <small>${escapeHtml(item.availability)}</small>
      </div>
      <small>${escapeHtml(item.email)} | ${escapeHtml(item.phone)}</small>
    </article>
  `).join("") || `<article class="doctor-card"><strong>No doctors found</strong><p>Try another search.</p></article>`;
}

function renderAppointments() {
  appointmentList.innerHTML = state.appointments.map((item) => `
    <article class="appointment ${String(item.status).toLowerCase().replaceAll(" ", "-")}">
      <span>${escapeHtml(item.date)} | ${escapeHtml(item.time)} | ${escapeHtml(item.department)}</span>
      <strong>${escapeHtml(item.patientName)}</strong>
      <p>${escapeHtml(item.reason)} with ${escapeHtml(item.doctorName)}</p>
      <div class="appointment-foot">
        <b>${escapeHtml(item.appointmentNo)}</b>
        <em>${escapeHtml(item.status)}</em>
      </div>
    </article>
  `).join("") || `<article class="appointment"><strong>No appointments</strong><p>Book a new appointment.</p></article>`;
}

async function refresh() {
  const [statsData, patientsData, doctorsData, appointmentsData] = await Promise.all([
    api("/api/stats"),
    api("/api/patients"),
    api("/api/doctors"),
    api("/api/appointments"),
  ]);
  state.stats = statsData.stats || {};
  state.patients = patientsData.patients || [];
  state.doctors = doctorsData.doctors || [];
  state.appointments = appointmentsData.appointments || [];
  renderRole();
  renderStats();
  renderPatients();
  renderDoctors();
  renderAppointments();
}

async function submitForm(form, path, messageEl, successText) {
  messageEl.textContent = "Saving...";
  messageEl.className = "form-message";
  const payload = Object.fromEntries(new FormData(form).entries());
  try {
    await api(path, { method: "POST", body: JSON.stringify(payload) });
    form.reset();
    messageEl.textContent = successText;
    messageEl.className = "form-message ok";
    await refresh();
  } catch (error) {
    messageEl.textContent = error.message;
    messageEl.className = "form-message bad";
  }
}

patientForm.addEventListener("submit", (event) => {
  event.preventDefault();
  submitForm(patientForm, "/api/patients", patientMessage, "Patient saved successfully.");
});

doctorForm.addEventListener("submit", (event) => {
  event.preventDefault();
  submitForm(doctorForm, "/api/doctors", doctorMessage, "Doctor saved successfully.");
});

appointmentForm.addEventListener("submit", (event) => {
  event.preventDefault();
  submitForm(appointmentForm, "/api/appointments", appointmentMessage, "Appointment booked successfully.");
});

patientSearch.addEventListener("input", () => {
  state.patientQuery = patientSearch.value;
  renderPatients();
});

doctorSearch.addEventListener("input", () => {
  state.doctorQuery = doctorSearch.value;
  renderDoctors();
});

document.querySelectorAll("[data-role]").forEach((button) => {
  button.addEventListener("click", () => {
    state.role = button.dataset.role;
    renderRole();
  });
});

refresh().catch((error) => {
  statsEl.innerHTML = `<article class="stat"><strong>!</strong><span>${escapeHtml(error.message)}</span></article>`;
});
