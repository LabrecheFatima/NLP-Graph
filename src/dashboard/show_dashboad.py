import streamlit as st
from src.neo4j_client import Neo4jClient
from src.dashboard.components.metrics import create_metrics
from src.dashboard.components.centrality import create_centrality_dashboard



def fetch_metrics():
    # Access secrets
    neo4j_uri = st.secrets["neo4j"]["NEO4J_URI"]
    neo4j_username = st.secrets["neo4j"]["NEO4J_USERNAME"]
    neo4j_password = st.secrets["neo4j"]["NEO4J_PASSWORD"]

    # Create Neo4j client with secrets
    neo4j_client = Neo4jClient(
           uri=neo4j_uri,
           username=neo4j_username,
           password=neo4j_password
       )
    metrics = neo4j_client.get_metrics()
    

    return metrics, neo4j_client

def show_neo4j_dashboard():
    st.title('Neo4j Network Analysis Dashboard')
    
    metrics, neo4j_client= fetch_metrics()

    if neo4j_client is None or metrics is None:
        st.error("Failed to connect to Neo4j database. Please check your configuration.")
        return
    
    st.header('Network Metrics')
    create_metrics(metrics)

    st.header('Centrality Analysis')
    create_centrality_dashboard(neo4j_client)
    st.write(neo4j_client.calculate_centralities())
    try:
        neo4j_client.close()
    except Exception as e:
        st.warning(f"Warning closing Neo4j connection: {str(e)}")
    
