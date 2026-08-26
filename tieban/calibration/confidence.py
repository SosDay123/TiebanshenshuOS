# -*- coding: utf-8 -*-
"""置信度 —— 高/中/低。刻意不输出百分比，避免被误读为统计概率。"""
from .types import MATCH, CONFLICT, TIER_STRONG

HIGH, MEDIUM, LOW = "high", "medium", "low"


def _strong_matches(cand):
    return sum(1 for e in cand.evidences
               if e.tier == TIER_STRONG and e.status == MATCH)


def _has_strong_conflict(cand):
    return any(e.tier == TIER_STRONG and e.status == CONFLICT for e in cand.evidences)


def evaluate(ranked, weights):
    """ranked: 已按分数降序的候选。返回 (置信度, 理由, 是否需要补充证据)。"""
    if not ranked or not ranked[0].evidences:
        return LOW, "没有可用证据", True
    top = ranked[0]
    tied = [c for c in ranked if c.score == top.score]
    runner = next((c for c in ranked if c.score < top.score), None)
    lead = top.score - runner.score if runner else top.score
    sm = _strong_matches(top)

    if len(tied) > 1:
        return LOW, "有 %d 个候选并列第一，无法区分" % len(tied), True
    if _has_strong_conflict(top):
        return LOW, "首位候选存在客观事实冲突", True

    cfg = weights["confidence"]
    if sm >= cfg["high"]["min_strong_matches"] and lead >= cfg["high"]["min_lead"]:
        return HIGH, "%d 条独立强事实吻合，且领先第二名 %g 分" % (sm, lead), False
    if sm >= cfg["medium"]["min_strong_matches"] and lead >= cfg["medium"]["min_lead"]:
        return MEDIUM, "%d 条强事实吻合，领先 %g 分" % (sm, lead), True
    return LOW, "仅 %d 条强事实吻合，证据不足" % sm, True
