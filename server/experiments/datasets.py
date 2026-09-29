"""
Експериментальні набори даних для дослідження методів трасування вимог.
Завантажуються з окремих JSON-файлів у каталозі server/experiments/data/:
  - dataset_s.json (20 вимог, автентифікація, Ground Truth)
  - dataset_m.json (60 вимог, 4 модулі, Ground Truth 110 зв'язків, cross-cutting)
  - new_requirement.json (REQ-NEW-01, Ground Truth impact)
  - dataset_l.json (300 вимог для стрес-тестування масштабованості)
"""

import os
import json
from typing import List, Dict, Tuple

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")

class RequirementItem:
    def __init__(self, req_id: str, text: str, component: str, aoc: Dict[str, str], rae: Dict[str, str]):
        self.id = req_id
        self.text = text
        self.component = component
        self.aoc = aoc
        self.rae = rae
        self.structured_data = json.dumps(aoc, ensure_ascii=False)

    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "text": self.text,
            "component": self.component,
            "aoc": self.aoc,
            "rae": self.rae
        }

def _load_json(filename: str) -> Dict:
    path = os.path.join(DATA_DIR, filename)
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

# ==============================================================================
# 1. ЗАВАНТАЖЕННЯ DATASET-S (Small: 20 вимог, 1 компонент)
# ==============================================================================
_data_s = _load_json("dataset_s.json")
DATASET_S_RAW = [
    (r["id"], r["text"], r["aoc"], r["rae"])
    for r in _data_s["requirements"]
]
DATASET_S_GT_PAIRS = [tuple(p) for p in _data_s["ground_truth_pairs"]]

def build_dataset_small() -> Tuple[List[RequirementItem], List[Tuple[str, str]]]:
    """Повертає Dataset-S (20 вимог) та еталонні зв'язки Ground Truth."""
    reqs = [
        RequirementItem(r["id"], r["text"], r["component"], r["aoc"], r["rae"])
        for r in _data_s["requirements"]
    ]
    gt_pairs = [tuple(p) for p in _data_s["ground_truth_pairs"]]
    return reqs, gt_pairs

# ==============================================================================
# 2. ЗАВАНТАЖЕННЯ DATASET-M (Medium: 60 вимог, 4 компоненти)
# ==============================================================================
_data_m = _load_json("dataset_m.json")
COMPONENTS = _data_m.get("components", [
    "Автентифікація та доступ",
    "Керування вимогами та проектами",
    "Трасування та семантичний аналіз",
    "Експорт та аналітична звітність"
])
CROSS_CUTTING_REQUIREMENT_IDS = _data_m.get("cross_cutting_ids", [
    "REQ-S-13", "REQ-M-22", "REQ-M-40", "REQ-M-57", "REQ-NEW-01"
])

def build_dataset_medium() -> Tuple[List[RequirementItem], List[Tuple[str, str]]]:
    """Повертає Dataset-M (60 вимог) та повну розмітку еталонних системних зв'язків."""
    reqs = [
        RequirementItem(r["id"], r["text"], r["component"], r["aoc"], r["rae"])
        for r in _data_m["requirements"]
    ]
    gt_pairs = [tuple(p) for p in _data_m["ground_truth_pairs"]]
    return reqs, gt_pairs

# ==============================================================================
# 3. СЦЕНАРІЙ ДОДАВАННЯ НОВОЇ ВИМОГИ (Change Impact Analysis)
# ==============================================================================
_data_new = _load_json("new_requirement.json")
_nr = _data_new["requirement"]
NEW_REQUIREMENT = RequirementItem(
    req_id=_nr["id"],
    text=_nr["text"],
    component=_nr["component"],
    aoc=_nr["aoc"],
    rae=_nr["rae"]
)
EXPECTED_IMPACT_PAIRS = [tuple(p) for p in _data_new["expected_impact_pairs"]]

# ==============================================================================
# 4. ЗАВАНТАЖЕННЯ DATASET-L (Large: 300 вимог для стрес-тестування)
# ==============================================================================
_data_l = _load_json("dataset_l.json")

def build_dataset_large() -> List[RequirementItem]:
    """Повертає набір Dataset-L (300 вимог) для перевірки обчислювальної складності O(N^2)."""
    return [
        RequirementItem(r["id"], r["text"], r["component"], r["aoc"], r["rae"])
        for r in _data_l["requirements"]
    ]

# ==============================================================================
# 5. ЗАВАНТАЖЕННЯ DATASET-RENT (Система прокату інструментів: 20 вимог)
# ==============================================================================
def build_dataset_rent() -> Tuple[List[RequirementItem], List[Tuple[str, str]], List[str]]:
    """Повертає Dataset-RENT (20 вимог) та еталонні зв'язки Ground Truth."""
    data_rent = _load_json("dataset_rent.json")
    reqs = [
        RequirementItem(r["id"], r["text"], r["component"], r["aoc"], r["rae"])
        for r in data_rent["requirements"]
    ]
    gt_pairs = [tuple(p) for p in data_rent["ground_truth_pairs"]]
    cross_cutting = data_rent.get("cross_cutting_ids", [])
    return reqs, gt_pairs, cross_cutting

