"use strict";

const API_URL = window.NID_API_URL || "http://127.0.0.1:8000";
const ACTIVE_STATUSES = new Set(["reported", "confirmed", "reappeared"]);
const map = L.map("map", { zoomControl: false }).setView([45.5017, -73.5673], 13);

L.control.zoom({ position: "bottomright" }).addTo(map);
L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
  attribution: "&copy; OpenStreetMap contributors",
  maxZoom: 19,
}).addTo(map);

const state = {
  hazards: [],
  roads: [],
  markers: [],
  selectedHazard: null,
  selectedReportLocation: null,
  severity: null,
  userLocation: null,
  userMarker: null,
  routeLine: null,
  routeCoordinates: [],
  routeHazards: [],
  announcedHazards: new Set(),
  muted: false,
  toastTimer: null,
};

const elements = {
  drivePanel: document.querySelector("#drive-panel"),
  communityPanel: document.querySelector("#community-panel"),
  reportSheet: document.querySelector("#report-sheet"),
  hazardSheet: document.querySelector("#hazard-sheet"),
  networkDot: document.querySelector("#network-dot"),
  networkLabel: document.querySelector("#network-label"),
  routeForm: document.querySelector("#route-form"),
  routeButton: document.querySelector("#route-button"),
  routeState: document.querySelector("#route-state"),
  gpsState: document.querySelector("#gps-state"),
  startInput: document.querySelector("#start-input"),
  destinationInput: document.querySelector("#destination-input"),
  nextHazardCard: document.querySelector("#next-hazard-card"),
  nextHazardTitle: document.querySelector("#next-hazard-title"),
  nextHazardMeta: document.querySelector("#next-hazard-meta"),
  muteButton: document.querySelector("#mute-button"),
  reportRoad: document.querySelector("#report-road"),
  reportCity: document.querySelector("#report-city"),
  reportDescription: document.querySelector("#report-description"),
  locationTitle: document.querySelector("#location-title"),
  locationDetail: document.querySelector("#location-detail"),
  submitReport: document.querySelector("#submit-report"),
  hazardStatus: document.querySelector("#hazard-status"),
  hazardTitle: document.querySelector("#hazard-title"),
  hazardDetails: document.querySelector("#hazard-details"),
  dashboardMetrics: document.querySelector("#dashboard-metrics"),
  communityCount: document.querySelector("#community-count"),
  roadList: document.querySelector("#road-list"),
  toast: document.querySelector("#toast"),
};

function getDeviceId() {
  const storageKey = "nid-de-poule-device-id";
  let id = localStorage.getItem(storageKey);
  if (!id) {
    id = `device-${crypto.randomUUID()}`;
    localStorage.setItem(storageKey, id);
  }
  return id;
}

function showToast(message) {
  window.clearTimeout(state.toastTimer);
  elements.toast.textContent = message;
  elements.toast.hidden = false;
  state.toastTimer = window.setTimeout(() => {
    elements.toast.hidden = true;
  }, 3600);
}

async function apiRequest(path, options = {}) {
  const response = await fetch(`${API_URL}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
  });
  if (!response.ok) {
    const payload = await response.json().catch(() => null);
    const detail = typeof payload?.detail === "string" ? payload.detail : "Request failed";
    throw new Error(detail);
  }
  return response.json();
}

function updateNetworkState() {
  const online = navigator.onLine;
  elements.networkDot.className = `status-dot ${online ? "online" : "offline"}`;
  elements.networkLabel.textContent = online ? "Online" : "Offline";
}

function distanceMeters(lat1, lon1, lat2, lon2) {
  const radius = 6371000;
  const toRadians = (degrees) => (degrees * Math.PI) / 180;
  const deltaLat = toRadians(lat2 - lat1);
  const deltaLon = toRadians(lon2 - lon1);
  const value =
    Math.sin(deltaLat / 2) ** 2 +
    Math.cos(toRadians(lat1)) *
      Math.cos(toRadians(lat2)) *
      Math.sin(deltaLon / 2) ** 2;
  return radius * 2 * Math.atan2(Math.sqrt(value), Math.sqrt(1 - value));
}

function distanceToRoute(hazard, coordinates) {
  let nearest = Number.POSITIVE_INFINITY;
  for (const [longitude, latitude] of coordinates) {
    nearest = Math.min(
      nearest,
      distanceMeters(hazard.latitude, hazard.longitude, latitude, longitude),
    );
  }
  return nearest;
}

function formatDistance(distance) {
  return distance < 1000 ? `${Math.round(distance)} m` : `${(distance / 1000).toFixed(1)} km`;
}

function markerIcon(severity) {
  const level = Math.max(1, Math.min(5, Number(severity) || 1));
  return L.divIcon({
    className: "",
    html: `<div class="pothole-marker severity-${level}" aria-hidden="true"><span>${level}</span></div>`,
    iconSize: [32, 32],
    iconAnchor: [16, 30],
  });
}

function createPopupContent(hazard) {
  const container = document.createElement("div");
  const title = document.createElement("strong");
  const meta = document.createElement("p");
  const button = document.createElement("button");

  title.textContent = hazard.road_name;
  meta.textContent = `${hazard.city} · Severity ${hazard.severity_score} · ${Math.round(hazard.confidence_score)}% confidence`;
  button.type = "button";
  button.textContent = "View and confirm";
  button.addEventListener("click", () => openHazard(hazard));

  container.append(title, meta, button);
  return container;
}

function renderHazards() {
  state.markers.forEach((marker) => map.removeLayer(marker));
  state.markers = [];
  const visibleHazards = state.routeCoordinates.length ? state.routeHazards : state.hazards;

  visibleHazards.forEach((hazard) => {
    const marker = L.marker([hazard.latitude, hazard.longitude], {
      icon: markerIcon(hazard.severity_score),
      title: `${hazard.road_name}, severity ${hazard.severity_score}`,
    }).addTo(map);
    marker.bindPopup(createPopupContent(hazard));
    marker.on("click", () => {
      state.selectedHazard = hazard;
    });
    state.markers.push(marker);
  });
}

async function loadHazards() {
  state.hazards = await apiRequest("/potholes/?active_only=true");
  updateRouteHazards();
  renderHazards();
}

function updateRouteHazards() {
  state.routeHazards = state.routeCoordinates.length
    ? state.hazards.filter((hazard) => distanceToRoute(hazard, state.routeCoordinates) <= 35)
    : [];
  if (state.routeCoordinates.length) {
    elements.routeState.textContent = `${state.routeHazards.length} active hazard${state.routeHazards.length === 1 ? "" : "s"} near route`;
  }
  updateNextHazard();
}

function updateNextHazard() {
  if (!state.userLocation || !state.routeHazards.length) {
    elements.nextHazardCard.hidden = true;
    return;
  }
  const sorted = state.routeHazards
    .map((hazard) => ({
      hazard,
      distance: distanceMeters(
        state.userLocation.latitude,
        state.userLocation.longitude,
        hazard.latitude,
        hazard.longitude,
      ),
    }))
    .sort((left, right) => left.distance - right.distance);

  const next = sorted[0];
  elements.nextHazardTitle.textContent = next.hazard.road_name;
  elements.nextHazardMeta.textContent =
    `${formatDistance(next.distance)} · Severity ${next.hazard.severity_score} · ${Math.round(next.hazard.confidence_score)}% confidence`;
  elements.nextHazardCard.hidden = false;

  if (
    next.distance <= 120 &&
    !state.muted &&
    !state.announcedHazards.has(next.hazard.id) &&
    "speechSynthesis" in window
  ) {
    // Announce once per route so repeated GPS updates do not distract the driver.
    speechSynthesis.speak(
      new SpeechSynthesisUtterance(
        `Road hazard ahead in ${Math.round(next.distance)} meters. Severity ${next.hazard.severity_score}.`,
      ),
    );
    state.announcedHazards.add(next.hazard.id);
  }
}

function detailRow(label, value) {
  const row = document.createElement("div");
  const labelElement = document.createElement("span");
  const valueElement = document.createElement("strong");
  row.className = "detail-row";
  labelElement.textContent = label;
  valueElement.textContent = value;
  row.append(labelElement, valueElement);
  return row;
}

function openHazard(hazard) {
  state.selectedHazard = hazard;
  elements.reportSheet.hidden = true;
  elements.communityPanel.hidden = true;
  elements.hazardStatus.textContent = hazard.status === "reappeared" ? "Returned hazard" : "Active report";
  elements.hazardTitle.textContent = hazard.road_name;
  elements.hazardDetails.replaceChildren(
    detailRow("Location", `${hazard.city}`),
    detailRow("Severity", `${hazard.severity_score} / 4`),
    detailRow("Confidence", `${Math.round(hazard.confidence_score)}%`),
    detailRow("Reported", new Date(hazard.created_at).toLocaleDateString()),
  );
  if (hazard.description) {
    elements.hazardDetails.append(detailRow("Note", hazard.description));
  }
  elements.hazardSheet.hidden = false;
}

async function submitConfirmation(action) {
  if (!state.selectedHazard) return;
  try {
    const result = await apiRequest(`/confirmations/${state.selectedHazard.id}`, {
      method: "PUT",
      body: JSON.stringify({ action, user_id: getDeviceId() }),
    });
    elements.hazardSheet.hidden = true;
    showToast(result.created ? "Observation added. Thank you." : "Your previous observation was updated.");
    await loadHazards();
  } catch (error) {
    showToast(error.message);
  }
}

async function geocode(query) {
  const response = await fetch(
    `https://nominatim.openstreetmap.org/search?format=jsonv2&limit=1&q=${encodeURIComponent(query)}`,
  );
  if (!response.ok) throw new Error("Address lookup is unavailable");
  const results = await response.json();
  if (!results.length) throw new Error(`Could not find "${query}"`);
  return {
    latitude: Number(results[0].lat),
    longitude: Number(results[0].lon),
    label: results[0].display_name,
  };
}

async function reverseGeocode(latitude, longitude) {
  const response = await fetch(
    `https://nominatim.openstreetmap.org/reverse?format=jsonv2&lat=${latitude}&lon=${longitude}`,
  );
  if (!response.ok) throw new Error("Road lookup is unavailable");
  const result = await response.json();
  const address = result.address || {};
  return {
    road:
      address.road ||
      address.pedestrian ||
      address.cycleway ||
      address.path ||
      "",
    city:
      address.city ||
      address.town ||
      address.village ||
      address.municipality ||
      "",
  };
}

function parseCoordinates(value) {
  const parts = value.split(",").map((part) => Number(part.trim()));
  if (parts.length !== 2 || parts.some(Number.isNaN)) return null;
  return { latitude: parts[0], longitude: parts[1], label: value };
}

async function resolveLocation(value, allowUserLocation) {
  const trimmed = value.trim();
  if (!trimmed && allowUserLocation && state.userLocation) {
    return { ...state.userLocation, label: "My location" };
  }
  if (!trimmed) throw new Error("Enter a start location or allow GPS");
  return parseCoordinates(trimmed) || geocode(trimmed);
}

async function buildRoute(event) {
  event.preventDefault();
  elements.routeButton.disabled = true;
  elements.routeButton.textContent = "Planning...";
  try {
    const start = await resolveLocation(elements.startInput.value, true);
    const destination = await resolveLocation(elements.destinationInput.value, false);
    const routeUrl =
      `https://router.project-osrm.org/route/v1/driving/` +
      `${start.longitude},${start.latitude};${destination.longitude},${destination.latitude}` +
      "?overview=full&geometries=geojson";
    const response = await fetch(routeUrl);
    const result = await response.json();
    if (!response.ok || !result.routes?.length) throw new Error("No driving route was found");

    state.routeCoordinates = result.routes[0].geometry.coordinates;
    state.announcedHazards.clear();
    if (state.routeLine) map.removeLayer(state.routeLine);
    state.routeLine = L.polyline(
      state.routeCoordinates.map(([longitude, latitude]) => [latitude, longitude]),
      { color: "#155eef", weight: 6, opacity: 0.86 },
    ).addTo(map);
    map.fitBounds(state.routeLine.getBounds(), { padding: [60, 60] });
    updateRouteHazards();
    renderHazards();
  } catch (error) {
    showToast(error.message);
  } finally {
    elements.routeButton.disabled = false;
    elements.routeButton.textContent = "Plan safer route";
  }
}

function openReport() {
  elements.communityPanel.hidden = true;
  elements.hazardSheet.hidden = true;
  elements.reportSheet.hidden = false;
  if (state.userLocation) {
    selectReportLocation(state.userLocation.latitude, state.userLocation.longitude, "Current GPS location");
  }
}

async function selectReportLocation(latitude, longitude, label) {
  state.selectedReportLocation = { latitude, longitude };
  elements.locationTitle.textContent = label;
  elements.locationDetail.textContent = `${latitude.toFixed(5)}, ${longitude.toFixed(5)}`;
  validateReport();
  try {
    const place = await reverseGeocode(latitude, longitude);
    if (!elements.reportRoad.value) elements.reportRoad.value = place.road;
    if (!elements.reportCity.value) elements.reportCity.value = place.city;
    validateReport();
  } catch {
    showToast("Location selected. Enter the road and city manually.");
  }
}

function validateReport() {
  elements.submitReport.disabled = !(
    state.selectedReportLocation &&
    state.severity &&
    elements.reportRoad.value.trim() &&
    elements.reportCity.value.trim()
  );
}

function nearbyHazard(latitude, longitude) {
  return state.hazards.find(
    (hazard) =>
      ACTIVE_STATUSES.has(hazard.status) &&
      distanceMeters(latitude, longitude, hazard.latitude, hazard.longitude) <= 20,
  );
}

async function submitReport() {
  const location = state.selectedReportLocation;
  if (!location || !state.severity) return;
  const existing = nearbyHazard(location.latitude, location.longitude);
  if (existing) {
    elements.reportSheet.hidden = true;
    openHazard(existing);
    showToast("An active report is already nearby. Confirm it instead.");
    return;
  }

  elements.submitReport.disabled = true;
  elements.submitReport.textContent = "Submitting...";
  try {
    await apiRequest("/potholes/", {
      method: "POST",
      body: JSON.stringify({
        latitude: location.latitude,
        longitude: location.longitude,
        road_name: elements.reportRoad.value.trim(),
        city: elements.reportCity.value.trim(),
        severity_label: state.severity.label,
        severity_score: state.severity.score,
        description: elements.reportDescription.value.trim() || null,
        immediate_risk: state.severity.score >= 4,
        vehicle_damage_risk: state.severity.score >= 3,
      }),
    });
    resetReportForm();
    elements.reportSheet.hidden = true;
    showToast("Hazard reported and added to the active map.");
    await loadHazards();
  } catch (error) {
    showToast(error.message);
  } finally {
    elements.submitReport.textContent = "Submit report";
    validateReport();
  }
}

function resetReportForm() {
  state.severity = null;
  state.selectedReportLocation = null;
  document.querySelectorAll(".severity-option").forEach((button) => button.classList.remove("selected"));
  elements.reportDescription.value = "";
  elements.locationTitle.textContent = "Waiting for location";
  elements.locationDetail.textContent = "Allow GPS or tap the map to select the hazard.";
}

function metric(label, value) {
  const card = document.createElement("div");
  const number = document.createElement("strong");
  const caption = document.createElement("span");
  card.className = "metric";
  number.textContent = String(value);
  caption.textContent = label;
  card.append(number, caption);
  return card;
}

function roadCard(road) {
  const button = document.createElement("button");
  const header = document.createElement("div");
  const title = document.createElement("strong");
  const urgency = document.createElement("span");
  const detail = document.createElement("span");

  button.type = "button";
  button.className = "road-card";
  header.className = "road-card-header";
  title.textContent = `${road.road_name}, ${road.city}`;
  urgency.className = "urgency";
  urgency.textContent = road.urgency_level;
  detail.textContent =
    `${road.pothole_count} active · ${Math.round(road.damage_percentage)}% damage · ${Math.round(road.repair_quality_score)}% repair quality`;
  header.append(title, urgency);
  button.append(header, detail);
  button.addEventListener("click", () => {
    const hazard = state.hazards.find(
      (item) => item.road_name === road.road_name && item.city === road.city,
    );
    if (hazard) {
      map.setView([hazard.latitude, hazard.longitude], 17);
      elements.communityPanel.hidden = true;
    }
  });
  return button;
}

async function openCommunity() {
  elements.reportSheet.hidden = true;
  elements.hazardSheet.hidden = true;
  elements.communityPanel.hidden = false;
  elements.dashboardMetrics.replaceChildren(metric("Status", "Loading"));
  elements.roadList.replaceChildren();
  try {
    const [summary, roads] = await Promise.all([
      apiRequest("/dashboard/summary"),
      apiRequest("/dashboard/worst-roads?limit=20"),
    ]);
    state.roads = roads;
    elements.dashboardMetrics.replaceChildren(
      metric("Active hazards", summary.total_potholes),
      metric("Urgent roads", summary.urgent_roads),
      metric("Roads tracked", summary.total_roads),
      metric("Average damage", `${summary.average_damage_percentage}%`),
    );
    elements.communityCount.textContent = `${roads.length} shown`;
    if (!roads.length) {
      const empty = document.createElement("p");
      empty.className = "empty-state";
      empty.textContent = "No road reports yet.";
      elements.roadList.append(empty);
    } else {
      elements.roadList.append(...roads.map(roadCard));
    }
  } catch (error) {
    const empty = document.createElement("p");
    empty.className = "empty-state";
    empty.textContent = "Road conditions could not be loaded. Check the API connection.";
    elements.roadList.replaceChildren(empty);
    showToast(error.message);
  }
}

function setMode(mode) {
  document.querySelectorAll(".nav-button").forEach((button) => {
    const active = button.dataset.mode === mode;
    button.classList.toggle("active", active);
    if (active) button.setAttribute("aria-current", "page");
    else button.removeAttribute("aria-current");
  });
  if (mode === "drive") {
    elements.drivePanel.hidden = false;
    elements.communityPanel.hidden = true;
    elements.reportSheet.hidden = true;
    elements.hazardSheet.hidden = true;
  } else if (mode === "report") {
    openReport();
  } else if (mode === "community") {
    openCommunity();
  }
}

function watchLocation() {
  if (!navigator.geolocation) {
    elements.gpsState.textContent = "GPS unavailable";
    return;
  }
  navigator.geolocation.watchPosition(
    (position) => {
      state.userLocation = {
        latitude: position.coords.latitude,
        longitude: position.coords.longitude,
        accuracy: position.coords.accuracy,
      };
      elements.gpsState.textContent = `GPS ±${Math.round(position.coords.accuracy)} m`;
      if (!state.userMarker) {
        state.userMarker = L.circleMarker(
          [state.userLocation.latitude, state.userLocation.longitude],
          { radius: 8, color: "white", weight: 3, fillColor: "#155eef", fillOpacity: 1 },
        ).addTo(map);
      } else {
        state.userMarker.setLatLng([state.userLocation.latitude, state.userLocation.longitude]);
      }
      updateNextHazard();
    },
    () => {
      elements.gpsState.textContent = "GPS denied · tap map to report";
    },
    { enableHighAccuracy: true, maximumAge: 5000, timeout: 12000 },
  );
}

document.querySelectorAll(".nav-button").forEach((button) => {
  button.addEventListener("click", () => setMode(button.dataset.mode));
});
document.querySelectorAll(".severity-option").forEach((button) => {
  button.addEventListener("click", () => {
    document.querySelectorAll(".severity-option").forEach((item) => item.classList.remove("selected"));
    button.classList.add("selected");
    state.severity = {
      score: Number(button.dataset.severity),
      label: button.dataset.label,
    };
    validateReport();
  });
});
document.querySelectorAll(".confirmation-grid button").forEach((button) => {
  button.addEventListener("click", () => submitConfirmation(button.dataset.action));
});
document.querySelector(".close-sheet").addEventListener("click", () => {
  elements.reportSheet.hidden = true;
  setMode("drive");
});
document.querySelector(".close-hazard").addEventListener("click", () => {
  elements.hazardSheet.hidden = true;
});
document.querySelector(".close-panel").addEventListener("click", () => setMode("drive"));
elements.routeForm.addEventListener("submit", buildRoute);
elements.submitReport.addEventListener("click", submitReport);
elements.reportRoad.addEventListener("input", validateReport);
elements.reportCity.addEventListener("input", validateReport);
elements.muteButton.addEventListener("click", () => {
  state.muted = !state.muted;
  elements.muteButton.textContent = state.muted ? "Unmute" : "Mute";
  elements.muteButton.setAttribute("aria-pressed", String(state.muted));
});
document.querySelector("#recenter-button").addEventListener("click", () => {
  if (!state.userLocation) {
    showToast("Your location is not available yet.");
    return;
  }
  map.setView([state.userLocation.latitude, state.userLocation.longitude], 16);
});
map.on("click", (event) => {
  if (!elements.reportSheet.hidden) {
    selectReportLocation(event.latlng.lat, event.latlng.lng, "Selected map location");
  }
});
window.addEventListener("online", updateNetworkState);
window.addEventListener("offline", updateNetworkState);

async function initialize() {
  updateNetworkState();
  watchLocation();
  try {
    await loadHazards();
  } catch (error) {
    showToast("The map is ready, but active hazards could not be loaded.");
    elements.networkLabel.textContent = "API unavailable";
    elements.networkDot.className = "status-dot offline";
    console.error(error);
  }
}

initialize();
