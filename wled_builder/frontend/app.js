// All API paths here are relative (no leading "/") — this page is served
// through Home Assistant's Ingress proxy under a dynamic prefix, so
// relative requests are the only ones that resolve correctly.

let schema = {
  boards: [],
  usermods: [],
  usermod_categories: [],
  pin_fields: [],
  color_orders: [],
  feature_flags: [],
  network_string_fields: [],
};
let pollTimer = null;

async function loadSchema() {
  schema = await (await fetch("api/schema")).json();
  renderBoards();
  renderUsermods();
  renderPinFields();
  renderColorOrders();
  renderFeatureFlags();
  renderNetworkFields();
}

function renderBoards() {
  const select = document.getElementById("board-select");
  select.innerHTML = schema.boards.map((b) => `<option value="${b.env}">${b.label}</option>`).join("");
}

function renderUsermods() {
  const container = document.getElementById("usermod-categories");
  container.innerHTML = schema.usermod_categories
    .map((cat) => {
      const mods = schema.usermods.filter((m) => m.category === cat.id);
      if (!mods.length) return "";
      const items = mods
        .map(
          (m) => `
          <label class="checkbox-item">
            <input type="checkbox" value="${m.id}" />
            <span><strong>${m.label}</strong><br /><span class="muted">${m.description}</span></span>
          </label>`
        )
        .join("");
      return `
        <details class="usermod-category" open>
          <summary>${cat.label} <span class="muted">(${mods.length})</span></summary>
          <div class="checkbox-grid">${items}</div>
        </details>`;
    })
    .join("");
}

function renderPinFields() {
  const grid = document.getElementById("pin-fields");
  grid.innerHTML = schema.pin_fields
    .map(
      (f) => `
      <label>
        ${f.label}
        <input type="text" data-pin-key="${f.key}" placeholder="e.g. 5" />
      </label>`
    )
    .join("");
}

function renderColorOrders() {
  const select = document.getElementById("color-order-select");
  select.innerHTML =
    `<option value="">(board default)</option>` +
    schema.color_orders.map((c) => `<option value="${c}">${c}</option>`).join("");
}

function renderFeatureFlags() {
  const grid = document.getElementById("feature-flag-list");
  grid.innerHTML = schema.feature_flags
    .map(
      (f) => `
      <label class="checkbox-item">
        <input type="checkbox" data-feature-key="${f.key}" />
        <span>${f.label}</span>
      </label>`
    )
    .join("");
}

function renderNetworkFields() {
  const grid = document.getElementById("network-fields");
  grid.innerHTML = schema.network_string_fields
    .map(
      (f) => `
      <label>
        ${f.label}
        <input type="text" data-network-key="${f.key}" />
      </label>`
    )
    .join("");
}

function collectBuildRequest() {
  const board = document.getElementById("board-select").value;
  const usermods = Array.from(
    document.querySelectorAll("#usermod-categories input[type=checkbox]:checked")
  ).map((el) => el.value);
  const pins = {};
  document.querySelectorAll("#pin-fields input[data-pin-key]").forEach((el) => {
    if (el.value.trim()) pins[el.dataset.pinKey] = el.value.trim();
  });
  const colorOrder = document.getElementById("color-order-select").value;
  const featureFlags = Array.from(
    document.querySelectorAll("#feature-flag-list input[data-feature-key]:checked")
  ).map((el) => el.dataset.featureKey);
  const network = {};
  document.querySelectorAll("#network-fields input[data-network-key]").forEach((el) => {
    if (el.value.trim()) network[el.dataset.networkKey] = el.value.trim();
  });
  const extraFlags = document.getElementById("extra-flags-input").value;

  return {
    board,
    usermods,
    pins,
    color_order: colorOrder || null,
    feature_flags: featureFlags,
    network,
    extra_flags: extraFlags,
  };
}

async function startBuild() {
  const statusEl = document.getElementById("build-status");
  const buildBtn = document.getElementById("build-btn");
  const logSection = document.getElementById("log-section");
  const logOutput = document.getElementById("log-output");
  const flashSection = document.getElementById("flash-section");

  buildBtn.disabled = true;
  flashSection.hidden = true;
  logSection.hidden = false;
  logOutput.textContent = "";
  statusEl.textContent = "Starting build…";

  let jobId;
  try {
    const res = await fetch("api/build", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(collectBuildRequest()),
    });
    if (!res.ok) {
      const body = await res.json().catch(() => ({}));
      throw new Error(body.detail || `HTTP ${res.status}`);
    }
    ({ job_id: jobId } = await res.json());
  } catch (err) {
    statusEl.textContent = `Could not start build: ${err.message}`;
    buildBtn.disabled = false;
    return;
  }

  let since = 0;
  pollTimer = setInterval(async () => {
    const res = await fetch(`api/build/${jobId}?since=${since}`);
    const data = await res.json();
    since = data.since;
    if (data.log.length) {
      logOutput.textContent += data.log.join("\n") + "\n";
      logOutput.scrollTop = logOutput.scrollHeight;
    }

    if (data.status === "running" || data.status === "queued") {
      statusEl.textContent = "Building…";
      return;
    }

    clearInterval(pollTimer);
    buildBtn.disabled = false;

    if (data.status === "success") {
      statusEl.textContent = "Build succeeded.";
      const installBtn = document.getElementById("install-btn");
      installBtn.manifest = `api/build/${jobId}/manifest`;
      flashSection.hidden = false;
    } else {
      statusEl.textContent = `Build failed: ${data.error || "see log"}`;
    }
  }, 1500);
}

document.getElementById("build-btn").addEventListener("click", startBuild);
loadSchema();
