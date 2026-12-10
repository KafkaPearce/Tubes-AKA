const $ = (id) => document.getElementById(id);
const MODE_LABEL = { iterative: "Iterative", recursive: "Recursive", compare: "Compare Both" };

let lastRequest = 0;

function showError(message) {
  $("error").textContent = message;
  $("error").classList.remove("hidden");
}

function hideError() {
  $("error").textContent = "";
  $("error").classList.add("hidden");
}

async function fetchJson(url, options) {
  let res;
  try {
    res = await fetch(url, options);
  } catch {
    throw new Error("Tidak dapat terhubung ke server. Pastikan backend Flask sedang berjalan.");
  }

  let body;
  try {
    body = await res.json();
  } catch {
    throw new Error(`Server mengembalikan respons yang tidak valid (HTTP ${res.status}).`);
  }

  if (!res.ok || !body.success) {
    throw new Error(body.error || `Permintaan gagal (HTTP ${res.status}).`);
  }
  return body.data;
}

function addCell(row, text, tag = "td") {
  const el = document.createElement(tag);
  el.textContent = text;
  row.appendChild(el);
}

function metricBox(label, value) {
  const div = document.createElement("div");
  div.className = "metric";
  const span = document.createElement("span");
  span.textContent = label;
  const strong = document.createElement("strong");
  strong.textContent = value;
  div.append(span, strong);
  return div;
}

function showResults(data) {
  const algos = data.algorithm_mode === "compare" ? ["iterative", "recursive"] : [data.algorithm_mode];

  $("metrics").replaceChildren(
    metricBox("Maximum Return", data.maximum_return.toFixed(2)),
    metricBox("Total Risk / Volatility", data.total_risk.toFixed(2)),
    ...algos.map((a) => metricBox(`Running Time (${MODE_LABEL[a]})`, `${data.execution_time[a].toFixed(6)} s`))
  );

  if ("results_identical" in data) {
    $("identical").textContent = `Saham terpilih oleh kedua algoritma ${data.results_identical ? "identik" : "berbeda"}.`;
  } else {
    $("identical").textContent = "";
  }

  const configTable = $("config-table");
  configTable.replaceChildren();
  const configRows = [
    ["Input Size", data.input_size],
    ["Risk Capacity", data.risk_capacity.toFixed(2)],
    ["Algorithm Mode", MODE_LABEL[data.algorithm_mode]],
  ];
  for (const [key, value] of configRows) {
    const tr = document.createElement("tr");
    addCell(tr, key, "th");
    addCell(tr, value);
    configTable.appendChild(tr);
  }

  const stocksBody = $("stocks-body");
  stocksBody.replaceChildren();
  data.selected_stocks.forEach((s, i) => {
    const tr = document.createElement("tr");
    addCell(tr, i + 1);
    addCell(tr, s.symbol);
    addCell(tr, s.name);
    addCell(tr, s.volatility);
    addCell(tr, s.return);
    stocksBody.appendChild(tr);
  });

  if (data.selected_stocks.length > 0) {
    $("selected-summary").textContent = `${data.selected_stocks.length} saham terpilih dari ${data.input_size} saham.`;
  } else {
    $("selected-summary").textContent = "Tidak ada saham yang terpilih dalam batas toleransi risiko.";
  }

  $("viz-img").src = data.visualization_url;

  const head = document.createElement("tr");
  addCell(head, "Input Size (n)", "th");
  algos.forEach((a) => addCell(head, `${MODE_LABEL[a]} (detik)`, "th"));
  $("growth-head").replaceChildren(head);

  const growthBody = $("growth-body");
  growthBody.replaceChildren();
  for (const row of data.growth) {
    const tr = document.createElement("tr");
    addCell(tr, row.n);
    algos.forEach((a) => addCell(tr, row[a].toFixed(6)));
    growthBody.appendChild(tr);
  }

  $("results").classList.remove("hidden");
}

async function loadConfig() {
  try {
    const config = await fetchJson("/api/config");
    $("input-size").max = config.total_stocks;
    $("size-range").textContent = `(1 - ${config.total_stocks})`;
    $("risk-capacity").value = config.default_risk_capacity;
    $("risk-capacity").max = config.max_risk_capacity;
    $("capacity-range").textContent = `(maks ${config.max_risk_capacity})`;
    $("run-btn").disabled = false;
  } catch (err) {
    showError(`Gagal memuat konfigurasi: ${err.message}`);
  }
}

async function runAnalysis(event) {
  event.preventDefault();
  hideError();

  const payload = {
    input_size: Number($("input-size").value),
    risk_capacity: Number($("risk-capacity").value),
    algorithm_mode: document.querySelector("input[name=mode]:checked").value,
  };

  const requestId = ++lastRequest;
  $("run-btn").disabled = true;
  $("status").textContent = "Menjalankan analisis...";

  try {
    const data = await fetchJson("/api/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (requestId === lastRequest) showResults(data);
  } catch (err) {
    if (requestId === lastRequest) showError(err.message);
  } finally {
    if (requestId === lastRequest) {
      $("status").textContent = "";
      $("run-btn").disabled = false;
    }
  }
}

$("viz-img").addEventListener("error", () => showError("Gagal memuat grafik visualisasi dari server."));
$("config-form").addEventListener("submit", runAnalysis);
loadConfig();
