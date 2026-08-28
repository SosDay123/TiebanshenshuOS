# -*- coding: utf-8 -*-
"""六亲考刻 —— 编排层。

流程：起卦定基点 → 枚举60候选并冻结 → 事实评分排除 → 置信度 → 追问建议。
补充事实时复用同一 snapshot，只 rescore。
"""
from dataclasses import asdict
from . import candidates as _cand, scorer as _scorer, confidence as _conf, questions as _q
from .types import ALGORITHM_VERSION, MATCH, CONFLICT, UNKNOWN
from .qigua import ManualBaseStrategy, UnavailableStrategy, AuthenticQiGuaStrategy


def build(birth_data, yao_zhi=None, gender="男", marriage_count=1, articles=None,
          bazi=None):
    """生成并冻结候选快照。

    优先级：显式给出的 yao_zhi > 由八字自动起卦 > 无从起卦（UnavailableStrategy）。
    自动起卦按书页68「年干支考父母、日干支考夫妻」，落中宫者不产出基点。
    """
    if yao_zhi:
        strategy = ManualBaseStrategy(yao_zhi)
    elif bazi:
        strategy = _AutoStrategy(bazi, gender)
    else:
        strategy = UnavailableStrategy()
    return _cand.build_snapshot(birth_data, strategy, gender, marriage_count, articles)


class _AutoStrategy(AuthenticQiGuaStrategy):
    """把八字与性别绑上，适配 base_slots(bazi, relations) 的调用签名。"""
    name = "authentic_auto"

    def __init__(self, bazi, gender):
        self._bazi, self._gender = bazi, gender

    def base_slots(self, _ignored, relations):
        return AuthenticQiGuaStrategy.base_slots(
            self, self._bazi, relations, gender=self._gender)


def calibrate(snapshot, facts, weights=None):
    """对已冻结的快照按事实评分。返回可直接 JSON 化的结果。"""
    weights = weights or _scorer.load_weights()
    ranked = _scorer.rescore(snapshot, facts, weights)
    conf, reason, need_more = _conf.evaluate(ranked, weights)

    recommended = None
    if not need_more and ranked:
        top = ranked[0]
        recommended = {
            "offset": top.offset, "slot": top.slot,
            "score": top.score, "confidence": conf,
            "label": _label(top.offset),
        }
    return {
        "algorithm_version": ALGORITHM_VERSION,
        "generated_at": snapshot.generated_at,
        "base_slots": snapshot.base_slots,
        "recommended": recommended,
        "confidence": conf,
        "confidence_reason": reason,
        "needs_more_evidence": need_more,
        "recommended_questions": _q.recommend(ranked),
        "candidates": [_dump(c) for c in ranked],
        "notes": [
            "刻分为术数内部索引，不等同于钟表时间；本系统不推断具体出生分钟。",
            "得分为规则匹配分，非统计概率。",
        ],
    }


def _label(offset):
    return "初刻" if offset == 0 else "初刻推进 %d 分" % offset


def _dump(c):
    return {
        "offset": c.offset, "slot": c.slot, "label": _label(c.offset),
        "score": c.score, "match_score": c.match_score,
        "conflict_score": c.conflict_score, "unknown_count": c.unknown_count,
        "predictions": c.predictions,
        "matches":   [asdict(e) for e in c.evidences if e.status == MATCH],
        "conflicts": [asdict(e) for e in c.evidences if e.status == CONFLICT],
        "unknown":   [asdict(e) for e in c.evidences if e.status == UNKNOWN],
    }
