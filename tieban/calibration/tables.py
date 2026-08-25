# -*- coding: utf-8 -*-
"""流度表 —— 六亲取数。

出处：《铁版神数大公开》(徐宇辳) 书页 68-73。
规律：条文号 = base + 10 * k，k = 地支序*5 + 天干槽，k = 0..59（六十甲子，地支为主序）。
每个地支占 50，内部按 +10 分 5 个天干槽；k%5==0 是「泛指槽」，断语常只写生肖。

本模块的 base 值均已逐条对照 DB/List.csv 验证（详见 tests/test_calibration.py::test_tables_verified）。
条文号解码规则（书页 63）：甲1 丙2 戊3 庚4 壬5 乙6 丁7 己8 辛9 癸0，月0 支0；
四字组合读作四位数，例「辛月月戊」= 9003 = 乾宫甲流度子位。
"""

TIAN_GAN = "甲乙丙丁戊己庚辛壬癸"
DI_ZHI = "子丑寅卯辰巳午未申酉戌亥"
SHENG_XIAO = "鼠牛虎兔龙蛇马羊猴鸡狗猪"

YANG_GAN = "甲丙戊庚壬"   # 配阳支（子寅辰午申戌）
YIN_GAN = "乙丁己辛癸"    # 配阴支（丑卯巳未酉亥）

STEP = 10          # 一个天干槽 = 10 分
SLOTS = 60         # 六十甲子
CYCLE = SLOTS * STEP   # 600 分 = 一轮生肖循环

# 关系 -> (表名, base, 适用条件)
LIUDU_TABLES = {
    "father":  ("乾宫甲流度", 9003,  None),
    "mother":  ("坤宫甲流度", 9605,  None),
    "spouse1": ("木宫甲流度", 9767,  "male"),    # 男命：正妻
    "spouse2": ("木宫甲乙度", 9818,  "male"),    # 男命：再娶
    "spouse3": ("戊木甲流度", 10622, "male"),
    "spouse4": ("庚木甲流度", 12002, "male"),
    "husband": ("金宫甲流度", 10363, "female"),  # 女命：看夫
}

# 尚未找到可靠依据的表，见书页 74：兄弟数查「比卦行度」，子女数从「艮」字着手。
# 书中仅提及表名，未列出 base，故不实现。
TODO_REQUIRES_AUTHENTIC_RULE = {
    "siblings": "兄弟数「比卦行度」表 —— 书页74提及，未列出",
    "children": "子女数「艮」表 —— 书页74提及，未列出",
}


def slot_to_ganzhi(k: int) -> str:
    """槽位 k -> 干支。k = 地支序*5 + 天干槽。"""
    if not 0 <= k < SLOTS:
        raise ValueError("槽位须在 0..59，收到 %r" % k)
    zi, si = divmod(k, 5)
    gan = (YANG_GAN if zi % 2 == 0 else YIN_GAN)[si]
    return gan + DI_ZHI[zi]


def slot_to_zodiac(k: int) -> str:
    return SHENG_XIAO[(k % SLOTS) // 5]


def ganzhi_to_slot(gz: str) -> int:
    """干支 -> 槽位。找不到则 ValueError。"""
    if len(gz) != 2:
        raise ValueError("干支须为两字，收到 %r" % gz)
    gan, zhi = gz[0], gz[1]
    zi = DI_ZHI.find(zhi)
    if zi < 0:
        raise ValueError("无效地支 %r" % zhi)
    stems = YANG_GAN if zi % 2 == 0 else YIN_GAN
    si = stems.find(gan)
    if si < 0:
        raise ValueError("%r 与 %r 不构成六十甲子" % (gan, zhi))
    return zi * 5 + si


def zodiac_to_zhi_index(zodiac: str) -> int:
    i = SHENG_XIAO.find(zodiac)
    if i < 0:
        i = DI_ZHI.find(zodiac)
    if i < 0:
        raise ValueError("无法识别的生肖/地支 %r" % zodiac)
    return i


def article_number(relation: str, k: int) -> int:
    """关系 + 槽位 -> 条文号。"""
    if relation not in LIUDU_TABLES:
        raise KeyError("无流度表：%s" % relation)
    return LIUDU_TABLES[relation][1] + STEP * (k % SLOTS)


def relations_for(gender: str, marriage_count: int = 1):
    """按性别与婚次给出应查的关系表。"""
    rels = ["father", "mother"]
    if gender == "女":
        rels.append("husband")
    else:
        n = max(1, min(int(marriage_count or 1), 4))
        rels += ["spouse%d" % i for i in range(1, n + 1)]
    return rels
