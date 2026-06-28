<script setup>
import { defineProps } from 'vue';
import { Line } from 'vue-chartjs';
import {
  Chart, LineElement, PointElement, LinearScale, CategoryScale
} from 'chart.js';

Chart.register(LineElement, PointElement, LinearScale, CategoryScale);

const props = defineProps({
  labels: Array,
  dataPoints: Array,
});
</script>

<template>
  <Line
    :data="{
      labels: props.labels,
      datasets: [{ data: props.dataPoints, borderColor: '#4F46E5', fill: false }]
    }"
  />
</template>
