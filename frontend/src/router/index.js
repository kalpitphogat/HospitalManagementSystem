import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  { path: '/', component: () => import('../views/LoginPage.vue') },
  { path: '/signup', component: () => import('../views/SignupPage.vue') },

  // ✅ Admin routes
  { 
    path: '/admin-dashboard', 
    component: () => import('../views/AdminDashboard.vue'), 
    meta: { requiresAdmin: true } 
  },
  { 
    path: '/admin-statistics', 
    component: () => import('../views/AdminStatistics.vue'), 
    meta: { requiresAdmin: true } 
  },

  // ✅ Patient routes
  { 
    path: '/patient-dashboard', 
    component: () => import('../views/PatientDashboard.vue'), 
    meta: { requiresPatient: true } 
  },
  { 
    path: '/doctor-dashboard', 
    component: () => import('../views/DoctorDashboard.vue'), 
    meta: { requiresDoctor: true } 
  },

  // ✅ Normal user route
  { 
    path: '/home', 
    component: () => import('../views/UserHome.vue'), 
    meta: { requiresUser: true } 
  },
  {
  path: '/doctor/:id',
  component: () => import('../views/DoctorDetail.vue'),
  meta: { requiresPatient: true }
},
{
  path: "/my-appointments",
  name: "my-appointments",
  component: () => import("../views/PatientAppointments.vue"),
  meta: { requiresPatient: true }
},
{
  path: "/doctor/slots",
  name: "doctor-slots",
  component: () => import("../views/DoctorSlots.vue"),
  meta: { requiresDoctor: true }
},
{
  path: "/doctors-statistics",
  name: "doctor-statistics",
  component: () => import("../views/DoctorStatistics.vue"),
  meta: { requiresDoctor: true }
},
{
  path: "/patient-profile",
  name: "patient-profile",
  component: () => import("../views/PatientProfile.vue"),
  meta: { requiresPatient: true }
}
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

router.beforeEach((to, from, next) => {
  const token = localStorage.getItem("auth_token");
  const role = localStorage.getItem("role");

  // Not logged in → block all protected routes
  if (!token) {
    if (to.meta.requiresAdmin || to.meta.requiresPatient || to.meta.requiresDoctor) {
      return next("/");
    }
  }

  // Correct role checks
  if (to.meta.requiresAdmin && role !== "admin") return next("/");
  if (to.meta.requiresPatient && role !== "patient") return next("/");
  if (to.meta.requiresDoctor && role !== "doctor") return next("/");

  next();
});


export default router
