<script setup>
import { ref, computed, onMounted } from "vue"
import { useRouter } from "vue-router"

const departments = ref([])
const doctors = ref([])
const selectedDept = ref(null)

const deptSearchTerm = ref('')    // search/filter for department table
const docSearchTerm = ref('')     // search/filter for doctors table

const router = useRouter()
const token = localStorage.getItem('auth_token')

const loadDepartments = async () => {
  const res = await fetch("http://localhost:5005/api/departments", {
    headers: { Authorization: `Bearer ${token}` }
  })
  const data = await res.json()
  departments.value = data
}

const exportCSV = async () => {
  const patient_id = localStorage.getItem("patient_id")
  const res = await fetch("http://localhost:5005/export/csv", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`
    },
    body: JSON.stringify({ patient_id })
  })
  const data = await res.json()
  alert(data.message)
}

const viewDetails = async (dept) => {
  selectedDept.value = dept
  docSearchTerm.value = ''  // reset doctor search when opening new department

  const res = await fetch(`http://localhost:5005/api/doctors/department/${dept}`, {
    headers: { Authorization: `Bearer ${token}` }
  })

  const data = await res.json()
  doctors.value = data
}

const goToDoctor = (id) => {
  router.push(`/doctor/${id}`)
}

// Computed filtered departments
const filteredDepartments = computed(() => {
  if (!deptSearchTerm.value.trim()) return departments.value
  const term = deptSearchTerm.value.toLowerCase()
  return departments.value.filter(d => d.toLowerCase().includes(term))
})

// Computed filtered doctors
const filteredDoctors = computed(() => {
  if (!docSearchTerm.value.trim()) return doctors.value
  const term = docSearchTerm.value.toLowerCase()
  return doctors.value.filter(doc =>
    (doc.full_name && doc.full_name.toLowerCase().includes(term)) ||
    (doc.specialization && doc.specialization.toLowerCase().includes(term))
  )
})

onMounted(loadDepartments)
</script>

<template>
  <br>
<button @click="exportCSV" style="background-color: lightblue;">Export Treatment CSV</button>

<!-- ===================== Departments ======================= -->
<div v-if="!selectedDept">
  <h2>Departments</h2>

  <!-- Department search box -->
  <input
    type="text"
    v-model="deptSearchTerm"
    placeholder="Search departments..."
    class="my-2 p-1 border rounded w-full"
  />

  <table border="1" cellpadding="6">
    <tr>
      <th>Department</th>
      <th>Action</th>
    </tr>

    <tr v-for="d in filteredDepartments" :key="d">
      <td>{{ d }}</td>
      <td>
        <button @click="viewDetails(d)">View Details</button>
      </td>
    </tr>
  </table>
</div>

<!-- ===================== Doctors by Department ======================= -->
<div v-if="selectedDept">
  <h2>Doctors in: {{ selectedDept }}</h2>
  <button @click="selectedDept=null">← Back</button>

  <!-- Doctor search box -->
  <input
    type="text"
    v-model="docSearchTerm"
    placeholder="Search doctors by name or specialization..."
    class="my-2 p-1 border rounded w-full"
  />

  <table border="1" cellpadding="6">
    <tr>
      <th>Name</th>
      <th>Email</th>
      <th>Gender</th>
      <th>Phone</th>
      <th>Specialization</th>
      <th>Consultation Fee</th>
      <th>Action</th>
    </tr>

    <tr v-for="doc in filteredDoctors" :key="doc.id">
      <td>{{ doc.full_name }}</td>
      <td>{{ doc.email }}</td>
      <td>{{ doc.gender }}</td>
      <td>{{ doc.phone }}</td>
      <td>{{ doc.specialization }}</td>
      <td>{{ doc.consultation_fee }}</td>
      <td>
        <button @click="goToDoctor(doc.id)">View Details</button>
      </td>
    </tr>
  </table>
</div>
</template>
