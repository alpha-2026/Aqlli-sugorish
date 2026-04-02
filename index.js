let chart;

function toggleSidebar() {
  document.getElementById("sidebar").classList.toggle("-translate-x-full");
}

function updateChart(weeklyData) {
  const labels = Object.keys(weeklyData);
  const values = Object.values(weeklyData);

  if (chart) {
    chart.data.labels = labels;
    chart.data.datasets[0].data = values;
    chart.update();
    return;
  }

  chart = new Chart(document.getElementById("weeklyChart"), {
    type: "bar",
    data: {
      labels,
      datasets: [{ data: values, backgroundColor: "#10b981", borderRadius: 8 }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
    },
  });
}

async function loadDashboard() {
  const data = await apiRequest("/dashboard");
  setText("moisture", `${data.sensors.soil_moisture}%`);
  setText("temp", `${data.sensors.temperature} C`);
  setText("water", `${data.sensors.water_used} L`);
  setText("mainStatus", data.system.status ? "ON" : "OFF");
  setText("statusText", data.system.status ? "ON" : "OFF");
  setText("nextIrrigationTime", data.irrigation.next_time);
  setText("nextIrrigationDate", data.irrigation.next_date);
  setText("nextIrrigationAmount", `${data.irrigation.amount} L`);
  setText("nextIrrigationDuration", `${data.irrigation.duration} daqiqa`);
  setText("notificationsCount", String(data.notifications_count));
  setText("plantsCount", String(data.plants_count));
  updateChart(data.weekly_data);
}

async function toggleIrrigation() {
  try {
    await apiRequest("/system/toggle", { method: "POST" });
    await loadDashboard();
  } catch (error) {
    showError(error);
  }
}

window.toggleSidebar = toggleSidebar;
window.toggleIrrigation = toggleIrrigation;

document.addEventListener("DOMContentLoaded", async () => {
  try {
    await loadDashboard();
    setInterval(() => {
      loadDashboard().catch(() => {});
    }, 5000);
  } catch (error) {
    showError(error);
  }
});
