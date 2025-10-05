import pandas as pd
import altair as alt
import streamlit as st
from typing import Dict, List

def create_line_chart(centrality_data: List[Dict], centrality_type: str, title: str, color_scheme='plasma'):
    """
    Create a line chart for centrality data from Neo4j GDS results
    
    Args:
        centrality_data: List of dictionaries with 'node_id' and '{centrality_type}_centrality' keys
        centrality_type: Type of centrality (degree, betweenness, closeness, eigenvector, pagerank)
        title: Chart title
        color_scheme: Altair color scheme
    """
    if not centrality_data:
        st.error(f'No centrality data available for {title}')
        return None
    
    # Extract centrality column name
    centrality_col = f'{centrality_type}_centrality'
    
    # Create DataFrame from Neo4j results
    df = pd.DataFrame(centrality_data)
    
    # Ensure we have the expected columns
    if 'node_id' not in df.columns or centrality_col not in df.columns:
        st.error(f'Invalid data format for {title}. Expected columns: node_id, {centrality_col}')
        return None
    
    # Sort by centrality score (descending) and add rank
    df = df.sort_values(centrality_col, ascending=False).reset_index(drop=True)
    df['Rank'] = range(1, len(df) + 1)
    df['NodeLabel'] = df['node_id'].astype(str)
    
    # Create dynamic sizing based on number of nodes
    chart_height = max(300, min(600, len(df) * 12))
    point_size = max(30, min(150, 250 - len(df)))
    
    # Create selections for interactivity
    hover = alt.selection_single(
        fields=['node_id'],
        on='mouseover',
        nearest=True,
        empty='none'
    )
    
    # Color scale for nodes
    color_scale = alt.Scale(scheme=color_scheme)
    
    # Base chart
    base = alt.Chart(df).properties(
        width=700,
        height=chart_height,
        title={
            "text": f"{title}",
            "subtitle": f"Top nodes ranked by centrality score ({len(df)} total nodes)",
            "fontSize": 14,
            "subtitleFontSize": 11
        }
    )
    
    # Line chart
    line = base.mark_line(
        interpolate='monotone',
        strokeWidth=2,
        opacity=0.7,
        color='steelblue'
    ).encode(
        x=alt.X('Rank:Q', 
                title='Node Rank',
                axis=alt.Axis(tickCount=min(15, len(df)//2))),
        y=alt.Y(f'{centrality_col}:Q', 
                title='Centrality Score', 
                scale=alt.Scale(zero=False, nice=True)),
        tooltip=[
            alt.Tooltip('node_id:N', title='Node ID'),
            alt.Tooltip('Rank:Q', title='Rank'),
            alt.Tooltip(f'{centrality_col}:Q', title='Score', format='.4f')
        ]
    )
    
    # Highlight points
    points = base.mark_circle(
        size=point_size,
        opacity=0.8
    ).encode(
        x='Rank:Q',
        y=f'{centrality_col}:Q',
        color=alt.condition(
            hover,
            alt.value('red'),
            alt.value('steelblue')
        ),
        size=alt.condition(
            hover,
            alt.value(point_size * 1.5),
            alt.value(point_size)
        ),
        tooltip=[
            alt.Tooltip('node_id:N', title='Node ID'),
            alt.Tooltip('Rank:Q', title='Rank'),
            alt.Tooltip(f'{centrality_col}:Q', title='Score', format='.4f')
        ]
    ).add_selection(hover)
    
    # Text labels for top nodes
    text = base.mark_text(
        align='left',
        baseline='middle',
        dx=8,
        dy=-8,
        fontSize=9,
        fontWeight='bold'
    ).encode(
        x='Rank:Q',
        y=f'{centrality_col}:Q',
        text=alt.condition(
            (alt.datum.Rank <= 5) | hover,  # Show labels for top 5 or hovered
            'NodeLabel:N',
            alt.value('')
        ),
        color=alt.value('black')
    )
    
    # Combine all elements
    chart = (line + points + text).configure_axis(
        labelFontSize=10,
        titleFontSize=12,
        grid=True,
    ).configure_view(
        strokeWidth=0
    ).interactive()
    
    return chart

def create_centrality_summary_table(centrality_summary: Dict) -> pd.DataFrame:
    summary_data= []
    for centrality_type, data in centrality_summary.items():
        if data['top_5_nodes']:
            summary_data.append({
                'Centrality Type': centrality_type.title(),
                'Max Score': f"{data['max_score']:.4f}",
                'Min Score': f"{data['min_score']:.4f}",
                'Top Node': data['top_5_nodes'][0]['node_id'] if data['top_5_nodes'] else 'N/A',
                'Top Score': f"{data['top_5_nodes'][0][f'{centrality_type}_centrality']:.4f}" if data['top_5_nodes'] else 'N/A'

            })
    return pd.DataFrame(summary_data)

def create_centrality_dashboard(neo4j_client):
    # make the session empty if there's no data
    if 'centrality_data' not in st.session_state:
        st.session_state.centrality_data = None
        st.session_state.centrality_summary = None
    
    if st.session_state.centrality_data is None: 
        with st.spinner('Calculating centralities using Neo4j GDS...'):
                try:
                    centralities= neo4j_client.calculate_centralities()
                    summary= neo4j_client.get_centrality_summary()

                    # store in the session
                    st.session_state.centrality_data= centralities
                    st.session_state.centrality_summary= summary

                    st.success('centralities calculated successfully')

                except Exception as e:
                    st.error(f'error calculating centralities: {str(e)}')
                    return 
    else:
        centralities = st.session_state.centrality_data
        neo4j_client.cleanup_graph_projection()
    
   
    # Centrality tabs
    st.subheader('Centrality Visualizations')
    
    # Create tabs for different centrality measures
    available_centralities = [key for key in centralities.keys() if centralities[key]]
    
    if not available_centralities:
        st.warning('No centrality data available for visualization')
        return
    
    # Map centrality types to display names and colors
    centrality_config = {
        'degree': {'name': 'Degree', 'color': 'viridis', 'description': 'Measures direct connections'},
        'betweenness': {'name': 'Betweenness', 'color': 'magma', 'description': 'Identifies bridge nodes'},
        'closeness': {'name': 'Closeness', 'color': 'plasma', 'description': 'Measures average distance to others'},
        'eigenvector': {'name': 'Eigenvector', 'color': 'cividis', 'description': 'Measures influence via important connections'},
        'pagerank': {'name': 'PageRank', 'color': 'turbo', 'description': 'Google\'s importance algorithm'}
    }
    
    # Create tabs dynamically based on available data
    tab_names = [centrality_config[key]['name'] for key in available_centralities if key in centrality_config]
    tabs = st.tabs(tab_names)
    
    for i, centrality_type in enumerate(available_centralities):
        if centrality_type not in centrality_config:
            continue
            
        config = centrality_config[centrality_type]
        
        with tabs[i]:
            # Create and display chart
            chart = create_line_chart(
                centralities[centrality_type],
                centrality_type,
                f"{config['name']} Centrality",
                config['color']
            )
            
            if chart:
                st.altair_chart(chart, use_container_width=True)
                
                # Show top nodes
                if centralities[centrality_type]:
                    st.subheader(f"🏆 Top 10 Nodes - {config['name']} Centrality")
                    df = pd.DataFrame(centralities[centrality_type][:10])
                    df['Rank'] = range(1, len(df) + 1)
                    df = df[['Rank', 'node_id', f'{centrality_type}_centrality']]
                    df.columns = ['Rank', 'Node ID', 'Centrality Score']
                    st.dataframe(df, use_container_width=True, hide_index=True)
                
                # Download button
                df_full = pd.DataFrame(centralities[centrality_type])
                csv = df_full.to_csv(index=False)
                st.download_button(
                    f"📥 Download {config['name']} Data",
                    csv,
                    f"neo4j_{centrality_type}_centrality.csv",
                    "text/csv",
                    key=f"download_{centrality_type}"
                )
            
            # Description
            st.markdown(f"**{config['name']} Centrality:** {config['description']}")
        






