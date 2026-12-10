import io
import threading
import uuid

import matplotlib
matplotlib.use("Agg")
from matplotlib.figure import Figure
from flask import Flask, jsonify, request, send_file

from main import DATASET_FILE, assign_stock_data, knapsack_iterative, knapsack_recursive, load_dataset, measure_time

threading.stack_size(128 * 1024 * 1024)

app = Flask(__name__)
all_stocks = load_dataset(DATASET_FILE)
images = {}
latest = None

algorithms = {"iterative": knapsack_iterative, "recursive": knapsack_recursive}


def get_stocks(n):
    return assign_stock_data([dict(s) for s in all_stocks[:n]], seed=42)


def create_chart(times, growth, algos):
    colors = {"iterative": "blue", "recursive": "red"}

    fig = Figure(figsize=(11, 4.2))
    ax1, ax2 = fig.subplots(1, 2)

    ax1.bar(algos, [times[a] for a in algos], color=[colors[a] for a in algos])
    ax1.set_title("Running Time pada Input Size Terpilih")
    ax1.set_ylabel("Running Time (detik)")

    for a in algos:
        ax2.plot([g["n"] for g in growth], [g[a] for g in growth], marker="o", color=colors[a], label=a)
    ax2.set_title("Running Time vs Input Size")
    ax2.set_xlabel("Input Size (n)")
    ax2.set_ylabel("Running Time (detik)")
    ax2.legend()
    ax2.grid(alpha=0.3)

    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png")
    return buf.getvalue()


@app.get("/")
def index():
    return app.send_static_file("index.html")


@app.get("/api/config")
def config():
    return jsonify({"success": True, "data": {"total_stocks": len(all_stocks), "default_risk_capacity": 5.0}})


@app.post("/api/analyze")
def analyze():
    global latest
    body = request.get_json()
    size = int(body["input_size"])
    capacity = float(body["risk_capacity"])
    mode = body["algorithm_mode"]

    if mode == "compare":
        algos = ["iterative", "recursive"]
    else:
        algos = [mode]

    stocks = get_stocks(size)
    times = {}
    for a in algos:
        (max_return, selected), times[a] = measure_time(algorithms[a], stocks, capacity)

    growth = []
    for k in range(1, 6):
        n = max(1, size * k // 5)
        subset = get_stocks(n)
        row = {"n": n}
        for a in algos:
            _, row[a] = measure_time(algorithms[a], subset, capacity)
        growth.append(row)

    image_id = uuid.uuid4().hex
    images[image_id] = create_chart(times, growth, algos)
    latest = image_id

    selected_stocks = [stocks[i] for i in selected]

    return jsonify({
        "success": True,
        "data": {
            "input_size": size,
            "risk_capacity": capacity,
            "algorithm_mode": mode,
            "maximum_return": round(max_return, 2),
            "total_risk": round(sum(s["volatility"] for s in selected_stocks), 2),
            "selected_stocks": selected_stocks,
            "execution_time": {"iterative": times.get("iterative"), "recursive": times.get("recursive")},
            "growth": growth,
            "visualization_url": "/api/visualization?id=" + image_id,
        },
    })


@app.get("/api/visualization")
def visualization():
    image_id = request.args.get("id", latest)
    if image_id not in images:
        return "", 404
    return send_file(io.BytesIO(images[image_id]), mimetype="image/png")


if __name__ == "__main__":
    app.run()
