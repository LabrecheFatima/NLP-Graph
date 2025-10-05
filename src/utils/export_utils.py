import json
import numpy as np
from typing import Dict, Any

class GraphExporter:
    @staticmethod
    def convert_to_serializable(obj: Any) -> Any:
        """Recursively convert numpy and other non-serializable types"""
        if isinstance(obj, (np.integer, np.int64)):
            return int(obj)
        elif isinstance(obj, (np.floating, np.float64)):
            return float(obj)
        elif isinstance(obj, np.ndarray):
            return obj.tolist()
        elif isinstance(obj, (list, tuple)):
            return [GraphExporter.convert_to_serializable(x) for x in obj]
        elif isinstance(obj, dict):
            return {k: GraphExporter.convert_to_serializable(v) for k, v in obj.items()}
        elif isinstance(obj, (str, int, float, bool)) or obj is None:
            return obj
        else:
            return str(obj)
    
    @staticmethod
    def generate_clean_json(graph_data: Dict, minimal: bool = False, 
                          include_attributes: bool = True, indent: int = 2) -> str:
        """Generate clean JSON output from graph data"""
        graph_data = GraphExporter.convert_to_serializable(graph_data)
        
        output = {
            "nodes": [],
            "edges": []
        }
        
        # Process nodes
        for node in graph_data.get('nodes', []):
            node_id = str(node.get('id'))
            node_entry = {"id": node_id}
            
            if not minimal:
                attrs = {k: v for k, v in node.items() if k not in ['id']}
                if include_attributes and attrs:
                    node_entry["attributes"] = attrs
                
                if 'type' in node:
                    node_entry["type"] = str(node['type'])
            
            output["nodes"].append(node_entry)
        
        # Process edges
        for edge in graph_data.get('edges', []):
            edge_entry = {
                "source": str(edge.get('source')),
                "target": str(edge.get('target'))
            }
            
            if not minimal:
                if 'relation' in edge:
                    edge_entry["relation"] = str(edge['relation'])
                if include_attributes:
                    attrs = {k: v for k, v in edge.items() 
                           if k not in ['source', 'target', 'relation']}
                    if attrs:
                        edge_entry["attributes"] = attrs
            
            output["edges"].append(edge_entry)
        
        return json.dumps(output, indent=indent if not minimal else None)
    
    @staticmethod
    def generate_clean_gexf(graph_data: Dict, include_weights: bool = True, 
                          include_attributes: bool = False) -> str:
        """Generate clean GEXF output from graph data"""
        graph_data = GraphExporter.convert_to_serializable(graph_data)
        
        gexf = """<?xml version="1.0" encoding="UTF-8"?>
<gexf xmlns="http://www.gexf.net/1.3" version="1.3">
  <graph mode="static" defaultedgetype="directed">
    <nodes>
"""
        # Add nodes
        for node in graph_data.get('nodes', []):
            node_id = str(node.get('id'))
            node_type = node.get('type', 'node')
            
            gexf += f'      <node id="{node_id}" label="{node_type}">\n'
            
            if include_attributes:
                attrs = {k: v for k, v in node.items() 
                        if k not in ['id', 'type'] and v is not None}
                if attrs:
                    gexf += '        <attvalues>\n'
                    for k, v in attrs.items():
                        gexf += f'          <attvalue for="{k}" value="{v}"/>\n'
                    gexf += '        </attvalues>\n'
            
            gexf += '      </node>\n'
        
        # Add edges
        gexf += "    </nodes>\n    <edges>\n"
        
        for i, edge in enumerate(graph_data.get('edges', [])):
            weight = edge.get('weight', 1) if include_weights else 1
            relation_type = edge.get('relation', 'RELATES')
            
            gexf += (
                f'      <edge id="e{i}" '
                f'source="{edge.get("source")}" '
                f'target="{edge.get("target")}" '
                f'weight="{weight}" '
                f'label="{relation_type}"/>\n'
            )
        
        gexf += "    </edges>\n  </graph>\n</gexf>"
        return gexf

   