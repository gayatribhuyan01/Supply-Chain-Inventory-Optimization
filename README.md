# Supply Chain & Inventory Optimization Pipeline 🚀

![Supply Chain Data](https://img.shields.io/badge/Domain-Supply_Chain_Analytics-blue.svg)
![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)
![Pandas](https://img.shields.io/badge/Pandas-Data_Processing-lightgrey.svg)
![SQLite](https://img.shields.io/badge/SQLite-Star_Schema-green.svg)

## 📋 Executive Summary
This project demonstrates an advanced, enterprise-grade data engineering and analytics solution designed to optimize supply chain operations and prevent stockouts. Utilizing the Kaggle DataCo Smart Supply Chain Dataset, a robust Python pipeline was built to clean raw transactional data, engineer advanced time-series and financial features, and calculate critical probabilistic inventory metrics.

Unlike basic arithmetic models, this project employs industry-standard statistical methodologies including **Probabilistic Safety Stock (95% Service Level)**, **Economic Order Quantity (EOQ)**, and **ABC Inventory Classification**. The final output is staged in a production-ready **Star Schema** SQLite database (`fact` and `dim` tables), designed specifically to power executive BI dashboards for high-performance operational monitoring.

This project bridges the gap between raw, messy transactional data and sophisticated, mathematically-backed business intelligence.

## 🛠️ Tech Stack
- **Data Processing & Feature Engineering**: Python, Pandas, NumPy
- **Statistical Modeling**: Z-Scores, Standard Deviations, Pareto Principle (ABC)
- **Database Architecture**: SQLite (`sqlite3`), Star Schema Design
- **BI / Data Visualization (Target)**: Power BI / Tableau

## 📂 Project Structure
1. `data_pipeline.py`: Simulates an enterprise ETL process. Standardizes schemas, handles datetime conversions, and engineers complex time-series (`is_weekend`, `order_month`) and profitability (`net_profit_margin`, `is_loss_making`) variables.
2. `inventory_optimization.py`: The statistical analytics engine. Calculates demand/lead time variances, applies the probabilistic safety stock formula, executes ABC classification, and derives the EOQ. Exports the final data model as a Star Schema.
3. `BI_Dashboard_Guide.md`: Comprehensive guide to constructing the Operations & Inventory Dashboard utilizing the Star Schema connections.
4. `supply_chain.db`: The final output SQLite database containing `fact_orders`, `dim_products`, and `dim_customers`.

## 💡 Key Business Insights Discovered
By running this statistical analysis on the DataCo dataset, several critical operational insights were uncovered:

1. **ABC Classification Validation (The Pareto Principle):**
   The automated ABC classification successfully grouped the catalog, revealing that a tiny fraction of 'Class A' products drove over 80% of total gross revenue. This allows procurement to dedicate strict safety stock monitoring directly to these high-value items, rather than treating all inventory equally.
2. **Probabilistic Vulnerability Detection:**
   By upgrading from basic averages to a 95% Service Level statistical model (incorporating both demand standard deviation and lead time variance), we found that previous safety stock levels were drastically under-estimating risk for products with highly volatile shipping delays.
3. **Actionable Restock Matrix via EOQ:**
   The combination of dynamic Reorder Points (ROP) and Economic Order Quantity (EOQ) allowed us to build a deterministic "Restock Matrix." Procurement can now see *exactly when* to order (Current Stock <= ROP) and *exactly how much* to order (EOQ) to mathematically minimize ordering and holding costs.

## 🚀 How to Run the Pipeline
1. Clone the repository and ensure the `DataCoSupplyChainDataset.csv` is in the root directory.
2. Run the data cleaning pipeline and inventory optimization engine:
   ```bash
   python inventory_optimization.py
   ```
3. Connect your BI tool to the newly generated `supply_chain.db` and follow the `BI_Dashboard_Guide.md` to map the Star Schema and build out the visualization layer.

---
*Created by a Data Professional passionate about translating complex data into measurable business value.*
