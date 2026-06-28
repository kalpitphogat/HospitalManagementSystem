<script setup>
import { useRouter } from 'vue-router'

const router = useRouter()

const logout = () => {
  localStorage.clear()
  router.push('/')
}
</script>

<template>
  <div>
    <h2>User Home</h2>
    <p>Welcome, normal user!</p>
    <button @click="logout">Logout</button>
  </div>
</template>
