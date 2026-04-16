const form = document.getElementById("testForm");
const commandPreview = document.getElementById("commandPreview");
const serverCommandPreview = document.getElementById("serverCommandPreview");
const consoleOutput = document.getElementById("consoleOutput");
const jsonOutput = document.getElementById("jsonOutput");
const parsedOutput = document.getElementById("parsedOutput");
const commandOutput = document.getElementById("commandOutput");
const remoteCommandPreview = document.getElementById("remoteCommandPreview");
const remoteOutputInput = document.getElementById("remoteOutputInput");
const serverOutput = document.getElementById("serverOutput");
const stateBadge = document.getElementById("stateBadge");
const elapsedMetric = document.getElementById("elapsedMetric");
const throughputMetric = document.getElementById("throughputMetric");
const jitterMetric = document.getElementById("jitterMetric");
const lossMetric = document.getElementById("lossMetric");
const progressBar = document.getElementById("progressBar");
const latestIntervalBody = document.getElementById("latestIntervalBody");
const summaryCards = document.getElementById("summaryCards");
const serverSummaryCards = document.getElementById("serverSummaryCards");
const serverSummaryHelp = document.getElementById("serverSummaryHelp");
const historyBody = document.getElementById("historyBody");
const historySearch = document.getElementById("historySearch");
const historyClear = document.getElementById("historyClear");
const liveUdpNote = document.getElementById("liveUdpNote");
const bidirMetricsRow = document.getElementById("bidirMetricsRow");
const txThroughputMetric = document.getElementById("txThroughputMetric");
const txDetailMetric = document.getElementById("txDetailMetric");
const rxThroughputMetric = document.getElementById("rxThroughputMetric");
const rxDetailMetric = document.getElementById("rxDetailMetric");
const jitterHelp = document.getElementById("jitterHelp");
const toast = new bootstrap.Toast(document.getElementById("appToast"));
const toastBody = document.getElementById("toastBody");
const autoscrollToggle = document.getElementById("autoscrollToggle");
const copyServerCommandBtn = document.getElementById("copyServerCommandBtn");
const copyRemoteCommandBtn = document.getElementById("copyRemoteCommandBtn");
const parseRemoteOutputBtn = document.getElementById("parseRemoteOutputBtn");
const clearRemoteOutputBtn = document.getElementById("clearRemoteOutputBtn");
const remoteServerOutputInput = document.getElementById("remoteServerOutputInput");

let lastResult = null;
let chartSeries = createEmptyChartSeries();
let latestDirectionalIntervals = { tx: null, rx: null };
let chartRevision = 0;

const chartLayoutBase = {
  paper_bgcolor: "rgba(0,0,0,0)",
  plot_bgcolor: "rgba(8, 17, 31, 0.82)",
  font: { color: "#dbeafe", family: "Barlow, sans-serif" },
  margin: { t: 28, r: 16, b: 45, l: 50 },
  showlegend: true,
  legend: {
    orientation: "h",
    yanchor: "bottom",
    y: 1.02,
    xanchor: "right",
    x: 1,
    font: { color: "#cbd5e1" },
  },
  xaxis: { title: "Time (s)", gridcolor: "rgba(255,255,255,0.08)" },
  yaxis: { gridcolor: "rgba(255,255,255,0.08)", rangemode: "tozero" },
  uirevision: "liveu-iperf",
};

Plotly.newPlot("throughputChart", throughputTraces(), { ...chartLayoutBase, title: "Throughput vs Time", yaxis: { title: "Mbps", gridcolor: "rgba(255,255,255,0.08)", rangemode: "tozero" } }, { responsive: true });

Plotly.newPlot("jitterChart", jitterTraces(), { ...chartLayoutBase, title: "Jitter vs Time", yaxis: { title: "ms", gridcolor: "rgba(255,255,255,0.08)", rangemode: "tozero" } }, { responsive: true });

function createEmptyChartSeries() {
  return {
    single: { x: [], throughput: [], jitter: [] },
    tx: { x: [], throughput: [], jitter: [] },
    rx: { x: [], throughput: [], jitter: [] },
    server: { x: [], throughput: [], jitter: [] },
  };
}

function makeTrace(series, label, color) {
  return {
    x: [...series.x],
    y: [...series.throughput],
    mode: "lines+markers",
    name: label,
    line: { color, width: 3 },
    marker: { size: 7 },
  };
}

function makeJitterTrace(series, label, color) {
  return {
    x: [...series.x],
    y: [...series.jitter],
    mode: "lines+markers",
    name: label,
    line: { color, width: 3 },
    marker: { size: 7 },
  };
}

function throughputTraces() {
  const traces = [];
  const hasDirectionalData = chartSeries.tx.x.length > 0 || chartSeries.rx.x.length > 0;
  if (!hasDirectionalData || chartSeries.single.x.length > 0) {
    traces.push(makeTrace(chartSeries.single, hasDirectionalData ? "Combined" : "Throughput", "#38bdf8"));
  }
  if (chartSeries.tx.x.length > 0) {
    traces.push(makeTrace(chartSeries.tx, "TX", "#22c55e"));
  }
  if (chartSeries.rx.x.length > 0) {
    traces.push(makeTrace(chartSeries.rx, "RX", "#f97316"));
  }
  if (chartSeries.server.x.length > 0) {
    traces.push(makeTrace(chartSeries.server, "Server RX", "#facc15"));
  }
  return traces;
}

function jitterTraces() {
  const traces = [];
  const hasDirectionalData = chartSeries.tx.x.length > 0 || chartSeries.rx.x.length > 0;
  if (!hasDirectionalData || chartSeries.single.x.length > 0) {
    traces.push(makeJitterTrace(chartSeries.single, hasDirectionalData ? "Combined Jitter" : "Jitter", "#a78bfa"));
  }
  if (chartSeries.tx.x.length > 0) {
    traces.push(makeJitterTrace(chartSeries.tx, "TX Jitter", "#06b6d4"));
  }
  if (chartSeries.rx.x.length > 0) {
    traces.push(makeJitterTrace(chartSeries.rx, "RX Jitter", "#f43f5e"));
  }
  if (chartSeries.server.x.length > 0) {
    traces.push(makeJitterTrace(chartSeries.server, "Server Jitter", "#eab308"));
  }
  return traces;
}

function refreshCharts() {
  chartRevision += 1;
  Plotly.react(
    "throughputChart",
    throughputTraces(),
    {
      ...chartLayoutBase,
      datarevision: chartRevision,
      title: "Throughput vs Time",
      yaxis: { title: "Mbps", gridcolor: "rgba(255,255,255,0.08)", rangemode: "tozero" },
    },
    { responsive: true }
  );
  Plotly.react(
    "jitterChart",
    jitterTraces(),
    {
      ...chartLayoutBase,
      datarevision: chartRevision,
      title: "Jitter vs Time",
      yaxis: { title: "ms", gridcolor: "rgba(255,255,255,0.08)", rangemode: "tozero" },
    },
    { responsive: true }
  );
}

function detectDirection(streamId) {
  const normalized = (streamId || "").toLowerCase();
  if (normalized.includes("tx")) return "tx";
  if (normalized.includes("rx")) return "rx";
  return "single";
}

function showToast(message) {
  toastBody.textContent = message;
  toast.show();
}

function stateClass(state) {
  return `state-${state || "idle"}`;
}

function updateStateBadge(state) {
  stateBadge.className = `badge state-badge ${stateClass(state)}`;
  stateBadge.textContent = (state || "idle").toUpperCase();
}

function formatNumber(value, suffix = "") {
  if (value === null || value === undefined || value === "") return "-";
  return `${Number(value).toFixed(2)}${suffix}`;
}

function formatJitter(value, protocol = null) {
  if (value === null || value === undefined || value === "") {
    return protocol === "tcp" ? "N/A (TCP)" : "Live jitter unavailable";
  }
  return `${Number(value).toFixed(2)} ms`;
}

function updateJitterHelp(protocol, hasJitterData) {
  if (protocol === "tcp") {
    jitterHelp.textContent = "Jitter is not reported by iperf3 for TCP tests.";
    liveUdpNote.textContent = "";
    return;
  }
  if (hasJitterData) {
    jitterHelp.textContent = "UDP jitter values are being plotted live from iperf3 interval output.";
    liveUdpNote.textContent = "Live UDP jitter/loss is available from this iperf3 output format.";
    return;
  }
  jitterHelp.textContent = "This iperf3 output is not providing live UDP jitter values.";
  liveUdpNote.textContent = "Live throughput is still valid. Final UDP jitter/loss should appear after completion from client receiver summaries or server output if available.";
}

function formatDirectionDetail(interval, protocol) {
  if (!interval) {
    return protocol === "tcp" ? "Waiting for intervals" : "Waiting for jitter/loss";
  }
  const detailParts = [];
  if (protocol === "udp") {
    detailParts.push(`Jitter ${formatNumber(interval.jitter_ms, " ms")}`);
    detailParts.push(interval.loss_percent != null ? `Loss ${interval.loss_percent.toFixed(2)}%` : "Loss -");
  } else {
    detailParts.push(`Retransmits ${interval.retransmits ?? "-"}`);
  }
  detailParts.push(`${interval.start.toFixed(1)}-${interval.end.toFixed(1)}s`);
  return detailParts.join(" | ");
}

function setBidirMetricVisibility(visible) {
  bidirMetricsRow.classList.toggle("d-none", !visible);
}

function updateDirectionMetrics(protocol) {
  const latestTx = latestDirectionInterval("tx");
  const latestRx = latestDirectionInterval("rx");
  txThroughputMetric.textContent = latestTx ? formatNumber(latestTx.throughput_mbps, " Mbps") : "-";
  txDetailMetric.textContent = formatDirectionDetail(latestTx, protocol);
  rxThroughputMetric.textContent = latestRx ? formatNumber(latestRx.throughput_mbps, " Mbps") : "-";
  rxDetailMetric.textContent = formatDirectionDetail(latestRx, protocol);
}

function hasBidirectionalData() {
  return chartSeries.tx.x.length > 0 || chartSeries.rx.x.length > 0;
}

function hasAnyJitterData() {
  return Object.values(chartSeries).some((series) => series.jitter.some((value) => value != null));
}

function latestDirectionInterval(direction) {
  return latestDirectionalIntervals[direction];
}

function resetDirectionMetrics(protocol = form.elements.protocol.value) {
  txThroughputMetric.textContent = "-";
  txDetailMetric.textContent = protocol === "tcp" ? "Waiting for TX intervals" : "Waiting for TX jitter/loss";
  rxThroughputMetric.textContent = "-";
  rxDetailMetric.textContent = protocol === "tcp" ? "Waiting for RX intervals" : "Waiting for RX jitter/loss";
  setBidirMetricVisibility(false);
}

function appendConsole(line) {
  consoleOutput.textContent += `${line}\n`;
  if (autoscrollToggle.checked) {
    consoleOutput.scrollTop = consoleOutput.scrollHeight;
  }
}

function collectFormData() {
  const data = Object.fromEntries(new FormData(form).entries());
  data.port = Number(data.port || 5201);
  data.duration = Number(data.duration || 10);
  data.parallel_streams = Number(data.parallel_streams || 1);
  data.omit_seconds = Number(data.omit_seconds || 0);
  data.report_interval = Number(data.report_interval || 1);
  data.mss = data.mss ? Number(data.mss) : null;
  data.reverse = form.elements.reverse.checked;
  data.bidirectional = form.elements.bidirectional.checked;
  data.get_server_output = form.elements.get_server_output.checked;
  for (const key of ["bitrate", "bind_address", "tcp_window", "extra_arguments", "label", "case_number", "notes"]) {
    if (!data[key]) data[key] = null;
  }
  return data;
}

function buildCommandPreview(data) {
  const command = ["iperf3", "--forceflush", "-c", data.server || "<server>", "-p", String(data.port || 5201)];
  if (data.protocol === "udp") command.push("-u");
  if (data.duration) command.push("-t", String(data.duration));
  if (data.bitrate) command.push("-b", data.bitrate);
  if (data.parallel_streams) command.push("-P", String(data.parallel_streams));
  if (data.reverse) command.push("-R");
  if (data.bidirectional) command.push("--bidir");
  if (data.get_server_output) command.push("--get-server-output");
  if (data.omit_seconds) command.push("-O", String(data.omit_seconds));
  if (data.report_interval) command.push("-i", String(data.report_interval));
  if (data.bind_address) command.push("-B", data.bind_address);
  if (data.tcp_window) command.push("-w", data.tcp_window);
  if (data.mss) command.push("-M", String(data.mss));
  if (data.ip_version === "4") command.push("-4");
  if (data.ip_version === "6") command.push("-6");
  if (data.extra_arguments) command.push(data.extra_arguments);
  return command.join(" ");
}

function buildRemoteClientCommandPreview(data) {
  const command = ["iperf3", "-c", data.server || "<server>", "-p", String(data.port || 5201)];
  if (data.protocol === "udp") command.push("-u");
  if (data.duration) command.push("-t", String(data.duration));
  if (data.bitrate) command.push("-b", data.bitrate);
  if (data.parallel_streams) command.push("-P", String(data.parallel_streams));
  if (data.reverse) command.push("-R");
  if (data.bidirectional) command.push("--bidir");
  if (data.get_server_output) command.push("--get-server-output");
  if (data.omit_seconds) command.push("-O", String(data.omit_seconds));
  if (data.report_interval) command.push("-i", String(data.report_interval));
  if (data.bind_address) command.push("-B", data.bind_address);
  if (data.tcp_window) command.push("-w", data.tcp_window);
  if (data.mss) command.push("-M", String(data.mss));
  if (data.ip_version === "4") command.push("-4");
  if (data.ip_version === "6") command.push("-6");
  if (data.extra_arguments) command.push(data.extra_arguments);
  return command.join(" ");
}

function buildServerCommandPreview(data) {
  const command = ["iperf3", "-s", "-p", String(data.port || 5201)];
  if (data.ip_version === "4") command.push("-4");
  if (data.ip_version === "6") command.push("-6");
  return command.join(" ");
}

async function copyToClipboard(text, successMessage) {
  try {
    await navigator.clipboard.writeText(text);
    showToast(successMessage);
  } catch {
    showToast("Copy failed. Clipboard access may be blocked in this browser.");
  }
}

function updateCommandPreviews(data) {
  commandPreview.textContent = buildCommandPreview(data);
  remoteCommandPreview.textContent = buildRemoteClientCommandPreview(data);
  serverCommandPreview.textContent = buildServerCommandPreview(data);
}

function renderInterval(interval) {
  if (!interval) {
    latestIntervalBody.innerHTML = `<tr><td colspan="6" class="text-secondary">No interval data yet.</td></tr>`;
    return;
  }
  latestIntervalBody.innerHTML = `
    <tr>
      <td>${interval.start.toFixed(1)}-${interval.end.toFixed(1)}s</td>
      <td>${formatNumber(interval.throughput_mbps, " Mbps")}</td>
      <td>${interval.bytes_transferred ?? "-"}</td>
      <td>${formatNumber(interval.jitter_ms, " ms")}</td>
      <td>${interval.loss_percent != null ? `${interval.loss_percent.toFixed(2)}%` : "-"}</td>
      <td>${interval.retransmits ?? "-"}</td>
    </tr>
  `;
}

function updateCharts(interval) {
  const direction = detectDirection(interval.stream_id);
  chartSeries[direction].x.push(interval.end);
  chartSeries[direction].throughput.push(interval.throughput_mbps ?? null);
  chartSeries[direction].jitter.push(interval.jitter_ms ?? null);
  if (direction === "tx" || direction === "rx") {
    latestDirectionalIntervals[direction] = interval;
  }
  refreshCharts();
}

function resetLiveView() {
  consoleOutput.textContent = "";
  jsonOutput.textContent = "";
  parsedOutput.textContent = "";
  commandOutput.textContent = "";
  serverOutput.textContent = "";
  chartSeries = createEmptyChartSeries();
  latestDirectionalIntervals = { tx: null, rx: null };
  refreshCharts();
  resetDirectionMetrics();
  renderInterval(null);
  summaryCards.innerHTML = `<div class="col-12 text-secondary">Run a test to populate the summary.</div>`;
  serverSummaryCards.innerHTML = `<div class="col-12 text-secondary">No server-side summary parsed yet.</div>`;
  serverSummaryHelp.innerHTML = 'This section fills only if iperf3 returns receiver-side output through <code>--get-server-output</code> and the remote server supports it.';
  jitterHelp.textContent = "Jitter is reported by `iperf3` for UDP tests. TCP runs will show jitter as not available.";
  liveUdpNote.textContent = "Some iperf3 UDP builds do not emit live jitter/loss in interval lines. When that happens, live throughput still updates and final jitter/loss appears after completion from receiver summary lines.";
}

function renderSummary(result) {
  const summary = result.summary || {};
  summaryCards.innerHTML = `
    <div class="col-6 col-lg-3"><div class="metric-card"><span>Average Throughput</span><strong>${formatNumber(summary.average_throughput_mbps, " Mbps")}</strong></div></div>
    <div class="col-6 col-lg-3"><div class="metric-card"><span>Total Transfer</span><strong>${summary.total_transfer_bytes ?? "-"}</strong></div></div>
    <div class="col-6 col-lg-3"><div class="metric-card"><span>Duration</span><strong>${formatNumber(summary.duration_seconds, " s")}</strong></div></div>
    <div class="col-6 col-lg-3"><div class="metric-card"><span>Protocol</span><strong>${(summary.protocol || "-").toUpperCase()}</strong></div></div>
    <div class="col-6 col-lg-3"><div class="metric-card"><span>Packet Loss</span><strong>${summary.packet_loss_percent != null ? `${summary.packet_loss_percent.toFixed(2)}%` : "-"}</strong></div></div>
    <div class="col-6 col-lg-3"><div class="metric-card"><span>Jitter</span><strong>${formatNumber(summary.jitter_ms, " ms")}</strong></div></div>
    <div class="col-6 col-lg-3"><div class="metric-card"><span>Retransmits</span><strong>${summary.retransmits ?? "-"}</strong></div></div>
    <div class="col-6 col-lg-3"><div class="metric-card"><span>Sender / Receiver</span><strong>${formatNumber(summary.sender_mbps, "")} / ${formatNumber(summary.receiver_mbps, "")}</strong></div></div>
  `;
}

function renderServerSummary(result) {
  const summary = result.server_summary;
  if (!summary) {
    serverSummaryCards.innerHTML = `<div class="col-12 text-secondary">No structured server-side summary was parsed from the returned output.</div>`;
    serverSummaryHelp.innerHTML = result.request?.get_server_output
      ? 'No structured server summary was returned. The remote iperf3 server may not support <code>--get-server-output</code>, or it may not have sent receiver summary lines back.'
      : 'Server summary fetching is disabled for this test. Enable <code>--get-server-output</code> to request receiver-side output from the remote server.';
    return;
  }
  serverSummaryHelp.innerHTML = 'Receiver-side output was returned by the remote iperf3 server and parsed into structured summary cards below.';
  serverSummaryCards.innerHTML = `
    <div class="col-6 col-lg-3"><div class="metric-card"><span>Server Throughput</span><strong>${formatNumber(summary.average_throughput_mbps, " Mbps")}</strong></div></div>
    <div class="col-6 col-lg-3"><div class="metric-card"><span>Server Transfer</span><strong>${summary.total_transfer_bytes ?? "-"}</strong></div></div>
    <div class="col-6 col-lg-3"><div class="metric-card"><span>Server Jitter</span><strong>${formatJitter(summary.jitter_ms, result.request?.protocol)}</strong></div></div>
    <div class="col-6 col-lg-3"><div class="metric-card"><span>Server Loss</span><strong>${summary.packet_loss_percent != null ? `${summary.packet_loss_percent.toFixed(2)}%` : "-"}</strong></div></div>
    <div class="col-6 col-lg-3"><div class="metric-card"><span>Duration</span><strong>${formatNumber(summary.duration_seconds, " s")}</strong></div></div>
    <div class="col-6 col-lg-3"><div class="metric-card"><span>Sender / Receiver</span><strong>${formatNumber(summary.sender_mbps, "")} / ${formatNumber(summary.receiver_mbps, "")}</strong></div></div>
    <div class="col-6 col-lg-3"><div class="metric-card"><span>Retransmits</span><strong>${summary.retransmits ?? "-"}</strong></div></div>
    <div class="col-6 col-lg-3"><div class="metric-card"><span>Protocol</span><strong>${(summary.protocol || "-").toUpperCase()}</strong></div></div>
  `;
}

async function loadHistory(query = "") {
  const response = await fetch(`/api/history${query ? `?q=${encodeURIComponent(query)}` : ""}`);
  const rows = await response.json();
  if (!rows.length) {
    historyBody.innerHTML = `<tr><td colspan="7" class="text-secondary">No saved results yet.</td></tr>`;
    return;
  }
  historyBody.innerHTML = rows.map(row => `
    <tr>
      <td>${new Date(row.started_at).toLocaleString()}</td>
      <td>${row.server}:${row.port}</td>
      <td>${row.protocol.toUpperCase()}</td>
      <td>${row.label || "-"}</td>
      <td>${row.case_number || "-"}</td>
      <td>${row.average_throughput_mbps != null ? row.average_throughput_mbps.toFixed(2) : "-"}</td>
      <td>
        <button class="btn btn-sm btn-outline-light me-2" onclick="window.loadResult('${row.test_id}')">Open</button>
        <button class="btn btn-sm btn-outline-success" onclick="window.rerunResult('${row.test_id}')">Rerun</button>
      </td>
    </tr>
  `).join("");
}

async function loadResult(testId) {
  const response = await fetch(`/api/results/${testId}`);
  if (!response.ok) {
    showToast("Failed to load saved result");
    return;
  }
  const result = await response.json();
  applyResult(result);
}

function applyResult(result) {
  lastResult = result;
  renderSummary(result);
  renderServerSummary(result);
  parsedOutput.textContent = JSON.stringify(result, null, 2);
  jsonOutput.textContent = result.raw_json ? JSON.stringify(result.raw_json, null, 2) : "No raw iperf3 JSON was captured for this run. This MVP uses text-mode streaming for live interval parsing and stores the normalized final result JSON.";
  commandOutput.textContent = result.command.join(" ");
  serverOutput.textContent = result.server_output_text || "No server-side summary was returned. Enable --get-server-output and ensure the remote server supports it.";
  consoleOutput.textContent = `${result.stdout_text || ""}${result.stderr_text ? `\n${result.stderr_text}` : ""}`;
  chartSeries = createEmptyChartSeries();
  result.intervals.forEach((item) => {
    const direction = detectDirection(item.stream_id);
    chartSeries[direction].x.push(item.end);
    chartSeries[direction].throughput.push(item.throughput_mbps);
    chartSeries[direction].jitter.push(item.jitter_ms);
    if (direction === "tx" || direction === "rx") {
      latestDirectionalIntervals[direction] = item;
    }
  });
  (result.server_intervals || []).forEach((item) => {
    chartSeries.server.x.push(item.end);
    chartSeries.server.throughput.push(item.throughput_mbps);
    chartSeries.server.jitter.push(item.jitter_ms);
  });
  refreshCharts();
  setBidirMetricVisibility(hasBidirectionalData());
  updateDirectionMetrics(result.request?.protocol);
  renderInterval(result.intervals.at(-1) || null);
  updateStateBadge(result.state);
  const effectiveJitter = result.summary?.jitter_ms ?? result.server_summary?.jitter_ms;
  const effectiveLoss = result.summary?.packet_loss_percent ?? result.server_summary?.packet_loss_percent;
  jitterMetric.textContent = formatJitter(effectiveJitter, result.request?.protocol);
  if (result.request?.protocol === "udp") {
    lossMetric.textContent = effectiveLoss != null ? `${effectiveLoss.toFixed(2)}%` : "-";
  }
  updateJitterHelp(
    result.request?.protocol,
    result.intervals.some(item => item.jitter_ms != null) || (result.server_intervals || []).some(item => item.jitter_ms != null)
  );
}

async function rerunResult(testId) {
  const response = await fetch(`/api/results/${testId}`);
  if (!response.ok) {
    showToast("Failed to load saved result for rerun");
    return;
  }
  const result = await response.json();
  Object.entries(result.request).forEach(([key, value]) => {
    if (form.elements[key]) {
      if (form.elements[key].type === "checkbox") {
        form.elements[key].checked = Boolean(value);
      } else {
        form.elements[key].value = value ?? "";
      }
    }
  });
  updateCommandPreviews(collectFormData());
  showToast("Configuration loaded from saved result");
}

window.loadResult = loadResult;
window.rerunResult = rerunResult;

form.addEventListener("input", () => {
  updateCommandPreviews(collectFormData());
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const payload = collectFormData();
  if (!payload.server) {
    showToast("Server IP / hostname is required");
    return;
  }
  resetLiveView();
  updateCommandPreviews(payload);
  commandOutput.textContent = commandPreview.textContent;
  const response = await fetch("/api/tests/start", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    const error = await response.json();
    showToast(error.detail || "Failed to start test");
    return;
  }
  showToast("Test started");
});

document.getElementById("stopBtn").addEventListener("click", async () => {
  const response = await fetch("/api/tests/stop", { method: "POST" });
  const body = await response.json();
  showToast(body.message);
});

document.getElementById("resetBtn").addEventListener("click", () => {
  form.reset();
  form.elements.port.value = 5201;
  form.elements.protocol.value = "tcp";
  form.elements.duration.value = 10;
  form.elements.parallel_streams.value = 1;
  form.elements.report_interval.value = 1;
  form.elements.omit_seconds.value = 0;
  form.elements.get_server_output.checked = true;
  updateCommandPreviews(collectFormData());
});

document.getElementById("historyRefresh").addEventListener("click", () => loadHistory(historySearch.value.trim()));
document.getElementById("historyClear").addEventListener("click", async () => {
  if (!confirm("Clear all saved history? This cannot be undone.")) {
    return;
  }
  const response = await fetch("/api/history", { method: "DELETE" });
  const body = await response.json();
  if (!response.ok) {
    showToast(body.detail || "Failed to clear history");
    return;
  }
  showToast(body.message || "History cleared");
  loadHistory(historySearch.value.trim());
});
historySearch.addEventListener("keydown", (event) => {
  if (event.key === "Enter") {
    event.preventDefault();
    loadHistory(historySearch.value.trim());
  }
});

const protocolSelect = form.elements.protocol;
protocolSelect.addEventListener("change", () => {
  if (protocolSelect.value === "tcp" && !form.elements.bitrate.value) {
    form.elements.bitrate.placeholder = "Optional for TCP";
  } else if (protocolSelect.value === "udp") {
    form.elements.bitrate.placeholder = "Required/recommended for UDP, e.g. 100M";
  }
  jitterMetric.textContent = protocolSelect.value === "tcp" ? "N/A (TCP)" : "Live jitter unavailable";
  updateJitterHelp(protocolSelect.value, false);
  updateCommandPreviews(collectFormData());
});

copyServerCommandBtn.addEventListener("click", async () => {
  await copyToClipboard(serverCommandPreview.textContent, "Server command copied");
});

copyRemoteCommandBtn.addEventListener("click", async () => {
  await copyToClipboard(remoteCommandPreview.textContent, "Remote client command copied");
});

parseRemoteOutputBtn.addEventListener("click", async () => {
  const payload = collectFormData();
  const rawClientOutput = remoteOutputInput.value.trim();
  const rawServerOutput = remoteServerOutputInput.value.trim();
  if (!payload.server) {
    showToast("Server IP / hostname is required");
    return;
  }
  if (!rawClientOutput && !rawServerOutput) {
    showToast("Paste the remote client output or server output first.");
    return;
  }

  const response = await fetch("/api/remote/parse", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      ...payload,
      raw_client_output: rawClientOutput || null,
      raw_server_output: rawServerOutput || null,
    }),
  });

  const result = await response.json();
  if (!response.ok) {
    showToast(result.detail || "Failed to parse remote output");
    return;
  }

  applyResult(result);
  showToast("Remote output parsed successfully");
});

clearRemoteOutputBtn.addEventListener("click", () => {
  remoteOutputInput.value = "";
  remoteServerOutputInput.value = "";
  showToast("Remote output cleared");
});

const wsProtocol = window.location.protocol === "https:" ? "wss" : "ws";
const ws = new WebSocket(`${wsProtocol}://${window.location.host}/ws`);
ws.onopen = () => ws.send("subscribe");
ws.onmessage = (event) => {
  const message = JSON.parse(event.data);
  const payload = message.payload;
  if (message.type === "state") {
    updateStateBadge(payload.state);
  } else if (message.type === "interval") {
    updateStateBadge(payload.state);
    elapsedMetric.textContent = `${formatNumber(payload.elapsed_seconds, "s")}`;
    throughputMetric.textContent = formatNumber(payload.current_bitrate_mbps, " Mbps");
    jitterMetric.textContent = formatJitter(payload.jitter_ms, payload.protocol);
    lossMetric.textContent = payload.loss_percent != null ? `${payload.loss_percent.toFixed(2)}%` : (payload.retransmits ?? "-");
    renderInterval(payload.latest_interval);
    updateCharts(payload.latest_interval);
    setBidirMetricVisibility(hasBidirectionalData());
    updateDirectionMetrics(payload.protocol);
    updateJitterHelp(payload.protocol, payload.latest_interval?.jitter_ms != null || hasAnyJitterData());
    const progress = payload.progress_percent ?? 0;
    progressBar.style.width = `${progress}%`;
    progressBar.textContent = `${progress.toFixed(0)}%`;
  } else if (message.type === "stdout" || message.type === "stderr") {
    appendConsole(payload);
  } else if (message.type === "completed") {
    applyResult(payload);
    loadHistory(historySearch.value.trim());
    showToast(`Test ${payload.state}`);
  }
};

fetch("/api/tests/current")
  .then((response) => response.json())
  .then((data) => {
    updateStateBadge(data.running_state.state);
    if (data.latest_result) applyResult(data.latest_result);
  });

jitterMetric.textContent = protocolSelect.value === "tcp" ? "N/A (TCP)" : "Live jitter unavailable";
updateJitterHelp(protocolSelect.value, false);
resetDirectionMetrics(protocolSelect.value);
updateCommandPreviews(collectFormData());
loadHistory();
