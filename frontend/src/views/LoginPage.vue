<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useStore } from 'vuex'

const email = ref('')
const password = ref('')
const error = ref('')
const router = useRouter()
const store = useStore()
const login = async () => {
  error.value = ''

  try {
    const res = await fetch('http://localhost:5005/api/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        email: email.value,
        password: password.value
      })
    })

    const data = await res.json()

    if (!res.ok) {
      error.value = data.error || 'Login failed'
      return
    }

    const userRole = data.roles?.[0] || null

    // Vuex update
    store.commit('login', {
      auth_token: data.access_token,
      roles: data.roles,
      email: data.email,
      user_id: data.user_id,
      patient_id: data.patient_id,
      doctor_id: data.doctor_id
    })


    if (data.patient_id)
      localStorage.setItem('patient_id', data.patient_id)

    if (data.doctor_id)
      localStorage.setItem('doctor_id', data.doctor_id)

    // Redirect based on roles
    if (userRole === 'admin') router.push('/admin-dashboard')
    else if (userRole === 'doctor') router.push('/doctor-dashboard')
    else if (userRole === 'patient') router.push('/patient-dashboard')
    else error.value = 'Unknown role!'
  } catch (e) {
    error.value = 'Network error'
  }
}

</script>

<template>
  <div class="login-container">
    <div class="login-box">
      <h2>Welcome Back</h2>
      <p class="subtitle">Please login to your account</p>

      <form @submit.prevent="login" class="login-form">
        <input
          v-model="email"
          type="text"
          placeholder="Email or Username"
          autocomplete="username"
          required
        />

        <input
          v-model="password"
          type="password"
          placeholder="Password"
          autocomplete="current-password"
          required
        />

        <button type="submit">Login</button>

        <p v-if="error" class="error">{{ error }}</p>

        <p class="signup-link">
          Don’t have an account?
          <router-link to="/signup">Sign Up</router-link>
        </p>
      </form>
    </div>
  </div>
</template>

<style>
/* Centered background layout */
.login-container {
  display: flex;
  justify-content: center;
  align-items: center;
  height: 100vh;
  background: linear-gradient(135deg, #64dfdf, #5e60ce);
  font-family: 'Poppins', sans-serif;
}

/* Login box */
.login-box {
  background: #fff;
  padding: 40px 50px;
  border-radius: 12px;
  box-shadow: 0 6px 20px rgba(0, 0, 0, 0.15);
  width: 360px;
  max-width: 90%;
  box-sizing: border-box;
  text-align: center;
}

/* Heading */
.login-box h2 {
  margin-bottom: 8px;
  font-size: 1.8rem;
  color: #333;
}

.subtitle {
  color: #666;
  margin-bottom: 25px;
  font-size: 0.95rem;
}

/* Input fields */
.login-form input {
  width: 100%;
  padding: 12px 14px;
  margin-bottom: 16px;
  border: 1px solid #ccc;
  border-radius: 8px;
  font-size: 15px;
  transition: all 0.3s;
  outline: none;
}

.login-form input:focus {
  border-color: #5e60ce;
  box-shadow: 0 0 6px rgba(94, 96, 206, 0.4);
}

/* Button */
.login-form button {
  width: 100%;
  background: #5e60ce;
  color: white;
  border: none;
  padding: 12px;
  border-radius: 8px;
  font-size: 16px;
  font-weight: 500;
  cursor: pointer;
  transition: background 0.3s ease;
}

.login-form button:hover {
  background: #4b4fc6;
}

/* Error text */
.error {
  color: red;
  font-size: 14px;
  margin-top: 10px;
}

/* Signup link */
.signup-link {
  margin-top: 20px;
  font-size: 14px;
  color: #555;
}

.signup-link a {
  color: #5e60ce;
  text-decoration: none;
  font-weight: 500;
}

.signup-link a:hover {
  text-decoration: underline;
}

/* Responsive */
@media (max-width: 500px) {
  .login-box {
    padding: 30px 25px;
  }

  .login-box h2 {
    font-size: 1.6rem;
  }
}
</style>
