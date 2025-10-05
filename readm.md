# Knowledge Graph Builder - Instructor Documentation

## Program Overview
This Streamlit application processes both structured and unstructured data to build interactive knowledge graphs using:
- spaCy for NLP processing
- Neo4j for graph visualization
- NLTK for text preprocessing

[Watch the Demo Video](./assets/neo4j_presentation.mp4)

## Dataset Descriptions

### 1. Structured Data: `wiski_sentences.zip`
**Location:** `data/structured_data/wiki_sentences zip`  
**Source:** Kaggle (Wikipedia Sentences Dataset)  
**Format:** ZIP containing EXCEL files  
**Contents:**
- Columns: `[sentence_id, sentence_text]`

### 2. Unstructured Data: `wiki_sentences.zip`
**Location:** `data\unstructured_data\International_Climate_Polic.txt`  
**Source:** Academia.edu (article about climate policy deadlocks)

**Format:** TXT


**Note**
you have to create an account in neo4j aura to run the application

**Standard Execution:**
```bash
python -m spacy download en_core_web_sm

streamlit run main.py

