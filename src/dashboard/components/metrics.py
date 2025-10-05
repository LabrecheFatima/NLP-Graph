import streamlit as st

def create_metrics(metrics_data):
    # Custom CSS for metrics styling
    st.markdown("""
    <style>
    .metric-card {
        background-color: #0e1117;
        border-radius: 10px;
        padding: 15px;
        box-shadow: 0 4px 8px rgba(0,0,0,0.1);
        transition: transform 0.3s;
    }
    .metric-card:hover {
        transform: translateY(-5px);
        border-left: 4px solid #1f77b4;
    }
    .metric-title {
        font-size: 1rem;
        color: #9e9e9e;
        margin-bottom: 5px;
    }
    .metric-value {
        font-size: 1.8rem;
        font-weight: bold;
        color: white;
    }
    .metric-delta {
        font-size: 0.9rem;
    }
    </style>
    """, unsafe_allow_html=True)
    
    # Create 4 columns with custom spacing
    row1_col1, row1_col2= st.columns(2)
    row2_col1, row2_col2= st.columns(2)
    
    # Helper function to create styled metric cards
    def metric_card(column, title, value, help_text=None, delta=None):
        with column:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-title">{title}</div>
                <div class="metric-value">{value}</div>
                {f'<div class="metric-delta">{delta}</div>' if delta else ''}
            </div>
            """, unsafe_allow_html=True)
            if help_text:
                st.caption(help_text)
    
    # Basic Network Metrics
    metric_card(row1_col1, 
               "Total Nodes", 
               metrics_data['total_nodes'],
               "Number of vertices in the network")
    
    metric_card(row1_col2,
               "Total Edges",
               metrics_data['total_edges'],
               "Number of connections in the network")
    
    
    metric_card(row2_col1,
               "Avg. Degree",
               metrics_data['avg_degree'],
               "Average number of connections per node")
    
    metric_card(row2_col2,
               "Network Type",
               metrics_data['network_type'],
               "Directionality of connections")

    # Visual separator
    st.markdown("---")