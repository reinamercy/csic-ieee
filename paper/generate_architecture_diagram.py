"""
Generates paper/figures/architecture.png — a schematic of the Phase-1
Secure Ingestion pipeline (Entry Routes -> JIT Auth Gateway -> Chunk
Streaming -> Merkle Tree Crypto Seal -> Sandbox Triage -> WORM Ledger)
plus the downstream DuckDB/Parquet split-storage hand-off.

Rendered directly with matplotlib (no external mermaid/pdftoppm
dependency available in this environment) so it stays reproducible.

Run with: paper/.venv/bin/python paper/generate_architecture_diagram.py
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

ROOT = Path(__file__).resolve().parent.parent
OUT_PATH = ROOT / "paper" / "figures" / "architecture.png"

NODES = [
    ("Node 1\nEntry Routes", "Manual / Cloud /\nTelemetry"),
    ("Node 2\nJIT Auth Gateway", "IP-bound, TTL,\nburn-on-use"),
    ("Node 3\nChunk Streaming", "WS SHA-256\nper-chunk verify"),
    ("Node 4\nMerkle Seal", "build_merkle_root()"),
    ("Node 5\nSandbox Triage", "ZIP-bomb / magic-byte /\nentropy scan"),
    ("Node 6\nWORM Ledger", "0o444 read-only\nhash-chain commit"),
]

DOWNSTREAM = ("Split-Brain\nStorage", "DuckDB (hot) +\nParquet (cold, S3)")

fig, ax = plt.subplots(figsize=(12, 4.2))
ax.set_xlim(0, 13.5)
ax.set_ylim(0, 4)
ax.axis("off")

box_w, box_h = 1.9, 1.6
gap = 0.35
x = 0.3
y = 1.6

colors = ["#4C72B0", "#4C72B0", "#4C72B0", "#8172B2", "#DD8452", "#55A868"]

centers = []
for (title, sub), color in zip(NODES, colors):
    box = FancyBboxPatch(
        (x, y), box_w, box_h,
        boxstyle="round,pad=0.02,rounding_size=0.08",
        linewidth=1.2, edgecolor="#222222", facecolor=color, alpha=0.85,
    )
    ax.add_patch(box)
    cx, cy = x + box_w / 2, y + box_h / 2
    centers.append((cx, cy))
    ax.text(cx, cy + 0.32, title, ha="center", va="center",
            fontsize=9.5, fontweight="bold", color="white")
    ax.text(cx, cy - 0.35, sub, ha="center", va="center",
            fontsize=7.6, color="white")
    x += box_w + gap

# Arrows between the 6 nodes
for i in range(len(centers) - 1):
    x0 = centers[i][0] + box_w / 2
    x1 = centers[i + 1][0] - box_w / 2
    arrow = FancyArrowPatch((x0, centers[i][1]), (x1, centers[i][1]),
                             arrowstyle="-|>", mutation_scale=14,
                             linewidth=1.3, color="#222222")
    ax.add_patch(arrow)

# Downstream storage box, below Node 6, connected by a vertical arrow
last_cx, last_cy = centers[-1]
ds_w, ds_h = 2.4, 1.1
ds_x = last_cx - ds_w / 2
ds_y = 0.0
ds_box = FancyBboxPatch(
    (ds_x, ds_y), ds_w, ds_h,
    boxstyle="round,pad=0.02,rounding_size=0.08",
    linewidth=1.2, edgecolor="#222222", facecolor="#C44E52", alpha=0.85,
)
ax.add_patch(ds_box)
ax.text(ds_x + ds_w / 2, ds_y + ds_h * 0.62, DOWNSTREAM[0], ha="center", va="center",
        fontsize=8.5, fontweight="bold", color="white")
ax.text(ds_x + ds_w / 2, ds_y + ds_h * 0.28, DOWNSTREAM[1], ha="center", va="center",
        fontsize=7.2, color="white")

v_arrow = FancyArrowPatch((last_cx, y), (ds_x + ds_w / 2, ds_y + ds_h),
                           arrowstyle="-|>", mutation_scale=14,
                           linewidth=1.3, color="#222222")
ax.add_patch(v_arrow)

ax.text(6.75, 3.75, "Phase 1 — Secure Ingestion Pipeline (NFLIP / CSIC)",
        ha="center", va="center", fontsize=13, fontweight="bold")

fig.tight_layout()
OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT_PATH, dpi=300, bbox_inches="tight")
print(f"Saved: {OUT_PATH}")
