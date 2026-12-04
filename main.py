import csv
import sys
import time
import random
import matplotlib.pyplot as plt


DATASET_FILE = "symbols_valid_meta.csv"


def load_dataset(filepath, limit=None):
    """
    Membaca dataset saham dari file CSV.
    Mengembalikan daftar dict dengan kunci: symbol, name.
    """
    stocks = []
    with open(filepath, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            symbol = (row.get("Symbol") or "").strip()
            name = (row.get("Security Name") or "").strip()
            if symbol:
                stocks.append({"symbol": symbol, "name": name})
            if limit is not None and len(stocks) >= limit:
                break
    return stocks


def assign_stock_data(stocks, seed=42):
    """
    Menambahkan data sintesis volatilitas (risiko) dan return ke setiap saham,
    karena file asli hanya berisi metadata saham (tidak ada kolom risiko/return).
    """
    random.seed(seed)
    for stock in stocks:
        stock["volatility"] = round(random.uniform(0.1, 2.0), 2)  # risiko (%)
        stock["return"] = round(random.uniform(0.05, 1.5), 2)     # imbal hasil (%)
    return stocks


def knapsack_iterative(stocks, capacity):
    """
    0/1 Knapsack pendekatan bottom-up (iteratif / tabulasi).
    Mengembalikan (maksimum_return, daftar_indeks_saham_terpilih).
    """
    n = len(stocks)
    weights = [s["volatility"] for s in stocks]
    values = [s["return"] for s in stocks]

    # Skala float menjadi integer agar dapat digunakan sebagai indeks array DP
    W = int(round(capacity * 100))
    w_int = [int(round(w * 100)) for w in weights]

    dp = [[0] * (W + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        for w in range(W + 1):
            if w_int[i - 1] <= w:
                dp[i][w] = max(dp[i - 1][w],
                               dp[i - 1][w - w_int[i - 1]] + values[i - 1])
            else:
                dp[i][w] = dp[i - 1][w]

    # Balik jejak (backtrack) untuk menentukan saham yang terpilih
    selected = []
    w = W
    for i in range(n, 0, -1):
        if dp[i][w] != dp[i - 1][w]:
            selected.append(i - 1)
            w -= w_int[i - 1]
    selected.reverse()

    return dp[n][W], selected


def knapsack_recursive(stocks, capacity):
    """
    0/1 Knapsack pendekatan top-down dengan memoisasi (rekursif).
    Mengembalikan (maksimum_return, daftar_indeks_saham_terpilih).
    """
    n = len(stocks)
    weights = [s["volatility"] for s in stocks]
    values = [s["return"] for s in stocks]

    W = int(round(capacity * 100))
    w_int = [int(round(w * 100)) for w in weights]

    memo = {}

    def rec(i, w):
        if i == 0 or w == 0:
            return 0
        if (i, w) in memo:
            return memo[(i, w)]
        if w_int[i - 1] <= w:
            memo[(i, w)] = max(rec(i - 1, w),
                               rec(i - 1, w - w_int[i - 1]) + values[i - 1])
        else:
            memo[(i, w)] = rec(i - 1, w)
        return memo[(i, w)]

    # Naikkan batas rekursi agar aman untuk input size yang lebih besar
    sys.setrecursionlimit(max(sys.getrecursionlimit(), n * 4 + 1000))

    max_value = rec(n, W)

    # Balik jejak untuk menentukan saham yang terpilih
    selected = []
    w = W
    for i in range(n, 0, -1):
        if rec(i, w) != rec(i - 1, w):
            selected.append(i - 1)
            w -= w_int[i - 1]
    selected.reverse()

    return max_value, selected


def measure_time(func, *args):
    """
    Mengukur waktu eksekusi fungsi dalam detik.
    Mengembalikan (hasil_fungsi, waktu_detik).
    """
    start = time.perf_counter()
    result = func(*args)
    elapsed = time.perf_counter() - start
    return result, elapsed


def print_selected_stocks(stocks, selected, label):
    """Menampilkan daftar saham yang terpilih."""
    print(f"\n--- {label} ---")
    if not selected:
        print("Tidak ada saham yang terpilih dalam batas toleransi risiko.")
        return
    total_risk = 0.0
    total_return = 0.0
    print(f"{'No':<4} {'Symbol':<10} {'Nama Saham':<40} {'Risiko':<8} {'Return':<8}")
    print("-" * 72)
    for idx, i in enumerate(selected, start=1):
        s = stocks[i]
        total_risk += s["volatility"]
        total_return += s["return"]
        print(f"{idx:<4} {s['symbol']:<10} {s['name']:<40} "
              f"{s['volatility']:<8} {s['return']:<8}")
    print("-" * 72)
    print(f"Total Risiko (Volatilitas): {total_risk:.2f}")
    print(f"Total Return (Imbal Hasil): {total_return:.2f}")


def display_table(results):
    """Menampilkan tabel perbandingan running time."""
    print("\n" + "=" * 78)
    print("TABEL PERBANDINGAN RUNNING TIME: ITERATIF vs REKURSIF")
    print("=" * 78)
    print(f"{'Input Size (n)':<18} {'Iteratif (detik)':<20} {'Rekursif (detik)':<20} {'Selisih (detik)':<18}")
    print("-" * 78)
    for r in results:
        diff = abs(r["iterative"] - r["recursive"])
        print(f"{r['n']:<18} {r['iterative']:<20.6f} {r['recursive']:<20.6f} {diff:<18.6f}")
    print("=" * 78)


def plot_graph(results):
    """Membuat dan menyimpan visualisasi grafik running time."""
    ns = [r["n"] for r in results]
    it_times = [r["iterative"] for r in results]
    rec_times = [r["recursive"] for r in results]

    plt.figure(figsize=(10, 6))
    plt.plot(ns, it_times, marker="o", label="Iteratif", color="blue", linewidth=2)
    plt.plot(ns, rec_times, marker="s", label="Rekursif", color="red", linewidth=2)
    plt.xlabel("Input Size (n) - Jumlah Saham")
    plt.ylabel("Running Time (detik)")
    plt.title("Perbandingan Running Time: Iteratif vs Rekursif")
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig("running_time_comparison.png", dpi=150)
    print("\nGrafik running time disimpan sebagai 'running_time_comparison.png'")
    plt.show()


def main():
    print("=" * 62)
    print("PROGRAM PEMILIHAN KOMBINASI SAHAM - Tubes AKA")
    print("=" * 62)
    print("Tema: Seleksi kombinasi saham dengan volatilitas berbeda")
    print("      dalam batas toleransi risiko tertentu (0/1 Knapsack)")
    print("=" * 62)

    # 1. Muat dataset
    print(f"\n[1] Memuat dataset dari '{DATASET_FILE}' ...")
    try:
        all_stocks = load_dataset(DATASET_FILE)
    except FileNotFoundError:
        print(f"ERROR: File '{DATASET_FILE}' tidak ditemukan.")
        return
    except Exception as e:
        print(f"ERROR saat membaca dataset: {e}")
        return

    print(f"Total saham tersedia dalam dataset: {len(all_stocks)}")

    # 2. Tentukan ukuran masukan (input size)
    while True:
        try:
            n_input = input(
                f"\n[2] Masukkan ukuran masukan / jumlah saham (1 - {len(all_stocks)}): "
            ).strip()
            n_input = int(n_input)
            if 1 <= n_input <= len(all_stocks):
                break
            print(f"Masukkan angka antara 1 dan {len(all_stocks)}.")
        except ValueError:
            print("Masukkan angka bulat yang valid.")

    stocks = assign_stock_data(all_stocks[:n_input], seed=42)

    # 3. Tentukan batas toleransi risiko (capacity)
    while True:
        try:
            capacity = input(
                "\n[3] Masukkan batas toleransi risiko / capacity (contoh 5.0): "
            ).strip()
            capacity = float(capacity)
            if capacity > 0:
                break
            print("Masukkan angka positif.")
        except ValueError:
            print("Masukkan angka yang valid.")

    # 4. Pilih mode
    print("\n[4] Pilih mode eksekusi:")
    print("    1. Iteratif saja")
    print("    2. Rekursif saja")
    print("    3. Keduanya (bandingkan running time)")
    mode = input("Pilihan (1/2/3): ").strip()

    results = []

    if mode in ("1", "3"):
        (max_val, selected), t_iter = measure_time(
            knapsack_iterative, stocks, capacity
        )
        print_selected_stocks(stocks, selected, "HASIL ITERATIF")
        print(f"Maksimum Return: {max_val:.2f}")
        print(f"Running Time Iteratif: {t_iter:.6f} detik")
        results.append({"n": n_input, "iterative": t_iter, "recursive": 0.0})

    if mode in ("2", "3"):
        (max_val, selected), t_rec = measure_time(
            knapsack_recursive, stocks, capacity
        )
        print_selected_stocks(stocks, selected, "HASIL REKURSIF")
        print(f"Maksimum Return: {max_val:.2f}")
        print(f"Running Time Rekursif: {t_rec:.6f} detik")
        if results:
            results[0]["recursive"] = t_rec
        else:
            results.append({"n": n_input, "iterative": 0.0, "recursive": t_rec})

    # 5. Tabel dan grafik perbandingan (hanya jika mode 3)
    if mode == "3":
        display_table(results)
        plot_graph(results)

    print("\nProgram selesai.")


if __name__ == "__main__":
    main()
