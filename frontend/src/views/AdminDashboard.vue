<script setup>
import { ref, onMounted } from 'vue'
import { useStore } from 'vuex'
import { useRouter } from 'vue-router'

const store = useStore()
const router = useRouter()

const selectedTab = ref('users')
const users = ref([])
const doctors = ref([])
const patients = ref([])
const error = ref('')

// Add Doctor Modal
const showAddDoctorModal = ref(false)
const newDoctor = ref({
  email: '',
  password: '',
  full_name: '',
  phone: '',
  dob: '',
  gender: '',
  specialization: '',
  department: '',
  consultation_fee: ''
})
// Patient Edit Modal
const showEditPatientModal = ref(false)
const selectedPatient = ref({})
const openEditPatient = (p) => {
  selectedPatient.value = { ...p }
  showEditPatientModal.value = true
}
const updatePatient = async () => {
  try {
    const token = localStorage.getItem('auth_token')

    const res = await fetch(`http://localhost:5005/api/patients/${selectedPatient.value.id}`, {
      method: "PUT",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`,
      },
      body: JSON.stringify(selectedPatient.value),
    })

    const data = await res.json()

    if (res.ok) {
      alert("✅ Patient updated")
      showEditPatientModal.value = false
      fetchData("patients", patients)
    } else {
      alert(data.error || "❌ Failed")
    }
  } catch (err) {
    alert("❌ Network error")
  }
}


const deletePatient = async (id) => {
  if (!confirm("Delete this patient?")) return
  
  try {
    const token = localStorage.getItem('auth_token')

    const res = await fetch(`http://localhost:5005/api/patients/${id}`, {
      method: "DELETE",
      headers: {
        Authorization: `Bearer ${token}`
      }
    })

    const data = await res.json()

    if (res.ok) {
      alert("✅ Patient deleted")
      fetchData("patients", patients)
    } else {
      alert(data.error || "❌ Failed")
    }
  } catch (err) {
    alert("❌ Network error")
  }
}

// Edit Doctor Modal
const showEditDoctorModal = ref(false)
const selectedDoctor = ref({})

// ----------------------
// Fetch Data
// ----------------------
const fetchData = async (endpoint, targetRef) => {
  error.value = ''
  try {
    const token = localStorage.getItem('auth_token')
    const res = await fetch(`http://localhost:5005/api/${endpoint}`, {
      headers: { Authorization: `Bearer ${token}` }
    })

    const data = await res.json()
    if (res.ok) {
      targetRef.value = data
    } else error.value = data.error || 'Failed to fetch data'
  } catch {
    error.value = 'Network error'
  }
}

// ----------------------
// Load tab
// ----------------------
const loadTab = async (tab) => {
  selectedTab.value = tab
  if (tab === 'users') fetchData('users', users)
  else if (tab === 'doctors') fetchData('doctors', doctors)
  else if (tab === 'patients') fetchData('patients', patients)
  else if (tab === 'appointments') fetchScheduledAppointments()
}
const appointments = ref([])   // ✅ add this at top with users, doctors, patients

const fetchScheduledAppointments = async () => {
  try {
    const token = localStorage.getItem('auth_token')
    const res = await fetch("http://localhost:5005/api/appointments/scheduled", {
      headers: { Authorization: `Bearer ${token}` }
    })
    const data = await res.json()
    if (res.ok) appointments.value = data
    else alert(data.error || "Failed to load appointments")
  } catch {
    alert("Network Error")
  }
}
// ----------------------
// Appointment History Modal
// ----------------------
const showHistoryModal = ref(false)
const selectedUserName = ref("")
const historyPatient = ref({})            // ✅ patient info
const historyMedicalRecords = ref([])     // ✅ medical records
const historyData = ref([])               // ✅ appointments

const viewHistory = async (patientId, userName) => {
  try {
    const token = localStorage.getItem('auth_token')
    const res = await fetch(`http://localhost:5005/api/appointments/user/${patientId}`, {
      headers: { Authorization: `Bearer ${token}` }
    })
    const data = await res.json()

    if (res.ok) {
      selectedUserName.value = userName
      historyPatient.value = data.patient || {}
      historyData.value = data.appointments || []
      historyMedicalRecords.value = data.medical_records || []
      showHistoryModal.value = true
    } else {
      alert(data.error || "Failed to load history")
    }
  } catch (err) {
    console.error(err)
    alert("Network Error")
  }
}




// ----------------------
// Add Doctor
// ----------------------
const addDoctor = async () => {
  error.value = ''
  try {
    const token = localStorage.getItem('auth_token')
    const res = await fetch('http://localhost:5005/api/create-doctor', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${token}`
      },
      body: JSON.stringify(newDoctor.value)
    })

    const data = await res.json()
    if (res.ok) {
      alert('Doctor added successfully!')
      showAddDoctorModal.value = false
      Object.keys(newDoctor.value).forEach(key => newDoctor.value[key] = '')
      fetchData('doctors', doctors)
    } else {
      error.value = data.error || 'Failed to add doctor'
    }
  } catch {
    error.value = 'Network error'
  }
}

// ----------------------
// Open Edit Modal
// ----------------------
const openEditDoctor = (doc) => {
  selectedDoctor.value = { ...doc }
  showEditDoctorModal.value = true
}

// ----------------------
// Update Doctor
// ----------------------
const updateDoctor = async () => {
  try {
    const token = localStorage.getItem('auth_token')

    const res = await fetch(`http://localhost:5005/api/doctors/${selectedDoctor.value.id}`, {
      method: "PUT",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`,
      },
      body: JSON.stringify(selectedDoctor.value),
    })

    const data = await res.json()

    if (res.ok) {
      alert("Doctor updated successfully")
      showEditDoctorModal.value = false
      fetchData("doctors", doctors)
    } else {
      alert(data.error || "Failed to update")
    }
  } catch {
    alert("Network error")
  }
}

// ----------------------
// Delete Doctor
// ----------------------
const deleteDoctor = async (id) => {
  if (!confirm("Delete this doctor?")) return

  try {
    const token = localStorage.getItem('auth_token')

    const res = await fetch(`http://localhost:5005/api/doctors/${id}`, {
      method: 'DELETE',
      headers: {
        Authorization: `Bearer ${token}`
      }
    })

    const data = await res.json()

    if (res.ok) {
      alert("Doctor deleted")
      fetchData("doctors", doctors)
    } else {
      alert(data.error || "Delete failed")
    }
  } catch {
    alert("Network error")
  }
}

// ----------------------
// Initial
// ----------------------
onMounted(() => loadTab(selectedTab.value))
</script>

<template>
  <div style="display:flex; height:100vh;">
    <!-- Sidebar -->
    <div style="width:220px; background:#f5f5f5; padding:20px;">
      <h3>Admin Dashboard</h3>
      <button @click="loadTab('users')" :style="{ fontWeight: selectedTab==='users' ? 'bold' : 'normal' }">Users</button>
      <button @click="loadTab('doctors')" :style="{ fontWeight: selectedTab==='doctors' ? 'bold' : 'normal' }">Doctors</button>
      <button @click="loadTab('patients')" :style="{ fontWeight: selectedTab==='patients' ? 'bold' : 'normal' }">Patients</button>
      <button @click="loadTab('appointments')" :style="{ fontWeight: selectedTab==='appointments' ? 'bold' : 'normal' }">Appointments</button>
      <hr />
    </div>

    <!-- Main -->
    <div style="flex:1; padding:20px; overflow:auto;">
      <h2 v-if="selectedTab==='users'">Users</h2>
      <h2 v-if="selectedTab==='doctors'">Doctors</h2>
      <h2 v-if="selectedTab==='patients'">Patients</h2>

      <p v-if="error" style="color:red">{{ error }}</p>
       <!-- APPOINTMENTS -->
      <div v-if="selectedTab==='appointments'">
        <h2>Scheduled Appointments</h2>
        <table v-if="appointments.length" border="1" cellpadding="10">
          <tr>
            <th>ID</th>
            <th>Doctor</th>
            <th>Patient</th>
            <th>Date & Time</th>
            <th>Status</th>
            <th>Notes</th>
          </tr>
         <tr v-for="a in appointments" :key="a.id">
  <td>{{ a.id }}</td>
  <td>{{ a.doctor_name }}</td>
  <td>{{ a.patient_name }}</td>
  <td>{{ a.appointment_date }}</td>
  <td>{{ a.status }}</td>
  <td>{{ a.notes }}</td>
  <td>
    <button @click="viewHistory(a.patient_user_id, a.patient_name)
">View History</button>

  </td>
</tr>

        </table>
        <p v-else>No scheduled appointments found.</p>
      </div>
<!-- Merged Appointment & Medical Record History Modal -->
<div v-if="showHistoryModal" 
     style="position:fixed; top:0; left:0; width:100%; height:100%; 
            background: rgba(0,0,0,0.6); display:flex; align-items:center; justify-content:center; z-index:1000;">
  
  <div style="background:#f9f9f9; color:#222; padding:20px; width:800px; border-radius:10px; 
              position:relative; max-height:85%; overflow:auto; box-shadow: 0 4px 12px rgba(0,0,0,0.3);">
    
    <h3 style="margin-bottom:15px; text-align:center;">{{ selectedUserName }}'s History</h3>
    <button @click="showHistoryModal=false" 
            style="position:absolute; top:15px; right:15px; background:#e74c3c; color:#fff; border:none; 
                   border-radius:50%; width:30px; height:30px; cursor:pointer;">X</button>
    
    <!-- Patient Info -->
    <div style="margin-bottom:20px; padding:10px; background:#eef2f7; border-radius:6px;">
      <strong>Patient Info:</strong>
      <p><b>Email:</b> {{ historyPatient.email || '-' }}</p>
      <p><b>Phone:</b> {{ historyPatient.phone || '-' }}</p>
      <p><b>DOB:</b> {{ historyPatient.dob || '-' }}</p>
      <p><b>Gender:</b> {{ historyPatient.gender || '-' }}</p>
      <p><b>Blood Group:</b> {{ historyPatient.blood_group || '-' }}</p>
      <p><b>Medical History:</b> {{ historyPatient.medical_history || '-' }}</p>
    </div>

    <!-- Merged Table -->
    <table border="1" cellpadding="6" cellspacing="0" style="width:100%; border-collapse:collapse; background:#fff; color:#222;">
      <thead style="background:#007BFF; color:#fff;">
        <tr>
          <th>ID</th>
          <th>Doctor</th>
          <th>Date & Time</th>
          <th>Status</th>
          <th>Notes</th>
          <th>Diagnosis</th>
          <th>Treatment</th>
          <th>Prescription</th>
        </tr>
      </thead>
      <tbody>
        <!-- Loop over appointments -->
        <tr v-for="a in historyData" :key="'appt-'+a.id" style="text-align:center;">
          <td>{{ a.id }}</td>
          <td>{{ a.doctor_name }}</td>
          <td>{{ a.appointment_date }}</td>
          <td>{{ a.status }}</td>
          <td>{{ a.notes }}</td>
          
          <!-- Find medical record for this appointment if exists -->
          <td>
            {{
              historyMedicalRecords.find(m => m.appointment_id === a.id)?.diagnosis || '-'
            }}
          </td>
          <td>
            {{
              historyMedicalRecords.find(m => m.appointment_id === a.id)?.treatment || '-'
            }}
          </td>
          <td>
            {{
              historyMedicalRecords.find(m => m.appointment_id === a.id)?.prescription || '-'
            }}
          </td>
        </tr>

        <!-- If no appointments, show fallback -->
        <tr v-if="historyData.length === 0">
          <td colspan="8" style="text-align:center; padding:10px; color:#555;">No history found.</td>
        </tr>
      </tbody>
    </table>

    <!-- Optional spacing -->
    <div style="height:15px;"></div>
  </div>
</div>



      <!-- ================= USERS ================= -->
      <table v-if="selectedTab==='users'" border="1" cellpadding="5">
        <tr>
          <th>ID</th><th>Email</th><th>Full Name</th><th>Roles</th>
        </tr>
        <tr v-for="user in users" :key="user.id">
          <td>{{ user.id }}</td>
          <td>{{ user.email }}</td>
          <td>{{ user.full_name }}</td>
          <td>{{ user.roles?.join(', ') }}</td>

        </tr>
      </table>

      <!-- ================= DOCTORS ================= -->
      <div v-if="selectedTab==='doctors'">
        <button @click="showAddDoctorModal=true" style="margin-bottom:10px;">Add Doctor</button>

        <table border="1" cellpadding="5">
          <tr>
            <th>ID</th><th>Email</th><th>Full Name</th><th>Phone</th><th>DOB</th><th>Gender</th><th>Specialization</th><th>Department</th><th>Fee</th><th>Actions</th>
          </tr>

          <tr v-for="doc in doctors" :key="doc.id">
            <td>{{ doc.id }}</td>
            <td>{{ doc.email }}</td>
            <td>{{ doc.full_name }}</td>
            <td>{{ doc.phone }}</td>
            <td>{{ doc.dob }}</td>
            <td>{{ doc.gender }}</td>
            <td>{{ doc.specialization }}</td>
            <td>{{ doc.department }}</td>
            <td>{{ doc.consultation_fee }}</td>

            <td>
              <button @click="openEditDoctor(doc)">Edit</button>
              <button @click="deleteDoctor(doc.id)">Delete</button>
            </td>
          </tr>
        </table>

        <!-- Add Doctor Modal -->
        <div v-if="showAddDoctorModal" style="position:fixed; top:0; left:0; width:100%; height:100%; background:rgba(0,0,0,0.5); display:flex; align-items:center; justify-content:center;">
          <div style="background:#fff; padding:20px; width:400px; border-radius:8px; position:relative;">
            <h3>Add Doctor</h3>
            <button @click="showAddDoctorModal=false" style="position:absolute; top:10px; right:10px;">X</button>
            
            <input v-model="newDoctor.full_name" placeholder="Full Name" />
            <input v-model="newDoctor.email" placeholder="Email" />
            <input v-model="newDoctor.password" type="password" placeholder="Password" />
            <input v-model="newDoctor.phone" placeholder="Phone" />
            <input v-model="newDoctor.dob" type="date" />
            
            <select v-model="newDoctor.gender">
              <option disabled value="">Select Gender</option>
              <option value="Male">Male</option>
              <option value="Female">Female</option>
              <option value="Other">Other</option>
            </select>

            <input v-model="newDoctor.specialization" placeholder="Specialization" />
            <input v-model="newDoctor.department" placeholder="Department" />
            <input v-model="newDoctor.consultation_fee" placeholder="Consultation Fee" />

            <button @click="addDoctor">Add</button>
          </div>
        </div>

        <!-- ✅ Edit Doctor Modal -->
        <div v-if="showEditDoctorModal" style="position:fixed; top:0; left:0; width:100%; height:100%; background:rgba(0,0,0,0.5); display:flex; align-items:center; justify-content:center;">
          <div style="background:#fff; padding:20px; width:400px; border-radius:8px; position:relative;">
            <h3>Edit Doctor</h3>
            <button @click="showEditDoctorModal=false" style="position:absolute; top:10px; right:10px;">X</button>

            <input v-model="selectedDoctor.full_name" placeholder="Full Name" />
            <input v-model="selectedDoctor.phone" placeholder="Phone" />
            <input v-model="selectedDoctor.dob" type="date" />

            <select v-model="selectedDoctor.gender">
              <option disabled value="">Select Gender</option>
              <option value="Male">Male</option>
              <option value="Female">Female</option>
              <option value="Other">Other</option>
            </select>

            <input v-model="selectedDoctor.specialization" placeholder="Specialization" />
            <input v-model="selectedDoctor.department" placeholder="Department" />
            <input v-model="selectedDoctor.consultation_fee" placeholder="Consultation Fee" />

            <button @click="updateDoctor">Save</button>
          </div>
        </div>

      </div>

      <!-- ================= PATIENTS ================= -->
      <table v-if="selectedTab==='patients'" border="1" cellpadding="5">
  <tr>
    <th>ID</th><th>Email</th><th>Full Name</th><th>Phone</th><th>DOB</th><th>Gender</th><th>Blood Group</th><th>Medical History</th><th>Actions</th>
  </tr>

  <tr v-for="p in patients" :key="p.id">
    <td>{{ p.id }}</td>
    <td>{{ p.email }}</td>
    <td>{{ p.full_name }}</td>
    <td>{{ p.phone }}</td>
    <td>{{ p.dob }}</td>
    <td>{{ p.gender }}</td>
    <td>{{ p.blood_group || '-' }}</td>
    <td>{{ p.medical_history || '-' }}</td>

    <td>
      <button @click="openEditPatient(p)">Edit</button>
      <button @click="deletePatient(p.id)">Delete</button>
    </td>
  </tr>
</table>

    </div>
    <!-- ✅ Edit Patient Modal -->
<div v-if="showEditPatientModal"
     style="position:fixed; top:0; left:0; width:100%; height:100%; 
     background:rgba(0,0,0,0.5); display:flex; align-items:center; justify-content:center;">

  <div style="background:#fff; padding:20px; width:400px; border-radius:8px; position:relative;">
    
    <h3>Edit Patient</h3>
    <button @click="showEditPatientModal=false" style="position:absolute; top:10px; right:10px;">X</button>

    <input v-model="selectedPatient.full_name" placeholder="Full Name" />
    <input v-model="selectedPatient.phone" placeholder="Phone" />
    <input v-model="selectedPatient.dob" type="date" />

    <select v-model="selectedPatient.gender">
      <option value="">Select Gender</option>
      <option value="Male">Male</option>
      <option value="Female">Female</option>
      <option value="Other">Other</option>
    </select>

    <input v-model="selectedPatient.blood_group" placeholder="Blood Group" />

    <textarea v-model="selectedPatient.medical_history" placeholder="Medical History"></textarea>

    <button @click="updatePatient">Save Changes</button>
  </div>
</div>
  </div>
  
</template>

