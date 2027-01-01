from datetime import date

import pandas as pd


def prepare_holdings(rows):
    if not rows:
        return pd.DataFrame()
    df = pd.DataFrame(rows)
    df["invested_inr"] = df["invested_amount"] * df["fx_to_inr"]
    df["current_inr"] = df["current_value"] * df["fx_to_inr"]
    df["absolute_return"] = df["current_inr"] - df["invested_inr"]
    df["return_pct"] = df["absolute_return"] / df["invested_inr"].replace(0, pd.NA) * 100
    df["allocation_pct"] = df["current_inr"] / df["current_inr"].sum() * 100
    df["purchase_date"] = pd.to_datetime(df["purchase_date"], errors="coerce")
    today = pd.Timestamp(date.today())
    days = (today - df["purchase_date"]).dt.days
    ratio = df["current_inr"] / df["invested_inr"].replace(0, pd.NA)
    df["annualized_pct"] = (ratio.pow(365 / days) - 1) * 100
    df.loc[(days <= 0) | (ratio <= 0), "annualized_pct"] = pd.NA
    return df


def portfolio_metrics(df):
    if df.empty:
        return {
            "invested": 0.0, "current": 0.0, "absolute": 0.0,
            "return_pct": 0.0, "profit_count": 0, "loss_count": 0,
            "top_holding_pct": 0.0, "diversification_score": 0.0,
        }
    invested = df["invested_inr"].sum()
    current = df["current_inr"].sum()
    absolute = current - invested
    return {
        "invested": invested,
        "current": current,
        "absolute": absolute,
        "return_pct": absolute / invested * 100 if invested else 0.0,
        "profit_count": int((df["absolute_return"] > 0).sum()),
        "loss_count": int((df["absolute_return"] < 0).sum()),
        "top_holding_pct": df["allocation_pct"].max(),
        "diversification_score": 100 * (1 - (df["allocation_pct"] / 100).pow(2).sum()),
    }


def category_summary(df):
    if df.empty:
        return pd.DataFrame()
    summary = df.groupby("category", sort=False).agg(
        invested_inr=("invested_inr", "sum"),
        current_inr=("current_inr", "sum"),
        holdings=("id", "count"),
    ).reset_index()
    summary["absolute_return"] = summary["current_inr"] - summary["invested_inr"]
    summary["return_pct"] = summary["absolute_return"] / summary["invested_inr"].replace(0, pd.NA) * 100
    summary["allocation_pct"] = summary["current_inr"] / summary["current_inr"].sum() * 100
    return summary.sort_values("current_inr", ascending=False)
