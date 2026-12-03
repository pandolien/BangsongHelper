"""
시청자 뽑기: 참여자 모으기 + 달리기 경주 계산
===============================================
기본 속도는 모두 같고, 먹은 아이템과 중간 이벤트로 승부가 나요.
랜덤은 가우시안 랜덤(SystemRandom.gauss)을 써요. 모든 선수에게 같은 규칙이라 우승 확률이 같아요.
"""

import random
from typing import Dict, List, Optional

F_LENGTH, F_SPEED, F_DT = 300.0, 10.0, 0.05
LIST_ITEM_AT = [30, 65, 100, 135, 170, 205, 240, 270]
N_LANES, N_MAX_LANES, N_MAX_FINALISTS = 6, 12, 5   # 달리는 인원(기본·최대), 결승 진출 인원 최대
F_WARN, F_EVENT = 1.5, 2.5       # 중간 이벤트: 경고 시간, 효과 시간(초)

# 종류: (속도 배수, 지속 시간)
DICT_EFFECTS = {
    "star": (2.2, 2.5), "rocket": (2.3, 1.6), "giant": (1.5, 2.2), "boost": (1.7, 1.5), "spring": (1.4, 1.2),
    "banana": (0.35, 1.2), "mud": (0.6, 2.0), "ice": (0.0, 1.3), "bolt": (0.15, 1.2),
}
SET_BAD = {"banana", "mud", "ice", "bolt"}
DICT_ITEM_NAMES = {
    "swap": "위치 바꾸기", "star": "황금 별", "rocket": "로켓", "giant": "거대화", "boost": "부스터", "spring": "점프",
    "shield": "방패", "banana": "바나나", "mud": "진흙", "ice": "얼음", "missile": "미사일", "bolt": "번개",
}
# 가우시안 값이 이 숫자보다 크면 그 아이템 (위에서부터)
LIST_ITEM_BANDS = [(2.33, "swap"), (2.05, "star"), (1.64, "rocket"), (1.28, "giant"), (0.7, "boost"),
                   (0.25, "spring"), (-0.1, "shield"), (-0.5, "banana"), (-0.9, "mud"), (-1.25, "ice"),
                   (-1.64, "missile")]


def ItemKind(fValue: float) -> str:
    return next((strKind for fMin, strKind in LIST_ITEM_BANDS if fValue > fMin), "bolt")


def EventKind(fValue: float) -> str:
    """회오리 약 20% · 충격파 약 35% · 없음 약 45%"""
    if fValue > 0.8416:
        return "tornado"
    return "shock" if fValue > -0.1257 else ""


class Participants:
    """모집 중인 참여자 (채널 ID 로 한 번만)."""

    def __init__(self):
        self.dictNames: Dict[str, str] = {}
        self.dictNumbers: Dict[str, int] = {}   # 채널 ID → 고른 캐릭터 번호 (1~12)

    def Offer(self, strKeyword: str, strContent: str, strChannelId: str, strNickname: str,
              strRole: str = "common_user", bExcludeStaff: bool = True, setExclude=()) -> bool:
        """'키워드' 또는 '키워드 번호'. 명단이 바뀌면 True. 번호는 마지막에 입력한 것으로 바뀌어요."""
        listWords = (strContent or "").split()
        if not strKeyword or not strChannelId or not listWords or len(listWords) > 2 or listWords[0] != strKeyword:
            return False
        nNumber = 0
        if len(listWords) == 2:
            if not (listWords[1].isascii() and listWords[1].isdigit() and 1 <= int(listWords[1][:3]) <= N_MAX_LANES
                    and len(listWords[1]) <= 2):
                return False
            nNumber = int(listWords[1])
        if bExcludeStaff and strRole != "common_user":
            return False
        if strChannelId in setExclude:
            return False
        if strChannelId in self.dictNames:
            if not nNumber or self.dictNumbers.get(strChannelId) == nNumber:
                return False
        self.dictNames[strChannelId] = strNickname
        if nNumber:
            self.dictNumbers[strChannelId] = nNumber
        return True


def SimulateRace(dictNames: Dict[str, str], objRandom: Optional[random.Random] = None, strForceEvent: Optional[str] = None,
                 dictNumbers: Optional[Dict[str, int]] = None, nLanes: int = N_LANES, nFinalists: int = 1) -> dict:
    """참여자(채널 ID → 닉네임) 2명 이상으로 경주를 끝까지 계산해요."""
    if len(dictNames) < 2:
        raise ValueError("참여자가 2명 이상이어야 해요")
    objRandom = objRandom or random.SystemRandom()

    def G() -> float:
        return objRandom.gauss(0.0, 1.0)

    def Shuffled(listValues):
        return [v for _, v in sorted(((G(), v) for v in listValues), key=lambda t: t[0])]

    # 번호 배정: 같은 번호를 고른 사람 중 한 명 → 남은 번호는 나머지 사람에게 무작위로.
    nRunners = min(max(2, min(N_MAX_LANES, nLanes)), len(dictNames))
    nLaneCount = max(2, min(N_MAX_LANES, nLanes))
    dictSlots: Dict[int, str] = {}
    for strId in Shuffled(list(dictNames)):
        nNumber = (dictNumbers or {}).get(strId, 0)
        if 1 <= nNumber <= nLaneCount and nNumber not in dictSlots and len(dictSlots) < nRunners:
            dictSlots[nNumber] = strId
    listRest = Shuffled([s for s in dictNames if s not in dictSlots.values()])
    for nNumber in Shuffled([n for n in range(1, nLaneCount + 1) if n not in dictSlots]):
        if len(dictSlots) < nRunners:
            dictSlots[nNumber] = listRest.pop()
    listNumbers = sorted(dictSlots)
    listIds = [dictSlots[n] for n in listNumbers]
    listRunners = [{"id": s, "name": dictNames[s], "z": 0.0, "kind": None, "mult": 1.0, "until": 0.0,
                    "shield": False, "next": 0, "finish": 0.0, "frames": [],
                    "items": [{"z": z, "kind": ItemKind(G()), "t": 999.0} for z in LIST_ITEM_AT]} for s in listIds]
    listLog: List[dict] = []
    dictEvent: Optional[dict] = None
    bEventDecided = False
    fTime, nStep = 0.0, 0

    def Give(r, strKind):
        fMult, fSec = DICT_EFFECTS[strKind]
        r["kind"], r["mult"], r["until"] = strKind, fMult, fTime + max(0.5, fSec * (1 + G() * 0.08))

    def Blocked(r) -> str:
        if r["kind"] == "star" and fTime < r["until"]:
            return "무적!"
        if r["shield"]:
            r["shield"] = False
            return "방패로 막음!"
        return ""

    def Hurt(r, strKind) -> str:
        strBlock = Blocked(r)
        if not strBlock:
            Give(r, strKind)
        return strBlock

    def SkipPassed(r):
        while r["next"] < len(LIST_ITEM_AT) and LIST_ITEM_AT[r["next"]] <= r["z"]:
            r["next"] += 1

    def Record():
        for r in listRunners:
            r["frames"].append([round(r["z"], 2), r["kind"] if fTime < r["until"] else None, int(r["shield"])])

    while any(not r["finish"] for r in listRunners) and fTime < 180:
        if nStep % 2 == 0:
            Record()
        nStep += 1
        fTime = nStep * F_DT

        if not bEventDecided and max(r["z"] for r in listRunners) >= F_LENGTH / 2:
            bEventDecided = True
            strKind = EventKind(G()) if strForceEvent is None else strForceEvent
            if strKind:
                listActive = [r for r in listRunners if not r["finish"]]
                listOld = [r["z"] for r in listActive]
                listHit = []
                if strKind == "tornado":
                    listNew = Shuffled(listOld)
                else:
                    listNew = []
                    for r in listActive:
                        if G() > 0 and not Blocked(r):
                            listHit.append(r["id"])
                            listNew.append(max(0.0, r["z"] - max(10.0, 25 + G() * 8)))
                        else:
                            listNew.append(r["z"])
                dictEvent = {"kind": strKind, "t": fTime, "hit": [listIds.index(s) for s in listHit]}
                nPause = int(round((F_WARN + F_EVENT) / F_DT))
                for _ in range(nPause):   # 이벤트 동안은 경주를 멈추고 자리만 옮겨요.
                    p = max(0.0, (fTime - dictEvent["t"] - F_WARN) / F_EVENT)
                    p = min(1.0, p * p * (3 - 2 * p))
                    for r, a, b in zip(listActive, listOld, listNew):
                        r["z"] = a + (b - a) * p
                    for r in listRunners:
                        r["until"] += F_DT
                    if nStep % 2 == 0:
                        Record()
                    nStep += 1
                    fTime = nStep * F_DT
                for r, b in zip(listActive, listNew):
                    r["z"] = b
                    SkipPassed(r)

        for r in Shuffled(listRunners):
            if r["finish"]:
                continue
            fBefore = r["z"]
            r["z"] += F_SPEED * (r["mult"] if fTime < r["until"] else 1.0) * F_DT
            if r["z"] >= F_LENGTH:
                r["finish"] = fTime + F_DT * (F_LENGTH - fBefore) / (r["z"] - fBefore)
                r["z"], r["until"] = F_LENGTH, 0.0
                continue
            if r["next"] >= len(r["items"]) or r["z"] < r["items"][r["next"]]["z"]:
                continue
            dictItem = r["items"][r["next"]]
            r["next"] += 1
            dictItem["t"] = fTime
            strKind = dictItem["kind"]
            listOthers = [o for o in listRunners if o is not r and not o["finish"]]
            strMessage = f"{r['name']}: {DICT_ITEM_NAMES[strKind]}"
            dictLog = {"t": fTime, "big": strKind in ("swap", "star", "missile")}
            if strKind == "shield":
                r["shield"] = True
            elif strKind == "swap":
                if listOthers:
                    o = Shuffled(listOthers)[0]
                    r["z"], o["z"] = o["z"], r["z"]
                    SkipPassed(r)
                    SkipPassed(o)
                    strMessage = f"위치 바꾸기! {r['name']} ↔ {o['name']}"
            elif strKind == "missile":
                if listOthers:
                    o = max(listOthers, key=lambda d: d["z"])
                    strMessage = f"{r['name']} 미사일 → {o['name']} {Hurt(o, 'bolt')}"
                    dictLog.update({"from": listIds.index(r["id"]), "to": listIds.index(o["id"])})
            elif strKind in SET_BAD:
                strMessage += " " + Hurt(r, strKind)
            else:
                Give(r, strKind)
            dictLog["msg"] = strMessage.strip()
            listLog.append(dictLog)

    for _ in range(30):
        Record()
    listRank = sorted(listRunners, key=lambda r: r["finish"] or 999)
    listFinal = [listRunners.index(r) for r in listRank[:max(1, min(N_MAX_FINALISTS, nFinalists, len(listRank)))]]
    nChampion = Shuffled(listFinal)[0]   # 룰렛은 진출자 모두 같은 확률
    return {
        "finalists": listFinal, "finalTime": listRunners[listFinal[-1]]["finish"],
        "champion": nChampion, "championId": listRunners[nChampion]["id"],
        "lanes": nLaneCount,
        "length": F_LENGTH, "frameSec": F_DT * 2, "total": len(dictNames), "log": listLog, "event": dictEvent,
        "names": DICT_ITEM_NAMES, "winTime": listRank[0]["finish"], "winnerId": listRank[0]["id"],
        "rank": [listRunners.index(r) for r in listRank],
        "runners": [{"name": r["name"], "number": n, "finish": r["finish"], "frames": r["frames"],
                     "items": r["items"]} for n, r in zip(listNumbers, listRunners)],
    }


def SimulateBetting(dictNames: Dict[str, str], dictNumbers: Optional[Dict[str, int]] = None, nHorses: int = N_LANES,
                    objRandom: Optional[random.Random] = None, strForceEvent: Optional[str] = None) -> dict:
    """시청자는 말(번호)에 걸고, 1등 말에 건 사람들 가운데 한 명을 룰렛으로 뽑아요.
    번호를 안 골랐거나 없는 번호면 무작위 말에 걸려요. 1등 말에 건 사람이 없으면 그다음 순위의 말이에요.
    """
    if len(dictNames) < 2:
        raise ValueError("참여자가 2명 이상이어야 해요")
    objRandom = objRandom or random.SystemRandom()
    nHorses = max(2, min(N_MAX_LANES, nHorses))

    def Pick(listValues):   # 가우시안 값이 가장 작은 것 → 모두 같은 확률
        return min(((objRandom.gauss(0.0, 1.0), v) for v in listValues), key=lambda t: t[0])[1]

    dictBets: Dict[int, List[str]] = {n: [] for n in range(1, nHorses + 1)}
    for strId in dictNames:
        nNumber = (dictNumbers or {}).get(strId, 0)
        dictBets[nNumber if nNumber in dictBets else Pick(list(dictBets))].append(strId)
    dictRace = SimulateRace({str(n): f"{n}번 말" for n in dictBets}, objRandom, strForceEvent,
                            dictNumbers={str(n): n for n in dictBets}, nLanes=nHorses)
    for dictRunner in dictRace["runners"]:
        dictRunner["bets"] = len(dictBets[dictRunner["number"]])
    nWin = next(i for i in dictRace["rank"] if dictRace["runners"][i]["bets"])
    listBackers = dictBets[dictRace["runners"][nWin]["number"]]
    nChampion = Pick(range(len(listBackers)))
    del dictRace["winnerId"]
    dictRace.update({
        "total": len(dictNames), "finalists": [nWin], "finalTime": dictRace["runners"][nWin]["finish"],
        "backers": [dictNames[s] for s in listBackers], "champion": nChampion, "championId": listBackers[nChampion],
    })
    return dictRace
