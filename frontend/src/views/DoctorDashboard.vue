<script setup>
import { ref, onMounted } from "vue"

const token = localStorage.getItem('auth_token')
const doctorId = localStorage.getItem("doctor_id")

const upcoming = ref([])
const allAppointments = ref([])
const error = ref("")

// Medical History Form
const showHistoryForm = ref(false)
const selectedAppointmentId = ref(null)
const diagnosis = ref("")
const treatment = ref("")
const prescription = ref("")
const showHistoryModal = ref(false)
const historyRecords = ref([])
const selectedPatientName = ref("")
const selectedPatientId = ref(null)

// ======================
// Fetch Upcoming Appointments
// ======================
const fetchUpcomingAppointments = async () => {
  try {
    const res = await fetch(
      `http://localhost:5005/api/doctor/${doctorId}/appointments/upcoming`,
      { headers: { Authorization: `Bearer ${token}` } }
    )

    const data = await res.json()
    if (res.ok) {
      upcoming.value = data
    } else {
      error.value = data.error || "Failed to load upcoming appointments"
    }
  } catch (err) {
    error.value = "Network Error"
  }
}
const fetchMedicalHistory = async (patient_id, patient_name) => {
  selectedPatientId.value = patient_id
  selectedPatientName.value = patient_name

  const res = await fetch(
    `http://localhost:5005/api/doctor/${doctorId}/patient/${patient_id}/medical-history`,
    { headers: { Authorization: `Bearer ${token}` } }
  )

  const data = await res.json()

  if (res.ok) {
    historyRecords.value = data
    showHistoryModal.value = true
  } else {
    alert(data.error || "Failed to load medical history")
  }
}

// ======================
// Fetch ALL Appointments
// ======================
const fetchAllAppointments = async () => {
  try {
    const res = await fetch(
      `http://localhost:5005/api/doctor/${doctorId}/appointments/all`,
      { headers: { Authorization: `Bearer ${token}` } }
    )

    const data = await res.json()
    if (res.ok) {
      allAppointments.value = data
    } else {
      error.value = data.error || "Failed to load all appointments"
    }
  } catch (err) {
    error.value = "Network Error"
  }
}

// ======================
// Mark Completed
// ======================
const markCompleted = async (id) => {
  await fetch(`http://localhost:5005/api/appointment/${id}/complete`, {
    method: "POST",
    headers: { 
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`
    },
    body: JSON.stringify({ doctor_id: doctorId })
  })
  fetchUpcomingAppointments()
  fetchAllAppointments()
}

// ======================
// Cancel Appointment
// ======================
const cancelAppointment = async (id) => {
  await fetch(`http://localhost:5005/api/doctor/appointment/${id}/cancel`, {
    method: "POST",
    headers: { 
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`
    },
    body: JSON.stringify({ doctor_id: doctorId })
  })
  fetchUpcomingAppointments()
  fetchAllAppointments()
}

// ======================
// Open Medical History Form
// ======================
const openHistoryForm = (id) => {
  selectedAppointmentId.value = id
  diagnosis.value = ""
  treatment.value = ""
  prescription.value = ""
  showHistoryForm.value = true
}

// ======================
// Save Medical History
// ======================
const saveMedicalHistory = async () => {
  const payload = {
    appointment_id: selectedAppointmentId.value,
    doctor_id: doctorId,
    diagnosis: diagnosis.value,
    treatment: treatment.value,
    prescription: prescription.value
  }

  await fetch(`http://localhost:5005/api/medical-history/add`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`
    },
    body: JSON.stringify(payload)
  })

  showHistoryForm.value = false
  fetchUpcomingAppointments()
  fetchAllAppointments()
}

// ======================
// Date & Time Formatters
// ======================
const formatDate = (dt) => {
  if (!dt) return "-"
  return new Date(dt).toLocaleDateString()
}

const formatTime = (dt) => {
  if (!dt) return "-"
  return new Date(dt).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })
}

onMounted(() => {
  fetchUpcomingAppointments()
  fetchAllAppointments()
})
</script>



<template>
  <div>
<!-- ========== Manage Slots Button ========== -->

    <!-- ===================== Upcoming ===================== -->
    <h2>Doctor Dashboard – Upcoming Appointments</h2>
    <p v-if="error" style="color:red">{{ error }}</p>

    <table v-if="upcoming.length" border="1" cellpadding="8">
      <thead>
        <tr>
          <th>ID</th>
          <th>Patient</th>
          <th>Phone</th>
          <th>Date</th>
          <th>Time</th>
          <th>Reason</th>
          <th>Status</th>
          <th>Actions</th>
        </tr>
      </thead>

      <tbody>
        <tr v-for="a in upcoming" :key="a.appointment_id">
          <td>{{ a.appointment_id }}</td>
          <td>{{ a.patient_name }}</td>
          <td>{{ a.patient_phone }}</td>
          <td>{{ formatDate(a.appointment_date) }}</td>
          <td>{{ formatTime(a.appointment_date) }}</td>
          <td>{{ a.notes || "-" }}</td>
          <td>{{ a.status }}</td>

          <td>
            <button @click="markCompleted(a.appointment_id)">Complete</button>
            <button @click="cancelAppointment(a.appointment_id)">Cancel</button>
            <button @click="openHistoryForm(a.appointment_id)">Add Medical Record</button>
          </td>
        </tr>
      </tbody>
    </table>

    <p v-else>No upcoming appointments.</p>



    <!-- ===================== All History ===================== -->
    <h2 style="margin-top: 40px;">All Assigned Appointments (History + Completed)</h2>

    <table v-if="allAppointments.length" border="1" cellpadding="8">
      <thead>
        <tr>
          <th>ID</th>
          <th>Patient</th>
          <th>Phone</th>
          <th>Date</th>
          <th>Time</th>
          <th>Status</th>
          <th>Actions</th>
        </tr>
      </thead>

      <tbody>
<tr v-for="a in allAppointments" :key="a.appointment_id">
  <td>{{ a.appointment_id }}</td>
  <td>{{ a.patient_name }}</td>
  <td>{{ a.patient_phone }}</td>
  <td>{{ formatDate(a.appointment_date) }}</td>
  <td>{{ formatTime(a.appointment_date) }}</td>
  <td>
    <strong :style="{ color: a.status === 'Completed' ? 'green' : a.status === 'Cancelled' ? 'red' : 'blue' }">
      {{ a.status }}
    </strong>
  </td>

  <td>
    <button @click="fetchMedicalHistory(a.patient_id, a.patient_name)">
      View History
    </button>
  </td>
</tr>

      </tbody>
    </table>

    <p v-else>No appointment history available.</p>



    <!-- ===================== Medical Form ===================== -->
    <div 
      v-if="showHistoryForm" 
      style="margin-top:20px; padding:15px; border:2px solid #555; width:400px;"
    >
      <h3>Add Medical Record</h3>

      <label>Diagnosis:</label><br>
      <textarea v-model="diagnosis" rows="2"></textarea><br><br>

      <label>Treatment:</label><br>
      <textarea v-model="treatment" rows="2"></textarea><br><br>

      <label>Prescription:</label><br>
      <textarea v-model="prescription" rows="2"></textarea><br><br>

      <button @click="saveMedicalHistory">Save</button>
      <button @click="showHistoryForm = false">Cancel</button>
    </div>
<!-- ===================== Medical History Modal ===================== -->
<div 
  v-if="showHistoryModal"
  style="position: fixed; top: 10%; left: 30%; width: 40%; 
         background: white; padding: 20px; border: 2px solid #444;
         box-shadow: 0 0 10px rgba(0,0,0,0.5); z-index: 1000;">
  
  <h3>Medical History for {{ selectedPatientName }}</h3>

  <div v-if="historyRecords.length === 0">
    <p>No medical records found.</p>
  </div>

  <ul v-else>
    <li v-for="rec in historyRecords" :key="rec.id" style="margin-bottom:10px;">
      <strong>Date:</strong> {{ rec.record_date }} <br>
      <strong>Diagnosis:</strong> {{ rec.diagnosis }} <br>
      <strong>Treatment:</strong> {{ rec.treatment || '-' }} <br>
      <strong>Prescription:</strong> {{ rec.prescription || '-' }}
    </li>
  </ul>

  <button @click="showHistoryModal = false">Close</button>
</div>

  </div>
</template>
