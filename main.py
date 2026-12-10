import csv
import sys
import time
import random

DATASET_FILE = "symbols_valid_meta.csv"

def load_dataset(filepath, limit=None):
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
    random.seed(seed)
    for stock in stocks:
        stock["volatility"] = round(random.uniform(0.1, 2.0), 2)
        stock["return"] = round(random.uniform(0.05, 1.5), 2)
    return stocks

def knapsack_iterative(stocks, capacity):
    n = len(stocks)
    weights = [s["volatility"] for s in stocks]
    values = [s["return"] for s in stocks]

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

    selected = []
    w = W
    for i in range(n, 0, -1):
        if dp[i][w] != dp[i - 1][w]:
            selected.append(i - 1)
            w -= w_int[i - 1]
    selected.reverse()

    return dp[n][W], selected

def knapsack_recursive(stocks, capacity):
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

    sys.setrecursionlimit(max(sys.getrecursionlimit(), n * 4 + 1000))

    max_value = rec(n, W)

    selected = []
    w = W
    for i in range(n, 0, -1):
        if rec(i, w) != rec(i - 1, w):
            selected.append(i - 1)
            w -= w_int[i - 1]
    selected.reverse()

    return max_value, selected

def measure_time(func, *args):
    start = time.perf_counter()
    result = func(*args)
    elapsed = time.perf_counter() - start
    return result, elapsed
