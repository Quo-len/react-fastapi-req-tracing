import time
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sentence_transformers import SentenceTransformer
import re

# Load model lazily
_semantic_model = None

def get_semantic_model():
    global _semantic_model
    if _semantic_model is None:
        # Using a multilingual model for UA, EN, RU support
        _semantic_model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
    return _semantic_model

def preprocess_text(text):
    # Lowercase and remove punctuation, preserving Cyrillic
    text = text.lower()
    # \w in Python 3 regex matches Unicode characters, including Cyrillic
    text = re.sub(r'[^\w\s]', '', text)
    return text

def lexical_trace(reqs, threshold=0.5):
    start_time = time.time()
    links = []
    
    # Simple word overlap
    req_texts = [preprocess_text(r.text).split() for r in reqs]
    
    for i in range(len(reqs)):
        for j in range(i + 1, len(reqs)):
            words_i = set(req_texts[i])
            words_j = set(req_texts[j])
            
            if not words_i or not words_j:
                continue
                
            overlap = words_i.intersection(words_j)
            score = len(overlap) / max(len(words_i), len(words_j))
            
            if score >= threshold:
                links.append({
                    "source_id": reqs[i].id,
                    "target_id": reqs[j].id,
                    "similarity_score": float(score),
                    "method": "Lexical"
                })
                
    execution_time = time.time() - start_time
    return links, execution_time

def tfidf_trace(reqs, threshold=0.5):
    start_time = time.time()
    links = []
    
    texts = [preprocess_text(r.text) for r in reqs]
    if not texts:
        return [], 0
        
    vectorizer = TfidfVectorizer()
    tfidf_matrix = vectorizer.fit_transform(texts)
    
    cosine_sim = cosine_similarity(tfidf_matrix, tfidf_matrix)
    
    for i in range(len(reqs)):
        for j in range(i + 1, len(reqs)):
            score = cosine_sim[i][j]
            if score >= threshold:
                links.append({
                    "source_id": reqs[i].id,
                    "target_id": reqs[j].id,
                    "similarity_score": float(score),
                    "method": "TF-IDF"
                })
                
    execution_time = time.time() - start_time
    return links, execution_time

def semantic_trace(reqs, threshold=0.5):
    start_time = time.time()
    links = []
    
    texts = [r.text for r in reqs]
    if not texts:
        return [], 0
        
    model = get_semantic_model()
    embeddings = model.encode(texts)
    
    cosine_sim = cosine_similarity(embeddings, embeddings)
    
    for i in range(len(reqs)):
        for j in range(i + 1, len(reqs)):
            score = cosine_sim[i][j]
            if score >= threshold:
                links.append({
                    "source_id": reqs[i].id,
                    "target_id": reqs[j].id,
                    "similarity_score": float(score),
                    "method": "Semantic"
                })
                
    execution_time = time.time() - start_time
    return links, execution_time
