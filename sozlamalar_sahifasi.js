function updateValue(slider) {
  if (slider.id === "minMoisture") {
    setText("minMoistureValue", `${slider.value}%`);
  }
  if (slider.id === "irrigationTime") {
    setText("irrigationTimeValue", `${slider.value} daq`);
  }
}

function setModeButton(mode) {
  document.querySelectorAll(".mode-btn").forEach((button) => {
    const active = button.dataset.mode === mode;
    button.classList.toggle("bg-emerald-600", active);
    button.classList.toggle("bg-slate-800", !active);
    button.dataset.active = active ? "true" : "false";
  });
}

function getSelectedMode() {
  return document.querySelector(".mode-btn[data-active='true']")?.dataset.mode || "automatic";
}

function collectSettings() {
  return {
    auto_irrigation: document.getElementById("autoIrrigation").checked,
    weather_integration: document.getElementById("weatherIntegration").checked,
    notifications_enabled: document.getElementById("notifications").checked,
    moisture_threshold: Number(document.getElementById("minMoisture").value),
    irrigation_duration: Number(document.getElementById("irrigationTime").value),
    irrigation_mode: getSelectedMode(),
    language: "uz",
    timezone: "Asia/Tashkent",
    max_daily_water: 50,
  };
}

async function loadSettings() {
  const data = await apiRequest("/settings/page");
  document.getElementById("autoIrrigation").checked = data.settings.auto_irrigation;
  document.getElementById("weatherIntegration").checked = data.settings.weather_integration;
  document.getElementById("notifications").checked = data.settings.notifications_enabled;
  document.getElementById("minMoisture").value = data.settings.moisture_threshold;
  document.getElementById("irrigationTime").value = data.settings.irrigation_duration;
  updateValue(document.getElementById("minMoisture"));
  updateValue(document.getElementById("irrigationTime"));
  setModeButton(data.settings.irrigation_mode);
  setText("deviceId", data.system.device_id);
  setText("firmwareVersion", data.system.firmware_version);
  setText("lastFirmwareUpdate", data.system.last_firmware_update);
  setText("ipAddress", data.system.ip_address);
  setText("twoFactorStatus", data.security.two_factor_enabled ? "Yoqilgan" : "O'chirilgan");
}

async function persistSettings(showMessage = false) {
  await apiRequest("/settings", { method: "PUT", body: collectSettings() });
  if (showMessage) {
    alert("Barcha sozlamalar saqlandi.");
  }
}

function selectMode(button) {
  setModeButton(button.dataset.mode);
}

async function saveSetting() {
  try {
    await persistSettings(false);
  } catch (error) {
    showError(error);
  }
}

async function saveAllSettings() {
  try {
    await persistSettings(true);
  } catch (error) {
    showError(error);
  }
}

async function checkUpdate() {
  try {
    const data = await apiRequest("/health");
    alert(`Firmware holati yangilandi.\nVersiya: ${document.getElementById("firmwareVersion").textContent}\nStatus: ${data.status}`);
  } catch (error) {
    showError(error);
  }
}

async function changePassword() {
  const oldPassword = prompt("Joriy parolni kiriting:");
  if (!oldPassword) return;
  const newPassword = prompt("Yangi parolni kiriting:");
  if (!newPassword) return;
  try {
    const response = await apiRequest("/profile/change-password", { method: "POST", body: { old_password: oldPassword, new_password: newPassword } });
    alert(response.message);
  } catch (error) {
    showError(error);
  }
}

async function twoFactor() {
  try {
    const response = await apiRequest("/profile/two-factor", { method: "POST" });
    setText("twoFactorStatus", response.two_factor_enabled ? "Yoqilgan" : "O'chirilgan");
    alert(`Ikki bosqichli himoya ${response.two_factor_enabled ? "yoqildi" : "o'chirildi"}.`);
  } catch (error) {
    showError(error);
  }
}

window.updateValue = updateValue;
window.selectMode = selectMode;
window.saveSetting = saveSetting;
window.saveAllSettings = saveAllSettings;
window.checkUpdate = checkUpdate;
window.changePassword = changePassword;
window.twoFactor = twoFactor;

document.addEventListener("DOMContentLoaded", () => {
  loadSettings().catch(showError);
});
