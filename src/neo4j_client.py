import streamlit as st
from neo4j import GraphDatabase
from typing import Dict, List, Any

class Neo4jClient:
    def __init__(self, uri: str, username: str, password: str):
        self.driver = GraphDatabase.driver(uri, auth=(username, password))
        

    def close(self):
        self.driver.close()
       

    def store_knowledge_graph(self, kg_data: Dict) -> bool:
        """Store knowledge graph data directly to Neo4j"""
        with self.driver.session() as session:
            try:
                # Clear existing data (optional)
                session.run("MATCH (n) DETACH DELETE n")
                
                # Create nodes
                for node in kg_data.get('nodes', []):
                    attrs = node.get('attributes', {})
                    query = """
                    CREATE (n:Entity {id: $id, type: $type, pos: $pos, frequency: $frequency})
                    """
                    session.run(query, 
                               id=node['id'],
                               type=attrs.get('type', 'Unknown'),
                               pos=attrs.get('pos', 'Unknown'),
                               frequency=attrs.get('frequency', 0))
                
                # Create relationships
                for edge in kg_data.get('edges', []):
                    query = """
                    MATCH (a:Entity {id: $source}), (b:Entity {id: $target})
                    CREATE (a)-[r:RELATES {type: $relation}]->(b)
                    """
                    session.run(query,
                               source=edge['source'],
                               target=edge['target'],
                               relation=edge.get('value', 'related'))
                
                return True
            except Exception as e:
                st.error(f"Error storing to Neo4j: {str(e)}")
                return False
    
    def get_graph_for_visualization(self, layout_type: str = "spring", 
                                  search_term: str = None) -> Dict:
        """Get graph data optimized for visualization"""
        with self.driver.session() as session:
            # Base query to get all nodes and relationships
            query = """
            MATCH (n:Entity)
            OPTIONAL MATCH (n)-[r:RELATES]->(m:Entity)
            RETURN n, r, m
            """
            
            result = session.run(query)
            
            # Process results directly for visualization
            nodes = {}
            edges = []
            
            for record in result:
                node = record['n']
                if node:
                    nodes[node['id']] = {
                        'id': node['id'],
                        'type': node.get('type', 'Unknown'),
                        'pos': node.get('pos', 'Unknown'),
                        'frequency': node.get('frequency', 0)
                    }
                
                if record['r'] and record['m']:
                    edges.append({
                        'source': node['id'],
                        'target': record['m']['id'],
                        'relation': record['r'].get('type', 'related')
                    })
            
            return {'nodes': list(nodes.values()), 'edges': edges}
    
    def get_graph_for_export(self) -> Dict:
        """Fetch graph data in a format suitable for export"""
        with self.driver.session() as session:
            # Get all nodes with their properties
            nodes_query = """
            MATCH (n)
            RETURN n.id AS id, 
                   n.type AS type,
                   n.pos AS pos,
                   n.frequency AS frequency,
                   properties(n) AS attributes
            """
            nodes_result = session.run(nodes_query)
            nodes = [dict(record) for record in nodes_result]
            
            # Get all relationships with their properties
            edges_query = """
            MATCH (n)-[r:RELATES]->(m)
            RETURN n.id AS source,
                   m.id AS target,
                   r.type AS relation,
                   properties(r) AS attributes
            """
            edges_result = session.run(edges_query)
            edges = [dict(record) for record in edges_result]
            
            return {'nodes': nodes, 'edges': edges}

 
    def get_metrics(self) -> Dict:
        with self.driver.session() as session:
            query = """
                MATCH (n)
                OPTIONAL MATCH (n)-[r:RELATES]->()
                RETURN count(DISTINCT n) AS total_nodes,
                    count(r) AS total_edges,
                    avg(size([(n)-[:RELATES]->(m) | m])) AS avg_degree,
                    CASE WHEN count(r) > 0 THEN 'Directed' ELSE 'Undirected' END AS network_type
            """
     
            result = session.run(query)
            metrics_result = result.single()
        
        return {
            'total_nodes': metrics_result['total_nodes'],
            'total_edges': metrics_result['total_edges'], 
            'avg_degree': metrics_result['avg_degree'],
            'network_type': metrics_result['network_type']
        }
    
    def calculate_centralities(self) -> Dict:
        return {}

        

    def cleanup_graph_projection(self, grpah_name: str = 'network_analysis_graph'):
            return {}

    def get_centrality_summary(self) -> Dict:
        return {}
                
                
    def search_nodes(self, search_term: str) -> List[Dict]:
        with self.driver.session() as session:
            query = """
            MATCH (n:Entity)
            WHERE toLower(n.id) STARTS WITH toLower($search_term)
            RETURN n
            """
            result = session.run(query, search_term=search_term)
            return [{'id': record['n']['id'], 
                    'type': record['n'].get('type', 'Unknown')} 
                for record in result]
        
