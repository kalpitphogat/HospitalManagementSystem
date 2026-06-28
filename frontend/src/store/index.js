import { createStore } from "vuex";

export default createStore({
  state: {
    loggedIn: localStorage.getItem("loggedIn") === "true",
    role: localStorage.getItem("role") || null,
    auth_token: localStorage.getItem("auth_token") || null,
    email: localStorage.getItem("email") || null,
    user_id: localStorage.getItem("user_id") || null,

    patient_id: localStorage.getItem("patient_id") || null,
    doctor_id: localStorage.getItem("doctor_id") || null,
  },

  mutations: {
    login(state, payload) {
      state.loggedIn = true;
      state.auth_token = payload.auth_token;
      state.role = payload.roles[0];
      state.email = payload.email;
      state.user_id = payload.user_id;

      state.patient_id = payload.patient_id || null;
      state.doctor_id = payload.doctor_id || null;

      // SAVE to localStorage
      localStorage.setItem("loggedIn", "true");
      localStorage.setItem("auth_token", payload.auth_token);
      localStorage.setItem("role", payload.roles[0]);
      localStorage.setItem("email", payload.email);
      localStorage.setItem("user_id", payload.user_id);

      if (payload.patient_id)
        localStorage.setItem("patient_id", payload.patient_id);

      if (payload.doctor_id)
        localStorage.setItem("doctor_id", payload.doctor_id);
    },

    logout(state) {
      state.loggedIn = false;
      state.auth_token = null;
      state.role = null;
      state.email = null;
      state.user_id = null;
      state.patient_id = null;
      state.doctor_id = null;

      // REMOVE ONLY APP KEYS (safe)
      localStorage.removeItem("loggedIn");
      localStorage.removeItem("auth_token");
      localStorage.removeItem("role");
      localStorage.removeItem("email");
      localStorage.removeItem("user_id");
      localStorage.removeItem("patient_id");
      localStorage.removeItem("doctor_id");
    }
  },
  actions: {
    initializeState({ state }) {
      // Restore state from localStorage if needed (already handled in state initialization)
      console.log("State initialized: loggedIn =", state.loggedIn, ", role =", state.role);
    }
  }
});
