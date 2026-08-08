"""
Generates paper/figures/performance_stats.png from benchmarks/stats.txt.

Produces a two-panel figure:
  (a) Latency breakdown (vectorization vs. detection), ms
  (b) Detection accuracy (precision / recall / F1) alongside throughput annotation

Run with: paper/.venv/bin/python paper/generate_performance_chart.py
"""

import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
STATS_PATH = ROOT / "benchmarks" / "stats.txt"
OUT_PATH = ROOT / "paper" / "figures" / "performance_stats.png"

raw = STATS_PATH.read_text()


def extract(pattern, cast=float):
    m = re.search(pattern, raw)
    if not m:
        raise ValueError(f"Pattern not found in stats.txt: {pattern}")
    return cast(m.group(1))


throughput = extract(r"Throughput:\s*([\d.]+)")
vec_latency = extract(r"Vectorization Latency:\s*([\d.]+)")
det_latency = extract(r"Detection Latency:\s*([\d.]+)")
precision = extract(r"Precision:\s*([\d.]+)")
recall = extract(r"Recall:\s*([\d.]+)")
f1 = extract(r"F1-Score:\s*([\d.]+)")

plt.rcParams.update({
    "font.size": 11,
    "axes.edgecolor": "#333333",
    "axes.linewidth": 0.8,
})

fig, axes = plt.subplots(1, 2, figsize=(9, 4))

# --- Panel (a): Latency breakdown ---
ax = axes[0]
stages = ["Vectorization", "Detection"]
latencies = [vec_latency, det_latency]
colors = ["#4C72B0", "#DD8452"]
bars = ax.bar(stages, latencies, color=colors, width=0.55)
for b, v in zip(bars, latencies):
    ax.text(b.get_x() + b.get_width() / 2, v + max(latencies) * 0.02,
             f"{v:.2f} ms", ha="center", va="bottom", fontsize=10)
ax.set_ylabel("Latency (ms)")
ax.set_title("(a) Per-Stage Latency")
ax.set_ylim(0, max(latencies) * 1.25)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)

# --- Panel (b): Accuracy metrics ---
ax2 = axes[1]
metrics = ["Precision", "Recall", "F1-Score"]
values = [precision, recall, f1]
bars2 = ax2.bar(metrics, values, color="#55A868", width=0.55)
for b, v in zip(bars2, values):
    ax2.text(b.get_x() + b.get_width() / 2, v + 0.02,
              f"{v:.4f}", ha="center", va="bottom", fontsize=10)
ax2.set_ylim(0, 1.15)
ax2.set_ylabel("Score")
ax2.set_title(f"(b) Detection Accuracy\n(Throughput: {throughput:,.2f} logs/sec)")
ax2.spines["top"].set_visible(False)
ax2.spines["right"].set_visible(False)

fig.suptitle("NFLIP / CSIC Empirical Performance Evaluation (n = 1000 logs)", fontsize=12, y=1.03)
fig.tight_layout()
OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT_PATH, dpi=300, bbox_inches="tight")
print(f"Saved: {OUT_PATH}")
