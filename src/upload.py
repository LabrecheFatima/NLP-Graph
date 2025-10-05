import streamlit as st 
import zipfile 
import pandas as pd
import io
import os
from typing import List, Dict, Any, Union
from src.process import process_excel_data, process_text_data, process_multiple_files
from src.visualization_neo4j import create_direct_neo4j_visualization
from src.neo4j_client import Neo4jClient

import logging
import docx

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize Neo4j client
@st.cache_resource
def init_neo4j_client():
    """Initialize Neo4j client"""
    try:
        NEO4J_URI = st.secrets.get("NEO4J_URI", "neo4j+s://6d8b243c.databases.neo4j.io")
        NEO4J_USERNAME = st.secrets.get("NEO4J_USERNAME", "neo4j")
        NEO4J_PASSWORD = st.secrets.get("NEO4J_PASSWORD", "MczFmfme4pG7s1hHYWZ7OxD7AjySQes5ckUI_gNve4E")
        return Neo4jClient(NEO4J_URI, NEO4J_USERNAME, NEO4J_PASSWORD)
    except Exception as e:
        st.error(f"Neo4j connection failed: {str(e)}")
        return None

def extract_files_from_zip(uploaded_file) -> List[Dict[str, Any]]:
    """
    Extract multiple file types from ZIP archive
    Returns list of file data with type and content
    """
    try:
        files_data = []
        
        with zipfile.ZipFile(io.BytesIO(uploaded_file.getvalue()), 'r') as z:
            for filename in z.namelist():
                # Skip directories and hidden files
                if filename.endswith('/') or filename.startswith('.'):
                    continue
                
                file_ext = os.path.splitext(filename)[1].lower()
                
                with z.open(filename) as file:
                    if file_ext in ['.xlsx', '.xls']:
                        # Excel file
                        temp_file = io.BytesIO()
                        temp_file.write(file.read())
                        temp_file.seek(0)
                        df = pd.read_excel(temp_file)
                        files_data.append({
                            'filename': filename,
                            'type': 'excel',
                            'data': df
                        })
                    
                    elif file_ext in ['.csv']:
                        # CSV file
                        content = file.read().decode('utf-8', errors='ignore')
                        df = pd.read_csv(io.StringIO(content))
                        files_data.append({
                            'filename': filename,
                            'type': 'excel',  # Process CSV like Excel
                            'data': df
                        })
                    
                    elif file_ext in ['.txt', '.md', '.rtf']:
                        # Text files
                        try:
                            text_content = file.read().decode('utf-8', errors='ignore')
                        except:
                            text_content = file.read().decode('latin-1', errors='ignore')
                        
                        files_data.append({
                            'filename': filename,
                            'type': 'text',
                            'data': text_content
                        })
                    
                    elif file_ext in ['.docx']:
                        # Word document (basic text extraction)
                        try:
                            doc = docx.Document(io.BytesIO(file.read()))
                            text_content = '\n'.join([paragraph.text for paragraph in doc.paragraphs])
                            files_data.append({
                                'filename': filename,
                                'type': 'text',
                                'data': text_content
                            })
                        except ImportError:
                            st.warning(f"Cannot process {filename}: python-docx not installed")
                        except Exception as e:
                            st.warning(f"Error processing {filename}: {str(e)}")
        
        return files_data
            
    except zipfile.BadZipFile:
        st.error('Invalid ZIP file')
        return []
    except Exception as e:
        st.error(f'Error processing ZIP file: {str(e)}')
        return []

def process_single_file(uploaded_file) -> Dict[str, Any]:
    """
    Process a single uploaded file
    """
    file_ext = os.path.splitext(uploaded_file.name)[1].lower()
    
    try:
        if file_ext in ['.xlsx', '.xls']:
            # Excel file
            df = pd.read_excel(uploaded_file)
            return {
                'filename': uploaded_file.name,
                'type': 'excel',
                'data': df
            }
        
        elif file_ext in ['.csv']:
            # CSV file
            df = pd.read_csv(uploaded_file)
            return {
                'filename': uploaded_file.name,
                'type': 'excel',  # Process like Excel
                'data': df
            }
        
        elif file_ext in ['.txt', '.md', '.rtf']:
            # Text files
            try:
                text_content = uploaded_file.read().decode('utf-8')
            except:
                uploaded_file.seek(0)
                text_content = uploaded_file.read().decode('latin-1', errors='ignore')
            
            return {
                'filename': uploaded_file.name,
                'type': 'text',
                'data': text_content
            }
        
        elif file_ext in ['.docx']:
            # Word document
            try:
                doc = docx.Document(uploaded_file)
                text_content = '\n'.join([paragraph.text for paragraph in doc.paragraphs])
                return {
                    'filename': uploaded_file.name,
                    'type': 'text',
                    'data': text_content
                }
            except ImportError:
                st.error("Cannot process Word documents: python-docx not installed")
                return None
            except Exception as e:
                st.error(f"Error processing Word document: {str(e)}")
                return None
        
        else:
            st.error(f"Unsupported file type: {file_ext}")
            return None
            
    except Exception as e:
        st.error(f"Error processing file {uploaded_file.name}: {str(e)}")
        return None

def process_files(uploaded_files: List, upload_method: str, relation_filter: str = None, batch_processing: bool = True):
    """
    Process the uploaded files and create knowledge graph
    """
    try: 
        with st.spinner("🔄 Processing files..."):
            files_data = []
            
            if upload_method == "ZIP Archive":
                # Extract from ZIP
                files_data = extract_files_from_zip(uploaded_files[0])
                
            else:
                # Process individual files
                for uploaded_file in uploaded_files:
                    file_data = process_single_file(uploaded_file)
                    if file_data:
                        files_data.append(file_data)
            
            if not files_data:
                st.error("No valid files found to process")
                return
            
            # Show processing information
            st.info(f"Found {len(files_data)} files to process:")
            for file_data in files_data:
                file_type_icon = "📊" if file_data['type'] == 'excel' else "📝"
                st.write(f"{file_type_icon} {file_data['filename']} ({file_data['type']})")
        
        # Process the data
        with st.spinner("🧠 Extracting knowledge graph..."):
            if len(files_data) == 1:
                # Single file processing
                file_data = files_data[0]
                if file_data['type'] == 'text':
                    processed_data = process_text_data(
                        file_data['data'], 
                        relation_filter if relation_filter else None
                    )
                else:
                    processed_data = process_excel_data(
                        file_data['data'], 
                        relation_filter if relation_filter else None
                    )
            else:
                # Multi-file processing
                processed_data = process_multiple_files(
                    files_data, 
                    relation_filter if relation_filter else None
                )
            
            if not processed_data.get('nodes') and not processed_data.get('edges'):
                st.warning("No knowledge graph could be extracted from the provided files. Please check your data format and content.")
                return
        
        # Store in Neo4j
        with st.spinner("💾 Storing in Neo4j database..."):
            neo4j_client = init_neo4j_client()
            
            if neo4j_client:
                success = neo4j_client.store_knowledge_graph(processed_data)
                
                if success:
                    st.session_state['graph_data'] = processed_data
                    st.session_state['processed_files'] = [f['filename'] for f in files_data]
                    st.success("✅ Knowledge graph successfully created and stored in Neo4j!")
                    
                    st.session_state['current_page'] = 'visualization'  # Change page
                    st.rerun()
                    
                   
                else:
                    st.error("Failed to store knowledge graph in Neo4j")
    except Exception as e:
        st.error(f"An error occurred during file processing: {e}")
    

def upload_file(): 
    st.title("📁 Upload Files")
    
    with st.expander("⚙️ Processing Settings"):
        relation_filter = st.text_input(
            "Relation Filter (optional)",
            placeholder="e.g., 'released on', 'located in', 'works for'",
            help="Filter relationships to specific types. Leave empty to include all relationships."
        )
        
        batch_processing = st.checkbox(
            "Enable Batch Processing",
            value=True,
            help="Process data in batches for better performance with large files"
        )

    with st.expander("Processing Time Notice"):
        st.warning("""
        **Processing Times (approximate):**
        - Small files (< 1MB): 10-30 seconds
        - Medium files (1-10MB): 1-5 minutes
        - Large files (> 10MB): 5-15 minutes
        
        Data will be stored in Neo4j graph database for advanced analytics.
        """)

    
    upload_method = st.radio(
        "Choose upload method:",
        ["Single File", "ZIP Archive", "Multiple Files"]
    )
    
    uploaded_files = []
    
    if upload_method == "Single File":
        uploaded_file = st.file_uploader(
            "Choose a file",
            type=['xlsx', 'xls', 'csv', 'txt', 'md', 'docx', 'rtf'],
            help="Upload a single file for knowledge graph extraction"
        )
        if uploaded_file:
            uploaded_files = [uploaded_file]
    
    elif upload_method == "ZIP Archive":
        uploaded_file = st.file_uploader(
            "Choose a ZIP file",
            type=['zip'],
            help="Upload a ZIP file containing multiple documents"
        )
        if uploaded_file:
            uploaded_files = [uploaded_file]
    
    else:  # Multiple Files
        uploaded_files = st.file_uploader(
            "Choose multiple files",
            type=['xlsx', 'xls', 'csv', 'txt', 'md', 'docx', 'rtf'],
            accept_multiple_files=True,
            help="Upload multiple files to combine into one knowledge graph"
        )

    if uploaded_files:
        # Show file information
        st.subheader("📄 File Information")
        for i, file in enumerate(uploaded_files):
            file_size = len(file.getvalue()) if hasattr(file, 'getvalue') else 0
            st.write(f"{i+1}. **{file.name}** ({file_size:,} bytes)")
        
        # Processing button
        if st.button("🚀 Process Files", type="primary"):
            process_files(uploaded_files, upload_method, relation_filter, batch_processing)

if __name__ == "__main__":
    upload_file()