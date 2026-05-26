import pandas as pd
import numpy as np
import os
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def load_and_clean_data(file_path: str) -> pd.DataFrame:
    """
    Simulates an enterprise data pipeline: loads a messy CSV, cleans column names,
    formats dates, engineers new features, and drops rows with critical missing values.
    """
    logging.info(f"Loading data from {file_path}...")
    try:
        df = pd.read_csv(file_path, encoding='latin1')
    except Exception as e:
        logging.error(f"Failed to load data: {e}")
        raise

    logging.info("Standardizing column names...")
    # Standardize column names: lowercase, strip whitespace, replace spaces with underscores
    df.columns = df.columns.str.lower().str.strip().str.replace(' ', '_').str.replace('(', '').str.replace(')', '')

    logging.info("Converting date strings to datetime objects...")
    # Convert dates: order_date_dateorders, shipping_date_dateorders
    # The dataset typically uses format 'M/D/YYYY H:MM'
    date_cols = ['order_date_dateorders', 'shipping_date_dateorders']
    for col in date_cols:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors='coerce')

    logging.info("Engineering 'actual_lead_time_days' and 'is_late' flag...")
    # Engineer actual_lead_time_days
    # Option 1: difference between shipping date and order date
    if 'order_date_dateorders' in df.columns and 'shipping_date_dateorders' in df.columns:
        df['actual_lead_time_days'] = (df['shipping_date_dateorders'] - df['order_date_dateorders']).dt.days
        # Sometimes there might be a 0 day diff but actually it took hours, dataset also provides 'days_for_shipping_real'
        # To be robust, let's use the explicit requirement: Engineer it.
    
    # Engineer binary is_late flag
    if 'days_for_shipment_scheduled' in df.columns:
        df['is_late'] = (df['actual_lead_time_days'] > df['days_for_shipment_scheduled']).astype(int)

    logging.info("Engineering advanced time-series and profitability features...")
    # Time-Series Features
    if 'order_date_dateorders' in df.columns:
        df['order_month'] = df['order_date_dateorders'].dt.month
        df['order_day_of_week'] = df['order_date_dateorders'].dt.dayofweek
        df['is_weekend'] = df['order_day_of_week'].isin([5, 6]).astype(int)
        
    # Profitability Features
    # Net profit margin = order_profit_per_order / sales
    if 'order_profit_per_order' in df.columns and 'sales' in df.columns:
        # Avoid division by zero by replacing 0 sales with NaN temporarily
        df['net_profit_margin'] = df['order_profit_per_order'] / df['sales'].replace(0, np.nan)
        df['net_profit_margin'] = df['net_profit_margin'].fillna(0) # or handle appropriately
        df['is_loss_making'] = (df['net_profit_margin'] < 0).astype(int)

    logging.info("Dropping rows missing critical quantitative data...")
    # Drop rows missing critical business metrics
    critical_cols = ['sales', 'order_item_quantity', 'product_price', 'product_name']
    existing_critical_cols = [c for c in critical_cols if c in df.columns]
    
    initial_rows = len(df)
    df.dropna(subset=existing_critical_cols, inplace=True)
    dropped_rows = initial_rows - len(df)
    logging.info(f"Dropped {dropped_rows} rows missing critical data.")

    return df

if __name__ == "__main__":
    # Define file paths
    INPUT_FILE = "DataCoSupplyChainDataset.csv"
    OUTPUT_FILE = "cleaned_transactions.csv"
    
    if os.path.exists(INPUT_FILE):
        cleaned_df = load_and_clean_data(INPUT_FILE)
        logging.info(f"Saving cleaned dataset to {OUTPUT_FILE}...")
        cleaned_df.to_csv(OUTPUT_FILE, index=False)
        logging.info("Data Cleaning & Feature Engineering pipeline complete.")
    else:
        logging.error(f"Input file {INPUT_FILE} not found in the current directory.")
