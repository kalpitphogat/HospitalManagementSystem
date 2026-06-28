<script setup>
import { ref, computed, onMounted } from 'vue'
import LineChart from '@/components/LineChart.vue'
import BarChart from '@/components/BarChart.vue'

// ----------------------
// User Management
// ----------------------
const users = ref([])
const searchTerm = ref('')
const error = ref('')

const fetchUsers = async () => {
  try {
    const res = await fetch('http://localhost:5005/api/users', {
      headers: { 'Authorization': 'Bearer ' + localStorage.getItem('auth_token') }
    })
    if (res.ok) {
      const data = await res.json()
      users.value = data.map(u => ({ ...u, is_blocked: !u.active }))
    } else {
      const data = await res.json()
      error.value = data.error || 'Failed to fetch users'
    }
  } catch (err) {
    error.value = 'Network error'
  }
}

const filteredUsers = computed(() => {
  if (!searchTerm.value.trim()) return users.value
  const term = searchTerm.value.toLowerCase()
  return users.value.filter(user => 
    (user.full_name && user.full_name.toLowerCase().includes(term)) ||
    (user.email && user.email.toLowerCase().includes(term)) ||
    (user.qualification && user.qualification.toLowerCase().includes(term))
  )
})

const toggleUserStatus = async (user) => {
  const action = user.is_blocked ? 'unblock' : 'block'
  if (!confirm(`Are you sure you want to ${action} ${user.full_name}?`)) return

  try {
    const token = localStorage.getItem('auth_token')
    const res = await fetch(`http://localhost:5005/api/users/${user.id}/status`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${token}` },
      body: JSON.stringify({ action })
    })
    const data = await res.json()
    if (res.ok) {
      alert(data.message)
      fetchUsers()
    } else {
      alert(data.error || 'Failed to update status')
    }
  } catch {
    alert('Network error')
  }
}

// ----------------------
// Admin Statistics
// ----------------------
const stats = ref({
  totalDoctors: 0,
  totalPatients: 0,
  totalAppointments: 0,
  revenue: 0
})

const chartAppointments = ref({ labels: [], values: [] })
const chartDoctors = ref({ labels: [], values: [] })

const fetchAdminStats = async () => {
  try {
    const token = localStorage.getItem('auth_token')
    const res = await fetch('http://localhost:5005/api/admin/stats', {
      headers: { 'Authorization': `Bearer ${token}` }
    })
    const data = await res.json()
    stats.value = data.summary

    chartAppointments.value = {
      labels: data.weeklyAppointments.map(i => i.day),
      values: data.weeklyAppointments.map(i => i.count)
    }

    chartDoctors.value = {
      labels: data.doctorStats.map(i => i.doctor),
      values: data.doctorStats.map(i => i.count)
    }
  } catch (err) {
    console.error("Failed to fetch admin stats", err)
  }
}

onMounted(() => {
  fetchUsers()
  fetchAdminStats()
})
</script>

<template>
  <div class="space-y-8">

    <!-- ---------------------- -->
    <!-- Admin Statistics -->
    <!-- ---------------------- -->
    <div class="p-6 bg-gray-50 rounded-2xl shadow space-y-6">
      <h2 class="text-2xl font-bold">Admin Statistics</h2>

      <div class="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div class="bg-white rounded-2xl p-4 shadow">
          <h3 class="font-semibold">Total Doctors</h3>
          <p class="text-3xl font-bold mt-2">{{ stats.totalDoctors }}</p>
        </div>
        <div class="bg-white rounded-2xl p-4 shadow">
          <h3 class="font-semibold">Total Patients</h3>
          <p class="text-3xl font-bold mt-2">{{ stats.totalPatients }}</p>
        </div>
        <div class="bg-white rounded-2xl p-4 shadow">
          <h3 class="font-semibold">Total Appointments</h3>
          <p class="text-3xl font-bold mt-2">{{ stats.totalAppointments }}</p>
        </div>
        <div class="bg-white rounded-2xl p-4 shadow">
          <h3 class="font-semibold">Revenue</h3>
          <p class="text-3xl font-bold mt-2">₹{{ stats.revenue }}</p>
        </div>
      </div>

      <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div class="bg-white rounded-2xl p-4 shadow">
          <h3 class="font-semibold mb-2">Weekly Appointments</h3>
          <LineChart :labels="chartAppointments.labels" :dataPoints="chartAppointments.values" />
        </div>
        <div class="bg-white rounded-2xl p-4 shadow">
          <h3 class="font-semibold mb-2">Appointments Per Doctor</h3>
          <BarChart :labels="chartDoctors.labels" :dataPoints="chartDoctors.values" />
        </div>
      </div>
    </div>

    <!-- ---------------------- -->
    <!-- User Management Table -->
    <!-- ---------------------- -->
    <div class="p-6 bg-white rounded-2xl shadow">
      <h2 class="text-2xl font-bold mb-4">User Management</h2>

      <input v-model="searchTerm" placeholder="Search by name, email, qualification" class="border p-2 mb-4 rounded w-full" />

      <p v-if="error" class="text-red-500">{{ error }}</p>

      <table class="w-full border-collapse border">
        <thead>
          <tr class="bg-gray-100">
            <th class="border p-2">ID</th>
            <th class="border p-2">Full Name</th>
            <th class="border p-2">Email</th>
            <th class="border p-2">Status</th>
            <th class="border p-2">Action</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="user in filteredUsers" :key="user.id">
            <td class="border p-2">{{ user.id }}</td>
            <td class="border p-2">{{ user.full_name }}</td>
            <td class="border p-2">{{ user.email }}</td>
            <td class="border p-2">{{ user.is_blocked ? 'Blocked' : 'Active' }}</td>
            <td class="border p-2">
              <button @click="toggleUserStatus(user)" class="px-2 py-1 bg-blue-500 text-white rounded">
                {{ user.is_blocked ? 'Unblacklist' : 'Blacklist' }}
              </button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

  </div>
</template>
