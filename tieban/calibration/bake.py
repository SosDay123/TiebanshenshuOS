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

#: 「月」为「癸」的代称（《铁版神数大公开》书页63、《入门诀窍秘笈》子书页026均有明文）；
#: 「支」同为 0 代号（前书书页63）。
TIAN_GAN_CODE = {"甲": 1, "乙": 6, "丙": 2, "丁": 7, "戊": 3,
                 "己": 8, "庚": 4, "辛": 9, "壬": 5, "癸": 0,
                 "月": 0, "支": 0}

#: 八刻天干数表：{地支: {刻: 四字天干码}}
#: 出处：子书页 004-005，页面分左右两块（右块 子丑寅卯辰巳、左块 午未申酉戌亥），
#: 各自一刻~八刻自右向左排列。
#:
#: 【证据强度】仅「卯時一刻」经书中算例外部验证（子书页065：丙甲丁丙→2172→
#: 「金年母先终方合此刻」）。其余为扫描件转写，已校验全部可解码且命中 List.csv 条文，
#: 但无独立佐证，故逐条标注 verified 标志，调用方可据此降权。
#:
#: TODO_REQUIRES_AUTHENTIC_RULE：未申酉戌 的四刻~八刻、亥時的三刻~八刻尚未收录
#: （共 26 格）。已试读但未采用，原因见下方 COLUMN_DRIFT_NOTE。
BAKE_TABLE = {
    "子": ["戊壬庚戊", "辛壬己壬", "丁壬庚壬", "戊乙丁壬",
           "丁乙壬乙", "甲甲月丁", "丁月己乙", "甲月月己"],
    "丑": ["壬戊乙壬", "庚月月戊", "壬辛辛戊", "乙戊丁庚",
           "乙丁丁丁", "乙辛己甲", "辛乙乙壬", "丁月乙己"],
    "寅": ["乙戊庚辛", "乙壬丁壬", "壬戊月戊", "庚己乙丁",
           "戊戊戊乙", "壬月月庚", "戊乙壬丙", "庚乙戊己"],
    "卯": ["丙甲丁丙", "丙戊丁壬", "戊己丁丁", "乙壬月乙",
           "乙丁壬己", "戊丁乙己", "戊壬乙己", "丙壬月乙"],
    "辰": ["戊丁辛己", "丁辛戊丁", "甲月月壬", "乙丁月丁",
           "丁月壬乙", "丁壬壬乙", "辛壬乙壬", "戊乙乙乙"],
    "巳": ["庚庚戊壬", "丁庚乙丁", "乙甲己乙", "甲己壬丁",
           "乙辛己甲", "戊月丁乙", "丙甲乙丁", "辛丙月壬"],
    "午": ["戊月丁戊", "壬丙月乙", "丁月乙月", "壬丁乙辛",
           "戊己辛丁", "甲甲月丁", "甲月乙辛", "辛丁月乙"],
    "未": ["乙己己丁", "庚丁丁己", "壬戊乙丁", "壬戊丁己",
           "壬戊丁己", "戊月月乙", "甲甲乙丁", "丁丁己乙"],
    "申": ["戊辛丙支", "乙壬己丁", "戊丁己乙", "庚丙庚丁",
           "庚丙庚丁", "乙戊己丁", "戊己乙乙", "乙壬丁己"],
    "酉": ["甲乙丁乙", "乙丁月壬", "丁月壬乙", "壬乙戊庚",
           "壬乙戊庚", "戊戊戊戊", "庚丁乙己", "丁丁丁丁"],
    "戌": ["甲乙乙丁", "甲甲甲丙", "辛乙丁壬", "乙月月乙",
           "乙月月乙", "丙甲乙壬", None, "壬乙丁乙"],
    "亥": ["丙甲乙丁", "壬月壬丁", "丙戊月壬", "庚乙壬丁",
           "庚乙壬丁", "戊辛戊支", "乙月己乙", "丁乙月己"],
}

#: 【原书异常，非转写错误】未申酉戌亥五行的四刻与五刻印的是同一组天干码：
#:   未 壬戊丁己 / 申 庚丙庚丁 / 酉 壬乙戊庚 / 戌 乙月月乙 / 亥 庚乙壬丁
#: 曾据此怀疑是竖排列切分漂移，但 1400dpi 单列对照确认两列逐字相同，系原书如此
#: （右块六行与午時无此现象）。忠实转写并保留，是否为原书排印之误由术者判断。
#: 同类异常：酉時六刻「戊戊戊戊」、八刻「丁丁丁丁」四字全同，亦经高倍确认。
DUPLICATE_KE_NOTE = ("未申酉戌亥五行的四刻与五刻在原书中印为同码，已高倍核对确认，"
                     "非转写错误；是否为原书排印之误请自行判断")

#: 戌時七刻原书只印「戊日」两字（相邻格均为四字），且「日」不在天干数密码表中，
#: 无法解码，故置 None。
DEFECTIVE_CELLS = {("戌", 7): "原书只印「戊日」两字，且「日」不在密码表中"}

#: 存疑读数：卯時四刻原扫描疑似「日」，因「日」在密码表中无出处，判为「月」之误读。
UNCERTAIN_READINGS = {("卯", 4): "原扫描疑似「日」，按「月」处理"}

#: 经书中算例外部验证的条目 {(地支, 刻)}
VERIFIED = {("卯", 1)}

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
    rows = BAKE_TABLE.get(zhi, [])
    out = []
    for idx, code in enumerate(rows):
        ke = idx + 1
        if code is None:            # 原书残缺格，跳过但计入缺口
            continue
        num = decode(code)
        out.append({
            "ke": ke,
            "ke_name": KE_NAMES[ke],
            "code": code,
            "article": num,
            "text": articles.get(num, ""),
            "verified": (zhi, ke) in VERIFIED,
        })
    defective = [k for (z, k) in DEFECTIVE_CELLS if z == zhi]
    return {"zhi": zhi, "candidates": out, "complete": len(out) == 8,
            "defective_ke": defective,
            "missing_note": None if len(out) == 8 else
            "八刻天干数表该时辰未收全（详见本模块 TODO_REQUIRES_AUTHENTIC_RULE）",
            "unverified_note": "仅卯時一刻经书中算例外部验证，余者为扫描件转写"}


#: 时辰边界：子时 23:00-01:00，其后每两小时一辰
_HOUR_TO_ZHI = "子子丑丑寅寅卯卯辰辰巳巳午午未未申申酉酉戌戌亥亥"


def zhi_of_hour(hour):
    """0-23 时 -> 时辰地支。23 与 0 同属子时。"""
    return _HOUR_TO_ZHI[(int(hour) + 1) % 24]


def narrow(zhi, articles, confirmations=None):
    """按命主对各刻条文的确认结果收敛候选。

    confirmations: {刻: True/False/None}，True=承认此事，False=否认，None/缺=未答。
    书页065：「如回答是肯定的，則該天干所註明的刻數就是被算者之出生刻數。」
    """
    conf = {int(k): v for k, v in (confirmations or {}).items() if v is not None}
    info = candidates_for_hour(zhi, articles)
    accepted, rejected, pending = [], [], []
    for c in info["candidates"]:
        c = dict(c, answer=conf.get(c["ke"]))
        (accepted if c["answer"] is True else
         rejected if c["answer"] is False else pending).append(c)

    resolved = None
    if len(accepted) == 1 and not (len(accepted) > 1):
        resolved = accepted[0]
    return {
        **info,
        "accepted": accepted, "rejected": rejected, "pending": pending,
        "resolved": resolved,
        "conflict": len(accepted) > 1,
        "next_question": pending[0] if (pending and not accepted) else None,
        "exhausted": bool(not pending and not accepted),
        "asked": len(accepted) + len(rejected),
        "total": len(info["candidates"]),
    }
