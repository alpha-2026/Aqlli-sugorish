function openProfileModal() {
  document.getElementById("profileModal").classList.remove("hidden");
}

function closeProfileModal() {
  document.getElementById("profileModal").classList.add("hidden");
}

function renderAchievements(items) {
  const container = document.getElementById("achievements");
  container.innerHTML = "";
  items.forEach((item) => {
    const badge = document.createElement("div");
    badge.className = "bg-emerald-500/10 text-emerald-300 px-5 py-2 rounded-2xl text-sm flex items-center gap-2";
    badge.innerHTML = `<i class="fa-solid fa-trophy"></i> ${item}`;
    container.appendChild(badge);
  });
}

function showAccountMessage(message, type = "success") {
  const box = document.getElementById("accountMessage");
  box.className = "rounded-2xl px-4 py-3 text-sm mb-4";
  box.classList.remove("hidden");
  if (type === "error") {
    box.classList.add("bg-red-500/10", "border", "border-red-400/30", "text-red-100");
  } else {
    box.classList.add("bg-emerald-500/10", "border", "border-emerald-400/30", "text-emerald-100");
  }
  box.textContent = message;
}

function populateProfile(user, stats) {
  setText("userName", user.name);
  setText("roleLocation", `${user.role} - ${user.location}`);
  setText("memberSince", `Member since ${user.member_since}`);
  setText("fullName", user.name);
  setText("username", user.username);
  setText("usernameBadge", user.username);
  setText("phone", user.phone);
  setText("email", user.email);
  setText("address", user.address);
  setText("locationText", user.location);
  setText("joinedAt", formatDateLabel(user.joined_at));
  setText("statPlants", String(stats.active_plants));
  setText("statWaterSaved", `${stats.water_saved} L`);
  setText("statEfficiency", `${stats.efficiency}%`);
  setText("statCycles", String(stats.cycle_count));
  renderAchievements(user.achievements || []);
}

async function loadProfile() {
  const data = await apiRequest("/profile/overview");
  populateProfile(data.user, data.stats);
  document.getElementById("editName").value = data.user.name;
  document.getElementById("editRole").value = data.user.role;
  document.getElementById("editPhone").value = data.user.phone;
  document.getElementById("editEmail").value = data.user.email;
  document.getElementById("editAddress").value = data.user.address;
  document.getElementById("editLocation").value = data.user.location;
  document.getElementById("accountUsername").value = data.user.username || "";
}

function editProfile() {
  openProfileModal();
}

async function saveProfile() {
  const payload = {
    name: document.getElementById("editName").value,
    role: document.getElementById("editRole").value,
    phone: document.getElementById("editPhone").value,
    email: document.getElementById("editEmail").value,
    address: document.getElementById("editAddress").value,
    location: document.getElementById("editLocation").value,
  };

  try {
    await apiRequest("/profile", { method: "PUT", body: payload });
    closeProfileModal();
    await loadProfile();
  } catch (error) {
    showError(error);
  }
}

async function saveAccountLogin() {
  const username = document.getElementById("accountUsername").value.trim();
  if (!username) {
    showAccountMessage("Login bo'sh bo'lmasligi kerak.", "error");
    return;
  }

  try {
    await apiRequest("/profile", { method: "PUT", body: { username } });
    await loadProfile();
    showAccountMessage("Login muvaffaqiyatli yangilandi.");
  } catch (error) {
    showAccountMessage(error.message, "error");
  }
}

async function changeAccountPassword() {
  const oldPassword = document.getElementById("oldPassword").value;
  const newPassword = document.getElementById("newPassword").value;
  const confirmPassword = document.getElementById("confirmPassword").value;

  if (!oldPassword || !newPassword || !confirmPassword) {
    showAccountMessage("Barcha parol maydonlarini to'ldiring.", "error");
    return;
  }

  try {
    const response = await apiRequest("/profile/change-password", {
      method: "POST",
      body: {
        old_password: oldPassword,
        new_password: newPassword,
        confirm_password: confirmPassword,
      },
    });
    document.getElementById("oldPassword").value = "";
    document.getElementById("newPassword").value = "";
    document.getElementById("confirmPassword").value = "";
    showAccountMessage(response.message);
  } catch (error) {
    showAccountMessage(error.message, "error");
  }
}

window.editProfile = editProfile;
window.closeProfileModal = closeProfileModal;
window.saveProfile = saveProfile;
window.saveAccountLogin = saveAccountLogin;
window.changeAccountPassword = changeAccountPassword;

document.addEventListener("DOMContentLoaded", () => {
  loadProfile().catch(showError);
});
