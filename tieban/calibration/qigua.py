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
from . import liuyao as _ly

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


# ==============================================================================
# 起卦数据表
# 出处：《中国绝学·第八集》所收《铁版神数入门诀窍秘笈》子书页 046-047
#   〈河洛配数例〉〈地支取数例〉〈天干配卦、日主配卦、地支配卦、洛书数、卦爻〉总表
# 注意：该书子书页 048 明言「此天干数和河洛配数不同」——
#   解码条文号用 TIAN_GAN_CODE（甲1乙6丙2丁7戊3己8庚4辛9壬5癸0），
#   起卦用下列 河洛配数 / 地支生成数 / 配卦表，两者不可混用。
# ==============================================================================

#: 地支取数（河图生成数）：亥子一六水，寅卯三八真，巳午二七火，申酉四九金，辰戌丑未五同归
DI_ZHI_HETU = {
    "亥": (1, 6), "子": (1, 6), "寅": (3, 8), "卯": (3, 8),
    "巳": (2, 7), "午": (2, 7), "申": (4, 9), "酉": (4, 9),
    "辰": (5, 10), "戌": (5, 10), "丑": (5, 10), "未": (5, 10),
}

#: 天干配卦 -> (卦名, 洛书数)
TIAN_GAN_GUA = {
    "甲": ("乾", 6), "壬": ("乾", 6), "乙": ("坤", 2), "癸": ("坤", 2),
    "丙": ("艮", 8), "丁": ("兑", 7), "戊": ("坎", 1), "己": ("离", 9),
    "庚": ("震", 3), "辛": ("巽", 4),
}

#: 日主配卦（地支 -> 卦名）
DI_ZHI_GUA = {
    "卯": "乾", "酉": "乾", "丑": "坤", "未": "艮", "申": "艮",
    "辰": "兑", "子": "坎", "亥": "坎", "巳": "离", "午": "离",
    "寅": "震", "戌": "巽",
}

_NUM_TO_GUA = {v: k for k, v in HOU_TIAN_GUA_NUM.items() if k != "中"}


class AuthenticQiGuaStrategy(QiGuaStrategy):
    """按《入门诀窍秘笈》子书页068算例起卦。

    算例（甲子年）：
      上卦 <- 地支生数 1 -> 坎
      下卦 <- 天干洛书数(甲->乾->6) + 地支成数(子->6) = 12，弃10得 2 -> 坤
      上坎下坤 = 水地比卦
    本策略以该唯一算例为依据实现；书中未给出更多验算，故仍标注可替换。
    """
    name = "authentic_v1"

    def gua_from_ganzhi(self, gan, zhi):
        sheng, cheng = DI_ZHI_HETU[zhi]
        upper = _NUM_TO_GUA.get(sheng % 10 or 10)
        n = TIAN_GAN_GUA[gan][1] + cheng
        if n > 10:
            n -= 10
        lower = _NUM_TO_GUA.get(n)
        return upper, lower

    def base_slots(self, bazi, relations, gender="男"):
        """书页68：年干支起卦考父母，日干支起卦考夫妻。

        起卦得上下卦后，用 liuyao 模块（通行纳甲）取六亲爻地支，
        再换算成流度表的初刻基点槽位。
        """
        out = {}
        year, day = (bazi or {}).get("year"), (bazi or {}).get("day")
        if year and len(year) == 2:
            h = self.hexagram_of(year[0], year[1])
            if h:
                fu = _ly.pick_yao(h, "父母", "shi")
                if fu:
                    out["father"] = out["mother"] = zodiac_to_zhi_index(fu["zhi"]) * 5
        if day and len(day) == 2:
            h = self.hexagram_of(day[0], day[1])
            if h:
                name, anchor = ("官鬼", "ying") if gender == "女" else ("妻财", "ying")
                y = _ly.pick_yao(h, name, anchor)
                if y:
                    key = "husband" if gender == "女" else "spouse1"
                    out[key] = zodiac_to_zhi_index(y["zhi"]) * 5
        return {k: v for k, v in out.items() if k in relations}

    def hexagram_of(self, gan, zhi):
        """干支 -> 完整卦象；落中宫(无卦可配)时返回 None。"""
        up, lo = self.gua_from_ganzhi(gan, zhi)
        if up is None or lo is None:
            return None
        return _ly.hexagram(lo, up)
