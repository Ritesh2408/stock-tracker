# Portfolio Tracker

A Streamlit portfolio tracker for Stocks, Commodities, Mutual Funds, Global holdings,
Bonds, and FD/RD.

## Run

```bash
python3 -m pip install -r requirements.txt
python3 -m streamlit run app.py
```

The app stores holdings in `portfolio.db` beside the Python files. It is a manual-entry
tracker; update current values and FX rates yourself. Global holdings are entered in
USD and use the manual `USD to INR rate` you provide. Every other category is entered
in INR and uses a 1.0 conversion rate. No exchange rate is fetched automatically.

## Analysis

- Invested, current value, absolute return, and percentage return
- Category allocation and category-level returns
- Top holdings and best/worst performers
- Annualized return when a purchase date is present
- Diversification score and concentration flags
- FD/RD and Bond maturity dates
- CSV export
