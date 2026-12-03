# S&P 500 trend explorer

An interactive look at how "line of best fit" choices change what a stock chart seems to say.

- **index.html**: open it in any browser. Zoom into a range of years, and linear and exponential trend lines are refit and projected forward. It also has oscilloscope and kaleidoscope views.
- **regression_demo.py**: Python version. It also shows that swapping the axes (as can happen after transposing data in Excel) gives a different regression line.
- **sp500_year_end.csv**: S&P 500 year-end closing levels, 2000–2024.

## Run it

```bash
# Interactive page: just open index.html, or publish with GitHub Pages
python regression_demo.py              # full 2000–2024 window, 5 years ahead
python regression_demo.py 2009 2021 5  # zoom into the post-2008 bull run
```

## Key ideas

1. A least-squares trendline minimizes **vertical** errors. Fitting y-from-x and x-from-y gives different lines unless the data is perfectly linear (R² = 1).
2. Stock indexes compound, so an exponential fit (or a log-scale axis) usually tracks long periods better than a straight line.
3. The projection depends heavily on which window you pick. This is trend extrapolation, **not a forecast** and not financial advice.

## Data

Year-end closing levels of the S&P 500, which are widely published public figures. Verify them against [FRED series SP500](https://fred.stlouisfed.org/series/SP500) or S&P Dow Jones Indices before relying on them. S&P 500 is a trademark of S&P Dow Jones Indices LLC; this project isn't affiliated with or endorsed by them.
