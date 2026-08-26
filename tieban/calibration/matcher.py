# -*- coding: utf-8 -*-
"""事实比对 —— 把候选的条文预测与用户提供的六亲事实逐项比对。

原则：
  · unknown 绝不等同 conflict（用户没说 ≠ 对不上）
  · 生肖(地支)可靠度高，作强证据；天干可靠度低（List.csv 存在错字与寅卯组错位），
    仅在用户明确给出完整干支时才比对，且标记 semantic_confidence
"""
from .types import Evidence, MATCH, CONFLICT, UNKNOWN, TIER_STRONG, TIER_MEDIUM
from . import tables as T

# 关系 -> (事实取值函数, 事实名)
def _spouse_of(inp):
    return inp.spouse


def compare(candidate, facts):
    """返回该候选下的全部 Evidence。"""
    ev = []
    preds = candidate.predictions

    # ---- 父 / 母 生肖（强证据） ----
    for rel, zod, gz, name in (
        ("father", facts.parents.father_zodiac, facts.parents.father_ganzhi, "father_zodiac"),
        ("mother", facts.parents.mother_zodiac, facts.parents.mother_ganzhi, "mother_zodiac"),
    ):
        p = preds.get(rel)
        if p is None:
            continue
        ev.append(_cmp_zodiac(name, p, zod))
        # 干支项恒生成：未提供时记为 unknown，追问模块据此发现「可问的点」
        ev.append(_cmp_ganzhi(name.replace("_zodiac", "_ganzhi"), p, gz))

    # ---- 配偶（强证据；本表给完整干支，判别力最高） ----
    sp = facts.spouse
    for rel in ("spouse1", "husband"):
        p = preds.get(rel)
        if p is None:
            continue
        ev.append(_cmp_zodiac("spouse_zodiac", p, sp.zodiac))
        ev.append(_cmp_ganzhi("spouse_ganzhi", p, sp.ganzhi))
    return ev


def _cmp_zodiac(fact_name, pred, actual):
    if not actual:
        return Evidence(fact=fact_name, tier=TIER_STRONG, expected=pred["zodiac"],
                        actual=None, status=UNKNOWN,
                        article_number=pred["article"], article_text=pred["text"])
    try:
        same = T.zodiac_to_zhi_index(actual) == T.zodiac_to_zhi_index(pred["zodiac"])
    except ValueError:
        return Evidence(fact=fact_name, tier=TIER_STRONG, expected=pred["zodiac"],
                        actual=actual, status=UNKNOWN,
                        article_number=pred["article"], article_text=pred["text"])
    return Evidence(fact=fact_name, tier=TIER_STRONG, expected=pred["zodiac"], actual=actual,
                    status=MATCH if same else CONFLICT,
                    article_number=pred["article"], article_text=pred["text"])


def _cmp_ganzhi(fact_name, pred, actual):
    # 天干维度可靠度较低，标记 low 以便降权
    status = UNKNOWN
    if actual:
        status = MATCH if actual == pred["ganzhi"] else CONFLICT
    return Evidence(fact=fact_name, tier=TIER_MEDIUM, expected=pred["ganzhi"], actual=actual,
                    status=status, article_number=pred["article"],
                    article_text=pred["text"], semantic_confidence="low")
