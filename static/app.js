const modeLabel = { iterative: "Iterative", recursive: "Recursive", compare: "Compare Both" };

async function loadConfig() {
  const res = await fetch("/api/config");
  const config = (await res.json()).data;
  document.getElementById("input-size").max = config.total_stocks;
  document.getElementById("size-range").textContent = "(1 - " + config.total_stocks + ")";
  document.getElementById("risk-capacity").value = config.default_risk_capacity;
}

async function runAnalysis(event) {
  event.preventDefault();

  const res = await fetch("/api/analyze", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      input_size: Number(document.getElementById("input-size").value),
      risk_capacity: Number(document.getElementById("risk-capacity").value),
      algorithm_mode: document.querySelector("input[name=mode]:checked").value,
    }),
  });
  const data = (await res.json()).data;

  let algos = [data.algorithm_mode];
  if (data.algorithm_mode === "compare") algos = ["iterative", "recursive"];

  let metrics = "";
  metrics += "<div class='metric'><span>Maximum Return</span><strong>" + data.maximum_return.toFixed(2) + "</strong></div>";
  metrics += "<div class='metric'><span>Total Risk / Volatility</span><strong>" + data.total_risk.toFixed(2) + "</strong></div>";
  for (const a of algos) {
    metrics += "<div class='metric'><span>Running Time (" + modeLabel[a] + ")</span><strong>" + data.execution_time[a].toFixed(6) + " s</strong></div>";
  }
  document.getElementById("metrics").innerHTML = metrics;

  document.getElementById("config-table").innerHTML =
    "<tr><th>Input Size</th><td>" + data.input_size + "</td></tr>" +
    "<tr><th>Risk Capacity</th><td>" + data.risk_capacity.toFixed(2) + "</td></tr>" +
    "<tr><th>Algorithm Mode</th><td>" + modeLabel[data.algorithm_mode] + "</td></tr>";

  let rows = "";
  data.selected_stocks.forEach((s, i) => {
    rows += "<tr><td>" + (i + 1) + "</td><td>" + s.symbol + "</td><td>" + s.name + "</td><td>" + s.volatility + "</td><td>" + s.return + "</td></tr>";
  });
  document.getElementById("stocks-body").innerHTML = rows;

  document.getElementById("viz-img").src = data.visualization_url;

  let head = "<tr><th>Input Size (n)</th>";
  for (const a of algos) head += "<th>" + modeLabel[a] + " (detik)</th>";
  document.getElementById("growth-head").innerHTML = head + "</tr>";

  let growthRows = "";
  for (const g of data.growth) {
    growthRows += "<tr><td>" + g.n + "</td>";
    for (const a of algos) growthRows += "<td>" + g[a].toFixed(6) + "</td>";
    growthRows += "</tr>";
  }
  document.getElementById("growth-body").innerHTML = growthRows;

  document.getElementById("results").style.display = "block";
}

document.getElementById("config-form").addEventListener("submit", runAnalysis);
loadConfig();
