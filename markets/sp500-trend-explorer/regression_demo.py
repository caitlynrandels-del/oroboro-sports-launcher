"""Compare regression lines on S&P 500 year-end closes.

Shows that fitting price-from-year and year-from-price (what happens when
Excel's axes get swapped after a transpose) gives two different lines, and
fits an exponential trend for projections.

Usage:  python regression_demo.py [start_year] [end_year] [years_ahead]
Needs:  numpy, pandas, matplotlib (all included with Anaconda)
"""
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

df = pd.read_csv(Path(__file__).with_name("sp500_year_end.csv"))

start = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
end = int(sys.argv[2]) if len(sys.argv) > 2 else 2024
ahead = int(sys.argv[3]) if len(sys.argv) > 3 else 5

w = df[(df.year >= start) & (df.year <= end)]
x, y = w.year.to_numpy(float), w.close.to_numpy(float)

# Price from year (Excel's normal trendline)
b_yx, a_yx = np.polyfit(x, y, 1)
# Year from price (axes swapped), re-expressed as price-per-year
b_xy, _ = np.polyfit(y, x, 1)
slope_swapped = 1 / b_xy
r2 = np.corrcoef(x, y)[0, 1] ** 2

# Exponential fit: log(price) = a + b*year
b_exp, a_exp = np.polyfit(x, np.log(y), 1)

target = end + ahead
print(f"Window {start}-{end}, R^2 = {r2:.3f}")
print(f"  Price-from-year slope:  {b_yx:,.1f} pts/yr")
print(f"  Year-from-price slope:  {slope_swapped:,.1f} pts/yr (after swapping back)")
print(f"  Exponential growth:     {(np.exp(b_exp) - 1) * 100:.1f}%/yr")
print(f"  Linear projection {target}:      {a_yx + b_yx * target:,.0f}")
print(f"  Exponential projection {target}: {np.exp(a_exp + b_exp * target):,.0f}")
print("Illustration only, not a forecast.")

xs = np.arange(start, target + 1)
plt.scatter(x, y, color="black", s=14, label="Year-end close")
plt.plot(xs, a_yx + b_yx * xs, label="Linear (price from year)")
mx, my = x.mean(), y.mean()
plt.plot(xs, my + slope_swapped * (xs - mx), "--", label="Linear (year from price)")
plt.plot(xs, np.exp(a_exp + b_exp * xs), ":", label="Exponential")
plt.axvline(end, color="gray", lw=0.8)
plt.title(f"S&P 500 {start}-{end}, projected to {target}")
plt.xlabel("Year")
plt.ylabel("Index level")
plt.legend()
plt.tight_layout()
plt.show()
