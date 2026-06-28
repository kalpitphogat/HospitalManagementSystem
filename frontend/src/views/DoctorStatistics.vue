<template>
  <div class="p-6 space-y-6">

    <h1 class="text-3xl font-bold mb-4">Doctor Statistics Dashboard</h1>

    <!-- Summary Cards -->
    <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
      <div class="rounded-2xl shadow p-4 bg-white">
        <h3 class="text-lg font-semibold">Total Appointments</h3>
        <p class="text-3xl font-bold mt-2">{{ stats.totalAppointments }}</p>
      </div>

      <div class="rounded-2xl shadow p-4 bg-white">
        <h3 class="text-lg font-semibold">Patients Treated</h3>
        <p class="text-3xl font-bold mt-2">{{ stats.patientsTreated }}</p>
      </div>

      <div class="rounded-2xl shadow p-4 bg-white">
        <h3 class="text-lg font-semibold">Revenue</h3>
        <p class="text-3xl font-bold mt-2">₹{{ stats.revenue }}</p>
      </div>
    </div>

    <!-- Charts Section -->
    <div class="grid grid-cols-1 md:grid-cols-2 gap-6">

      <div class="rounded-2xl shadow p-4 bg-white">
        <h3 class="text-lg font-semibold mb-2">Weekly Appointments</h3>
        <LineChart
          v-if="chartAppointments.labels.length"
          :labels="chartAppointments.labels"
          :dataPoints="chartAppointments.values"
        />
        <p v-else class="text-center text-gray-500">No weekly data</p>
      </div>

      <div class="rounded-2xl shadow p-4 bg-white">
        <h3 class="text-lg font-semibold mb-2">Patients Per Time Slot</h3>
        <BarChart
          v-if="chartSlots.labels.length"
          :labels="chartSlots.labels"
          :dataPoints="chartSlots.values"
        />
        <p v-else class="text-center text-gray-500">No slot data</p>
      </div>

    </div>

  </div>
</template>

<script>
import { ref, onMounted } from "vue";
import LineChart from "@/components/LineChart.vue";
import BarChart from "@/components/BarChart.vue";
import axios from "axios";

export default {
  name: "DoctorStatistics",
  components: { LineChart, BarChart },

  setup() {
    const stats = ref({
      totalAppointments: 0,
      patientsTreated: 0,
      revenue: 0,
    });

    const chartAppointments = ref({ labels: [], values: [] });
    const chartSlots = ref({ labels: [], values: [] });

    const doctorId = localStorage.getItem("doctor_id");
    const token = localStorage.getItem('auth_token');

    onMounted(async () => {
      try {
        const response = await axios.get(
          `http://localhost:5005/api/doctor/${doctorId}/stats`,
          { headers: { Authorization: `Bearer ${token}` } }
        );

        // ---- SUMMARY ----
        stats.value = response.data.summary || {
          totalAppointments: 0,
          patientsTreated: 0,
          revenue: 0,
        };

        // ---- WEEKLY APPOINTMENTS ----
        const weekly = response.data.weeklyAppointments || [];
        chartAppointments.value = {
          labels: weekly.map((i) => i.day),
          values: weekly.map((i) => i.count),
        };

        // ---- SLOT STATS ----
        const slots = response.data.slotStats || [];
        chartSlots.value = {
          labels: slots.map((i) => i.slot),
          values: slots.map((i) => i.count),
        };
      } catch (err) {
        console.error("Failed to load doctor stats", err);
      }
    });

    return { stats, chartAppointments, chartSlots };
  },
};
</script>
