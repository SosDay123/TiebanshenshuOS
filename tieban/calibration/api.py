# -*- coding: utf-8 -*-
"""六亲考刻 HTTP 接口逻辑（与具体 web 框架解耦，便于测试）。

快照冻结跨请求生效：首次 calibrate 建快照并返回 snapshot_id；
补充六亲信息时带上同一 id，只重新评分，绝不重算候选。
"""
import uuid, threading
from collections import OrderedDict

from . import build, calibrate
from .types import (FamilyCalibrationInput, ParentFacts, SiblingFacts,
                    SpouseFacts, ChildFacts)
from .candidates import load_articles
from .tables import TODO_REQUIRES_AUTHENTIC_RULE
from .qigua import UnavailableStrategy
from . import bake as _bake

_MAX_SNAPSHOTS = 200
_snapshots = OrderedDict()
_lock = threading.Lock()
_articles = None


def _get_articles():
    global _articles
    if _articles is None:
        _articles = load_articles()
    return _articles


def _put(snap):
    sid = uuid.uuid4().hex
    with _lock:
        _snapshots[sid] = snap
        while len(_snapshots) > _MAX_SNAPSHOTS:
            _snapshots.popitem(last=False)
    return sid


def _get(sid):
    with _lock:
        return _snapshots.get(sid)


def _facts_from(d):
    d = d or {}
    p, s, sp, c = (d.get("parents") or {}, d.get("siblings") or {},
                   d.get("spouse") or {}, d.get("children") or {})
    return FamilyCalibrationInput(
        parents=ParentFacts(
            father_zodiac=p.get("fatherZodiac") or None,
            mother_zodiac=p.get("motherZodiac") or None,
            father_ganzhi=p.get("fatherGanzhi") or None,
            mother_ganzhi=p.get("motherGanzhi") or None,
            death_order=p.get("deathOrder") or None),
        siblings=SiblingFacts(
            total=_int(s.get("total")), brothers=_int(s.get("brothers")),
            sisters=_int(s.get("sisters")), birth_order=_int(s.get("birthOrder")),
            only_child=s.get("onlyChild")),
        spouse=SpouseFacts(
            zodiac=sp.get("zodiac") or None, ganzhi=sp.get("ganzhi") or None,
            marriage_count=_int(sp.get("marriageCount")),
            married=sp.get("married")),
        children=ChildFacts(
            total=_int(c.get("total")), sons=_int(c.get("sons")),
            daughters=_int(c.get("daughters"))))


def _int(v):
    try:
        return int(v) if v not in (None, "") else None
    except (TypeError, ValueError):
        return None


def handle_calibrate(payload):
    """payload -> (status_code, response_dict)"""
    payload = payload or {}
    sid = payload.get("snapshot_id")
    snap = _get(sid) if sid else None

    if snap is None:
        birth = payload.get("birth") or {}
        if not birth:
            return 400, {"success": False, "error": "缺少 birth"}
        yao = payload.get("yao_zhi") or None
        snap = build(birth,
                     yao_zhi=yao,
                     gender=payload.get("gender", "男"),
                     marriage_count=_int((payload.get("facts", {}).get("spouse") or {})
                                         .get("marriageCount")) or 1,
                     articles=_get_articles())
        sid = _put(snap)

    result = calibrate(snap, _facts_from(payload.get("facts")))
    result["snapshot_id"] = sid
    result["success"] = True
    # 明确告知前端哪些证据维度当前无据可依，UI 据此置灰而非假装支持
    result["unsupported_evidence"] = dict(TODO_REQUIRES_AUTHENTIC_RULE)
    if not snap.base_slots:
        result["qigua_unavailable"] = UnavailableStrategy.reason
    return 200, result


def handle_bake(payload):
    """考时定刻方法①（八刻天干数）—— 不需要起卦。

    payload: {birth: {hour} 或 {date: "YYYY-MM-DD HH:MM"} 或 {zhi}, confirmations: {刻: bool}}
    """
    payload = payload or {}
    b = payload.get("birth") or {}
    zhi = b.get("zhi")
    if not zhi:
        hour = b.get("hour")
        if hour is None and b.get("date"):
            try:
                hour = int(str(b["date"]).split()[1].split(":")[0])
            except (IndexError, ValueError):
                hour = None
        if hour is None:
            return 400, {"success": False, "error": "缺少出生时辰（birth.zhi 或 birth.hour 或 birth.date）"}
        zhi = _bake.zhi_of_hour(hour)

    r = _bake.narrow(zhi, _get_articles(), payload.get("confirmations"))
    r["success"] = True
    r["method"] = "八刻天干数（考时定刻方法①）"
    r["note"] = "本法不需要起卦：按出生时辰逐刻翻查条文向命主求证，承认者即其出生刻。"
    return 200, r
