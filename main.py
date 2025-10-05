# main.py
import streamlit as st
from src.upload import upload_file
from src.visualization_neo4j import create_direct_neo4j_visualization
from src.dashboard.show_dashboad import show_neo4j_dashboard
from src.utils.export_interface import export_interface
from src.neo4j_client import Neo4jClient


   

def main():
    # Initialize session state
    if 'current_page' not in st.session_state:
        st.session_state['current_page'] = 'upload'
    
    
    # Sidebar navigation
    st.sidebar.title("Navigation")
    page_options = ['Upload', 'Visualization', 'Dashboard', 'Export']
    selected_page = st.sidebar.selectbox("Go to:", page_options, 
                                   index=page_options.index(st.session_state['current_page'].title()))
    
    # Update session state
    st.session_state['current_page'] = selected_page.lower()

    # Page routing
    if st.session_state['current_page'] == 'upload':
        upload_file()
    elif st.session_state['current_page'] == 'visualization':
        create_direct_neo4j_visualization()
        if st.button('Back to Upload'):
            st.session_state['current_page'] = 'upload'
            st.rerun()
    elif st.session_state['current_page'] == 'dashboard':
        show_neo4j_dashboard()
    elif st.session_state['current_page'] == 'export':
        export_interface()

if __name__ == '__main__':
    main()
