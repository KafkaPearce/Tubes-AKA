import csv
import math
import os
import sys
import time

TRADING_DAYS = 252

def getDatasetPath():
    return os.path.join(os.path.dirname(__file__), "datasets")


def calculate_metrics(price_file):
    with open(price_file, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))[-(TRADING_DAYS + 1):]

    prices = [float(r["Adj Close"]) for r in rows if r["Adj Close"]]
    if len(prices) < TRADING_DAYS + 1 or min(prices) <= 0:
        return None

    daily_returns = [prices[i] / prices[i - 1] - 1 for i in range(1, len(prices))]
    mean = sum(daily_returns) / len(daily_returns)
    variance = sum((r - mean) ** 2 for r in daily_returns) / (len(daily_returns) - 1)

    volatility = math.sqrt(variance) * math.sqrt(TRADING_DAYS)
    annual_return = prices[-1] / prices[0] - 1
    return round(volatility, 2), round(annual_return, 2)


def loadDataset(limit=None):
    path = getDatasetPath()
    stocks = []
    with open(os.path.join(path, "symbols_valid_meta.csv"), newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["ETF"] == "Y":
                continue
            price_file = os.path.join(path, "stocks", row["Symbol"] + ".csv")
            if not os.path.exists(price_file):
                continue
            metrics = calculate_metrics(price_file)
            if metrics is None or metrics[0] <= 0:
                continue
            stocks.append({
                "symbol": row["Symbol"],
                "name": row["Security Name"].strip(),
                "volatility": metrics[0],
                "return": metrics[1],
            })
            if limit is not None and len(stocks) >= limit:
                break
    return stocks

def iteratif(stocks, capacity):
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

def rec(i, w, w_int, values, memo):
    if i == 0 or w <= 0:
        return 0
    if (i, w) in memo:
        return memo[(i, w)]
    if w_int[i - 1] <= w:
        memo[(i, w)] = max(rec(i - 1, w, w_int, values, memo),
                           rec(i - 1, w - w_int[i - 1], w_int, values, memo) + values[i - 1])
    else:
        memo[(i, w)] = rec(i - 1, w, w_int, values, memo)
    return memo[(i, w)]


def rekursif(stocks, capacity):
    n = len(stocks)
    weights = [s["volatility"] for s in stocks]
    values = [s["return"] for s in stocks]

    W = int(round(capacity * 100))
    w_int = [int(round(w * 100)) for w in weights]

    memo = {}

    sys.setrecursionlimit(max(sys.getrecursionlimit(), n * 4 + 1000))

    max_value = rec(n, W, w_int, values, memo)

    selected = []
    w = W
    for i in range(n, 0, -1):
        if rec(i, w, w_int, values, memo) != rec(i - 1, w, w_int, values, memo):
            selected.append(i - 1)
            w -= w_int[i - 1]
    selected.reverse()

    return max_value, selected

def ukurWaktu(func, *args):
    start = time.perf_counter()
    result = func(*args)
    elapsed = time.perf_counter() - start
    return result, elapsed
