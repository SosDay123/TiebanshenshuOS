# -*- coding: utf-8 -*-
"""动态追问 —— 找出最能区分当前并列候选的、尚未提供的客观事实。"""
from .types import UNKNOWN, TIER_STRONG

# 事实 -> (问题, 客观性排序权重；越大越客观)
QUESTION_BANK = {
    "spouse_ganzhi":  ("你配偶是哪一年出生的（干支或公历年）？", 5),
    "spouse_zodiac":  ("你配偶属什么生肖？", 4),
    "father_zodiac":  ("你父亲属什么生肖？", 4),
    "mother_zodiac":  ("你母亲属什么生肖？", 4),
    "father_ganzhi":  ("你父亲是哪一年出生的？", 3),
    "mother_ganzhi":  ("你母亲是哪一年出生的？", 3),
}


def recommend(ranked, limit=3):
    """在并列/接近的候选之间，挑判别力最高的未知事实提问。

    判别力 = 该事实在这批候选中取值的不同种数（种数越多越能拆开它们）。
    """
    if not ranked:
        return []
    top = ranked[0].score
    contenders = [c for c in ranked if top - c.score <= 1]
    if len(contenders) < 2:
        return []

    unknown_facts = {e.fact for c in contenders for e in c.evidences if e.status == UNKNOWN}
    scored = []
    for fact in unknown_facts:
        if fact not in QUESTION_BANK:
            continue
        vals = {e.expected for c in contenders for e in c.evidences if e.fact == fact}
        text, objectivity = QUESTION_BANK[fact]
        scored.append({
            "fact": fact,
            "question": text,
            "discriminating_power": len(vals),
            "objectivity": objectivity,
        })
    scored.sort(key=lambda d: (-d["discriminating_power"], -d["objectivity"]))
    return [d for d in scored if d["discriminating_power"] > 1][:limit]
