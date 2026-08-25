# -*- coding: utf-8 -*-
"""六亲考刻 —— 数据结构定义。

术语对照：
  流度表   六亲取数表，形如 条文号 = base + 10*k, k=0..59
  k        六十甲子索引，k = 地支序*5 + 天干槽
  偏移     刻分偏移，单位「分」；1 槽 = 10 分
"""
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any

ALGORITHM_VERSION = "tieban_calibration_v1"

# ---------- 输入 ----------

@dataclass
class ParentFacts:
    father_zodiac: Optional[str] = None      # 鼠/牛/...
    mother_zodiac: Optional[str] = None
    father_ganzhi: Optional[str] = None      # 甲子 等，若已知年柱
    mother_ganzhi: Optional[str] = None
    death_order: Optional[str] = None        # father_first/mother_first/both_alive/unknown

@dataclass
class SiblingFacts:
    total: Optional[int] = None              # 同胞手足总数
    brothers: Optional[int] = None
    sisters: Optional[int] = None
    birth_order: Optional[int] = None
    only_child: Optional[bool] = None

@dataclass
class SpouseFacts:
    zodiac: Optional[str] = None
    ganzhi: Optional[str] = None
    marriage_count: Optional[int] = None
    married: Optional[bool] = None

@dataclass
class ChildFacts:
    total: Optional[int] = None
    sons: Optional[int] = None
    daughters: Optional[int] = None

@dataclass
class FamilyCalibrationInput:
    parents: ParentFacts = field(default_factory=ParentFacts)
    siblings: SiblingFacts = field(default_factory=SiblingFacts)
    spouse: SpouseFacts = field(default_factory=SpouseFacts)
    children: ChildFacts = field(default_factory=ChildFacts)

# ---------- 证据 ----------

MATCH, CONFLICT, UNKNOWN = "match", "conflict", "unknown"

# 证据强度：一级客观事实 / 二级中等事实 / 三级解释性事实
TIER_STRONG, TIER_MEDIUM, TIER_SOFT = "strong", "medium", "soft"

@dataclass
class Evidence:
    fact: str                    # father_zodiac 等
    tier: str
    expected: Any                # 条文预测值
    actual: Any                  # 用户提供值
    status: str                  # match/conflict/unknown
    article_number: Optional[int] = None
    article_text: str = ""
    weight: float = 0.0          # 实际计入的分值（含正负）
    semantic_confidence: str = "high"   # high/low，古文语义不确定时降级

@dataclass
class Candidate:
    offset: int                              # 刻分偏移（分）
    slot: int                                # 偏移槽位 0..59
    predictions: Dict[str, Dict[str, Any]]   # 六亲 -> {ganzhi, zodiac, article, text}
    evidences: List[Evidence] = field(default_factory=list)
    match_score: float = 0.0
    conflict_score: float = 0.0
    unknown_count: int = 0

    @property
    def score(self) -> float:
        return self.match_score - self.conflict_score

@dataclass
class CalculationSnapshot:
    """第一次生成后冻结。补充事实只能重新评分，不得重算候选。"""
    algorithm_version: str
    generated_at: str
    birth_data: Dict[str, Any]
    base_slots: Dict[str, int]               # 六亲 -> 起卦得到的初刻基点槽位
    candidates: List[Candidate]
    frozen: bool = True
