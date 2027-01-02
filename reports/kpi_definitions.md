# KPI contract
Apply date range inclusively to recorded transaction date, and optional exact standardized country filter.
- Gross sales: sum of gross_sales; merchandise only.
- Return value: sum of return_value; recorded cancellations and returns, not matched cohort.
- Net merchandise revenue: gross minus return value; excludes separate discounts, shipping, fees, adjustments.
- Orders: distinct invoice IDs among merchandise sales; fully reversed invoices still count as recorded sales invoices.
- Gross units: sum of positive merchandise quantities; net units include negative return quantities.
- Gross AOV: gross sales / orders; undefined when no orders.
- Active customers: distinct non-null purchaser IDs within selection.
- Repeat customers: identified customers with 2+ distinct sales invoices in selection; repeat rate divides by identified active customers.
- Return value rate: return value / gross sales; period aggregate, not cohort return probability.
- Product ranking: group by normalized product ID and sort by net merchandise revenue; quantity ranking uses gross units.
- Watchlist: at least 180 observed days since first sale, last two consecutive 90-day windows through latest complete date; flag no sale for >=60 days or at least 50% net revenue decline with prior positive revenue. May include discontinued / unavailable products; not inventory advice.
- Forecast: fixed historical December 2011 monthly estimate through November 2011. Compare linear model to naive previous month; residual error heuristic not guaranteed interval.
- Unknown country retained. Source lacks cost, source categories and inventory levels. No profit, stock turnover or sell-through calculations.
