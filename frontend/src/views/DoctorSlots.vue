<script setup>
import { ref, onMounted } from "vue"

const token = localStorage.getItem('auth_token')
const doctorId = localStorage.getItem("doctor_id")

const slots = ref([])
const error = ref("")
const loading = ref(true)

// Fetch all doctor's slots
const fetchSlots = async () => {
  loading.value = true

  try {
    const res = await fetch(`http://localhost:5005/api/doctor/${doctorId}/slots`, {
      headers: { Authorization: `Bearer ${token}` }
    })

    const data = await res.json()

    if (res.ok) {
      slots.value = data
    } else {
      error.value = data.error || "Failed to load slots"
    }
  } catch (e) {
    error.value = "Network Error"
  }

  loading.value = false
}

// Toggle slot open/close
const toggleSlot = async (slotId, isOpen) => {
  await fetch(`http://localhost:5005/api/doctor/slot/${slotId}/toggle`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`
    },
    body: JSON.stringify({ doctor_id: doctorId, is_open: !isOpen })
  })

  fetchSlots()
}

// Friendly date/time
const formatDate = (d) => new Date(d).toLocaleDateString()
const formatTime = (t) => t.substring(0, 5)   // "09:00:00" → "09:00"

onMounted(() => {
  fetchSlots()
})
</script>

<template>
  <div style="padding: 20px;">
    <h2>Manage Your Available Slots</h2>

    <p v-if="error" style="color: red;">{{ error }}</p>
    <p v-if="loading">Loading...</p>

    <table v-if="slots.length" border="1" cellpadding="8" style="margin-top: 20px;">
      <thead>
        <tr>
          <th>Date</th>
          <th>Start</th>
          <th>End</th>
          <th>Booked?</th>
          <th>Open/Closed</th>
          <th>Actions</th>
        </tr>
      </thead>

      <tbody>
        <tr v-for="s in slots" :key="s.id">
          <td>{{ formatDate(s.date) }}</td>
          <td>{{ formatTime(s.start_time) }}</td>
          <td>{{ formatTime(s.end_time) }}</td>
          <td>
            <strong :style="{ color: s.is_booked ? 'green' : 'gray' }">
              {{ s.is_booked ? "Booked" : "Free" }}
            </strong>
          </td>

          <td>
            <strong :style="{ color: s.is_open ? 'green' : 'red' }">
              {{ s.is_open ? "Open" : "Closed" }}
            </strong>
          </td>

          <td>
            <button
              :disabled="s.is_booked"
              @click="toggleSlot(s.id, s.is_open)"
              :style="{
                background: s.is_open ? 'red' : 'green',
                color: 'white',
                padding: '5px 10px'
              }"
            >
              {{ s.is_open ? "Close Slot" : "Open Slot" }}
            </button>
          </td>
        </tr>
      </tbody>
    </table>

    <p v-else>No Slots Found.</p>
  </div>
</template>
