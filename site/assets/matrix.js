const MATRIX_CONFIGURATION = {
  endpoints: {
    chrome: "Chrome",
    edge: "Edge",
    firefox: "Firefox",
    pywebtransport: "PyWebTransport",
    wtransport_interop_service: "WTransport Interoperability Service",
  },
  scenarios: {
    echo: "ECHO",
    devious_baton: "DEVIOUS BATON",
  },
  scenarioOrder: ["echo", "devious_baton"],
};

function groupResults(data, groupField, versionField) {
  const grouped = new Map();

  data.forEach((item) => {
    const key = item[groupField];
    if (!grouped.has(key)) {
      grouped.set(key, {
        name: MATRIX_CONFIGURATION.endpoints[key] || key,
        version: "unknown",
        scenarios: {},
      });
    }

    const entry = grouped.get(key);
    if (entry.version === "unknown" && item[versionField] !== "unknown") {
      entry.version = item[versionField];
    }
    entry.scenarios[item.scenario_name] = item.verdict;
  });

  return Array.from(grouped.values());
}

function renderRow(implementation) {
  const tagsHtml = MATRIX_CONFIGURATION.scenarioOrder
    .filter((scenario) => implementation.scenarios[scenario])
    .map(
      (scenario) =>
        `<span class="tag tag-${implementation.scenarios[scenario]}">${MATRIX_CONFIGURATION.scenarios[scenario]}</span>`,
    )
    .join("");

  const versionText =
    implementation.version === "unknown"
      ? "unknown"
      : `v${implementation.version}`;

  return `
    <div class="endpoint-row">
      <div class="endpoint-name">
        ${implementation.name} <span class="version-badge">${versionText}</span>
      </div>
      <div class="scenario-tags">${tagsHtml}</div>
    </div>
  `;
}

async function loadMatrix() {
  try {
    const response = await fetch("matrix_result.json?t=" + Date.now());
    if (!response.ok) throw new Error("network response was not ok");
    const data = await response.json();

    const baselineRecord = data.results.find(
      (result) =>
        result.server_name === "wtransport_interop_service" &&
        result.server_version !== "unknown",
    );

    if (baselineRecord && baselineRecord.server_version) {
      const version = baselineRecord.server_version;
      document.getElementById("lib-version").textContent =
        version === "unknown" ? "unknown" : `v${version}`;
    } else {
      document.getElementById("lib-version").textContent = "unknown";
    }

    document.getElementById("harness-version").textContent =
      `v${data.meta.version}`;

    const date = new Date(data.meta.timestamp * 1000);
    const timeString = `${date.getUTCFullYear()}-${String(date.getUTCMonth() + 1).padStart(2, "0")}-${String(date.getUTCDate()).padStart(2, "0")} ${String(date.getUTCHours()).padStart(2, "0")}:${String(date.getUTCMinutes()).padStart(2, "0")} UTC`;

    document.getElementById("report-meta").innerHTML = `
      <div class="meta-pill">Protocol: <strong>${data.meta.protocol}</strong></div>
      <div class="meta-pill">Generated: <strong>${timeString}</strong></div>
    `;

    const clientRowsData = data.results.filter(
      (result) => result.server_name === "wtransport_interop_service",
    );
    const clientRows = groupResults(
      clientRowsData,
      "client_name",
      "client_version",
    );

    const serverRowsData = data.results.filter(
      (result) =>
        result.client_name === "pywebtransport" &&
        result.server_name !== "wtransport_interop_service",
    );
    const serverRows = groupResults(
      serverRowsData,
      "server_name",
      "server_version",
    );

    document.getElementById("client-rows").innerHTML = clientRows
      .map(renderRow)
      .join("");
    document.getElementById("server-rows").innerHTML = serverRows
      .map(renderRow)
      .join("");
  } catch {
    document.getElementById("report-meta").innerHTML = `
      <div class="meta-pill" style="color: var(--text-tertiary)">
        Status: <strong>unavailable</strong>
      </div>`;
  }
}

document.addEventListener("DOMContentLoaded", loadMatrix);
