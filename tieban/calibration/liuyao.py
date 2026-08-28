# -*- coding: utf-8 -*-
"""六爻纳甲与六亲爻定位。

【来源声明】本模块用的是**通行六爻（纳甲筮法）规则**，不是从本项目那两本铁板神数
书里抄来的。之所以敢用，是因为《入门诀窍秘笈》子书页056-057 列出的六组纳甲
（乾 壬戌壬申壬午 / 兑 丁丑丁卯丁巳 / 震 庚戌庚申庚午 / 巽 辛卯辛巳辛未 /
兑 丁未丁酉丁亥 / 坤 乙卯乙巳乙未）与通行纳甲逐项吻合，见 tests 中的对照断言。

书页069 只交代了「父母爻取最近世爻者、妻财爻与官鬼爻取最近应爻者」，
世应定位与六亲配属的具体规则书中未列，故取通行规则补足。
若日后发现该派另有其法，替换本模块即可，上游 qigua/calibration 不受影响。
"""

# 卦 -> 三爻阴阳，自下而上，1=阳
TRIGRAM_BITS = {
    "乾": (1, 1, 1), "兑": (1, 1, 0), "离": (1, 0, 1), "震": (1, 0, 0),
    "巽": (0, 1, 1), "坎": (0, 1, 0), "艮": (0, 0, 1), "坤": (0, 0, 0),
}
BITS_TO_TRIGRAM = {v: k for k, v in TRIGRAM_BITS.items()}

# 八卦纳甲：(内卦三爻干支自下而上, 外卦三爻干支自下而上)
NAJIA = {
    "乾": (("甲子", "甲寅", "甲辰"), ("壬午", "壬申", "壬戌")),
    "坤": (("乙未", "乙巳", "乙卯"), ("癸丑", "癸亥", "癸酉")),
    "震": (("庚子", "庚寅", "庚辰"), ("庚午", "庚申", "庚戌")),
    "巽": (("辛丑", "辛亥", "辛酉"), ("辛未", "辛巳", "辛卯")),
    "坎": (("戊寅", "戊辰", "戊午"), ("戊申", "戊戌", "戊子")),
    "离": (("己卯", "己丑", "己亥"), ("己酉", "己未", "己巳")),
    "艮": (("丙辰", "丙午", "丙申"), ("丙戌", "丙子", "丙寅")),
    "兑": (("丁巳", "丁卯", "丁丑"), ("丁亥", "丁酉", "丁未")),
}

PALACE_WUXING = {"乾": "金", "兑": "金", "坤": "土", "艮": "土",
                 "震": "木", "巽": "木", "坎": "水", "离": "火"}

ZHI_WUXING = {"子": "水", "丑": "土", "寅": "木", "卯": "木", "辰": "土", "巳": "火",
              "午": "火", "未": "土", "申": "金", "酉": "金", "戌": "土", "亥": "水"}

SHENG = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}   # 我生者
KE = {"木": "土", "土": "水", "水": "火", "火": "金", "金": "木"}      # 我克者


def liuqin(palace_wx, zhi_wx):
    """以卦宫五行为「我」，判某爻地支五行的六亲属性。"""
    if zhi_wx == palace_wx:
        return "兄弟"
    if SHENG[zhi_wx] == palace_wx:
        return "父母"          # 生我者
    if SHENG[palace_wx] == zhi_wx:
        return "子孙"          # 我生者
    if KE[zhi_wx] == palace_wx:
        return "官鬼"          # 克我者
    return "妻财"              # 我克者


def _build_palaces():
    """按八宫卦序生成六十四卦：首卦→一世→…→五世→游魂→归魂。"""
    out = {}
    for pal in TRIGRAM_BITS:
        base = list(TRIGRAM_BITS[pal] + TRIGRAM_BITS[pal])
        seq = [(tuple(base), 6)]                      # 本宫首卦，世在六爻
        cur = list(base)
        for i in range(5):                            # 一世~五世：自初爻起依次变
            cur[i] ^= 1
            seq.append((tuple(cur), i + 1))
        you = list(cur); you[3] ^= 1                  # 游魂：五世卦第四爻变回
        seq.append((tuple(you), 4))
        gui = list(you); gui[0:3] = TRIGRAM_BITS[pal] # 归魂：内卦复为本宫卦
        seq.append((tuple(gui), 3))
        for bits, shi in seq:
            out[bits] = (pal, shi)
    return out


PALACE_TABLE = _build_palaces()


def hexagram(lower, upper):
    """由上下卦名给出完整卦象。爻序 1..6 自下而上。"""
    if lower not in TRIGRAM_BITS or upper not in TRIGRAM_BITS:
        raise ValueError("未知卦名 %r / %r" % (lower, upper))
    bits = TRIGRAM_BITS[lower] + TRIGRAM_BITS[upper]
    palace, shi = PALACE_TABLE[bits]
    ying = shi + 3 if shi <= 3 else shi - 3
    pal_wx = PALACE_WUXING[palace]

    gz = list(NAJIA[lower][0]) + list(NAJIA[upper][1])
    yao = []
    for i, g in enumerate(gz, 1):
        zhi = g[1]
        yao.append({
            "pos": i, "ganzhi": g, "zhi": zhi, "wuxing": ZHI_WUXING[zhi],
            "liuqin": liuqin(pal_wx, ZHI_WUXING[zhi]),
            "shi": i == shi, "ying": i == ying,
        })
    return {"lower": lower, "upper": upper, "palace": palace,
            "palace_wuxing": pal_wx, "shi": shi, "ying": ying, "yao": yao}


def pick_yao(hexa, liuqin_name, anchor):
    """取指定六亲的爻；多个时按书页069取距锚爻（世/应）最近者。"""
    anchor_pos = hexa["shi"] if anchor == "shi" else hexa["ying"]
    cand = [y for y in hexa["yao"] if y["liuqin"] == liuqin_name]
    if not cand:
        return None
    return min(cand, key=lambda y: (abs(y["pos"] - anchor_pos), y["pos"]))


def yao_zhi_for_relations(hexa, gender="男"):
    """按书页069给出各六亲应取的爻地支。

    父母爻取最近「世」爻；妻财爻（男命看妻）、官鬼爻（女命看夫）取最近「应」爻。
    """
    out = {}
    fu = pick_yao(hexa, "父母", "shi")
    if fu:
        out["father"] = out["mother"] = fu["zhi"]
    if gender == "女":
        gy = pick_yao(hexa, "官鬼", "ying")
        if gy:
            out["husband"] = gy["zhi"]
    else:
        qc = pick_yao(hexa, "妻财", "ying")
        if qc:
            out["spouse1"] = qc["zhi"]
    return out
