# Advanced BI Dashboard Build Guide: Supply Chain & Inventory Optimization

This guide outlines how to build an executive BI dashboard in Power BI or Tableau using the advanced `supply_chain.db` SQLite database.

## Prerequisites: The Star Schema
Unlike a basic flat-file dashboard, we have engineered a **Star Schema** data model to optimize performance and enable complex filtering.
1. Connect your BI tool to `supply_chain.db`.
2. Import all three tables: `fact_orders`, `dim_products`, and `dim_customers`.
3. Establish Relationships:
   - Link `fact_orders[customer_id]` to `dim_customers[customer_id]` (Many-to-1).
   - Link `fact_orders[product_name]` to `dim_products[product_name]` (Many-to-1).

---

## Page 1: Operations & Delivery KPIs

**Objective**: Monitor delivery performance and identify profitability leaks using our new time-series and financial features.

### 1. High-Level KPI Cards
**A. Late Delivery Rate**
* DAX: `Late Delivery Rate = SUM('fact_orders'[is_late]) / COUNTROWS('fact_orders')`

**B. Total Lost Revenue (from canceled/suspected fraud)**
* DAX: `Total Lost Revenue = CALCULATE(SUM('fact_orders'[sales]), 'fact_orders'[order_status] IN {"CANCELED", "SUSPECTED_FRAUD"})`

**C. Average Net Profit Margin**
* DAX: `Avg Profit Margin = AVERAGE('fact_orders'[net_profit_margin])`

### 2. Operations KPI View (Visualizations)
- **Seasonality of Late Deliveries (Line Chart)**:
  - Axis: `order_month` (from `fact_orders`)
  - Values: `Late Delivery Rate`
  - *Insight: Watch for spikes in late deliveries during specific months or weekends (`is_weekend` flag).*
- **Loss-Making Orders by Category (Bar Chart)**:
  - Axis: `category_name`
  - Values: Count of `fact_orders` where `is_loss_making == 1`.

---

## Page 2: Inventory Optimization (ABC & EOQ)

**Objective**: Leverage statistical modeling to identify high-priority inventory actions.

### 1. ABC Inventory Analysis (Donut Chart or Treemap)
This visual immediately tells executives which products drive the most revenue.
- Group By: `abc_class` (from `dim_products`)
- Values: Count of `product_name`
- *Insight: 80% of revenue usually comes from 'A' items. Ensure these items never stock out!*

### 2. The "Restock Action Matrix" (Table Matrix Visual)
Build a table with the following columns from the `dim_products` table:
- `product_name`
- `abc_class`
- `safety_stock` (now using a 95% Service Level Probabilistic Z-Score model)
- `eoq` (Economic Order Quantity)
- `reorder_point`
- `current_stock`

**Applying Conditional Formatting:**
Highlight rows in **RED** where an immediate restock action is needed.
- **Rule**: If `current_stock <= reorder_point`
- **Action**: When restocking, Procurement should order the exact quantity suggested by the `eoq` column to minimize holding/ordering costs.

### 3. Supporting Visualizations
- **Current Stock vs Reorder Point (Bullet Chart)**:
  - Filter: Only show `abc_class` = "A" (Protect the most valuable items first!)
  - Bar: `current_stock`
  - Target Marker: `reorder_point`
