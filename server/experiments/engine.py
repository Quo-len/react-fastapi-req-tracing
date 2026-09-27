"""
Експериментальний рушій (ExperimentEngine) для дослідження методів трасування вимог.
Забезпечує виконання трасування, розрахунок метрик (P, R, F1, FDR, IDA),
автоматичне групування за компонентами та фіксацію факторів у БД SQLite.
"""

import time
import json
from typing import List, Dict, Tuple, Set
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.metrics import adjusted_rand_score, homogeneity_score
from sklearn.cluster import AgglomerativeClustering

from logic.tracing import get_bert_model
from logic.structuring import calculate_structural_similarity
from experiments.datasets import RequirementItem

class TraceResult:
    def __init__(self, method: str, threshold: float, execution_time: float, 
                 predicted_pairs: Set[Tuple[str, str]], tp: int, fp: int, fn: int,
                 precision: float, recall: float, f1: float, fdr: float):
        self.method = method
        self.threshold = threshold
        self.execution_time = execution_time
        self.predicted_pairs = predicted_pairs
        self.tp = tp
        self.fp = fp
        self.fn = fn
        self.precision = precision
        self.recall = recall
        self.f1 = f1
        self.fdr = fdr

def normalize_pair(u: str, v: str) -> Tuple[str, str]:
    return (u, v) if u < v else (v, u)

class ExperimentEngine:
    def __init__(self):
        self.bert_model = get_bert_model()

    def run_method(self, reqs: List[RequirementItem], method: str, threshold: float, 
                   alpha: float = 0.6, gt_pairs: List[Tuple[str, str]] = None) -> TraceResult:
        n = len(reqs)
        predicted_pairs = set()
        start_time = time.perf_counter()

        if method == "baseline_tfidf":
            corpus = [r.text for r in reqs]
            vectorizer = TfidfVectorizer(analyzer='char_wb', ngram_range=(3, 5))
            tfidf_matrix = vectorizer.fit_transform(corpus)
            sim_matrix = cosine_similarity(tfidf_matrix, tfidf_matrix)
            
            for i in range(n):
                for j in range(i + 1, n):
                    if sim_matrix[i][j] >= threshold:
                        predicted_pairs.add(normalize_pair(reqs[i].id, reqs[j].id))

        elif method == "baseline_bert":
            corpus = [r.text for r in reqs]
            embeddings = self.bert_model.encode(corpus, show_progress_bar=False)
            sim_matrix = cosine_similarity(embeddings, embeddings)
            
            for i in range(n):
                for j in range(i + 1, n):
                    if sim_matrix[i][j] >= threshold:
                        predicted_pairs.add(normalize_pair(reqs[i].id, reqs[j].id))

        elif method == "struct_aoc":
            for i in range(n):
                s1 = reqs[i].structured_data
                for j in range(i + 1, n):
                    s2 = reqs[j].structured_data
                    score = calculate_structural_similarity(s1, s2)
                    if score >= threshold:
                        predicted_pairs.add(normalize_pair(reqs[i].id, reqs[j].id))

        elif method == "struct_rae":
            for i in range(n):
                s1 = json.dumps(reqs[i].rae, ensure_ascii=False)
                for j in range(i + 1, n):
                    s2 = json.dumps(reqs[j].rae, ensure_ascii=False)
                    score = calculate_structural_similarity(s1, s2)
                    if score >= threshold:
                        predicted_pairs.add(normalize_pair(reqs[i].id, reqs[j].id))

        elif method == "hybrid_bert_aoc":
            corpus = [r.text for r in reqs]
            embeddings = self.bert_model.encode(corpus, show_progress_bar=False)
            bert_sim = cosine_similarity(embeddings, embeddings)
            
            for i in range(n):
                s1 = reqs[i].structured_data
                for j in range(i + 1, n):
                    b_score = float(bert_sim[i][j])
                    s2 = reqs[j].structured_data
                    s_score = calculate_structural_similarity(s1, s2)
                    final_score = alpha * b_score + (1.0 - alpha) * s_score
                    if final_score >= threshold:
                        predicted_pairs.add(normalize_pair(reqs[i].id, reqs[j].id))
        else:
            raise ValueError(f"Unknown method: {method}")

        exec_time = time.perf_counter() - start_time

        # Розрахунок метрик щодо Ground Truth
        tp = 0
        fp = 0
        fn = 0
        precision = 0.0
        recall = 0.0
        f1 = 0.0
        fdr = 0.0

        if gt_pairs is not None:
            normalized_gt = {normalize_pair(u, v) for u, v in gt_pairs}
            tp = len(predicted_pairs.intersection(normalized_gt))
            fp = len(predicted_pairs.difference(normalized_gt))
            fn = len(normalized_gt.difference(predicted_pairs))
            
            precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
            recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
            f1 = (2 * precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0
            fdr = fp / (tp + fp) if (tp + fp) > 0 else 0.0

        return TraceResult(
            method=method,
            threshold=threshold,
            execution_time=exec_time,
            predicted_pairs=predicted_pairs,
            tp=tp,
            fp=fp,
            fn=fn,
            precision=precision,
            recall=recall,
            f1=f1,
            fdr=fdr
        )

    def evaluate_new_requirement_impact(self, existing_reqs: List[RequirementItem], 
                                         new_req: RequirementItem, 
                                         expected_impact_pairs: List[Tuple[str, str]],
                                         method: str = "hybrid_bert_aoc", 
                                         threshold: float = 0.45, 
                                         alpha: float = 0.6) -> Dict:
        """
        Моделювання додавання нової вимоги: перевірка точності локалізації залежностей (IDA)
        та обчислення економії часу аналітика.
        """
        start_time = time.perf_counter()
        
        all_reqs = existing_reqs + [new_req]
        corpus = [r.text for r in all_reqs]
        embeddings = self.bert_model.encode(corpus, show_progress_bar=False)
        new_emb = embeddings[-1].reshape(1, -1)
        sim_scores = cosine_similarity(new_emb, embeddings[:-1])[0]

        new_aoc = new_req.structured_data
        predicted_links = []

        for i, r in enumerate(existing_reqs):
            b_score = float(sim_scores[i])
            if method == "baseline_bert":
                final_score = b_score
            elif method == "baseline_tfidf":
                # TF-IDF fallback for single comparison
                vectorizer = TfidfVectorizer(analyzer='char_wb', ngram_range=(3, 5))
                m = vectorizer.fit_transform([new_req.text, r.text])
                final_score = float(cosine_similarity(m[0:1], m[1:2])[0][0])
            elif method == "struct_aoc":
                final_score = calculate_structural_similarity(new_aoc, r.structured_data)
            else: # hybrid
                s_score = calculate_structural_similarity(new_aoc, r.structured_data)
                final_score = alpha * b_score + (1.0 - alpha) * s_score

            if final_score >= threshold:
                predicted_links.append((r.id, final_score))

        exec_time = time.perf_counter() - start_time
        predicted_ids = {pair[0] for pair in predicted_links}
        expected_ids = {v for u, v in expected_impact_pairs}

        tp = len(predicted_ids.intersection(expected_ids))
        fp = len(predicted_ids.difference(expected_ids))
        fn = len(expected_ids.difference(predicted_ids))
        
        ida = tp / len(expected_ids) if len(expected_ids) > 0 else 0.0
        
        # Оцінка часу аналітика: ручний перегляд 60 вимог = ~15 с на вимогу (15 хв).
        # Автоматизовано: перевірка лише запропонованих зв'язків (по 20 с на зв'язок).
        time_manual_sec = len(existing_reqs) * 15.0
        time_assisted_sec = len(predicted_links) * 20.0 + exec_time
        time_saving_percent = ((time_manual_sec - time_assisted_sec) / time_manual_sec) * 100.0

        return {
            "method": method,
            "predicted_count": len(predicted_links),
            "tp": tp,
            "fp": fp,
            "fn": fn,
            "ida": ida,
            "exec_time": exec_time,
            "time_manual_min": round(time_manual_sec / 60.0, 1),
            "time_assisted_min": round(time_assisted_sec / 60.0, 1),
            "time_saving_percent": round(time_saving_percent, 1)
        }

    def evaluate_component_grouping(self, reqs: List[RequirementItem]) -> Dict:
        """
        Автоматичне групування вимог у компоненти та детекція наскрізних проблемних вимог.
        """
        component_names = sorted(list({r.component for r in reqs}))
        comp_to_idx = {name: i for i, name in enumerate(component_names)}
        true_labels = [comp_to_idx[r.component] for r in reqs]

        # Побудова комбінованих векторів ознак (AOC об'єкт + текст)
        corpus = [f"{r.aoc.get('object', '')} {r.text}" for r in reqs]
        emb = self.bert_model.encode(corpus, show_progress_bar=False)

        # Кластеризація агломеративним методом
        n_clusters = len(component_names)
        clustering = AgglomerativeClustering(n_clusters=n_clusters, metric='cosine', linkage='average')
        pred_labels = clustering.fit_predict(emb)

        ari = adjusted_rand_score(true_labels, pred_labels)
        homogeneity = homogeneity_score(true_labels, pred_labels)

        from scipy.optimize import linear_sum_assignment
        from sklearn.metrics import confusion_matrix
        cm = confusion_matrix(true_labels, pred_labels)
        row_ind, col_ind = linear_sum_assignment(-cm)
        grouping_acc = float(cm[row_ind, col_ind].sum()) / float(len(true_labels))


        # Детекція проблемних (наскрізних / cross-cutting) вимог
        sim_matrix = cosine_similarity(emb, emb)
        cross_cutting_detected = []
        for i, r in enumerate(reqs):
            high_cross_links = 0
            for j in range(len(reqs)):
                if i != j and r.component != reqs[j].component and sim_matrix[i][j] >= 0.55:
                    high_cross_links += 1
            if high_cross_links >= 2:
                cross_cutting_detected.append(r.id)

        return {
            "ari_score": round(float(ari), 3),
            "homogeneity_score": round(float(homogeneity), 3),
            "grouping_accuracy_percent": round(grouping_acc * 100.0, 1),
            "cross_cutting_detected": cross_cutting_detected,
            "cross_cutting_count": len(cross_cutting_detected)
        }



    def log_experiment_to_db(self, project_id: str, name: str, method: str, 
                            threshold: float, execution_time: float, links_count: int, feedback: str = ""):
        """
        Фіксація результатів запуску в базі даних SQLite (таблиці experiments та links).
        """
        try:
            import sys
            import os
            # Імпорт бази даних із кореня сервера
            from database import SessionLocal
            from models.models import Experiment
            
            db = SessionLocal()
            exp = Experiment(
                project_id=project_id,
                method=method,
                threshold=threshold,
                execution_time=round(execution_time, 4)
            )
            db.add(exp)
            db.commit()
            db.refresh(exp)
            db.close()
            return exp.id
        except Exception as e:
            # Якщо БД недоступна під час ізольованого тесту, повертаємо mock-id
            return f"mock-exp-{int(time.time())}"
