from backend.services import db
from backend.config.settings import azure_mode
from threading import Lock
from time import monotonic

_lock=Lock(); _cached=None; _time=0


def overview():
    global _cached,_time
    with _lock:
        if _cached is not None and monotonic()-_time<90: return _cached
        metrics=db.query('SELECT COUNT(*) AS sales_lines, COUNT(DISTINCT product) AS products, COUNT(DISTINCT category) AS categories, COUNT(DISTINCT region) AS territories, SUM(quantity) AS units, SUM(revenue) AS gross_revenue, AVG(revenue) AS avg_line_value, MIN(order_date) AS start_date, MAX(order_date) AS end_date FROM sales_analytics')[0]
        month="CONVERT(varchar(7), order_date, 120)" if azure_mode() else "substr(order_date,1,7)"
        top='TOP (10) ' if azure_mode() else ''; tail='' if azure_mode() else ' LIMIT 10'
        monthly=db.query(f'SELECT {month} AS month, SUM(revenue) AS revenue, SUM(quantity) AS units FROM sales_analytics GROUP BY {month} ORDER BY month')
        category=db.query('SELECT category, SUM(revenue) AS revenue FROM sales_analytics GROUP BY category ORDER BY revenue DESC')
        region=db.query('SELECT region, SUM(revenue) AS revenue FROM sales_analytics GROUP BY region ORDER BY revenue DESC')
        products=db.query(f'SELECT {top}product, SUM(revenue) AS revenue FROM sales_analytics GROUP BY product ORDER BY revenue DESC{tail}')
        _cached={'metrics':metrics,'monthly':monthly,'categories':category,'regions':region,'products':products,'mode':'azure' if azure_mode() else 'local'}; _time=monotonic()
        return _cached
