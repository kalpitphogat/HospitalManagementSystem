<script setup>
import { defineProps } from 'vue';
import { Bar } from 'vue-chartjs';
import {
  Chart, BarElement, CategoryScale, LinearScale
} from 'chart.js';

Chart.register(BarElement, CategoryScale, LinearScale);

const props = defineProps({
  labels: Array,
  dataPoints: Array,
});
</script>

<template>
  <Bar
    :data="{
      labels: props.labels,
      datasets: [{ data: props.dataPoints, backgroundColor: '#34D399' }]
    }"
  />
</template>
