# -*- coding: utf-8 -*-
"""六亲考刻测试。覆盖规格要求的 5 个 Case，外加流度表数据验证。"""
import os, sys, re
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from tieban import calibration as cal
from tieban.calibration import tables as T, candidates as C
from tieban.calibration.types import (FamilyCalibrationInput, ParentFacts, SpouseFacts)

YAO = {"father": "巳", "mother": "寅", "spouse1": "子"}
BIRTH = {"date": "2002-11-26 19:30"}


@pytest.fixture(scope="module")
def articles():
    return C.load_articles()


def _snap(articles, **kw):
    kw.setdefault("yao_zhi", YAO)
    return cal.build(BIRTH, articles=articles, **kw)


def _facts(**kw):
    return FamilyCalibrationInput(
        parents=ParentFacts(father_zodiac=kw.get("fz"), mother_zodiac=kw.get("mz"),
                            father_ganzhi=kw.get("fgz")),
        spouse=SpouseFacts(zodiac=kw.get("sz"), ganzhi=kw.get("sgz")))


# ---------- 数据层：流度表须与 List.csv 一致 ----------

def test_tables_verified(articles):
    """每张表的 12 个泛指槽都应落在对应地支/生肖的条文上。"""
    for rel in ("father", "mother", "spouse1", "husband"):
        hits = 0
        for zi in range(12):
            txt = articles.get(T.article_number(rel, zi * 5), "")
            if T.DI_ZHI[zi] in txt or T.SHENG_XIAO[zi] in txt:
                hits += 1
        # husband 表 10/12：List.csv 自身错字「夫命己*已*生」「夫命乙*末*生」，非公式问题
        assert hits >= 10, "%s 仅 %d/12 命中" % (rel, hits)


def test_slot_roundtrip():
    for k in range(T.SLOTS):
        assert T.ganzhi_to_slot(T.slot_to_ganzhi(k)) == k


def test_book_worked_example(articles):
    """书页69/70 原例：乾宫甲流度巳=9253 父命蛇；对宫亥=9553 父命猪。"""
    assert T.article_number("father", T.ganzhi_to_slot("乙巳")) == 9253
    assert "蛇" in articles[9253]
    assert "猪" in articles[9553] or "亥" in articles[9553]


# ---------- Case 1：唯一匹配 ----------

def test_case1_unique_match(articles):
    snap = _snap(articles)
    off = 30 * T.STEP          # 任取一个偏移作为「真值」
    truth = snap.candidates[30].predictions
    facts = _facts(fz=truth["father"]["zodiac"], mz=truth["mother"]["zodiac"],
                   sz=truth["spouse1"]["zodiac"], sgz=truth["spouse1"]["ganzhi"])
    res = cal.calibrate(snap, facts)
    assert res["candidates"][0]["offset"] == off
    assert res["confidence"] in ("high", "medium")
    assert not res["candidates"][0]["conflicts"]


# ---------- Case 2：只有一个事实 -> 不得强制定刻 ----------

def test_case2_single_fact_no_forced_pick(articles):
    snap = _snap(articles)
    facts = _facts(fz=snap.candidates[0].predictions["father"]["zodiac"])
    res = cal.calibrate(snap, facts)
    assert res["needs_more_evidence"] is True
    assert res["recommended"] is None, "单一事实不得定刻"
    assert res["confidence"] == "low"


# ---------- Case 3：强冲突须显著降分 ----------

def test_case3_strong_conflict_penalised(articles):
    snap = _snap(articles)
    c0 = snap.candidates[0].predictions
    wrong = "牛" if c0["father"]["zodiac"] != "牛" else "马"
    res = cal.calibrate(snap, _facts(fz=wrong, mz=c0["mother"]["zodiac"]))
    by_off = {c["offset"]: c for c in res["candidates"]}
    assert by_off[0]["conflicts"], "应记录冲突"
    assert by_off[0]["score"] < by_off[0]["match_score"]


# ---------- Case 4：补充信息不得改变候选数字 ----------

def test_case4_snapshot_frozen(articles):
    snap = _snap(articles)
    before = [(c.offset, dict(c.predictions)) for c in snap.candidates]
    cal.calibrate(snap, _facts(fz="蛇"))
    cal.calibrate(snap, _facts(fz="蛇", mz="虎", sz="鼠"))   # 二次补充
    after = [(c.offset, dict(c.predictions)) for c in snap.candidates]
    assert before == after, "补充事实后候选条文不得变化"
    assert snap.algorithm_version == cal.ALGORITHM_VERSION


# ---------- Case 5：缺失数据不得当成冲突 ----------

def test_case5_unknown_is_not_conflict(articles):
    snap = _snap(articles)
    res = cal.calibrate(snap, _facts())          # 什么都不知道
    for c in res["candidates"]:
        assert not c["conflicts"], "无输入时不应产生冲突"
        assert c["unknown_count"] > 0
    assert res["needs_more_evidence"] is True
    assert res["recommended"] is None


# ---------- 动态追问 ----------

def test_recommends_discriminating_question(articles):
    snap = _snap(articles)
    res = cal.calibrate(snap, _facts(fz=snap.candidates[0].predictions["father"]["zodiac"]))
    qs = res["recommended_questions"]
    assert qs, "并列候选下应给出追问"
    assert all(q["discriminating_power"] > 1 for q in qs)


# ---------- 起卦缺失时的降级 ----------

def test_no_yao_zhi_degrades_gracefully(articles):
    snap = cal.build(BIRTH, yao_zhi=None, articles=articles)
    res = cal.calibrate(snap, _facts(fz="蛇", mz="虎"))
    assert len(snap.candidates) == 60
    assert res["recommended"] is None
    assert res["needs_more_evidence"] is True


def test_output_makes_no_clock_time_claim(articles):
    snap = _snap(articles)
    res = cal.calibrate(snap, _facts(fz="蛇"))
    blob = repr({k: v for k, v in res.items() if k != "generated_at"})
    assert not re.search(r"\d{1,2}:\d{2}", blob), "不得输出钟表时间"
    assert any("不等同于钟表时间" in n for n in res["notes"])


# ---------- 起卦（书页046-047表 + 书页068算例） ----------

def test_qigua_reproduces_book_example():
    """《入门诀窍秘笈》子书页068：甲子年 -> 上坎下坤 -> 水地比卦。"""
    from tieban.calibration.qigua import AuthenticQiGuaStrategy
    assert AuthenticQiGuaStrategy().gua_from_ganzhi("甲", "子") == ("坎", "坤")


def test_qigua_hetu_tables_match_book():
    """地支取数歌诀：亥子一六、寅卯三八、巳午二七、申酉四九、辰戌丑未五同归。"""
    from tieban.calibration.qigua import DI_ZHI_HETU, TIAN_GAN_GUA
    assert DI_ZHI_HETU["亥"] == DI_ZHI_HETU["子"] == (1, 6)
    assert DI_ZHI_HETU["巳"] == DI_ZHI_HETU["午"] == (2, 7)
    assert DI_ZHI_HETU["辰"] == DI_ZHI_HETU["丑"] == (5, 10)
    assert TIAN_GAN_GUA["甲"] == TIAN_GAN_GUA["壬"] == ("乾", 6)
    assert TIAN_GAN_GUA["戊"] == ("坎", 1)


def test_qigua_middle_palace_gap_is_explicit():
    """洛书数落中宫(5/10)时暂无卦可配 —— 寄宫规则尚未取得，须显式暴露而非静默。"""
    from tieban.calibration.qigua import AuthenticQiGuaStrategy
    upper, lower = AuthenticQiGuaStrategy().gua_from_ganzhi("乙", "丑")
    assert upper is None, "中宫情形应返回 None，提示规则缺失"


# ---------- 八刻天干数（考时定刻方法①） ----------

def test_bake_decodes_book_example(articles):
    """子书页065算例：卯時一刻「丙甲丁丙」→ 2172 →「金年母先终方合此刻」。"""
    from tieban.calibration import bake
    assert bake.decode("丙甲丁丙") == 2172
    assert "此刻" in articles[2172]


def test_bake_table_incompleteness_is_explicit(articles):
    """未收全的时辰必须显式暴露，不得让调用方误以为可以定刻。"""
    from tieban.calibration import bake
    assert bake.candidates_for_hour("卯", articles)["complete"] is True
    half = bake.candidates_for_hour("戌", articles)      # 七刻残缺
    assert half["complete"] is False and half["missing_note"]
    assert bake.candidates_for_hour("亥", articles)["complete"] is True


def test_bake_all_cells_decode_to_real_articles(articles):
    """已收录的每一格都必须能解码并命中真实条文。"""
    from tieban.calibration import bake
    n = 0
    for zhi in bake.BAKE_TABLE:
        for c in bake.candidates_for_hour(zhi, articles)["candidates"]:
            assert c["article"] in articles, "%s%d刻 %s" % (zhi, c["ke"], c["code"])
            n += 1
    assert n == 95, "已收录格数变化时请同步更新此断言"


def test_bake_verification_status_is_exposed(articles):
    """仅卯時一刻经外部验证，其余须标为未验证，供调用方降权。"""
    from tieban.calibration import bake
    r = bake.candidates_for_hour("卯", articles)
    assert r["candidates"][0]["verified"] is True
    assert all(not c["verified"] for c in r["candidates"][1:])
    assert r["unverified_note"]



# ---------- 考时定刻方法①的收敛与 API ----------

def test_bake_zhi_of_hour_boundaries():
    """子时跨午夜：23时与0时同属子时。"""
    from tieban.calibration import bake
    assert bake.zhi_of_hour(23) == bake.zhi_of_hour(0) == "子"
    assert bake.zhi_of_hour(19) == bake.zhi_of_hour(20) == "戌"
    assert bake.zhi_of_hour(5) == "卯"

def test_bake_narrow_resolves_on_confirmation(articles):
    """命主承认某刻条文所述之事，该刻即其出生刻（子书页065）。"""
    from tieban.calibration import bake
    r = bake.narrow("卯", articles, {1: True})
    assert r["resolved"]["ke"] == 1 and r["resolved"]["article"] == 2172
    assert not r["conflict"]

def test_bake_narrow_flags_multiple_acceptance(articles):
    """承认多刻属矛盾，必须显式标记而非任选其一。"""
    from tieban.calibration import bake
    r = bake.narrow("卯", articles, {1: True, 3: True})
    assert r["conflict"] is True and r["resolved"] is None

def test_bake_narrow_rejection_advances_question(articles):
    """否认某刻后应继续问下一刻，且不得据否认定刻。"""
    from tieban.calibration import bake
    r = bake.narrow("卯", articles, {1: False})
    assert r["resolved"] is None
    assert r["next_question"]["ke"] == 2
    assert len(r["rejected"]) == 1

def test_bake_api_derives_zhi_from_birth_date(articles):
    from tieban.calibration.api import handle_bake
    status, r = handle_bake({"birth": {"date": "2002-11-26 19:30"}})
    assert status == 200 and r["success"] and r["zhi"] == "戌"

def test_bake_api_requires_hour():
    from tieban.calibration.api import handle_bake
    status, r = handle_bake({"birth": {}})
    assert status == 400 and not r["success"]


def test_bake_duplicate_ke_is_documented():
    """未申酉戌亥的四刻/五刻在原书中同码，须留记录以免后人当成录入错误。"""
    from tieban.calibration import bake
    assert bake.DUPLICATE_KE_NOTE
    for zhi in ("未", "申", "酉", "戌", "亥"):
        row = bake.BAKE_TABLE[zhi]
        assert row[3] == row[4], "%s時四刻五刻应同码" % zhi


def test_bake_defective_cell_is_skipped_not_guessed():
    """戌時七刻原书残缺，须跳过并显式标记，不得臆测补全。"""
    from tieban.calibration import bake
    assert bake.BAKE_TABLE["戌"][6] is None
    assert ("戌", 7) in bake.DEFECTIVE_CELLS


def test_bake_complete_hours(articles):
    """右块六时辰加午時共七个时辰已收全。"""
    from tieban.calibration import bake
    full = [z for z in "子丑寅卯辰巳午未申酉戌亥"
            if bake.candidates_for_hour(z, articles)["complete"]]
    assert full == list("子丑寅卯辰巳午未申酉亥")   # 戌時因七刻残缺不计


# ---------- 逐条追问状态机 ----------

def _step(conf, zhi="卯"):
    from tieban.calibration.api import handle_bake
    return handle_bake({"birth": {"zhi": zhi}, "mode": "step",
                        "confirmations": conf})[1]["step"]


def test_step_asks_one_at_a_time():
    st = _step({})
    assert st["status"] == "asking" and st["ke"] == 1 and st["progress"] == "1/8"


def test_step_advances_on_denial():
    assert _step({1: False})["ke"] == 2
    assert _step({1: False, 2: False})["ke"] == 3


def test_step_resolves_on_acceptance():
    st = _step({1: False, 2: False, 3: True})
    assert st["status"] == "resolved" and st["ke"] == 3


def test_step_exhausted_suggests_other_method():
    st = _step({i: False for i in range(1, 9)})
    assert st["status"] == "exhausted"
    assert "方法②" in st["prompt"]


def test_step_conflict_on_multiple_acceptance():
    st = _step({1: True, 3: True})
    assert st["status"] == "conflict"


def test_step_mode_hides_full_list_by_default():
    """逐条模式下不应把八刻全表一次抛给前端，以免命主先看到答案。"""
    from tieban.calibration.api import handle_bake
    _, r = handle_bake({"birth": {"zhi": "卯"}, "mode": "step"})
    assert "candidates" not in r
    _, r2 = handle_bake({"birth": {"zhi": "卯"}, "mode": "step", "include_all": True})
    assert len(r2["candidates"]) == 8


# ---------- 六爻纳甲（通行规则，与书中所列六组对照） ----------

def test_najia_matches_book_listing():
    """《入门诀窍秘笈》子书页056-057列出的六组纳甲，须与通行纳甲逐项吻合。

    书中自上而下印，本模块自下而上存，故比对时反转。
    """
    from tieban.calibration import liuyao as L
    book = {                     # (卦, 内/外) -> 书中所印（自上而下）
        ("乾", 1): ("壬戌", "壬申", "壬午"),
        ("兑", 0): ("丁丑", "丁卯", "丁巳"),
        ("震", 1): ("庚戌", "庚申", "庚午"),
        ("巽", 1): ("辛卯", "辛巳", "辛未"),
        ("兑", 1): ("丁未", "丁酉", "丁亥"),
        ("坤", 0): ("乙卯", "乙巳", "乙未"),
    }
    for (gua, outer), printed in book.items():
        mine = tuple(reversed(L.NAJIA[gua][outer]))
        assert mine == printed, "%s %s: %s != %s" % (gua, outer, mine, printed)


def test_hexagram_reproduces_book_bi_gua():
    """书页69-70：甲子年起水地比卦，父母爻为乙巳，查乾宫甲流度巳=9253。"""
    from tieban.calibration import liuyao as L
    from tieban.calibration import tables as T
    h = L.hexagram("坤", "坎")                       # 下坤上坎 = 水地比
    assert h["palace"] == "坤" and h["shi"] == 3 and h["ying"] == 6
    fu = L.pick_yao(h, "父母", "shi")
    assert fu["pos"] == 2 and fu["ganzhi"] == "乙巳"
    assert T.article_number("father", T.zodiac_to_zhi_index(fu["zhi"]) * 5) == 9253


def test_eight_palaces_cover_all_64():
    """八宫卦序须不重不漏覆盖六十四卦。"""
    from tieban.calibration import liuyao as L
    assert len(L.PALACE_TABLE) == 64


def test_liuqin_assignment():
    """六亲以卦宫五行为『我』：生我父母、我生子孙、克我官鬼、我克妻财、同我兄弟。"""
    from tieban.calibration import liuyao as L
    assert L.liuqin("土", "火") == "父母"
    assert L.liuqin("土", "金") == "子孙"
    assert L.liuqin("土", "木") == "官鬼"
    assert L.liuqin("土", "水") == "妻财"
    assert L.liuqin("土", "土") == "兄弟"


def test_qigua_middle_palace_gap_is_quantified():
    """起卦规则B在六十甲子中仅半数可用，缺口须可度量而非静默失败。"""
    from tieban.calibration.qigua import AuthenticQiGuaStrategy
    st = AuthenticQiGuaStrategy()
    GAN, ZHI = "甲乙丙丁戊己庚辛壬癸", "子丑寅卯辰巳午未申酉戌亥"
    ok = sum(1 for i in range(60) if st.hexagram_of(GAN[i % 10], ZHI[i % 12]))
    assert ok == 30, "覆盖数变化时请复核中宫规则是否已补入"


def test_auto_base_slots_from_bazi():
    """甲子年 + 任一可起卦日柱，应能自动算出父母基点。"""
    from tieban.calibration.qigua import AuthenticQiGuaStrategy
    from tieban.calibration import tables as T
    st = AuthenticQiGuaStrategy()
    slots = st.base_slots({"year": "甲子", "day": "甲子"},
                          ["father", "mother", "spouse1"], gender="男")
    assert slots["father"] == T.zodiac_to_zhi_index("巳") * 5
    assert T.article_number("father", slots["father"]) == 9253
