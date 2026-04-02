const API_BASE = window.location.protocol === "file:"
  ? "http://localhost:5000/api"
  : `${window.location.origin}/api`;

async function apiRequest(path, options = {}) {
  const requestOptions = { ...options };
  const normalizedPath = path.split("?")[0];
  requestOptions.credentials = "same-origin";
  requestOptions.headers = {
    "Content-Type": "application/json",
    ...(options.headers || {}),
  };

  if (requestOptions.body && typeof requestOptions.body !== "string") {
    requestOptions.body = JSON.stringify(requestOptions.body);
  }

  const response = await fetch(`${API_BASE}${path}`, requestOptions);
  const isJson = response.headers.get("content-type")?.includes("application/json");
  const data = isJson ? await response.json() : null;

  if (!response.ok) {
    if (response.status === 401 && normalizedPath !== "/auth/login" && normalizedPath !== "/auth/me") {
      window.location.href = "/";
    }
    throw new Error(data?.message || data?.error || `So'rov muvaffaqiyatsiz tugadi (${response.status})`);
  }

  return data;
}

function setText(id, value) {
  const element = document.getElementById(id);
  if (element) {
    element.textContent = value;
  }
}

function formatDateLabel(value) {
  if (!value) return "--";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleDateString("uz-UZ", { day: "2-digit", month: "long", year: "numeric" });
}

function formatDateTimeLabel(value) {
  if (!value) return "--";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleTimeString("uz-UZ", { hour: "2-digit", minute: "2-digit" });
}

function showError(error) {
  alert(error?.message || "Xatolik yuz berdi.");
}

async function logout() {
  try {
    const response = await apiRequest("/auth/logout", { method: "POST" });
    window.location.href = response.redirect || "/";
  } catch (error) {
    showError(error);
  }
}

window.API_BASE = API_BASE;
window.apiRequest = apiRequest;
window.setText = setText;
window.formatDateLabel = formatDateLabel;
window.formatDateTimeLabel = formatDateTimeLabel;
window.showError = showError;
window.logout = logout;
