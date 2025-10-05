import streamlit as st
from neo4j_viz import Node, Relationship, VisualizationGraph
from src.neo4j_client import Neo4jClient
from src.config import NEO4J_CONFIG
import json


def create_direct_neo4j_visualization():
    """Enhanced neo4j-viz with working sidebar controls"""
    st.title("Enhanced Neo4j Graph Visualization")
    
    neo4j_client = Neo4jClient(
        uri=NEO4J_CONFIG["uri"],
        username=NEO4J_CONFIG["username"],
        password=NEO4J_CONFIG["password"]
    )
    
    # Sidebar controls
    st.sidebar.subheader("Graph Controls")
    search_term = st.sidebar.text_input('Search node by ID', key='node_search')
    
    # Layout options - Note: neo4j-viz has limited layout control
    st.sidebar.subheader("Layout Settings")
    layout_algorithm = st.sidebar.selectbox(
        "Layout Algorithm",
        ["force-directed", "hierarchical"],  # Simplified options that actually work
        index=0,
        help="Choose the layout algorithm for node positioning"
    )
    
    # Visual customization
    st.sidebar.subheader("Visual Settings")
    base_node_size = st.sidebar.slider("Base Node Size", 10, 50, 20)
    highlight_size_multiplier = st.sidebar.slider("Highlight Size Multiplier", 1.2, 3.0, 1.5)
    
    # Color settings
    st.sidebar.subheader("Color Settings")
    normal_color = st.sidebar.color_picker("Normal Node Color", "#97c2fc")
    search_highlight_color = st.sidebar.color_picker("Search Highlight Color", "#ff6b6b")
    
    
    # Get the graph data
    graph_data = neo4j_client.get_graph_for_visualization(
        layout_type=layout_algorithm,
        search_term=search_term
    )
    
    if not graph_data['nodes']:
        st.warning("No graph data found in Neo4j. Please upload a file first.")
        return
    
    
    
    # Store node information for interaction
    node_info = {}
    
    # Convert neo4j data to neo4j-viz format with enhanced features
    nodes = []
    relationships = []
    
    # Find matching nodes for search highlighting
    matching_ids = []
    if search_term:
        matching_nodes = neo4j_client.search_nodes(search_term)
        matching_ids = [node['id'] for node in matching_nodes]
    
    # Create node ID to index mapping
    node_id_index = {}
    
    # Create nodes with enhanced properties
    for i, node in enumerate(graph_data['nodes']):
        node_id = node['id']
        node_id_index[node_id] = i
        
        # Calculate size based on frequency and slider
        frequency_size = node.get('frequency', 1)
        calculated_size = max(base_node_size, min(base_node_size * 2, base_node_size + frequency_size * 2))
        
        # Determine color and size based on search results
        if search_term and node_id in matching_ids:
            color = search_highlight_color
            size = int(calculated_size * highlight_size_multiplier)
        else:
            color = normal_color
            size = calculated_size
        
        # Store node information
        node_info[node_id] = {
            'type': node.get('type', 'Unknown'),
            'frequency': node.get('frequency', 1)
        }
        
        # Create enhanced caption with more information
        caption = f"{node_id}\nType: {node.get('type', 'Unknown')}"
        
        # Create the neo4j viz node with actual color parameter
        viz_node = Node(
            id=i,
            size=size,
            caption=caption,
            color=color  # This is the key fix - actually using the color parameter
        )
        nodes.append(viz_node)
    
    # Create relationships
    for edge in graph_data['edges']:
        source_id = edge['source']
        target_id = edge['target']
        
        if source_id in node_id_index and target_id in node_id_index:
            relationship = Relationship(
                source=node_id_index[source_id],
                target=node_id_index[target_id],
                caption=edge.get('relation', 'CONNECTED')
            )
            relationships.append(relationship)
    
    # Create the visualization with enhanced options
    if nodes:
        try:
            # Generate the visualization with unique key to force re-rendering
            VG = VisualizationGraph(nodes=nodes, relationships=relationships)
            
            # FIX: Correct way to get HTML content from neo4j-viz
            html_content = VG.render()
            
            # If render() returns an object with methods, try different approaches
            if hasattr(html_content, '_repr_html_'):
                html_content = html_content._repr_html_()
            elif hasattr(html_content, 'data'):
                html_content = html_content.data
            elif not isinstance(html_content, str):
                # If it's not a string, convert it
                html_content = str(html_content)
            
            
            # Display the enhanced visualization with unique key
            st.subheader("Interactive Graph Visualization")
            st.components.v1.html(
                html_content, 
                height=800, 
                scrolling=True
            )
                    
                    
            
        except Exception as e:
            st.error(f"Failed to render graph: {str(e)}")
            st.write("Raw graph data for debugging:")
            st.json({
                'nodes_count': len(nodes),
                'relationships_count': len(relationships),
                'layout': layout_algorithm,
                'search_term': search_term,
                'matching_nodes': len(matching_ids)
            })
    
    # Display graph statistics in sidebar
    st.sidebar.subheader("📈 Graph Statistics")
    st.sidebar.metric("Nodes", len(nodes))
    st.sidebar.metric("Relationships", len(relationships))
    st.sidebar.metric("Layout", layout_algorithm.title())
    
    if search_term:
        matching_nodes = neo4j_client.search_nodes(search_term)
        for node in matching_nodes:
            st.sidebar.metric(f"Search Matches of {node['id']}", len(matching_ids))
        else:
            st.info(f"No nodes found matching '{search_term}'")

   


# Alternative simplified version that focuses on working functionality
def create_working_visualization():
    """Simplified but working version of the visualization"""
    st.title("Working Neo4j Graph Visualization")
    
    neo4j_client = Neo4jClient(
        uri=NEO4J_CONFIG["uri"],
        username=NEO4J_CONFIG["username"],
        password=NEO4J_CONFIG["password"]
    )
    
    # Sidebar controls with session state to detect changes
    st.sidebar.subheader("Graph Controls")
    
    # Initialize session state
    if 'prev_search' not in st.session_state:
        st.session_state.prev_search = ""
    if 'prev_color' not in st.session_state:
        st.session_state.prev_color = "#97c2fc"
    if 'prev_size' not in st.session_state:
        st.session_state.prev_size = 20
    
    search_term = st.sidebar.text_input('Search node by ID', key='node_search')
    node_color = st.sidebar.color_picker("Node Color", "#97c2fc", key='node_color')
    node_size = st.sidebar.slider("Node Size", 10, 50, 20, key='node_size')
    highlight_color = st.sidebar.color_picker("Highlight Color", "#ff6b6b", key='highlight_color')
    
    # Check if any parameter changed
    params_changed = (
        search_term != st.session_state.prev_search or
        node_color != st.session_state.prev_color or 
        node_size != st.session_state.prev_size
    )
    
    # Update session state
    st.session_state.prev_search = search_term
    st.session_state.prev_color = node_color
    st.session_state.prev_size = node_size
    
    # Get graph data
    graph_data = neo4j_client.get_graph_for_visualization(search_term=search_term)
    
    if not graph_data['nodes']:
        st.warning("No graph data found. Please upload and process a file first.")
        return
    
    # Find search matches
    matching_ids = []
    if search_term:
        matching_nodes = neo4j_client.search_nodes(search_term)
        matching_ids = [node['id'] for node in matching_nodes]
    
    # Create nodes with applied parameters
    nodes = []
    node_id_index = {}
    
    for i, node in enumerate(graph_data['nodes']):
        node_id = node['id']
        node_id_index[node_id] = i
        
        # Apply size parameter
        size = node_size + (node.get('frequency', 1) * 2)
        
        # Apply color parameters
        if search_term and node_id in matching_ids:
            color = highlight_color
            size = int(size * 1.5)  # Make search results bigger
        else:
            color = node_color
        
        caption = f"{node_id}\\n{node.get('type', 'Unknown')}"
        
        viz_node = Node(
            id=i,
            size=size,
            caption=caption,
            color=color
        )
        nodes.append(viz_node)
    
    # Create relationships
    relationships = []
    for edge in graph_data['edges']:
        source_id = edge['source']
        target_id = edge['target']
        
        if source_id in node_id_index and target_id in node_id_index:
            relationship = Relationship(
                source=node_id_index[source_id],
                target=node_id_index[target_id],
                caption=edge.get('relation', 'CONNECTED')
            )
            relationships.append(relationship)
    
    # Build adjacency list for neighbor highlighting
    adjacency_list = {}
    for edge in graph_data['edges']:
        source = edge['source']
        target = edge['target']
        
        if source not in adjacency_list:
            adjacency_list[source] = []
        if target not in adjacency_list:
            adjacency_list[target] = []
            
        adjacency_list[source].append(target)
        adjacency_list[target].append(source)
    
    # Create and display visualization
    if nodes:
        try:
            VG = VisualizationGraph(nodes=nodes, relationships=relationships)
            
            # FIX: Correct way to get HTML content from neo4j-viz
            html_content = VG.render()
            
            # Handle different return types from render()
            if hasattr(html_content, '_repr_html_'):
                html_content = html_content._repr_html_()
            elif hasattr(html_content, 'data'):
                html_content = html_content.data
            elif not isinstance(html_content, str):
                html_content = str(html_content)
            
            # Add neighbor highlighting functionality
            enhanced_html = add_working_highlighting_script(
                html_content,
                adjacency_list,
                node_id_index,
                node_color,
                highlight_color
            )
            
        
            st.subheader("Interactive Graph")
            st.info("🖱️ **Click nodes** to highlight neighbors | 🖱️ **Double-click** to reset")
            st.components.v1.html(enhanced_html, height=800, scrolling= True)
            
            # Show applied parameters
            st.sidebar.success("✅ Parameters Applied!")
            st.sidebar.write(f"Color: {node_color}")
            st.sidebar.write(f"Size: {node_size}")
            if search_term:
                st.sidebar.write(f"Search: {search_term} ({len(matching_ids)} matches)")
            
            # Download button
            st.download_button(
                label="Download Interactive Visualization",
                data=enhanced_html,  # Download the enhanced version with highlighting
                file_name="interactive_graph.html",
                mime="text/html"
            )
            
        except Exception as e:
            st.error(f"Visualization error: {str(e)}")
            st.write("Debug info:")
            st.write(f"Nodes: {len(nodes)}, Relationships: {len(relationships)}")
    
    # Show search results
    if search_term and matching_ids:
        st.subheader(f"Found {len(matching_ids)} matches for '{search_term}':")
        for node_id in matching_ids:
            st.write(f"• {node_id}")
    elif search_term:
        st.info(f"No matches found for '{search_term}'")


def add_working_highlighting_script(html_content, adjacency_list, node_id_index, normal_color, highlight_color):
    """Add neighbor highlighting functionality to the working visualization"""
    
    # Convert adjacency list to use indices instead of IDs
    index_adjacency = {}
    id_to_index = {node_id: idx for node_id, idx in node_id_index.items()}
    
    for node_id, neighbors in adjacency_list.items():
        if node_id in id_to_index:
            node_idx = id_to_index[node_id]
            index_adjacency[node_idx] = [id_to_index[neighbor] for neighbor in neighbors if neighbor in id_to_index]
    
    # JavaScript for neighbor highlighting
    highlight_script = f"""
    <script>
        setTimeout(function() {{
            if (typeof network !== 'undefined') {{
                var adjacencyList = {json.dumps(index_adjacency)};
                var originalColors = {{}};
                var isHighlighting = false;
                var selectedNodeId = null;
                
                // Store original node colors
                var allNodes = nodes.get();
                allNodes.forEach(function(node) {{
                    originalColors[node.id] = node.color;
                }});
                
                // Handle node clicks
                network.on("click", function (params) {{
                    if (params.nodes.length > 0) {{
                        var clickedNodeId = params.nodes[0];
                        
                        if (selectedNodeId === clickedNodeId) {{
                            // Same node clicked - reset
                            resetHighlighting();
                        }} else {{
                            // New node clicked - highlight neighbors
                            highlightNeighbors(clickedNodeId);
                        }}
                    }} else {{
                        // Clicked on empty space - reset
                        resetHighlighting();
                    }}
                }});
                
                // Handle double-click to reset
                network.on("doubleClick", function (params) {{
                    resetHighlighting();
                }});
                
                function highlightNeighbors(nodeId) {{
                    var neighbors = adjacencyList[nodeId] || [];
                    var allNodes = nodes.get();
                    var allEdges = edges.get();
                    
                    // Update node colors
                    allNodes.forEach(function(node) {{
                        var newColor;
                        if (node.id === nodeId) {{
                            // Selected node - use highlight color
                            newColor = '{highlight_color}';
                        }} else if (neighbors.includes(node.id)) {{
                            // Neighbor nodes - use orange
                            newColor = '#ffa500';
                        }} else {{
                            // Other nodes - dim them
                            newColor = '#e0e0e0';
                        }}
                        
                        nodes.update({{
                            id: node.id,
                            color: {{
                                background: newColor,
                                border: node.id === nodeId ? '#000000' : '#cccccc'
                            }},
                            borderWidth: node.id === nodeId ? 3 : 1
                        }});
                    }});
                    
                    // Update edge colors
                    allEdges.forEach(function(edge) {{
                        var isConnected = (edge.from === nodeId && neighbors.includes(edge.to)) ||
                                        (edge.to === nodeId && neighbors.includes(edge.from));
                        
                        edges.update({{
                            id: edge.id,
                            color: {{
                                color: isConnected ? '{highlight_color}' : '#e0e0e0'
                            }},
                            width: isConnected ? 3 : 1
                        }});
                    }});
                    
                    isHighlighting = true;
                    selectedNodeId = nodeId;
                }}
                
                function resetHighlighting() {{
                    if (!isHighlighting) return;
                    
                    var allNodes = nodes.get();
                    var allEdges = edges.get();
                    
                    // Reset node colors to original
                    allNodes.forEach(function(node) {{
                        nodes.update({{
                            id: node.id,
                            color: originalColors[node.id] || '{normal_color}',
                            borderWidth: 1
                        }});
                    }});
                    
                    // Reset edge colors
                    allEdges.forEach(function(edge) {{
                        edges.update({{
                            id: edge.id,
                            color: {{color: '#848484'}},
                            width: 2
                        }});
                    }});
                    
                    isHighlighting = false;
                    selectedNodeId = null;
                }}
                
                // Add hover effects
                network.on("hoverNode", function (params) {{
                    document.body.style.cursor = 'pointer';
                }});
                
                network.on("blurNode", function (params) {{
                    document.body.style.cursor = 'default';
                }});
                
                console.log('Neighbor highlighting initialized with', Object.keys(adjacencyList).length, 'nodes');
            }} else {{
                console.error('Network not found - retrying...');
                setTimeout(arguments.callee, 500);
            }}
        }}, 1000);
    </script>
    """
    
    # Insert the script before the closing body tag
    if '</body>' in html_content:
        enhanced_html = html_content.replace('</body>', highlight_script + '</body>')
    else:
        enhanced_html = html_content + highlight_script
    
    return enhanced_html