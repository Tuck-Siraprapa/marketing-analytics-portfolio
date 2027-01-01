"""Rebuild the two nonclinical, deterministic signal fixtures."""

from math import sin, tau
from pathlib import Path

for mode in ["steady", "burst"]:
    with Path("samples", mode + ".csv").open("w", newline="") as out:
        out.write("ms,A,B,C\n")
        for n in range(1000):
            t = n / 100
            scale = 2 if mode == "burst" and 1 <= t < 2 else 1
            values = [
                scale * (12 * sin(tau * f * t) + 4 * sin(37 * t + i)) + 3 * sin(11 * t)
                for i, f in enumerate([5, 9, 13])
            ]
            out.write(str(n * 10) + "," + ",".join(f"{v:.3f}" for v in values) + "\n")
