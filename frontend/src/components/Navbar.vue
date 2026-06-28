<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { useStore } from 'vuex'

const router = useRouter()
const store = useStore()

const role = computed(() => store.state.role)
const loggedIn = computed(() => store.state.loggedIn)

// 🚀 NEW: Hide user dashboard navbar on login/signup/homepage
const hideUserNav = computed(() => {
  const path = router.currentRoute.value.path
  return path === '/' || path === '/login' || path === '/signup'
})

const logout = () => {
  store.commit('logout')
  router.push('/')
}
</script>

<template>
  <nav class="navbar">
    <div class="nav-left">
      <h2 class="logo" @click="router.push('/')">My App</h2>
    </div>

    <div class="nav-right">

      <!-- 🚀 Hide user navbar on login/signup/home -->
      <template v-if="loggedIn && !hideUserNav">

        <!-- Admin -->
        <template v-if="role === 'admin'">
          <router-link to="/admin-statistics" class="nav-link">Admin Statistics</router-link>
        </template>

        <!-- Patient -->
        <template v-else-if="role === 'patient'">
          <router-link to="/patient-dashboard" class="nav-link">Home</router-link>
          <router-link to="/patient-profile" class="nav-link">Profile</router-link>
          <router-link to="/my-appointments" class="nav-link">My Appointments</router-link>
        </template>

        <!-- Doctor -->
        <template v-else-if="role === 'doctor'">
          <router-link to="/doctor-dashboard" class="nav-link">Dashboard</router-link>
          <router-link to="/doctors-statistics" class="nav-link">Statistics</router-link>
          <router-link to="/doctor/slots" class="nav-link">Manage Slots</router-link>
        </template>

        <button @click="logout" class="logout-btn">Logout</button>
      </template>

      <!-- 🚀 Always show login/signup on landing pages -->
      <template v-if="!loggedIn || hideUserNav">
        <router-link to="/" class="nav-link">Login</router-link>
        <router-link to="/signup" class="nav-link">Signup</router-link>
      </template>

    </div>
  </nav>
</template>

<style>
/* Navbar Container */
.navbar {
  background-color: #2c3e50;
  color: #fff;
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 40px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.2);
  position: sticky;
  top: 0;
  z-index: 1000;
}

/* Logo / Brand */
.logo {
  margin: 0;
  font-size: 1.5rem;
  font-weight: 600;
  cursor: pointer;
  transition: color 0.3s ease;
}

.logo:hover {
  color: #64dfdf;
}

/* Right-side Links */
.nav-right {
  display: flex;
  align-items: center;
  gap: 18px;
}

/* Router Links */
.nav-link {
  color: #ecf0f1;
  text-decoration: none;
  font-weight: 500;
  transition: color 0.3s ease, border-bottom 0.3s ease;
  padding-bottom: 3px;
  position: relative;
}

/* Underline Hover Effect */
.nav-link::after {
  content: '';
  position: absolute;
  width: 0%;
  height: 2px;
  background-color: #64dfdf;
  left: 0;
  bottom: 0;
  transition: width 0.3s;
}

.nav-link:hover::after {
  width: 100%;
}

.nav-link:hover {
  color: #64dfdf;
}

/* Logout Button */
.logout-btn {
  background-color: #e74c3c;
  color: #fff;
  border: none;
  padding: 8px 14px;
  border-radius: 5px;
  cursor: pointer;
  font-weight: 500;
  transition: background-color 0.3s;
}

.logout-btn:hover {
  background-color: #c0392b;
}

/* Responsive (for mobile) */
@media (max-width: 600px) {
  .navbar {
    flex-direction: column;
    align-items: flex-start;
    padding: 15px 25px;
  }

  .nav-right {
    flex-wrap: wrap;
    gap: 12px;
    margin-top: 8px;
  }

  .logo {
    font-size: 1.3rem;
  }
}
</style>
