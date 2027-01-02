"""Simple Pandas functions; shared by API, notebook and assistant."""
from pathlib import Path
from functools import lru_cache
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
@lru_cache(maxsize=1)
def load_data():
    columns = ["invoice_id","product_id","display_name","quantity","unit_price","customer_id","transaction_datetime","country","transaction_type","gross_sales","return_value","net_revenue","year_month","is_incomplete_month"]
    return pd.read_parquet(ROOT/"dataset/cleaned/transactions.parquet",columns=columns)

def records(frame):
    # Converts Pandas and NumPy values to plain JSON-safe Python values.
    return __import__("json").loads(frame.to_json(orient="records",date_format="iso"))

def filter_data(start=None,end=None,country=None):
    df = load_data()
    mask = df.transaction_type.isin(["merchandise_sale","merchandise_return"])
    if start: mask &= df.transaction_datetime >= pd.Timestamp(start)
    if end: mask &= df.transaction_datetime < pd.Timestamp(end)+pd.Timedelta(days=1)
    if country: mask &= df.country.eq(country)
    return df[mask]

def overview(df):
    sales = df[df.transaction_type.eq("merchandise_sale")]
    orders = sales.invoice_id.nunique()
    gross = float(df.gross_sales.sum())
    returns = float(df.return_value.sum())
    customer_orders = sales.dropna(subset=["customer_id"]).groupby("customer_id").invoice_id.nunique()
    customers = len(customer_orders)
    repeat = int((customer_orders>=2).sum())
    return {"gross_sales":round(gross,2),"return_value":round(returns,2),
            "net_revenue":round(gross-returns,2),"orders":int(orders),
            "units_sold":int(sales.quantity.sum()),"net_units":int(df.quantity.sum()),
            "aov":round(gross/orders,2) if orders else None,
            "active_customers":customers,"repeat_customers":repeat,
            "repeat_rate":round(100*repeat/customers,2) if customers else None,
            "return_rate":round(100*returns/gross,2) if gross else None,
            "identified_sales_share":round(100*sales.loc[sales.customer_id.notna(),"gross_sales"].sum()/gross,2) if gross else None}

def trends(df):
    amounts = df.groupby("year_month")[["gross_sales","return_value","net_revenue"]].sum()
    orders = df[df.transaction_type.eq("merchandise_sale")].groupby("year_month").invoice_id.nunique().rename("orders")
    out = amounts.join(orders).fillna(0).reset_index()
    out["aov"] = out.gross_sales.div(out.orders.replace(0,np.nan))
    out["partial_month"] = out.year_month.eq("2011-12")
    return out.round(2)

def products(df):
    out = df.groupby("product_id").agg(product_name=("display_name","first"),gross_sales=("gross_sales","sum"),return_value=("return_value","sum"),net_revenue=("net_revenue","sum"),net_units=("quantity","sum"))
    units = df[df.transaction_type.eq("merchandise_sale")].groupby("product_id").quantity.sum().rename("units_sold")
    out = out.join(units).fillna({"units_sold":0}).reset_index()
    out["return_rate"] = out.return_value.div(out.gross_sales.replace(0,np.nan))*100
    return out.sort_values("net_revenue",ascending=False).round(2)

def countries(df):
    out = df.groupby("country")[["gross_sales","return_value","net_revenue"]].sum()
    orders = df[df.transaction_type.eq("merchandise_sale")].groupby("country").invoice_id.nunique().rename("orders")
    return out.join(orders).fillna(0).reset_index().sort_values("net_revenue",ascending=False).round(2)

def customers(df):
    sales = df[df.transaction_type.eq("merchandise_sale") & df.customer_id.notna()]
    out = sales.groupby("customer_id").agg(orders=("invoice_id","nunique"),gross_sales=("gross_sales","sum"))
    out["aov"] = out.gross_sales/out.orders
    out["repeat"] = out.orders>=2
    return out.reset_index().sort_values("gross_sales",ascending=False).round(2)

def order_value_distribution(df):
    orders = df[df.transaction_type.eq("merchandise_sale")].groupby("invoice_id").gross_sales.sum()
    bins = [0,25,50,100,250,500,1000,float("inf")]
    labels = ["0–25","25–50","50–100","100–250","250–500","500–1000","1000+"]
    return pd.cut(orders,bins=bins,labels=labels,include_lowest=True).value_counts(sort=False).rename_axis("range").reset_index(name="orders")

def watchlist(df, end=None):
    # Fixed relative to selected end; never uses future records.
    if df.empty: return pd.DataFrame(columns=["product_id","product_name","recent_revenue","prior_revenue","days_since_sale","reason"])
    last = min(pd.Timestamp(end) if end else df.transaction_datetime.max().normalize(),pd.Timestamp("2011-11-30"))
    history = df[df.transaction_datetime < last+pd.Timedelta(days=1)]
    sales = history[history.transaction_type.eq("merchandise_sale")]
    dates = sales.groupby("product_id").transaction_datetime.agg(first="min",last="max")
    dates = dates[dates["first"]<=last-pd.Timedelta(days=179)].copy()
    recent_start = last-pd.Timedelta(days=89)
    prior_start = last-pd.Timedelta(days=179)
    recent = history[history.transaction_datetime>=recent_start].groupby("product_id").net_revenue.sum()
    prior = history[(history.transaction_datetime>=prior_start)&(history.transaction_datetime<recent_start)].groupby("product_id").net_revenue.sum()
    dates["recent_revenue"] = recent
    dates["prior_revenue"] = prior
    dates[["recent_revenue","prior_revenue"]] = dates[["recent_revenue","prior_revenue"]].fillna(0)
    dates["days_since_sale"] = (last-dates["last"].dt.normalize()).dt.days
    dates["product_name"] = history.groupby("product_id").display_name.first()
    dates["reason"] = np.select([dates.days_since_sale>=60,(dates.prior_revenue>0)&(dates.recent_revenue<=.5*dates.prior_revenue)],["No sale for 60+ days","Revenue fell at least 50%"],default="")
    return dates[dates.reason!=""].reset_index()[["product_id","product_name","recent_revenue","prior_revenue","days_since_sale","reason"]].sort_values("recent_revenue").round(2)
