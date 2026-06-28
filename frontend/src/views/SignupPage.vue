<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'

const email = ref('')
const password = ref('')
const fullName = ref('')
const dob = ref('')
const phone = ref('')
const gender = ref('')
const address = ref('')
const bloodGroup = ref('')
const error = ref('')

const router = useRouter()

const signup = async () => {
  error.value = ''
  try {
    const res = await fetch('http://localhost:5005/api/signup', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        email: email.value,
        password: password.value,
        full_name: fullName.value,
        dob: dob.value,
        phone: phone.value,
        gender: gender.value,
        address: address.value,
        blood_group: bloodGroup.value
      })
    })

    const data = await res.json()

    if (res.ok) {
      alert('Signup successful! Please log in.')
      router.push('/')
    } else {
      error.value = data.error || 'Signup failed'
    }
  } catch (err) {
    error.value = 'Network error'
  }
}
</script>

<template>
  <div class="signup-container">
    <div class="signup-box">
      <h2>Sign Up</h2>

      <form @submit.prevent="signup" class="signup-form">
        
        <input v-model="fullName" placeholder="Full Name" required />
        <input v-model="email" placeholder="Email" type="email" required />

        <input v-model="password" type="password" placeholder="Password" required />

        <input v-model="dob" type="date" placeholder="Date of Birth" />

        <input v-model="phone" placeholder="Phone Number" />

        <select v-model="gender" required>
          <option disabled value="">Select Gender</option>
          <option value="Male">Male</option>
          <option value="Female">Female</option>
          <option value="Other">Other</option>
        </select>

        <select v-model="bloodGroup">
          <option disabled value="">Select Blood Group</option>
          <option value="A+">A+</option>
          <option value="A-">A-</option>
          <option value="B+">B+</option>
          <option value="B-">B-</option>
          <option value="O+">O+</option>
          <option value="O-">O-</option>
          <option value="AB+">AB+</option>
          <option value="AB-">AB-</option>
        </select>

        <textarea v-model="address" placeholder="Address"></textarea>

        <button type="submit">Sign Up</button>
        <p v-if="error" class="error">{{ error }}</p>
      </form>

    </div>
  </div>
</template>

<style>
/* Background + Centering */
.signup-container {
  display: flex;
  justify-content: center;
  align-items: center;
  height: 100vh;
  background: linear-gradient(135deg, #5e60ce, #64dfdf);
  font-family: 'Poppins', sans-serif;
}

/* Card box */
.signup-box {
  background: #ffffff;
  padding: 40px 50px;
  border-radius: 12px;
  box-shadow: 0 6px 20px rgba(0, 0, 0, 0.15);
  width: 380px;
  max-width: 90%;
  box-sizing: border-box;
}

/* Heading */
.signup-box h2 {
  text-align: center;
  color: #333;
  margin-bottom: 25px;
  font-weight: 600;
}

/* Form inputs */
.signup-form input,
.signup-form select,
.signup-form textarea {
  width: 100%;
  padding: 12px 14px;
  margin-bottom: 15px;
  border: 1px solid #ccc;
  border-radius: 8px;
  font-size: 15px;
  transition: border-color 0.3s, box-shadow 0.3s;
  outline: none;
}

.signup-form input:focus,
.signup-form select:focus,
.signup-form textarea:focus {
  border-color: #5e60ce;
  box-shadow: 0 0 6px rgba(94, 96, 206, 0.4);
}

/* Textarea */
.signup-form textarea {
  resize: vertical;
  min-height: 80px;
}

/* Button */
.signup-form button {
  width: 100%;
  background: #5e60ce;
  color: #fff;
  border: none;
  padding: 12px;
  border-radius: 8px;
  cursor: pointer;
  font-size: 16px;
  font-weight: 500;
  transition: background 0.3s;
}

.signup-form button:hover {
  background: #4b4fc6;
}

/* Error text */
.error {
  color: red;
  text-align: center;
  margin-top: 10px;
  font-size: 14px;
}
</style>
