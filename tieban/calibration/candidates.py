# -*- coding: utf-8 -*-
"""候选生成 —— 枚举 60 个刻分偏移并冻结快照。

防过拟合的关键：候选与其条文预测在用户提供任何六亲事实【之前】一次算完并冻结；
之后补充事实只允许重新评分（rescore），不得重算候选。
"""
import csv, io, os, datetime
from .types import Candidate, CalculationSnapshot, ALGORITHM_VERSION
from . import tables as T

_DEFAULT_DB = os.path.join(os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.abspath(__file__)))), "DB", "List.csv")


def load_articles(path=None):
    """条文号 -> 断语。List.csv 为 UTF-8-BOM。"""
    path = path or _DEFAULT_DB
    out = {}
    with io.open(path, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            try:
                out[int(r["条文数"])] = (r.get("吉凶断词") or "").strip()
            except (TypeError, ValueError):
                continue
    return out


def enumerate_candidates(base_slots, articles, relations=None):
    """对每个偏移槽 0..59，让每个六亲从各自基点平移同样多，生成预测。

    base_slots: {关系: 初刻基点槽位}
    返回 [Candidate] * 60（即使 base_slots 为空也返回 60 个空预测候选，
    以保证快照结构稳定、下游可判定「证据不足」）。
    """
    rels = list(relations or base_slots.keys())
    out = []
    for shift in range(T.SLOTS):
        preds = {}
        for r in rels:
            if r not in base_slots:
                continue
            k = (base_slots[r] + shift) % T.SLOTS
            num = T.article_number(r, k)
            preds[r] = {
                "slot": k,
                "ganzhi": T.slot_to_ganzhi(k),
                "zodiac": T.slot_to_zodiac(k),
                "article": num,
                "text": articles.get(num, ""),
                "table": T.LIUDU_TABLES[r][0],
            }
        out.append(Candidate(offset=shift * T.STEP, slot=shift, predictions=preds))
    return out


def build_snapshot(birth_data, strategy, gender="男", marriage_count=1, articles=None):
    """一次性生成并冻结。"""
    articles = articles if articles is not None else load_articles()
    rels = T.relations_for(gender, marriage_count)
    base = strategy.base_slots(birth_data, rels)
    cands = enumerate_candidates(base, articles, rels)
    return CalculationSnapshot(
        algorithm_version=ALGORITHM_VERSION,
        generated_at=datetime.datetime.now().isoformat(timespec="seconds"),
        birth_data=dict(birth_data or {}),
        base_slots=base,
        candidates=cands,
    )
