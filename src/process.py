import pandas as pd
import spacy
from spacy.matcher import Matcher  
from tqdm import tqdm
from collections import defaultdict
import re
from typing import List, Dict, Any, Union
import nltk
from nltk.tokenize import sent_tokenize
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Download required NLTK data
try:
    nltk.data.find('tokenizers/punkt')
except LookupError:
    nltk.download('punkt')

# Load spaCy model with error handling
try:
    nlp = spacy.load('en_core_web_sm')
except OSError:
    logger.error("spaCy model 'en_core_web_sm' not found. Please install it with: python -m spacy download en_core_web_sm")
    raise

# Optimize spaCy pipeline for better performance
nlp.max_length = 10000000  # Increase max length for large documents

# Disable unnecessary components for better performance
disabled_pipes = ['ner', 'textcat'] if 'textcat' in nlp.pipe_names else ['ner']
nlp.disable_pipes(*[pipe for pipe in disabled_pipes if pipe in nlp.pipe_names])


class TextProcessor:
    def __init__(self, batch_size: int = 100):
        self.batch_size = batch_size
        self.matcher = Matcher(nlp.vocab)
        self._setup_patterns()

       
    
    def _setup_patterns(self):
        patterns = [
            # Subject-Verb-Object pattern
            [{'DEP':'nsubj'}, {'POS':'VERB'}, {'DEP':'dobj'}],
            # Subject-Verb-Preposition-Object pattern
            [{'DEP':'nsubj'}, {'POS':'VERB'}, {'DEP':'prep'}, {'DEP':'pobj'}],
            # Compound relations
            [{'DEP':'nsubj'}, {'POS':'VERB'}, {'DEP':'compound'}, {'DEP':'dobj'}]
        ]
        # Clear existing patterns first
        self.matcher = Matcher(nlp.vocab)
        for i, pattern in enumerate(patterns):
            self.matcher.add(f"relation_pattern_{i}", [pattern])


    def preprocess_text(self, text: str) -> List[str]:
        """
        Preprocess text and split into sentences
        """
        if not text or not text.strip():
            return []
        
        # Clean the text
        text = re.sub(r'\s+', ' ', text.strip())
        text = re.sub(r'[^\w\s\.\,\;\:\!\?\-\']', ' ', text)
        
        # Split into sentences using NLTK for better accuracy
        try:
            sentences = sent_tokenize(text)
        except:
            # Fallback to simple splitting
            sentences = [s.strip() for s in re.split(r'[.!?]+', text) if s.strip()]
        
        # Filter out very short sentences and clean them
        filtered_sentences = []
        for sent in sentences:
            sent = sent.strip()
            if len(sent) > 10 and len(sent.split()) >= 3:  # At least 3 words
                filtered_sentences.append(sent)
        
        return filtered_sentences
    
    def get_entities_batch(self, sentences: List[str]) -> List[List[str]]:
        """
        Extract entities from sentences in batches for better performance
        """
        if not sentences:
            return []
        
        entity_pairs = []
        
        # Process in batches using spaCy's nlp.pipe for efficiency
        batch_docs = list(nlp.pipe(sentences, batch_size=self.batch_size))
        
        for doc in batch_docs:
            if doc.ents:
                ents= [e.text for e in doc.ents]
                if len(ents) >=2:
                    entity_pairs.append([ents[0], ents[1]])
                    continue
            ent1, ent2 = "", ""
            prv_tok_dep = ""
            prv_tok_text = ""
            prefix = ""
            modifier = ""
            
            for tok in doc:
                if tok.dep_ != "punct":
                    # Handle compound words
                    if tok.dep_ == "compound":
                        prefix = tok.text
                        if prv_tok_dep == "compound":
                            prefix = prv_tok_text + " " + tok.text
                    
                    # Handle modifiers
                    if tok.dep_.endswith("mod"):
                        modifier = tok.text
                        if prv_tok_dep == "compound":
                            modifier = prv_tok_text + " " + tok.text
                    
                    # Extract subjects
                    if "subj" in tok.dep_:
                        ent1 = f"{modifier} {prefix} {tok.text}".strip()
                        prefix = ""
                        modifier = ""
                        prv_tok_dep = ""
                        prv_tok_text = ""
                    
                    # Extract objects
                    if "obj" in tok.dep_:
                        ent2 = f"{modifier} {prefix} {tok.text}".strip()
                
                # Update variables
                prv_tok_dep = tok.dep_
                prv_tok_text = tok.text
            
            entity_pairs.append([ent1.strip(), ent2.strip()])
        
        return entity_pairs
    
    def get_relations_batch(self, sentences: List[str]) -> List[str]:
        """
        Extract relations from sentences in batches
        """
        if not sentences:
            return []
        
        relations = []
        batch_docs = list(nlp.pipe(sentences, batch_size=self.batch_size, disable=['ner']))
        
        for doc in batch_docs:
            matches = self.matcher(doc)
            if matches:
                # Use the last match (usually the most relevant)
                k = len(matches) - 1
                span = doc[matches[k][1]:matches[k][2]]
                relations.append(span.text.strip())
            else:
                # Fallback to finding ROOT verb
                root_tokens = [token for token in doc if token.dep_ == "ROOT"]
                if root_tokens:
                    relations.append(root_tokens[0].text)
                else:
                    relations.append("related")
        
        return relations


def process_text_data(text_content: str, relation_filter: str = None) -> Dict[str, Any]:
    """
    Process unstructured text data and create knowledge graph
    
    Args:
        text_content: Raw text content
        relation_filter: Optional relation to filter by (e.g., "released on")
    
    Returns:
        Dict containing the knowledge graph structure
    """
    if not text_content or not text_content.strip():
        return {"nodes": [], "edges": []}
    
    logger.info("Starting text processing...")
    
    # Initialize processor
    processor = TextProcessor(batch_size=100)
    
    # Preprocess and split text into sentences
    sentences = processor.preprocess_text(text_content)
    logger.info(f"Extracted {len(sentences)} sentences from text")
    
    if not sentences:
        return {"nodes": [], "edges": []}
    
    # Process in batches for better performance
    logger.info("Extracting entities and relations...")
    
    # Extract entities and relations in batches
    entity_pairs = processor.get_entities_batch(sentences)
    relations = processor.get_relations_batch(sentences)
    
    # Create knowledge graph DataFrame
    source = [pair[0] for pair in entity_pairs if pair[0]]
    target = [pair[1] for pair in entity_pairs if pair[1]]
    
    # Ensure all lists have the same length
    min_length = min(len(source), len(target), len(relations))
    source = source[:min_length]
    target = target[:min_length]
    relations = relations[:min_length]
    
    kg_df = pd.DataFrame({
        'source': source, 
        'target': target, 
        'edge': relations
    })
    
    # Remove empty entries
    kg_df = kg_df[(kg_df['source'].str.strip() != '') & 
                  (kg_df['target'].str.strip() != '') & 
                  (kg_df['edge'].str.strip() != '')]
    
    logger.info(f"Created knowledge graph with {len(kg_df)} relationships")
    
    # Apply relation filter if specified
    if relation_filter:
        kg_df_filtered = kg_df[kg_df['edge'].str.contains(relation_filter, case=False, na=False)]
        logger.info(f"Filtered to {len(kg_df_filtered)} relationships containing '{relation_filter}'")
    else:
        kg_df_filtered = kg_df
    
    if kg_df_filtered.empty:
        logger.warning("No relationships found after filtering")
        return {"nodes": [], "edges": []}
    
    # Extract nodes and create attributes
    source_filtered = kg_df_filtered['source']
    target_filtered = kg_df_filtered['target']
    
    nodes = set(source_filtered.tolist() + target_filtered.tolist())
    node_attributes = defaultdict(dict)
    
    logger.info(f"Processing {len(nodes)} unique nodes...")
    
    # Process nodes in batches for entity recognition
    node_list = list(nodes)
    batch_size = 50
    
    for i in tqdm(range(0, len(node_list), batch_size), desc="Processing nodes"):
        batch_nodes = node_list[i:i + batch_size]
        batch_docs = list(nlp.pipe(batch_nodes, batch_size=batch_size))
        
        for node, doc in zip(batch_nodes, batch_docs):
            if not node.strip():
                continue
            
            # Determine entity type
            entity_type = "Object"  # Default
            if doc.ents:
                entity_type = doc.ents[0].label_
            elif any(token.ent_type_ for token in doc):
                ent_types = [token.ent_type_ for token in doc if token.ent_type_]
                entity_type = max(set(ent_types), key=ent_types.count)
            
            # Get POS tag
            pos_tags = [token.pos_ for token in doc if token.pos_]
            pos = max(set(pos_tags), key=pos_tags.count) if pos_tags else "NOUN"
            
            # Calculate frequency
            frequency = ((source_filtered == node).sum() + 
                        (target_filtered == node).sum())
            
            node_attributes[node] = {
                "type": entity_type,
                "pos": pos,
                "frequency": int(frequency)
            }
    
    # Build final knowledge graph structure
    knowledge_graph = {
        "nodes": [
            {"id": node, "attributes": attrs}
            for node, attrs in node_attributes.items()
            if node.strip()
        ],
        "edges": [
            {"source": row["source"], "target": row["target"], "value": row["edge"]}
            for _, row in kg_df_filtered.iterrows()
            if row["source"].strip() and row["target"].strip()
        ]
    }
    
    logger.info(f"Knowledge graph created with {len(knowledge_graph['nodes'])} nodes and {len(knowledge_graph['edges'])} edges")
    
    return knowledge_graph


def process_excel_data(df: pd.DataFrame, relation_filter: str = None) -> Dict[str, Any]:
    """
    Process Excel/CSV data (enhanced version of original function)
    """
    if 'sentence' not in df.columns:
        # Try to find text columns
        text_columns = df.select_dtypes(include=['object']).columns
        if len(text_columns) == 0:
            raise ValueError("No text columns found in the data")
        
        # Use the first text column or look for common names
        text_col = None
        for col in ['text', 'content', 'sentence', 'sentences']:
            if col in df.columns:
                text_col = col
                break
        
        if not text_col:
            text_col = text_columns[0]
            logger.info(f"Using column '{text_col}' as text source")
        
        df = df.rename(columns={text_col: 'sentence'})
    
    # Initialize processor
    processor = TextProcessor(batch_size=100)
    
    # Filter out null/empty sentences
    valid_sentences = df['sentence'].dropna().astype(str)
    valid_sentences = valid_sentences[valid_sentences.str.strip() != '']
    
    if valid_sentences.empty:
        return {"nodes": [], "edges": []}
    
    logger.info(f"Processing {len(valid_sentences)} sentences from Excel data...")
    
    # Convert to list for batch processing
    sentences_list = valid_sentences.tolist()
    
    # Extract entities and relations in batches
    entity_pairs = processor.get_entities_batch(sentences_list)
    relations = processor.get_relations_batch(sentences_list)
    
    # Create knowledge graph
    source = [pair[0] for pair in entity_pairs if pair[0]]
    target = [pair[1] for pair in entity_pairs if pair[1]]
    
    # Ensure consistent lengths
    min_length = min(len(source), len(target), len(relations))
    source = source[:min_length]
    target = target[:min_length]
    relations = relations[:min_length]
    
    kg_df = pd.DataFrame({'source': source, 'target': target, 'edge': relations})
    
    # Clean the data
    kg_df = kg_df[(kg_df['source'].str.strip() != '') & 
                  (kg_df['target'].str.strip() != '') & 
                  (kg_df['edge'].str.strip() != '')]
    
    # Apply relation filter
    if relation_filter:
        kg_df_filtered = kg_df[kg_df['edge'].str.contains(relation_filter, case=False, na=False)]
    else:
        kg_df_filtered = kg_df
    
    if kg_df_filtered.empty:
        return {"nodes": [], "edges": []}
    
    # Process nodes (same as in process_text_data)
    source_filtered = kg_df_filtered['source']
    target_filtered = kg_df_filtered['target']
    
    nodes = set(source_filtered.tolist() + target_filtered.tolist())
    node_attributes = defaultdict(dict)
    
    # Process nodes in batches
    node_list = list(nodes)
    batch_size = 50
    
    for i in tqdm(range(0, len(node_list), batch_size), desc="Processing nodes"):
        batch_nodes = node_list[i:i + batch_size]
        batch_docs = list(nlp.pipe(batch_nodes, batch_size=batch_size))
        
        for node, doc in zip(batch_nodes, batch_docs):
            if not node.strip():
                continue
            
            entity_type = "Object"
            if doc.ents:
                entity_type = doc.ents[0].label_
            elif any(token.ent_type_ for token in doc):
                ent_types = [token.ent_type_ for token in doc if token.ent_type_]
                entity_type = max(set(ent_types), key=ent_types.count)
            
            pos_tags = [token.pos_ for token in doc if token.pos_]
            pos = max(set(pos_tags), key=pos_tags.count) if pos_tags else "NOUN"
            
            frequency = ((source_filtered == node).sum() + 
                        (target_filtered == node).sum())
            
            node_attributes[node] = {
                "type": entity_type,
                "pos": pos,
                "frequency": int(frequency)
            }
    
    # Build final structure
    knowledge_graph = {
        "nodes": [
            {"id": node, "attributes": attrs}
            for node, attrs in node_attributes.items()
            if node.strip()
        ],
        "edges": [
            {"source": row["source"], "target": row["target"], "value": row["edge"]}
            for _, row in kg_df_filtered.iterrows()
            if row["source"].strip() and row["target"].strip()
        ]
    }
    
    return knowledge_graph


def process_multiple_files(files_data: List[Dict[str, Union[str, pd.DataFrame]]], 
                          relation_filter: str = None) -> Dict[str, Any]:
    """
    Process multiple files and combine their knowledge graphs
    
    Args:
        files_data: List of dicts with 'type' ('text' or 'excel') and 'data' keys
        relation_filter: Optional relation filter
    
    Returns:
        Combined knowledge graph
    """
    all_nodes = {}
    all_edges = []
    
    for file_data in files_data:
        file_type = file_data['type']
        data = file_data['data']
        
        if file_type == 'text':
            kg = process_text_data(data, relation_filter)
        elif file_type == 'excel':
            kg = process_excel_data(data, relation_filter)
        else:
            continue
        
        # Merge nodes (combine frequencies for duplicates)
        for node in kg.get('nodes', []):
            node_id = node['id']
            if node_id in all_nodes:
                # Combine frequencies
                all_nodes[node_id]['attributes']['frequency'] += node['attributes'].get('frequency', 0)
            else:
                all_nodes[node_id] = node
        
        # Add edges
        all_edges.extend(kg.get('edges', []))
    
    # Remove duplicate edges
    unique_edges = []
    seen_edges = set()
    
    for edge in all_edges:
        edge_key = (edge['source'], edge['target'], edge['value'])
        if edge_key not in seen_edges:
            unique_edges.append(edge)
            seen_edges.add(edge_key)
    
    return {
        "nodes": list(all_nodes.values()),
        "edges": unique_edges
    }