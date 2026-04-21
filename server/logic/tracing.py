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

# Basic stop words for RU and UA
STOP_WORDS = {
    'и', 'в', 'во', 'не', 'что', 'он', 'на', 'я', 'с', 'со', 'как', 'а', 'то', 'все', 'она', 'так', 'его', 'но', 'да', 'ты', 'к', 'у', 'же', 'вы', 'за', 'бы', 'по', 'только', 'ее', 'мне', 'было', 'вот', 'от', 'меня', 'еще', 'нет', 'о', 'из', 'ему', 'теперь', 'когда', 'даже', 'ну', 'вдруг', 'ли', 'если', 'уже', 'или', 'ни', 'быть', 'был', 'него', 'до', 'вас', 'нибудь', 'опять', 'уж', 'вам', 'ведь', 'там', 'потом', 'себя', 'ничего', 'ей', 'может', 'они', 'тут', 'где', 'есть', 'надо', 'ней', 'для', 'мы', 'тебя', 'их', 'чем', 'была', 'сам', 'чтоб', 'без', 'будто', 'чего', 'раз', 'тоже', 'себе', 'под', 'будет', 'ж', 'тогда', 'кто', 'этот', 'того', 'потому', 'этого', 'какой', 'совсем', 'ним', 'здесь', 'этом', 'один', 'почти', 'мой', 'тем', 'чтобы',
    'і', 'та', 'у', 'в', 'не', 'що', 'на', 'також', 'для', 'за', 'до', 'як', 'про', 'це', 'при', 'від', 'але', 'все', 'чи', 'було', 'його', 'який', 'під', 'цього', 'через', 'хоча', 'після', 'цих', 'тому', 'проте', 'вона', 'ними', 'лише', 'може', 'коли', 'свої', 'він', 'саме', 'були', 'цьому', 'яка', 'які', 'яку', 'того', 'цієї', 'всі', 'був', 'навіть', 'має', 'вони', 'й', 'же', 'ж', 'ще', 'б', 'би', 'ні', 'ти', 'ми', 'ви', 'мене', 'мені', 'нам', 'вас', 'їх', 'їм', 'ними'
}

def preprocess_text(text):
    # Lowercase and remove punctuation, preserving Cyrillic
    text = text.lower()
    text = re.sub(r'[^\w\s]', ' ', text)
    words = text.split()
    
    # Filter stop words and short noise
    filtered_words = [w for w in words if w not in STOP_WORDS and len(w) > 2]
    
    # Very simple pseudo-stemming for RU/UA (take first 5-6 chars)
    stemmed = []
    for w in filtered_words:
        if len(w) <= 5:
            stemmed.append(w)
        else:
            # Strip common suffixes
            w = re.sub(r'(ий|ий|а|я|е|о|и|і|у|ю|ів|ов|ам|ами|ах|ого|ому|им|ими|ій)$', '', w)
            stemmed.append(w[:6])
            
    return stemmed

def lexical_trace(reqs, threshold=0.1): # Lowered default threshold
    start_time = time.time()
    links = []
    
    # Preprocess all requirements
    processed_reqs = [set(preprocess_text(r.text)) for r in reqs]
    
    for i in range(len(reqs)):
        words_i = processed_reqs[i]
        if not words_i: continue
            
        for j in range(i + 1, len(reqs)):
            words_j = processed_reqs[j]
            if not words_j: continue
                
            intersection = words_i.intersection(words_j)
            if not intersection: continue
                
            # Use Dice coefficient for better balance than strict max-denominator
            score = (2 * len(intersection)) / (len(words_i) + len(words_j))
            
            if score >= threshold:
                links.append({
                    "source_id": str(reqs[i].id),
                    "target_id": str(reqs[j].id),
                    "similarity_score": float(score),
                    "method": "Lexical"
                })
                
    execution_time = time.time() - start_time
    return links, execution_time

def tfidf_trace(reqs, threshold=0.1): # Lowered default threshold
    start_time = time.time()
    links = []
    
    # For TF-IDF, we'll use slightly different preprocessing
    texts = [" ".join(preprocess_text(r.text)) for r in reqs]
    # Filter out empty texts to avoid vocabulary errors
    valid_texts = [t for t in texts if t.strip()]
    if len(valid_texts) < 2:
        return [], 0
        
    # 'char_wb' focuses on characters within word boundaries
    vectorizer = TfidfVectorizer(
        analyzer='char_wb', 
        ngram_range=(2, 5), # Slightly wider range
        min_df=1,
        token_pattern=None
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

def lsa_trace(reqs, threshold=0.1): # Lowered default threshold
    start_time = time.time()
    links = []
    
    texts = [" ".join(preprocess_text(r.text)) for r in reqs]
    valid_texts = [t for t in texts if t.strip()]
    if len(valid_texts) < 2:
        return [], 0
        
    # LSA works better with character n-grams for small datasets
    vectorizer = TfidfVectorizer(analyzer='char_wb', ngram_range=(2, 5))
    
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

def bert_trace(reqs, threshold=0.3): # Lowered default threshold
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
                    "source_id": str(reqs[i].id),
                    "target_id": str(reqs[j].id),
                    "similarity_score": float(score),
                    "method": "BERT"
                })
                
    execution_time = time.time() - start_time
    return links, execution_time
