# -*- coding: utf-8 -*-
"""起卦 —— 由出生四柱定各六亲的「初刻基点」。

书页68：以出生【年】干支起卦考父母，【月】考兄弟姐妹，【日】考夫妻，【时】考子女。
书页69：从卦式中取六亲爻的地支；父母爻取最近「世」爻，妻财爻/官鬼爻取最近「应」爻。

【TODO_REQUIRES_AUTHENTIC_RULE】
书页68给出唯一算例：「甲子年，单数1；『1』为坎作上卦；双数天干6、地支6，两6相加为12，
弃10不用，以2数『坤』作下卦」→ 水地比卦。
但书页515「洛书天干河图地支所属图」的扫描件无法唯一确定完整的干支→生成数对照：
  · 河图五行生成数给 甲乙=木=3/8，与算例要求的 甲=1/6 不符
  · 太玄数（书页528，已在 main.py:167 实现）给 甲己=9，同样不符
故本模块不臆造该对照表。默认策略 ManualBaseStrategy 要求调用方直接提供各六亲的爻地支
（术者本可由卦式读出）；待取得可靠依据后，实现 AuthenticQiGuaStrategy 替换即可，
下游（候选枚举、评分、证据链）完全不受影响。
"""
from .tables import zodiac_to_zhi_index

#: 已验证成立的部分：卦数用后天九宫数（书页68算例 1=坎、2=坤），
#: 与 main.py:187 的 HOU_TIAN_GUA_NUM 一致。
HOU_TIAN_GUA_NUM = {"坎": 1, "坤": 2, "震": 3, "巽": 4, "中": 5,
                    "乾": 6, "兑": 7, "艮": 8, "离": 9}

PILLAR_FOR = {           # 六亲 -> 取哪一柱起卦（书页68）
    "father": "year", "mother": "year",
    "siblings": "month",
    "spouse1": "day", "spouse2": "day", "spouse3": "day", "spouse4": "day",
    "husband": "day",
    "children": "hour",
}


class QiGuaStrategy:
    """起卦策略接口。base_slots() 返回 {关系: 初刻基点槽位}。"""
    name = "abstract"

    def base_slots(self, bazi, relations):
        raise NotImplementedError


class ManualBaseStrategy(QiGuaStrategy):
    """由调用方直接给出各六亲爻的地支（或生肖）。

    这是当前唯一有据可依的路径：术者从卦式读出六亲爻地支后填入。
    """
    name = "manual"

    def __init__(self, yao_zhi):
        # yao_zhi: {关系: 地支或生肖}
        self._yao = dict(yao_zhi or {})

    def base_slots(self, bazi, relations):
        out = {}
        for r in relations:
            z = self._yao.get(r)
            if z is None:
                continue                      # 缺基点的六亲直接不参与
            out[r] = zodiac_to_zhi_index(z) * 5
        return out


class UnavailableStrategy(QiGuaStrategy):
    """未提供爻地支时的占位：不产出任何基点，系统据此报告证据不足。"""
    name = "unavailable"
    reason = "TODO_REQUIRES_AUTHENTIC_RULE: 起卦干支→生成数对照缺乏可靠依据"

    def base_slots(self, bazi, relations):
        return {}
