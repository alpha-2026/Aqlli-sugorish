let waterChart;
let moistureChart;
let tempChart;

function createChart(canvasId, type, color, minValue = null, maxValue = null) {
  return new Chart(document.getElementById(canvasId).getContext("2d"), {
    type,
    data: { labels: [], datasets: [{ data: [], backgroundColor: type === "bar" ? color : undefined, borderColor: color, borderRadius: 8, borderWidth: 3, tension: 0.35, pointRadius: type === "line" ? 3 : 0 }] },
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

function applySeries(chart, labels, values) {
  chart.data.labels = labels;
  chart.data.datasets[0].data = values;
  chart.update();
}

async function loadStatistics() {
  const period = Number(document.getElementById("period").value);
  const data = await apiRequest(`/statistics/overview?period=${period}`);
  setText("totalWater", `${data.summary.total_water} L`);
  setText("waterChange", `${data.summary.water_change_percent}%`);
  setText("avgMoisture", `${data.summary.avg_moisture}%`);
  setText("peakWater", `${data.summary.peak_water} L`);
  setText("peakDate", data.summary.peak_date);
  setText("cycleCount", `${data.summary.cycle_count} marta`);
  setText("cycleAverage", `O'rtacha ${data.summary.avg_daily_cycles} marta/kun`);
  applySeries(waterChart, data.series.labels, data.series.water);
  applySeries(moistureChart, data.series.labels, data.series.moisture);
  applySeries(tempChart, data.series.labels, data.series.temperature);
}

async function changePeriod() {
  try {
    await loadStatistics();
  } catch (error) {
    showError(error);
  }
}

window.changePeriod = changePeriod;

document.addEventListener("DOMContentLoaded", async () => {
  waterChart = createChart("waterChart", "bar", "#10b981");
  moistureChart = createChart("moistureChart", "line", "#22d3ee", 20, 95);
  tempChart = createChart("tempChart", "line", "#f97316", 10, 45);
  try {
    await loadStatistics();
  } catch (error) {
    showError(error);
  }
});
