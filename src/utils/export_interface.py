import streamlit as st
from src.neo4j_client import Neo4jClient
from src.utils.export_utils import GraphExporter

def export_interface():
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
    
    st.title("Graph Export")
    
    if neo4j_client is None:
        st.warning("⚠️ No Neo4j connection available")
        return
    
    try:
        # Fetch graph data from Neo4j
        with st.spinner("Fetching graph data from Neo4j..."):
            graph_data = neo4j_client.get_graph_for_export()
            
        node_count = len(graph_data['nodes'])
        edge_count = len(graph_data['edges'])
        st.subheader(f"Export Options ({node_count} nodes, {edge_count} edges)")
        
        # Format selection as tabs
        tab1, tab2 = st.tabs(["JSON Export", "GEXF Export"])
        
        with tab1:
            st.markdown("### JSON Configuration")
            col1, col2 = st.columns(2)
            
            with col1:
                minimal_json = st.checkbox("Minimal format", False)
                indent = st.slider("Indentation", 0, 4, 2)
            
            with col2:
                include_attributes = st.checkbox("Include attributes", True,
                                               disabled=minimal_json)
            
            # Generate JSON
            json_data = GraphExporter.generate_clean_json(
                graph_data,
                minimal=minimal_json,
                include_attributes=include_attributes,
                indent=indent
            )
            
            with st.expander("Preview JSON"):
                st.code(json_data, language='json')
            
            st.download_button(
                label="Download JSON",
                data=json_data,
                file_name="neo4j_graph.json",
                mime="application/json"
            )
        
        with tab2:
            st.markdown("### GEXF Configuration")
            include_weights = st.checkbox("Include edge weights", True)
            include_attributes_gexf = st.checkbox("Include node attributes", True)
            
            # Generate GEXF
            gexf_data = GraphExporter.generate_clean_gexf(
                graph_data,
                include_weights=include_weights,
                include_attributes=include_attributes_gexf
            )
            
            with st.expander("Preview GEXF"):
                st.code(gexf_data, language='xml')
            
            st.download_button(
                label="Download GEXF",
                data=gexf_data,
                file_name="neo4j_graph.gexf",
                mime="application/xml"
            )
            
    except Exception as e:
        st.error(f"Error during export: {str(e)}")

