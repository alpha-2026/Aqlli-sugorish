let moistureChart;
let tempChart;

function buildLineChart(canvasId, color, minValue, maxValue) {
  return new Chart(document.getElementById(canvasId).getContext("2d"), {
    type: "line",
    data: { labels: [], datasets: [{ data: [], borderColor: color, tension: 0.35, borderWidth: 3, pointRadius: 0 }] },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        y: { min: minValue, max: maxValue, grid: { color: "#334155" }, ticks: { color: "#64748b" } },
        x: { grid: { color: "#334155" }, ticks: { color: "#64748b" } },
      },
    },
  });
}

function statusBadgeClass(kind) {
  if (kind === "success") return "bg-emerald-500 text-black";
  if (kind === "warning") return "bg-orange-500 text-black";
  return "bg-slate-600 text-white";
}

function renderDevices(devices) {
  const container = document.getElementById("devicesContainer");
  container.innerHTML = "";
  devices.forEach((device) => {
    const card = document.createElement("div");
    card.className = "bg-slate-900 rounded-3xl p-6 border border-slate-700";
    card.innerHTML = `
      <div class="flex items-center justify-between gap-4">
        <div class="flex items-center gap-4">
          <div class="w-12 h-12 bg-slate-800 rounded-2xl flex items-center justify-center text-xl">
            <i class="${device.icon_class}"></i>
          </div>
          <div>
            <p class="font-semibold">${device.name}</p>
            <p class="text-slate-400 text-sm">${device.description}</p>
          </div>
        </div>
        <span class="px-4 py-2 rounded-2xl text-sm font-semibold ${statusBadgeClass(device.status_kind)}">${device.status_label}</span>
      </div>
    `;
    container.appendChild(card);
  });
}

async function loadMonitoring() {
  const data = await apiRequest("/monitoring/live");
  setText("lastUpdate", formatDateTimeLabel(data.timestamp));
  setText("soilMoisture", `${data.sensors.soil_moisture}%`);
  setText("temperature", `${data.sensors.temperature} C`);
  setText("airHumidity", `${data.sensors.humidity}%`);
  setText("lightLevel", String(data.sensors.light_level));
  document.getElementById("soilMoistureBar").style.width = `${data.sensors.soil_moisture}%`;

  const labels = data.history.map((item) => item.label);
  moistureChart.data.labels = labels;
  moistureChart.data.datasets[0].data = data.history.map((item) => item.moisture);
  tempChart.data.labels = labels;
  tempChart.data.datasets[0].data = data.history.map((item) => item.temperature);
  moistureChart.update();
  tempChart.update();
  renderDevices(data.devices);
}

async function refreshMonitoring() {
  try {
    await loadMonitoring();
  } catch (error) {
    showError(error);
  }
}

window.refreshMonitoring = refreshMonitoring;

document.addEventListener("DOMContentLoaded", async () => {
  moistureChart = buildLineChart("moistureLiveChart", "#10b981", 20, 95);
  tempChart = buildLineChart("tempLiveChart", "#f97316", 10, 45);
  try {
    await loadMonitoring();
    setInterval(() => {
      loadMonitoring().catch(() => {});
    }, 5000);
  } catch (error) {
    showError(error);
  }
});
