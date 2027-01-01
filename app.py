from datetime import date

import pandas as pd
import plotly.express as px
import streamlit as st

import analytics
import db


CATEGORIES = ["Stocks", "Commodities", "Mutual Funds", "Global", "Bonds", "FD/RD"]
st.set_page_config(page_title="Portfolio Tracker", page_icon="📈", layout="wide")
db.initialize()


def money(value):
    return f"₹{value:,.2f}"


def pct(value):
    return f"{value:,.2f}%"


def holding_form(key, category, defaults=None):
    d = defaults or {}
    name = st.text_input("Holding name / symbol", d.get("name", ""), key=f"{key}_name")
    c1, c2 = st.columns(2)
    invested = c1.number_input(
        "Invested amount (USD)" if category == "Global" else "Invested amount (INR)",
        min_value=0.0, step=1000.0,
        value=float(d.get("invested_amount", 0.0)), key=f"{key}_invested",
    )
    current = c2.number_input(
        "Current value (USD)" if category == "Global" else "Current value (INR)",
        min_value=0.0, step=1000.0,
        value=float(d.get("current_value", 0.0)), key=f"{key}_current",
    )
    if category == "Global":
        currency = "USD"
        st.caption("Global holdings are entered in USD.")
        fx = st.number_input(
            "Manual USD to INR rate", min_value=0.0001, step=0.01,
            value=float(d.get("fx_to_inr", 1.0)),
            help="Enter how many INR equal 1 USD. This rate is never fetched automatically.",
            key=f"{key}_fx",
        )
    else:
        currency = "INR"
        st.caption(f"{category} holdings are entered in INR.")
        fx = 1.0
    c1, c2 = st.columns(2)
    units = c1.number_input(
        "Units (optional)", min_value=0.0, step=1.0,
        value=float(d.get("units") or 0.0), key=f"{key}_units",
    )
    rate = c2.number_input(
        "Annual interest/coupon rate % (optional)", min_value=0.0, step=0.1,
        value=float(d.get("annual_rate") or 0.0), key=f"{key}_rate",
    )
    c1, c2 = st.columns(2)
    purchase = c1.date_input(
        "Purchase / investment date (optional)",
        value=pd.to_datetime(d.get("purchase_date")).date()
        if d.get("purchase_date") else None,
        key=f"{key}_purchase",
    )
    maturity = c2.date_input(
        "Maturity date (optional)",
        value=pd.to_datetime(d.get("maturity_date")).date()
        if d.get("maturity_date") else None,
        key=f"{key}_maturity",
    )
    notes = st.text_area("Notes", d.get("notes", ""), key=f"{key}_notes")
    return {
        "category": category, "name": name.strip(), "invested_amount": invested,
        "current_value": current, "currency": currency, "fx_to_inr": fx,
        "units": units or None, "purchase_date": purchase.isoformat() if purchase else None,
        "maturity_date": maturity.isoformat() if maturity else None,
        "annual_rate": rate or None, "notes": notes.strip(),
    }


with st.sidebar:
    st.title("Portfolio Tracker")
    page = st.radio("Navigate", ["Dashboard", "Add Holding", "Edit / Delete", "Portfolio Table", "Insights"])
    st.caption("Manual-entry tracker. Update current values and FX rates regularly.")

rows = db.fetch_holdings()
df = analytics.prepare_holdings(rows)

if page == "Dashboard":
    st.title("Portfolio Dashboard")
    if df.empty:
        st.info("Add your first holding to start tracking your portfolio.")
        st.stop()
    metrics = analytics.portfolio_metrics(df)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total invested", money(metrics["invested"]))
    c2.metric("Current value", money(metrics["current"]))
    c3.metric("Absolute return", money(metrics["absolute"]), pct(metrics["return_pct"]))
    c4.metric("Diversification score", pct(metrics["diversification_score"]))
    st.divider()
    left, right = st.columns([1.35, 1])
    category_df = analytics.category_summary(df)
    with left:
        st.subheader("Current allocation")
        fig = px.pie(category_df, values="current_inr", names="category", hole=0.42)
        fig.update_traces(textposition="inside", textinfo="percent+label")
        st.plotly_chart(fig, use_container_width=True)
    with right:
        st.subheader("Category performance")
        display = category_df[["category", "invested_inr", "current_inr", "absolute_return", "return_pct", "allocation_pct"]]
        display.columns = ["Category", "Invested ₹", "Current ₹", "Return ₹", "Return %", "Allocation %"]
        st.dataframe(display.style.format({
            "Invested ₹": "₹{:,.2f}", "Current ₹": "₹{:,.2f}",
            "Return ₹": "₹{:,.2f}", "Return %": "{:,.2f}%",
            "Allocation %": "{:,.2f}%"
        }), hide_index=True, use_container_width=True)
    st.subheader("Top holdings")
    top = df.nlargest(5, "current_inr")[["name", "category", "current_inr", "absolute_return", "return_pct", "allocation_pct"]]
    top.columns = ["Holding", "Category", "Current ₹", "Return ₹", "Return %", "Allocation %"]
    st.dataframe(top.style.format({
        "Current ₹": "₹{:,.2f}", "Return ₹": "₹{:,.2f}",
        "Return %": "{:,.2f}%", "Allocation %": "{:,.2f}%"
    }), hide_index=True, use_container_width=True)

elif page == "Add Holding":
    st.title("Add Holding")
    category = st.selectbox(
        "Category", CATEGORIES, index=0, key="add_category_v3",
    )
    with st.form("add_holding", clear_on_submit=True):
        data = holding_form("add", category)
        submitted = st.form_submit_button("Add holding", type="primary")
    if submitted:
        if not data["name"]:
            st.error("Holding name / symbol is required.")
        elif data["invested_amount"] <= 0:
            st.error("Invested amount must be greater than zero.")
        else:
            db.add_holding(data)
            st.success(f"Added {data['name']}.")
            st.rerun()

elif page == "Edit / Delete":
    st.title("Edit / Delete Holding")
    if df.empty:
        st.info("No holdings to edit.")
        st.stop()
    options = {f"{row['category']} · {row['name']} (ID {row['id']})": row["id"] for row in rows}
    selected = st.selectbox("Choose holding", list(options))
    holding_id = options[selected]
    defaults = next(row for row in rows if row["id"] == holding_id)
    category = st.selectbox(
        "Category", CATEGORIES,
        index=CATEGORIES.index(defaults.get("category", "Stocks")),
        key=f"edit_category_{holding_id}_v3",
    )
    with st.form("edit_holding"):
        data = holding_form("edit", category, defaults)
        updated = st.form_submit_button("Save changes", type="primary")
    if updated:
        if not data["name"]:
            st.error("Holding name / symbol is required.")
        elif data["invested_amount"] <= 0:
            st.error("Invested amount must be greater than zero.")
        else:
            db.update_holding(holding_id, data)
            st.success("Holding updated.")
            st.rerun()
    st.divider()
    confirm = st.checkbox("Confirm deletion")
    if st.button("Delete selected holding", disabled=not confirm, type="secondary"):
        db.delete_holding(holding_id)
        st.success("Holding deleted.")
        st.rerun()

elif page == "Portfolio Table":
    st.title("Portfolio Table")
    if df.empty:
        st.info("No holdings yet.")
        st.stop()
    category_filter = st.multiselect("Filter categories", CATEGORIES, default=CATEGORIES)
    filtered = df[df["category"].isin(category_filter)].copy()
    table = filtered[[
        "category", "name", "invested_amount", "current_value", "currency",
        "fx_to_inr", "invested_inr", "current_inr", "absolute_return",
        "return_pct", "annualized_pct", "allocation_pct", "units",
        "purchase_date", "maturity_date", "annual_rate", "notes",
    ]]
    table.columns = [
        "Category", "Holding", "Invested", "Current", "Currency", "FX to INR",
        "Invested ₹", "Current ₹", "Return ₹", "Return %", "Annualized %",
        "Allocation %", "Units", "Purchase date", "Maturity date",
        "Annual rate %", "Notes",
    ]
    st.dataframe(table, hide_index=True, use_container_width=True)
    csv = table.to_csv(index=False).encode("utf-8")
    st.download_button("Download CSV", csv, "portfolio.csv", "text/csv")

elif page == "Insights":
    st.title("Portfolio Insights")
    if df.empty:
        st.info("Add holdings to generate insights.")
        st.stop()
    metrics = analytics.portfolio_metrics(df)
    category_df = analytics.category_summary(df)
    st.subheader("Concentration & diversification")
    c1, c2, c3 = st.columns(3)
    c1.metric("Largest holding", pct(metrics["top_holding_pct"]))
    c2.metric("Largest category", pct(category_df["allocation_pct"].max()))
    c3.metric("Diversification score", pct(metrics["diversification_score"]))
    st.caption("Diversification score is 100 for a perfectly equal portfolio and approaches 0 for one dominant holding.")
    st.subheader("Attention flags")
    flags = []
    if metrics["top_holding_pct"] > 25:
        flags.append(f"One holding is {metrics['top_holding_pct']:.1f}% of your portfolio. Consider reducing concentration.")
    if category_df["allocation_pct"].max() > 50:
        row = category_df.loc[category_df["allocation_pct"].idxmax()]
        flags.append(f"{row['category']} is {row['allocation_pct']:.1f}% of your portfolio.")
    if (df["absolute_return"] < 0).any():
        loss_count = int((df["absolute_return"] < 0).sum())
        flags.append(f"{loss_count} holding(s) are currently below invested value.")
    if df["purchase_date"].isna().any():
        flags.append("Some holdings have no purchase date, so annualized return is unavailable for them.")
    if not flags:
        flags.append("No major concentration or loss flags detected.")
    for flag in flags:
        st.warning(flag)
    st.subheader("Best and worst performers")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Highest return %**")
        best = df.nlargest(5, "return_pct")[["name", "category", "return_pct", "absolute_return"]]
        st.dataframe(best, hide_index=True, use_container_width=True)
    with c2:
        st.markdown("**Lowest return %**")
        worst = df.nsmallest(5, "return_pct")[["name", "category", "return_pct", "absolute_return"]]
        st.dataframe(worst, hide_index=True, use_container_width=True)
    st.subheader("FD / RD and Bond maturity")
    fixed = df[df["category"].isin(["FD/RD", "Bonds"]) & df["maturity_date"].notna()]
    if fixed.empty:
        st.caption("Add maturity dates to Bonds or FD/RD holdings to see them here.")
    else:
        fixed["days_to_maturity"] = (fixed["maturity_date"] - pd.Timestamp(date.today())).dt.days
        st.dataframe(fixed[["name", "category", "maturity_date", "days_to_maturity", "annual_rate", "current_inr"]], hide_index=True)
