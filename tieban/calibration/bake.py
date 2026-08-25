# -*- coding: utf-8 -*-
"""八刻天干数 —— 考时定刻方法①。

出处：《中国绝学·第八集》所收《铁版神数入门诀窍秘笈》子书页 065
「考時定刻的方法有三：①八刻天干數、②乾宮甲流度和坤宮甲流度、③十二地支刻。
 前者係根據被算者出生時辰，按『八刻天干數』依次翻查條文，問被算者是否有這種遭遇…
 如回答是肯定的，則該天干所註明的刻數就是被算者之出生刻數。」

要点：**本方法不需要起卦**。给定出生时辰，八个刻各对应一个四字天干码，
解码成条文号后逐一向命主求证，命中者即其出生刻。

书中算例（已对照 DB/List.csv 验证）：
    卯時一刻「丙甲丁丙」→ 2172 →「金年母先终方合此刻。」

天干数（子书页 048，与 tables.py 解码规则同源）：
    甲1 乙6 丙2 丁7 戊3 己8 庚4 辛9 壬5 癸/月 0
"""

TIAN_GAN_CODE = {"甲": 1, "乙": 6, "丙": 2, "丁": 7, "戊": 3,
                 "己": 8, "庚": 4, "辛": 9, "壬": 5, "癸": 0, "月": 0}

#: 八刻天干数表：{地支: [一刻..八刻 的四字天干码]}
#: TODO_REQUIRES_AUTHENTIC_RULE —— 全表 12 时辰 × 8 刻 = 96 格印于子书页 004-005，
#: 但该页为竖排小字扫描件，转写误读率高：以「断语应含『此刻』或『方合』」为判据自检时，
#: 试读的 32 格仅 1 格命中（全库基线 3.8%），故判定读数不可信，不予收录。
#: 仅收录书中明文给出且已对照 List.csv 验证的条目。
BAKE_TABLE = {
    "卯": {1: "丙甲丁丙"},
}

KE_NAMES = {1: "一刻", 2: "二刻", 3: "三刻", 4: "四刻",
            5: "五刻", 6: "六刻", 7: "七刻", 8: "正刻"}


def decode(code):
    """四字天干码 -> 条文号。"""
    if not code or len(code) != 4:
        raise ValueError("天干码须为四字，收到 %r" % (code,))
    try:
        return int("".join(str(TIAN_GAN_CODE[c]) for c in code))
    except KeyError as e:
        raise ValueError("无法识别的天干字 %s" % e)


def candidates_for_hour(zhi, articles):
    """给定出生时辰地支，返回该时辰下可用的刻候选。

    表不全时只返回已收录的刻；调用方据 `complete` 判断可否据此定刻。
    """
    rows = BAKE_TABLE.get(zhi, {})
    out = []
    for ke in sorted(rows):
        num = decode(rows[ke])
        out.append({
            "ke": ke,
            "ke_name": KE_NAMES[ke],
            "code": rows[ke],
            "article": num,
            "text": articles.get(num, ""),
        })
    return {"zhi": zhi, "candidates": out, "complete": len(out) == 8,
            "missing_note": None if len(out) == 8 else
            "八刻天干数表未收全（详见本模块 TODO_REQUIRES_AUTHENTIC_RULE）"}
