async function redirectIfAuthenticated() {
  try {
    const data = await apiRequest("/auth/me");
    if (data.authenticated) {
      window.location.href = "/dashboard";
    }
  } catch (_error) {
    // Keep the user on the login page if session check fails.
  }
}

async function handleLogin(event) {
  event.preventDefault();
  const login = document.getElementById("login").value.trim();
  const password = document.getElementById("password").value;
  const submitButton = document.getElementById("loginButton");
  const errorBox = document.getElementById("loginError");

  errorBox.classList.add("hidden");
  submitButton.disabled = true;
  submitButton.textContent = "Tekshirilmoqda...";

  try {
    const response = await apiRequest("/auth/login", {
      method: "POST",
      body: { login, password },
    });
    window.location.href = response.redirect || "/dashboard";
  } catch (error) {
    errorBox.textContent = error.message;
    errorBox.classList.remove("hidden");
  } finally {
    submitButton.disabled = false;
    submitButton.textContent = "Dashboardga kirish";
  }
}

document.addEventListener("DOMContentLoaded", async () => {
  await redirectIfAuthenticated();
  document.getElementById("loginForm").addEventListener("submit", handleLogin);
});
