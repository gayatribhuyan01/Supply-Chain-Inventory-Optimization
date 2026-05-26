import pandas as pd
import sqlite3
import logging
import os

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def calculate_inventory_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """
    Calculates predictive inventory metrics to prevent stockouts.
    Groups by product and date to find daily demand, then aggregates to find averages and maximums.
    """
    logging.info("Calculating Average and Max Daily Demand per product...")
    
    # Extract date just for aggregation (demand per day)
    df['order_date_only'] = df['order_date_dateorders'].dt.date
    
    # 1. Calculate Daily Demand per Product
    daily_demand = df.groupby(['product_name', 'order_date_only'])['order_item_quantity'].sum().reset_index()
    daily_demand.rename(columns={'order_item_quantity': 'daily_quantity'}, inplace=True)
    
    # Aggregate to find Average and Std Dev Daily Demand
    demand_stats = daily_demand.groupby('product_name')['daily_quantity'].agg(['mean', 'std']).reset_index()
    demand_stats.rename(columns={'mean': 'avg_daily_demand', 'std': 'std_daily_demand'}, inplace=True)
    demand_stats['std_daily_demand'].fillna(0, inplace=True) # Handle single-day products
    
    logging.info("Calculating Average and Std Dev Lead Time per product...")
    # 2. Calculate Average and Std Dev Lead Time per Product
    lead_time_stats = df.groupby('product_name')['actual_lead_time_days'].agg(['mean', 'std']).reset_index()
    lead_time_stats.rename(columns={'mean': 'avg_lead_time', 'std': 'std_lead_time'}, inplace=True)
    lead_time_stats['std_lead_time'].fillna(0, inplace=True) # Handle single-order products
    
    # Merge stats
    inventory_strategy = pd.merge(demand_stats, lead_time_stats, on='product_name', how='inner')
    
    logging.info("Calculating Probabilistic Safety Stock and Reorder Point (ROP)...")
    # 3. Calculate Probabilistic Safety Stock (Z-Score = 1.65 for 95% Service Level)
    import numpy as np
    Z = 1.65
    inventory_strategy['safety_stock'] = Z * np.sqrt(
        (inventory_strategy['avg_lead_time'] * (inventory_strategy['std_daily_demand'] ** 2)) +
        ((inventory_strategy['avg_daily_demand'] ** 2) * (inventory_strategy['std_lead_time'] ** 2))
    )
    inventory_strategy['safety_stock'] = inventory_strategy['safety_stock'].apply(lambda x: max(0, round(np.nan_to_num(x))))
    
    # 4. Calculate Reorder Point (ROP)
    inventory_strategy['reorder_point'] = (
        (inventory_strategy['avg_daily_demand'] * inventory_strategy['avg_lead_time']) + 
        inventory_strategy['safety_stock']
    ).apply(lambda x: max(0, round(x)))
    
    # 5. Calculate Economic Order Quantity (EOQ)
    # Assume $50 ordering cost and 20% holding cost. Use product price average for holding cost.
    avg_price = df.groupby('product_name')['product_price'].mean().reset_index()
    inventory_strategy = pd.merge(inventory_strategy, avg_price, on='product_name', how='left')
    
    ordering_cost = 50.0
    holding_cost_rate = 0.20
    # Annualize daily demand
    inventory_strategy['annual_demand'] = inventory_strategy['avg_daily_demand'] * 365
    inventory_strategy['eoq'] = np.sqrt(
        (2 * inventory_strategy['annual_demand'] * ordering_cost) / 
        (inventory_strategy['product_price'] * holding_cost_rate)
    ).apply(lambda x: max(0, round(np.nan_to_num(x))))
    
    # 6. ABC Classification based on Total Revenue
    product_revenue = df.groupby('product_name')['sales'].sum().reset_index()
    product_revenue.sort_values(by='sales', ascending=False, inplace=True)
    product_revenue['cum_revenue_pct'] = product_revenue['sales'].cumsum() / product_revenue['sales'].sum()
    
    def classify_abc(pct):
        if pct <= 0.80: return 'A'
        elif pct <= 0.95: return 'B'
        else: return 'C'
        
    product_revenue['abc_class'] = product_revenue['cum_revenue_pct'].apply(classify_abc)
    inventory_strategy = pd.merge(inventory_strategy, product_revenue[['product_name', 'sales', 'abc_class']], on='product_name', how='left')
    
    # 7. Simulate Current Stock for Dashboard Demonstration
    np.random.seed(42)
    inventory_strategy['current_stock'] = inventory_strategy['reorder_point'] * np.random.uniform(0.5, 2.5, len(inventory_strategy))
    inventory_strategy['current_stock'] = inventory_strategy['current_stock'].apply(lambda x: round(x))
    
    return inventory_strategy

def export_to_sqlite(transactions_df: pd.DataFrame, inventory_df: pd.DataFrame, db_path: str):
    """
    Outputs the final cleaned transactions and the inventory strategy to a SQLite database.
    """
    logging.info(f"Connecting to SQLite database at {db_path}...")
    conn = sqlite3.connect(db_path)
    
    logging.info("Exporting data into a Star Schema design...")
    
    # Clean datetime objects for SQLite
    for col in transactions_df.select_dtypes(include=['datetime64[ns]']).columns:
        transactions_df[col] = transactions_df[col].astype(str)
        
    transactions_df.drop(columns=['order_date_only'], inplace=True, errors='ignore')
    
    # 1. Create dim_products
    # Combining inventory_strategy with product dimension details
    dim_products = inventory_df.copy()
    dim_products.to_sql('dim_products', conn, if_exists='replace', index=False)
    logging.info(f"Exported dim_products ({len(dim_products)} rows).")
    
    # 2. Create dim_customers
    customer_cols = ['customer_id', 'customer_fname', 'customer_lname', 'customer_segment', 
                     'customer_city', 'customer_state', 'customer_country', 'customer_zipcode']
    # Select existing columns
    customer_cols = [c for c in customer_cols if c in transactions_df.columns]
    dim_customers = transactions_df[customer_cols].drop_duplicates()
    dim_customers.to_sql('dim_customers', conn, if_exists='replace', index=False)
    logging.info(f"Exported dim_customers ({len(dim_customers)} rows).")
    
    # 3. Create fact_orders
    fact_cols = [c for c in transactions_df.columns if c not in customer_cols or c == 'customer_id']
    fact_orders = transactions_df[fact_cols]
    fact_orders.to_sql('fact_orders', conn, if_exists='replace', index=False)
    logging.info(f"Exported fact_orders ({len(fact_orders)} rows).")
    
    conn.close()
    logging.info("Database export complete (Star Schema architecture).")

if __name__ == "__main__":
    from data_pipeline import load_and_clean_data
    
    INPUT_FILE = "DataCoSupplyChainDataset.csv"
    DB_FILE = "supply_chain.db"
    
    if os.path.exists(INPUT_FILE):
        # 1. Load and clean data (reusing Deliverable 1)
        cleaned_df = load_and_clean_data(INPUT_FILE)
        
        # 2. Calculate Inventory Metrics
        inventory_strategy_df = calculate_inventory_metrics(cleaned_df)
        
        # 3. Export to SQLite
        export_to_sqlite(cleaned_df, inventory_strategy_df, DB_FILE)
        
        logging.info("Inventory Optimization script complete. Database ready for BI tools.")
    else:
        logging.error(f"Input file {INPUT_FILE} not found. Cannot compute inventory metrics.")
