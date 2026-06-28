<script setup>
import { ref, onMounted } from "vue"
import { useRouter } from "vue-router"
const router = useRouter()
const appointments = ref([])
const token = localStorage.getItem('auth_token')
const patient_id = localStorage.getItem("patient_id")

const goToDoctor = (id) => {
  router.push(`/doctor/${id}`)
}

const loadAppointments = async () => {
  if (!patient_id) return
  const res = await fetch(
    `http://localhost:5005/api/patient/${patient_id}/appointments`,
    { headers: { Authorization: `Bearer ${token}` } }
  )
  const data = await res.json()
  appointments.value = data
}

const cancelAppointment = async (id) => {
  if (!confirm("Are you sure you want to cancel this appointment?")) return;

  const res = await fetch(`http://localhost:5005/api/appointment/${id}/cancel`, {
    method: "POST",
    headers: { Authorization: `Bearer ${token}` }
  });

  if (res.ok) {
    alert("Appointment canceled");
    loadAppointments();
  } else {
    alert("Failed to cancel");
  }
};

onMounted(loadAppointments)
</script>

<template>
  <div class="appointments-page">
    <h2>My Appointments</h2>

    <table v-if="appointments.length" border="1" cellpadding="6">
      <tr>
        <th>Doctor</th>
        <th>Department</th>
        <th>Date</th>
        <th>Start</th>
        <th>End</th>
        <th>Status</th>
        <th>Actions</th>
      </tr>

      <tr v-for="a in appointments" :key="a.appointment_id">
        <td>{{ a.doctor_name }}</td>
        <td>{{ a.department }}</td>
        <td>{{ a.date }}</td>
        <td>{{ a.start_time }}</td>
        <td>{{ a.end_time }}</td>
        <td>{{ a.status }}</td>
        <td>
          <button @click="cancelAppointment(a.appointment_id)" :disabled="a.status !== 'Scheduled'">Cancel</button>
          <button @click="goToDoctor(a.doctor_id)">Reschedule</button>
        </td>
      </tr>
    </table>

    <p v-else>No appointments found.</p>
  </div>
</template>

<style>
.appointments-page {
  padding: 20px;
}
</style>
