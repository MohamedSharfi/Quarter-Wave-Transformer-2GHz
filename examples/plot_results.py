"""Redraw the two figures in docs/ from the data in data/.

Needs numpy and matplotlib:  python examples/plot_results.py
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle

ROOT = Path(__file__).resolve().parent.parent
PURPLE, GOLD, GREY, INK = "#6d28d9", "#e0a100", "#8b8b99", "#222222"


def layout(path):
    """Top view of the board. Widths are enlarged so that they can be seen."""
    zoom = 5
    parts = (("Input line", "50 Ω", 1.858, 22.94, "λ/4", PURPLE),
             ("Transformer", "70.71 Ω", 1.008, 23.51, "λ/4", GOLD),
             ("Load line", "100 Ω", 0.458, 48.17, "λ/2", PURPLE))
    total = sum(p[3] for p in parts)
    fig, ax = plt.subplots(figsize=(10, 3.5))
    ax.add_patch(Rectangle((0, -11), total, 22, fc="#f4f1fb", ec="#c9bfe6"))
    x = 0
    for name, z, width, length, part, colour in parts:
        ax.add_patch(Rectangle((x, -width * zoom / 2), length, width * zoom, fc=colour, ec="none"))
        mid = x + length / 2
        ax.text(mid, 7.7, name, ha="center", weight="bold", size=11, color=INK)
        ax.text(mid, 5.4, z, ha="center", size=10, color=INK)
        ax.text(mid, -8.6, f"{width:.3f} mm wide", ha="center", size=9.5, color=INK)
        ax.annotate("", (x, -13), (x + length, -13), arrowprops=dict(arrowstyle="<->", color=INK, lw=1))
        ax.text(mid, -16.2, f"{length:.2f} mm ({part})", ha="center", size=9.5, color=INK)
        x += length
    for at, text, side in ((0, "Source\n50 Ω", -1), (total, "Load\n100 Ω", 1)):
        ax.plot([at, at + side * 3], [0, 0], color=INK, lw=1.4)
        ax.plot(at + side * 3.6, 0, "o", mfc="white", mec=INK, ms=7)
        ax.text(at + side * 8.6, 0, text, ha="center", va="center", size=10, color=INK)
    ax.set(xlim=(-14, total + 14), ylim=(-18, 12.5))
    ax.axis("off")
    fig.savefig(path, dpi=160, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def reflection(path):
    ads = np.genfromtxt(ROOT / "data" / "ads_s11.csv", delimiter=",", names=True)
    cst = np.genfromtxt(ROOT / "data" / "cst_matched.csv", delimiter=",", names=True)
    fig, ax = plt.subplots(figsize=(9, 4.6))
    ax.plot(ads["freq_GHz"], ads["S11_without_dB"], color=GOLD, lw=2.5, label="Without transformer (ADS)")
    ax.plot(2, -9.28, "D", color=GOLD, mec=INK, ms=7, label="Without transformer (CST, 2 GHz)")
    ax.plot(ads["freq_GHz"], ads["S11_with_dB"], color=PURPLE, lw=2.5, label="With transformer (ADS)")
    ax.plot(cst["freq_GHz"], cst["S11_dB"], color=PURPLE, lw=2, ls="--", label="With transformer (CST)")
    ax.axhline(-20, color=GREY, lw=1, ls=":")
    ax.text(2.99, -22.6, "-20 dB: 1% of the power reflected", ha="right", size=9, color="#555")
    ax.set(xlim=(1, 3), ylim=(-60, 0), xlabel="Frequency (GHz)", ylabel="S11 (dB)")
    ax.grid(alpha=0.25)
    ax.legend(loc="lower left", fontsize=9)
    fig.savefig(path, dpi=160, bbox_inches="tight", facecolor="white")
    plt.close(fig)

    for name, data, column in (("ADS", ads, "S11_with_dB"), ("CST", cst, "S11_dB")):
        inside = data["freq_GHz"][data[column] <= -20]
        print(f"{name}: S11 below -20 dB from {inside.min():.2f} to {inside.max():.2f} GHz")


if __name__ == "__main__":
    (ROOT / "docs").mkdir(exist_ok=True)
    layout(ROOT / "docs" / "layout.png")
    reflection(ROOT / "docs" / "reflection.png")
