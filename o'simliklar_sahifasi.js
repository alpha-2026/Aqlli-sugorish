function statusClass(status) {
  return status === "Yaxshi" ? "bg-emerald-500/10 text-emerald-400" : "bg-orange-500/10 text-orange-400";
}

function openModal(id) {
  document.getElementById(id).classList.remove("hidden");
}

function closeModalById(id) {
  document.getElementById(id).classList.add("hidden");
}

function renderPlants(plants) {
  const container = document.getElementById("plantsContainer");
  container.innerHTML = "";
  setText("plantsCountLabel", `${plants.length} ta o'simlik boshqarilmoqda`);

  plants.forEach((plant) => {
    const card = document.createElement("div");
    card.className = "plant-card bg-slate-900 border border-slate-700 rounded-3xl p-6";
    card.innerHTML = `
      <div class="flex justify-between items-start mb-6">
        <div class="text-5xl"><i class="${plant.icon_class}"></i></div>
        <span class="px-4 py-1.5 bg-emerald-500/10 text-emerald-400 text-xs font-medium rounded-2xl">${plant.type}</span>
      </div>
      <h3 class="text-2xl font-semibold mb-1">${plant.name}</h3>
      <p class="text-slate-400 text-sm mb-6">${plant.area} m2 maydon, zona ${plant.zone}</p>
      <div class="grid grid-cols-2 gap-6 text-sm">
        <div><p class="text-slate-400">Namlik</p><p class="text-3xl font-bold text-emerald-400">${plant.moisture}%</p></div>
        <div><p class="text-slate-400">Harorat</p><p class="text-3xl font-bold">${plant.temperature} C</p></div>
      </div>
      <div class="mt-6 pt-6 border-t border-slate-700 flex items-center justify-between">
        <span class="text-xs px-4 py-2 rounded-2xl ${statusClass(plant.status)}">${plant.status}</span>
        <button onclick="viewPlant(${plant.id})" class="text-emerald-400 hover:text-emerald-300 text-sm font-medium flex items-center gap-1">
          Batafsil <i class="fa-solid fa-arrow-right"></i>
        </button>
      </div>
    `;
    container.appendChild(card);
  });
}

async function loadPlants() {
  const plants = await apiRequest("/plants");
  renderPlants(plants);
}

async function saveNewPlant() {
  const payload = {
    name: document.getElementById("plantName").value || "Yangi o'simlik",
    type: document.getElementById("plantType").value,
    area: Number(document.getElementById("area").value || 1),
    moisture: Number(document.getElementById("moisture").value || 65),
  };

  try {
    await apiRequest("/plants", { method: "POST", body: payload });
    closeModalById("addModal");
    document.getElementById("plantName").value = "";
    await loadPlants();
  } catch (error) {
    showError(error);
  }
}

async function viewPlant(id) {
  try {
    const plant = await apiRequest(`/plants/${id}`);
    setText("detailTitle", plant.name);
    setText("detailType", plant.type);
    setText("detailZone", plant.zone);
    setText("detailArea", `${plant.area} m2`);
    setText("detailMoisture", `${plant.moisture}%`);
    setText("detailTemp", `${plant.temperature} C`);
    setText("detailRange", `${plant.moisture_min}% - ${plant.moisture_max}%`);
    setText("detailStatus", plant.status);
    openModal("detailModal");
  } catch (error) {
    showError(error);
  }
}

function addNewPlant() {
  openModal("addModal");
}

function closeModal() {
  closeModalById("addModal");
}

function closeDetailModal() {
  closeModalById("detailModal");
}

window.addNewPlant = addNewPlant;
window.closeModal = closeModal;
window.closeDetailModal = closeDetailModal;
window.saveNewPlant = saveNewPlant;
window.viewPlant = viewPlant;

document.addEventListener("DOMContentLoaded", () => {
  loadPlants().catch(showError);
});
