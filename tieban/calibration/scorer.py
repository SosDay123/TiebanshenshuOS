# -*- coding: utf-8 -*-
"""评分 —— score = 匹配权重和 - 冲突权重和。权重来自 weights.json。"""
import json, os
from .types import MATCH, CONFLICT, UNKNOWN

_W_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "weights.json")


def load_weights(path=None):
    with open(path or _W_PATH, encoding="utf-8") as f:
        return json.load(f)


def score_candidate(candidate, evidences, weights):
    m = c = 0.0
    unk = 0
    factor = weights["low_semantic_confidence_factor"]
    for e in evidences:
        tier = weights[e.tier]
        if e.status == MATCH:
            w = tier["match"]
        elif e.status == CONFLICT:
            w = tier["conflict"]
        else:
            unk += 1
            e.weight = 0.0
            continue
        if e.semantic_confidence == "low":
            w *= factor
        e.weight = w
        if w >= 0:
            m += w
        else:
            c += -w
    candidate.evidences = evidences
    candidate.match_score, candidate.conflict_score, candidate.unknown_count = m, c, unk
    return candidate


def rescore(snapshot, facts, weights=None):
    """只重新评分，绝不重算候选。"""
    from .matcher import compare
    if not snapshot.frozen:
        raise RuntimeError("快照未冻结，拒绝评分")
    weights = weights or load_weights()
    for cand in snapshot.candidates:
        score_candidate(cand, compare(cand, facts), weights)
    return sorted(snapshot.candidates, key=lambda c: (-c.score, c.offset))
