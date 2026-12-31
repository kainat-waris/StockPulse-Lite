# StockPulse data dictionary
Source: StockPulse Lite / reports/data_dictionary.md
invoice_id identifies a sales or cancellation invoice. product_id identifies a normalized stock code. display_name is the most frequent paid-sale description for that code. quantity is signed; unit_price is GBP per unit. transaction_datetime is the recorded invoice time, customer_id is nullable, country is a standardized country or region. transaction_type separates merchandise sales and returns from other entries. line_revenue equals quantity times unit_price.

# KPI contract
Source: StockPulse Lite / reports/kpi_definitions.md
Gross sales includes positive paid merchandise lines only. Return value is the absolute signed value of negative merchandise cancellation lines. Net merchandise revenue equals gross sales minus return value; it excludes separately recorded shipping, discounts, fees and financial adjustments. Orders are distinct sales invoices. Average order value is gross sales divided by orders. Active customers are unique identified purchasers; repeat customers have at least two distinct sales invoices within the selected interval. Anonymous customers remain in revenue but not customer counts. Return value rate is return value divided by gross sales, not a cohort return probability.

# Constraints and watchlist
Source: StockPulse Lite / reports/kpi_definitions.md
Data covers 2009-12-01 through 2011-12-09. December 2011 is partial. Established products with at least 180 days of observed history qualify for a watchlist of no sale in 60 days or at least 50% net revenue decline between consecutive 90-day windows. This is a review signal, not proof of excess inventory or stockout. No cost, stock-on-hand, product category or profit data exists. Derived categories depend on descriptions.

# Forecasting
Source: StockPulse Lite / train_model.py and models/metrics.json
Linear Regression predicts next-month net merchandise revenue using lagged revenues, rolling prior three-month average and time indicators. Compare to last month's revenue. Chronological test covers the last four complete months. December 2011 is forecast from November and earlier, not treated as a complete outcome. The prior observed zero is recorded sales zero, not evidence stock was available.
