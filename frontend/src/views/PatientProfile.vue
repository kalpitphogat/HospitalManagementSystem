<script setup>
import { ref, onMounted } from "vue"

const token = localStorage.getItem('auth_token')
const patient = ref({
  full_name: "",
  email: "",
  phone: "",
  dob: "",
  gender: "",
  address: "",
  blood_group: "",
  medical_history: ""
})
const patient_id = ref(null)
const message = ref("")
const error = ref("")
const editing = ref(false)  // Edit mode toggle

// ----------------------- Load Patient Profile -----------------------
const loadProfile = async () => {
  try {
    const res = await fetch("http://localhost:5005/api/patient/me", {
      headers: { Authorization: `Bearer ${token}` }
    })
    const data = await res.json()

    if (res.ok) {
      patient.value.full_name = data.name
      patient.value.email = data.email
      patient_id.value = data.patient_id
      patient.value.phone = data.phone || ""
      patient.value.dob = data.dob || ""
      patient.value.gender = data.gender || ""
      patient.value.address = data.address || ""
      patient.value.blood_group = data.blood_group || ""
      patient.value.medical_history = data.medical_history || ""
    } else {
      error.value = data.error || "Failed to load profile"
    }
  } catch (err) {
    error.value = "Network Error"
  }
}

// ----------------------- Update Patient Profile -----------------------
const updateProfile = async () => {
  if (!patient_id.value) return alert("Patient ID missing!")

  try {
    const res = await fetch("http://localhost:5005/api/patient/me", {
  method: "PUT",
  headers: { 
    "Content-Type": "application/json",
    Authorization: `Bearer ${token}`
  },
  body: JSON.stringify(patient.value)
})

    const data = await res.json()
    if (res.ok) {
      message.value = data.message || "Profile updated successfully"
      editing.value = false
      setTimeout(() => message.value = "", 3000)
    } else {
      error.value = data.error || "Update failed"
      setTimeout(() => error.value = "", 3000)
    }
  } catch {
    error.value = "Network Error"
  }
}

// ----------------------- On Mounted -----------------------
onMounted(loadProfile)
</script>

<template>
  <div style="padding:20px; max-width:600px;">
    <h2>My Profile</h2>

    <p v-if="message" style="color:green">{{ message }}</p>
    <p v-if="error" style="color:red">{{ error }}</p>

    <!-- Readonly view -->
    <div v-if="!editing" style="border:1px solid #ccc; padding:15px; border-radius:5px;">
      <p><b>Full Name:</b> {{ patient.full_name }}</p>
      <p><b>Email:</b> {{ patient.email }}</p>
      <p><b>Phone:</b> {{ patient.phone }}</p>
      <p><b>Date of Birth:</b> {{ patient.dob }}</p>
      <p><b>Gender:</b> {{ patient.gender }}</p>
      <p><b>Address:</b> {{ patient.address }}</p>
      <p><b>Blood Group:</b> {{ patient.blood_group }}</p>
      <p><b>Medical History:</b> {{ patient.medical_history }}</p>

      <button @click="editing=true" style="margin-top:10px;">Edit Profile</button>
    </div>

    <!-- Edit form -->
    <form v-else @submit.prevent="updateProfile" style="border:1px solid #ccc; padding:15px; border-radius:5px;">
      <div style="margin-bottom:10px;">
        <label>Full Name:</label><br>
        <input v-model="patient.full_name" type="text" required />
      </div>

      <div style="margin-bottom:10px;">
        <label>Email:</label><br>
        <input v-model="patient.email" type="email" disabled />
      </div>

      <div style="margin-bottom:10px;">
        <label>Phone:</label><br>
        <input v-model="patient.phone" type="text" />
      </div>

      <div style="margin-bottom:10px;">
        <label>Date of Birth:</label><br>
        <input v-model="patient.dob" type="date" />
      </div>

      <div style="margin-bottom:10px;">
        <label>Gender:</label><br>
        <select v-model="patient.gender">
          <option value="">Select</option>
          <option value="Male">Male</option>
          <option value="Female">Female</option>
          <option value="Other">Other</option>
        </select>
      </div>

      <div style="margin-bottom:10px;">
        <label>Address:</label><br>
        <textarea v-model="patient.address" rows="3"></textarea>
      </div>

      <div style="margin-bottom:10px;">
        <label>Blood Group:</label><br>
        <input v-model="patient.blood_group" type="text" />
      </div>

      <div style="margin-bottom:10px;">
        <label>Medical History:</label><br>
        <textarea v-model="patient.medical_history" rows="3"></textarea>
      </div>

      <button type="submit">Save</button>
      <button type="button" @click="editing=false" style="margin-left:10px;">Cancel</button>
    </form>
  </div>
</template>
