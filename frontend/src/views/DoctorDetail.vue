<script setup>
import { ref, onMounted, computed } from "vue"
import { useRoute, useRouter } from "vue-router"

const route = useRoute()
const router = useRouter()

const token = localStorage.getItem('auth_token')

/* -------------------------
   Doctor details
-------------------------- */
const doctor = ref(null)
const error = ref("")

const loadDoctor = async () => {
  try {
    const res = await fetch(
      `http://localhost:5005/api/doctors/${route.params.id}`,
      { headers: { Authorization: `Bearer ${token}` } }
    )
    const data = await res.json()
    if (res.ok) doctor.value = data
    else error.value = data.error || "Failed"
  } catch {
    error.value = "Network Error"
  }
}

/* -------------------------
   SLOT handling
-------------------------- */
const slots = ref([])
const slotError = ref("")
const loadingSlots = ref(false)

const loadSlots = async () => {
  try {
    loadingSlots.value = true
    const res = await fetch(
      `http://localhost:5005/api/doctors/${route.params.id}/slots`,
      { headers: { Authorization: `Bearer ${token}` } }
    )
    const data = await res.json()
    if (res.ok) slots.value = data.availableSlots || data
    else slotError.value = data.error || "Failed to load slots"
  } catch {
    slotError.value = "Network Error"
  } finally {
    loadingSlots.value = false
  }
}

/* -------------------------
   Group slots by date
-------------------------- */
const groupedSlots = computed(() => {
  const groups = {}
  slots.value.forEach(s => {
    if (!groups[s.date]) groups[s.date] = []
    groups[s.date].push(s)
  })
  return groups
})

/* -------------------------
   Book a Slot
-------------------------- */
const bookSlot = async (slot) => {
  try {
    let patient_id = localStorage.getItem("patient_id")

    // Fetch patient ID if missing
    if (!patient_id) {
      const profileRes = await fetch("http://localhost:5005/api/patient/me", {
        headers: { Authorization: `Bearer ${token}` }
      })
      const pdata = await profileRes.json()
      if (profileRes.ok && pdata.patient_id) {
        patient_id = pdata.patient_id
        localStorage.setItem("patient_id", patient_id)
      } else {
        return alert("❌ Patient ID missing. Login again.")
      }
    }

    // Cancel previous appointment for this doctor (if exists)
    const prevRes = await fetch(
      `http://localhost:5005/api/patient/${patient_id}/appointments`,
      { headers: { Authorization: `Bearer ${token}` } }
    )
    const prevAppts = await prevRes.json()
    const prevForDoctor = prevAppts.find(a => a.doctor_id === doctor.value.id && a.status === "Scheduled")
    if (prevForDoctor) {
      await fetch(
        `http://localhost:5005/api/appointment/${prevForDoctor.appointment_id}/cancel`,
        { method: "POST", headers: { Authorization: `Bearer ${token}` } }
      )
    }

    // Book new slot
    const res = await fetch("http://localhost:5005/api/appointments/book", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`
      },
      body: JSON.stringify({ patient_id, slot_id: slot.slot_id })
    })
    const data = await res.json()
    if (res.ok) {
      alert("✅ Appointment booked successfully!")
      await loadSlots()
    } else {
      alert(data.error || "Booking failed")
    }
  } catch (err) {
    console.log(err)
    alert("Network Error")
  }
}

/* -------------------------
   On page load
-------------------------- */
onMounted(() => {
  loadDoctor()
  loadSlots()
})
</script>

<template>
  <div style="padding:20px;">
    <button @click="router.back()">⬅ Back</button>

    <h2>Doctor Profile</h2>
    <p v-if="error" style="color:red">{{ error }}</p>

    <div v-if="doctor" class="doctor-card">
      <p><b>Full Name:</b> {{ doctor.full_name }}</p>
      <p><b>Email:</b> {{ doctor.email }}</p>
      <p><b>Phone:</b> {{ doctor.phone }}</p>
      <p><b>DOB:</b> {{ doctor.dob }}</p>
      <p><b>Gender:</b> {{ doctor.gender }}</p>
      <p><b>Specialization:</b> {{ doctor.specialization }}</p>
      <p><b>Department:</b> {{ doctor.department }}</p>
      <p><b>Consultation Fee:</b> ₹{{ doctor.consultation_fee }}</p>
    </div>

    <h3>Available Slots</h3>
    <p v-if="loadingSlots">Loading slots...</p>
    <p v-if="slotError" style="color:red">{{ slotError }}</p>

    <div v-for="(slotsArr, date) in groupedSlots" :key="date" class="date-card">
      <h4>{{ date }}</h4>
      <div class="slots-row">
        <button v-for="s in slotsArr" :key="s.slot_id" @click="bookSlot(s)">
          {{ s.start_time }} - {{ s.end_time }}
        </button>
      </div>
    </div>

    <p v-if="!loadingSlots && slots.length === 0">No slots available</p>
  </div>
</template>

<style>
.doctor-card {
  color: black;
  border:1px solid #000000;
  padding:20px;
  width:400px;
  margin-bottom:20px;
  border-radius:6px;
  background-color:#e8d2d2;
}

.date-card {
  border:1px solid #040404;
  padding:10px;
  margin-bottom:10px;
  border-radius:6px;
  background-color:#f0f8ff;
}

.slots-row {
  display:flex;
  flex-wrap:wrap;
  gap:8px;
  margin-top:6px;
}

.slots-row button {
  padding:6px 10px;
  border-radius:4px;
  border:1px solid #2c3e50;
  background-color:#f0f0f0;
  cursor:pointer;
  transition:0.2s;
}
.slots-row button:hover {
  background-color:#2c3e50;
  color:white;
}
</style>
