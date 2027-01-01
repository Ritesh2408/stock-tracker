from datetime import date, timedelta

import pandas as pd

import analytics


def test_prepare_holdings_normalizes_currency_and_calculates_returns():
    rows = [{
        "id": 1, "category": "Global", "name": "US ETF",
        "invested_amount": 100, "current_value": 120, "currency": "USD",
        "fx_to_inr": 83, "units": 1, "purchase_date": None,
        "maturity_date": None, "annual_rate": None, "notes": "",
    }]
    df = analytics.prepare_holdings(rows)
    assert df.loc[0, "invested_inr"] == 8300
    assert df.loc[0, "current_inr"] == 9960
    assert df.loc[0, "absolute_return"] == 1660
    assert df.loc[0, "return_pct"] == 20


def test_annualized_return_uses_purchase_date():
    purchase = (date.today() - timedelta(days=365)).isoformat()
    rows = [{
        "id": 1, "category": "Stocks", "name": "Example",
        "invested_amount": 100, "current_value": 110, "currency": "INR",
        "fx_to_inr": 1, "units": 1, "purchase_date": purchase,
        "maturity_date": None, "annual_rate": None, "notes": "",
    }]
    df = analytics.prepare_holdings(rows)
    assert abs(df.loc[0, "annualized_pct"] - 10) < 0.01


def test_category_summary_returns_allocation():
    rows = [
        {"id": 1, "category": "Stocks", "name": "A", "invested_amount": 100,
         "current_value": 150, "currency": "INR", "fx_to_inr": 1,
         "units": None, "purchase_date": None, "maturity_date": None,
         "annual_rate": None, "notes": ""},
        {"id": 2, "category": "Bonds", "name": "B", "invested_amount": 100,
         "current_value": 50, "currency": "INR", "fx_to_inr": 1,
         "units": None, "purchase_date": None, "maturity_date": None,
         "annual_rate": None, "notes": ""},
    ]
    summary = analytics.category_summary(analytics.prepare_holdings(rows))
    assert summary.loc[summary["category"] == "Stocks", "return_pct"].iloc[0] == 50
    assert summary.loc[summary["category"] == "Bonds", "return_pct"].iloc[0] == -50
