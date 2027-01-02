"""Create reproducible EDA figures, summary and exports."""
from pathlib import Path
import json
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
from backend.analytics import filter_data,overview,trends,products,countries,customers,watchlist,order_value_distribution,load_data
ROOT=Path(__file__).resolve().parent
REPORTS=ROOT/"reports"
def run_eda():
    df=filter_data()
    t=trends(df);p=products(df);c=countries(df);u=customers(df);w=watchlist(df)
    for name,frame in [("monthly_trends",t),("product_performance",p),("country_performance",c),("customer_performance",u),("watchlist",w),("order_value_distribution",order_value_distribution(df))]:
        frame.to_csv(REPORTS/(name+".csv"),index=False)
    sns.set_theme(style="whitegrid")
    fig,axes=plt.subplots(2,1,figsize=(13,8))
    sns.lineplot(data=t,x="year_month",y="net_revenue",marker="o",ax=axes[0],color="#087f8c")
    sns.barplot(data=t,x="year_month",y="orders",ax=axes[1],color="#087f8c")
    for ax,title in zip(axes,["Monthly net merchandise revenue (GBP)","Monthly sales invoices"]):
        ax.set_title(title+" — Dec 2011 partial")
        ax.tick_params(axis="x",rotation=60)
        ax.set_xlabel("")
    fig.tight_layout();fig.savefig(REPORTS/"monthly_trends.png",dpi=130);plt.close(fig)
    fig,axes=plt.subplots(1,2,figsize=(15,6))
    sns.barplot(data=p.head(10),y="product_name",x="net_revenue",ax=axes[0],color="#087f8c")
    sns.barplot(data=c.head(10),y="country",x="net_revenue",ax=axes[1],color="#087f8c")
    axes[0].set_title("Top products by net merchandise revenue")
    axes[1].set_title("Top markets by net merchandise revenue")
    fig.tight_layout();fig.savefig(REPORTS/"rankings.png",dpi=130);plt.close(fig)
    fig,ax=plt.subplots(figsize=(8,4))
    counts=order_value_distribution(df)
    sns.barplot(data=counts,x="range",y="orders",ax=ax,color="#087f8c")
    ax.set_title("Distribution of gross sales invoice value");ax.set_xlabel("Invoice gross merchandise value (GBP)")
    fig.tight_layout();fig.savefig(REPORTS/"order_value.png",dpi=130);plt.close(fig)
    # Categories are derived, never source-provided. Keyword priority is explicit.
    category_rules=[("Seasonal",r"CHRISTMAS|XMAS"),("Lighting",r"LIGHT|LANTERN|CANDLE"),("Kitchenware",r"MUG|CUP|PLATE|BOWL"),("Bags",r"BAG|PURSE"),("Toys and games",r"TOY|PUZZLE|GAME")]
    p["derived_category"]="Other / unclassified"
    for label,pattern in category_rules:
        p.loc[p.derived_category.eq("Other / unclassified") & p.product_name.str.contains(pattern,case=False,na=False),"derived_category"]=label
    cat=p.groupby("derived_category")[["net_revenue","units_sold"]].sum().sort_values("net_revenue",ascending=False)
    cat.to_csv(REPORTS/"derived_categories.csv")
    complete=t[~t.partial_month]
    best=complete.loc[complete.net_revenue.idxmax()]
    o=overview(df)
    top_share=100*p.head(10).net_revenue.sum()/o["net_revenue"]
    report=f"""# Product performance and business findings
Period: 2009-12-01 to 2011-12-09. GBP. December 2011 is partial.
- Gross merchandise sales: £{o['gross_sales']:,.2f}; return value £{o['return_value']:,.2f}; net merchandise revenue £{o['net_revenue']:,.2f}.
- {o['orders']:,} sales invoices; average order value £{o['aov']:,.2f}. {o['active_customers']:,} identified purchasers, {o['repeat_customers']:,} repeat purchasers ({o['repeat_rate']}%). Anonymous purchase lines remain in sales.
- Highest complete net revenue month: {best.year_month}, £{best.net_revenue:,.2f}. Do not infer long-term seasonality from two years alone.
- Highest net-revenue product: {p.iloc[0].product_name} ({p.iloc[0].product_id}), £{p.iloc[0].net_revenue:,.2f}. Top 10 products account for {top_share:.2f}% of net merchandise revenue.
- Highest units-sold product: {p.sort_values('units_sold',ascending=False).iloc[0].product_name}.
- Largest market: {c.iloc[0].country} (£{c.iloc[0].net_revenue:,.2f}, {100*c.iloc[0].net_revenue/o['net_revenue']:.2f}%).
- Watchlist: {len(w):,} established products triggered a review condition as at 2011-11-30. Review actual inventory, assortment, promotions and returns before taking action.
- Extreme orders: possible reversals are recorded in possible_extreme_reversals.csv. No outliers automatically removed.
- Categories are keyword-derived; see derived_categories.csv. No source category, cost, stock-on-hand or profit fields.
- Evidence: monthly_trends.csv, product_performance.csv, country_performance.csv, customer_performance.csv, watchlist.csv, cleaning_summary.json.
"""
    (REPORTS/"product_performance_report.md").write_text(report)
    print(report)
if __name__=="__main__":run_eda()
