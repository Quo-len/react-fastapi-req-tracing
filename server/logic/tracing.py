import time
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sentence_transformers import SentenceTransformer
import re
import os
from huggingface_hub import login

from sklearn.decomposition import TruncatedSVD

# Load model lazily
_bert_model = None

def get_bert_model():
    global _bert_model
    if _bert_model is None:
        # Login if token is provided in environment
        hf_token = os.getenv("HF_TOKEN")
        if hf_token:
            login(token=hf_token)
        
        # Using a highly-rated multilingual BERT-based model
        _bert_model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
    return _bert_model

def preprocess_text(text):
    # Lowercase and remove punctuation, preserving Cyrillic
    text = text.lower()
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
    
    texts = [r.text for r in reqs]
    if len(texts) < 2:
        return [], 0
        
    # Use character n-grams (3-5 chars) to better handle UA/RU morphology and typos
    # 'char_wb' focuses on characters within word boundaries
    vectorizer = TfidfVectorizer(
        analyzer='char_wb', 
        ngram_range=(3, 5),
        min_df=1,
        use_idf=True,
        smooth_idf=True
    )
    
    try:
        tfidf_matrix = vectorizer.fit_transform(texts)
        cosine_sim = cosine_similarity(tfidf_matrix, tfidf_matrix)
        
        for i in range(len(reqs)):
            for j in range(i + 1, len(reqs)):
                score = float(cosine_sim[i][j])
                if score >= threshold:
                    links.append({
                        "source_id": str(reqs[i].id),
                        "target_id": str(reqs[j].id),
                        "similarity_score": score,
                        "method": "TF-IDF"
                    })
    except Exception as e:
        print(f"TF-IDF error: {e}")
        return [], 0
                
    execution_time = time.time() - start_time
    return links, execution_time

def lsa_trace(reqs, threshold=0.5):
    start_time = time.time()
    links = []
    
    texts = [r.text for r in reqs]
    if len(texts) < 2:
        return [], 0
        
    # LSA works better with character n-grams for small datasets
    vectorizer = TfidfVectorizer(analyzer='char_wb', ngram_range=(3, 5))
    
    try:
        tfidf_matrix = vectorizer.fit_transform(texts)
        
        # Calculate optimal n_components for LSA
        n_features = tfidf_matrix.shape[1]
        n_samples = tfidf_matrix.shape[0]
        n_components = min(100, n_features - 1, n_samples - 1)
        
        if n_components < 1:
            return tfidf_trace(reqs, threshold)
            
        svd = TruncatedSVD(n_components=n_components, random_state=42)
        lsa_matrix = svd.fit_transform(tfidf_matrix)
        
        cosine_sim = cosine_similarity(lsa_matrix, lsa_matrix)
        
        for i in range(len(reqs)):
            for j in range(i + 1, len(reqs)):
                score = float(cosine_sim[i][j])
                # LSA scores can sometimes slightly exceed 1.0 or be negative due to SVD
                score = max(0.0, min(1.0, score))
                if score >= threshold:
                    links.append({
                        "source_id": str(reqs[i].id),
                        "target_id": str(reqs[j].id),
                        "similarity_score": score,
                        "method": "LSA"
                    })
    except Exception as e:
        print(f"LSA error: {e}")
        return [], 0
                
    execution_time = time.time() - start_time
    return links, execution_time

def bert_trace(reqs, threshold=0.5):
    start_time = time.time()
    links = []
    
    texts = [r.text for r in reqs]
    if not texts:
        return [], 0
        
    model = get_bert_model()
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
                    "method": "BERT"
                })
                
    execution_time = time.time() - start_time
    return links, execution_time
