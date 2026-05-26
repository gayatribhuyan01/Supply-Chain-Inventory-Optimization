import streamlit as st
import pandas as pd
import sqlite3
import plotly.express as px

# Configuration
st.set_page_config(page_title="Supply Chain & Inventory Dashboard", layout="wide")

# Database Connection
@st.cache_data
def load_data():
    conn = sqlite3.connect("supply_chain.db")
    dim_products = pd.read_sql("SELECT * FROM dim_products", conn)
    # Using a sample of fact_orders to keep the dashboard fast if it's very large
    fact_orders = pd.read_sql("SELECT * FROM fact_orders LIMIT 10000", conn) 
    conn.close()
    return dim_products, fact_orders

st.title("📦 Supply Chain & Inventory Optimization")
st.markdown("An executive overview of operations, SLA compliance, and probabilistic inventory metrics.")

try:
    dim_products_raw, fact_orders_raw = load_data()
    
    # ------------------
    # SIDEBAR INTERACTIVITY
    # ------------------
    st.sidebar.header("🎛️ Interactive Filters")
    
    # 1. Market Filter
    markets = ["All"] + list(fact_orders_raw['market'].unique())
    selected_market = st.sidebar.selectbox("Select Market", markets)
    
    if selected_market != "All":
        fact_orders = fact_orders_raw[fact_orders_raw['market'] == selected_market].copy()
    else:
        fact_orders = fact_orders_raw.copy()
        
    # 2. ABC Class Filter
    abc_classes = ["All", "A", "B", "C"]
    selected_abc = st.sidebar.selectbox("Select ABC Class", abc_classes)
    
    if selected_abc != "All":
        dim_products = dim_products_raw[dim_products_raw['abc_class'] == selected_abc].copy()
    else:
        dim_products = dim_products_raw.copy()
        
    # 3. Simulate Stock Level Drop
    st.sidebar.divider()
    st.sidebar.subheader("📉 Demand Simulation")
    stock_multiplier = st.sidebar.slider("Adjust Current Stock Levels (%)", min_value=10, max_value=200, value=100, step=10)
    
    # Apply simulation
    if stock_multiplier != 100:
        dim_products['current_stock'] = (dim_products['current_stock'] * (stock_multiplier / 100)).astype(int)
    
    # ------------------
    # PAGE 1: OPERATIONS
    # ------------------
    st.header("1. Operations & Delivery KPIs")
    
    # KPIs
    late_rate = fact_orders['is_late'].mean() * 100
    lost_revenue = fact_orders.loc[fact_orders['order_status'].isin(["CANCELED", "SUSPECTED_FRAUD"]), 'sales'].sum()
    avg_margin = fact_orders['net_profit_margin'].mean() * 100
    
    col1, col2, col3 = st.columns(3)
    col1.metric("Late Delivery Rate", f"{late_rate:.2f}%")
    col2.metric("Lost Revenue (Cancellations)", f"${lost_revenue:,.2f}")
    col3.metric("Avg Net Profit Margin", f"{avg_margin:.2f}%")
    
    # Visual: Delivery by Market
    st.subheader("Orders by Delivery Status & Market")
    status_market = fact_orders.groupby(['market', 'delivery_status']).size().reset_index(name='Count')
    fig1 = px.bar(status_market, x="market", y="Count", color="delivery_status", barmode="stack", title="Delivery Status per Market")
    st.plotly_chart(fig1, use_container_width=True)

    st.divider()

    # ------------------
    # PAGE 2: INVENTORY
    # ------------------
    st.header("2. Inventory Optimization & Restock Actions")
    
    # ABC Classification Treemap
    st.subheader("ABC Inventory Revenue Classification")
    abc_summary = dim_products.groupby('abc_class')['sales'].sum().reset_index()
    fig2 = px.pie(abc_summary, values='sales', names='abc_class', title="Revenue Contribution by ABC Class", hole=0.4)
    st.plotly_chart(fig2, use_container_width=True)
    
    # Restock Action Matrix
    st.subheader("🚨 Restock Action Matrix")
    st.markdown("Items highlighted below have dropped below their **Reorder Point (ROP)**. Procurement should order the **Economic Order Quantity (EOQ)** amount to minimize costs.")
    
    # Filter for items needing restock
    restock_df = dim_products[dim_products['current_stock'] <= dim_products['reorder_point']].copy()
    restock_df = restock_df[['product_name', 'abc_class', 'safety_stock', 'eoq', 'reorder_point', 'current_stock']]
    restock_df.sort_values(by=['abc_class', 'current_stock'], ascending=[True, True], inplace=True) # Prioritize A items with lowest stock
    
    # Display table with conditional formatting
    def highlight_restock(row):
        # Using a bold blue color for the entire row if it needs restock
        is_critical = row['current_stock'] <= row['reorder_point']
        # Return css styles for each cell in the row
        return ['background-color: #1E88E5; color: white; font-weight: bold' if is_critical else '' for _ in row]
    
    st.dataframe(
        restock_df.style.apply(highlight_restock, axis=1).format({
            "safety_stock": "{:,.0f}",
            "eoq": "{:,.0f}",
            "reorder_point": "{:,.0f}",
            "current_stock": "{:,.0f}"
        }), 
        use_container_width=True,
        hide_index=True
    )

except Exception as e:
    st.error(f"Error loading dashboard: {e}")
    st.info("Make sure you have run `python inventory_optimization.py` to generate the `supply_chain.db` database first.")
