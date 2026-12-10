import io
import os
import threading
import uuid
from collections import OrderedDict

import matplotlib
matplotlib.use("Agg")
from matplotlib.figure import Figure
from flask import Flask, jsonify, request, send_file, send_from_directory

from main import (
    DATASET_FILE,
    assign_stock_data,
    knapsack_iterative,
    knapsack_recursive,
    load_dataset,
    measure_time,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")

SEED = 42
DEFAULT_CAPACITY = 5.0
MAX_CAPACITY = 50.0
GROWTH_STEPS = 5
MAX_IMAGES = 20

ALGORITHMS = {"iterative": knapsack_iterative, "recursive": knapsack_recursive}
MODES = {
    "iterative": ["iterative"],
    "recursive": ["recursive"],
    "compare": ["iterative", "recursive"],
}

app = Flask(__name__, static_folder=None)
all_stocks = load_dataset(os.path.join(BASE_DIR, DATASET_FILE))

images = OrderedDict()
latest_image = None
images_lock = threading.Lock()
stack_lock = threading.Lock()


def save_image(png):
    global latest_image
    image_id = uuid.uuid4().hex
    with images_lock:
        images[image_id] = png
        latest_image = image_id
        while len(images) > MAX_IMAGES:
            images.popitem(last=False)
    return image_id


def get_image(image_id):
    with images_lock:
        return images.get(image_id or latest_image)


def error(message, status):
    return jsonify({"success": False, "error": message}), status


def get_stocks(n):
    subset = [dict(s) for s in all_stocks[:n]]
    return assign_stock_data(subset, seed=SEED)


def run_algorithm(name, stocks, capacity):
    func = ALGORITHMS[name]
    if name == "iterative":
        return measure_time(func, stocks, capacity)

    result = {}

    def worker():
        try:
            result["value"] = measure_time(func, stocks, capacity)
        except BaseException as e:
            result["error"] = e

    with stack_lock:
        old = threading.stack_size()
        threading.stack_size(128 * 1024 * 1024)
        try:
            t = threading.Thread(target=worker)
            t.start()
        finally:
            threading.stack_size(old)
    t.join()

    if "error" in result:
        raise result["error"]
    return result["value"]


def create_chart(times, growth, algos):
    labels = {"iterative": "Iterative", "recursive": "Recursive"}
    colors = {"iterative": "#3b5b92", "recursive": "#c0504d"}
    markers = {"iterative": "o", "recursive": "s"}

    fig = Figure(figsize=(11, 4.2))
    ax1, ax2 = fig.subplots(1, 2)

    values = [times[a] for a in algos]
    bars = ax1.bar([labels[a] for a in algos], values,
                   color=[colors[a] for a in algos], width=0.5)
    for bar, val in zip(bars, values):
        ax1.annotate(f"{val:.6f} s", (bar.get_x() + bar.get_width() / 2, val),
                     ha="center", va="bottom", fontsize=9,
                     xytext=(0, 3), textcoords="offset points")
    ax1.set_title("Running Time pada Input Size Terpilih")
    ax1.set_ylabel("Running Time (detik)")
    ax1.grid(axis="y", alpha=0.3)

    sizes = [row["n"] for row in growth]
    for a in algos:
        ax2.plot(sizes, [row[a] for row in growth], marker=markers[a],
                 color=colors[a], linewidth=2, label=labels[a])
    ax2.set_title("Running Time vs Input Size")
    ax2.set_xlabel("Input Size (n) - Jumlah Saham")
    ax2.set_ylabel("Running Time (detik)")
    ax2.grid(alpha=0.3)
    ax2.legend()

    if len(algos) == 2:
        fig.suptitle("Perbandingan Running Time: Iterative vs Recursive")
    fig.tight_layout()

    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=120)
    return buf.getvalue()


def is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def validate(body):
    if not isinstance(body, dict):
        raise ValueError("Request body harus berupa JSON object")

    total = len(all_stocks)

    size = body.get("input_size")
    if not is_number(size) or int(size) != size:
        raise ValueError("Invalid input size: harus berupa bilangan bulat")
    size = int(size)
    if size < 1 or size > total:
        raise ValueError(f"Invalid input size: harus antara 1 dan {total}")

    capacity = body.get("risk_capacity")
    if not is_number(capacity):
        raise ValueError("Invalid risk capacity: harus berupa angka")
    capacity = float(capacity)
    if not 0 < capacity <= MAX_CAPACITY:
        raise ValueError(f"Invalid risk capacity: harus lebih dari 0 dan maksimal {MAX_CAPACITY}")

    mode = body.get("algorithm_mode")
    if mode not in MODES:
        raise ValueError("Invalid algorithm mode: gunakan 'iterative', 'recursive', atau 'compare'")

    return size, capacity, mode


@app.get("/")
def index():
    return send_from_directory(STATIC_DIR, "index.html")


@app.get("/static/<path:filename>")
def static_files(filename):
    return send_from_directory(STATIC_DIR, filename)


@app.get("/api/config")
def config():
    return jsonify({
        "success": True,
        "data": {
            "total_stocks": len(all_stocks),
            "default_risk_capacity": DEFAULT_CAPACITY,
            "max_risk_capacity": MAX_CAPACITY,
        },
    })


@app.post("/api/analyze")
def analyze():
    body = request.get_json(silent=True)
    if body is None:
        return error("Request body harus berupa JSON yang valid", 400)
    try:
        size, capacity, mode = validate(body)
    except ValueError as e:
        return error(str(e), 400)

    algos = MODES[mode]
    try:
        stocks = get_stocks(size)
        times = {}
        outputs = {}
        for name in algos:
            outputs[name], times[name] = run_algorithm(name, stocks, capacity)

        steps = sorted({max(1, round(size * k / GROWTH_STEPS)) for k in range(1, GROWTH_STEPS + 1)})
        growth = []
        for n in steps:
            subset = get_stocks(n)
            row = {"n": n}
            for name in algos:
                _, row[name] = run_algorithm(name, subset, capacity)
            growth.append(row)

        image_id = save_image(create_chart(times, growth, algos))
    except (RecursionError, MemoryError) as e:
        return error(f"Analisis gagal ({type(e).__name__}). Coba kecilkan input size atau risk capacity.", 500)
    except Exception as e:
        app.logger.exception("Analisis gagal")
        return error(f"Terjadi kesalahan server: {e}", 500)

    max_return, selected = outputs[algos[0]]
    selected_stocks = []
    for i in selected:
        s = stocks[i]
        selected_stocks.append({
            "symbol": s["symbol"],
            "name": s["name"],
            "volatility": s["volatility"],
            "return": s["return"],
        })

    data = {
        "input_size": size,
        "risk_capacity": capacity,
        "algorithm_mode": mode,
        "maximum_return": round(max_return, 2),
        "total_risk": round(sum(s["volatility"] for s in selected_stocks), 2),
        "selected_stocks": selected_stocks,
        "execution_time": {
            "iterative": times.get("iterative"),
            "recursive": times.get("recursive"),
        },
        "growth": growth,
        "visualization_url": f"/api/visualization?id={image_id}",
    }
    if mode == "compare":
        data["results_identical"] = outputs["iterative"][1] == outputs["recursive"][1]

    return jsonify({"success": True, "data": data})


@app.get("/api/visualization")
def visualization():
    png = get_image(request.args.get("id"))
    if png is None:
        return error("Belum ada hasil analisis", 404)
    response = send_file(io.BytesIO(png), mimetype="image/png")
    response.headers["Cache-Control"] = "no-store"
    return response


@app.errorhandler(404)
def not_found(e):
    return error("Endpoint tidak ditemukan", 404)


@app.errorhandler(405)
def method_not_allowed(e):
    return error("Method tidak diizinkan", 405)


if __name__ == "__main__":
    app.run(debug=False, threaded=True)
