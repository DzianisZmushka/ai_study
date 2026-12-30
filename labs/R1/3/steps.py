"""Which step to take when a derivative is measured. f(x) = x**3 at x = 2, the exact answer is 12.

Usage: uv run python R1/3/steps.py
"""
import numpy as np

for kind in (np.float64, np.float32):
    print(f"\n{kind.__name__}\n   step     one side      two sides")
    for power in (1, 2, 3, 5, 7, 9, 12, 16):
        x, h = kind(2), kind(10.0**-power)
        one, two = ((x + h) ** 3 - x**3) / h, ((x + h) ** 3 - (x - h) ** 3) / (2 * h)
        print(f"  1e-{power:02}  {one:<12.7f}  {two:<12.7f}")
