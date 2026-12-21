"""Python port of TradingView Pine "쿠박스 재현 v1" (v95).

Bar-by-bar, oldest to newest, same call order as the Pine script:
  f_leg x4 -> f_onLeg (lvl 0,1,2,[3]) -> f_range -> f_prov x3(+XL)
  -> f_step over act[0..23] then pool -> pool cleanup -> onePos alive check
  -> f_pick (at the snapshot bar only).

Drawing calls (box/line/label) are dropped; only state that affects values is kept.
Settings live in one dict (DEFAULTS = Pine defaults). Extra keys marked "ext" are
experiment toggles that do not exist in v95; their default reproduces v95.
"""
from __future__ import annotations
import bisect

import copy
import csv
import math
import os
from dataclasses import dataclass, field
from datetime import datetime, timezone

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
MINTICK = 0.1

DEFAULTS = dict(
    autoLen=True, lenSi=5, lenMi=12, lenLi=30, useXL=False, lenXi=60,
    useMerge=False, useZigzag=False, useCascade=False, useSplitHL=False,
    ovlPoolOnly=True, zzDevS=0.2, zzDevM=0.5, zzDevL=1.0, zzDevX=2.0, zzMinBars=3,
    minLeg=1.0, slBuf=0.5, tpFront=0.04, tpFrontS=0.01, tp1Ratio=0.53, useDeep=False,
    cautionPct=0.26, tp2Ratio=1.13, srTol=0.1, showSmall=False, maxKeep=10,
    tpMode="자동", showFast=True, use11=False, trimBox=False, tp2Auto=True,
    showProv=True, useRange=True, rangeLen=500, ovPct=0, maxShow=1, showRef=True,
    needOvl=True, onePos=False, useArm=False, armK=0.0,
    # ext (not in v95): fast box top coefficient
    fastTop=1.13,
    # ext: hypothesis 1 — earlyPiv>0: when a left/right-N pivot confirms at the running zigzag
    # extreme of a level, spawn that level's (L, running max) box right away (before the zigzag
    # reversal). regen: on every later N-pivot in the box direction's swing (new swing high for
    # longs, low for shorts), re-create live boxes: 1 = unfilled only, 2 = also open positions.
    earlyPiv=0, regen=0, regenPiv=2,
    # ext: killThru — an unfilled box whose far edge (z2) is traded through is removed.
    # 1 = only if not armed, 2 = any unfilled box.
    killThru=0,
    # ext: killFree — killThru only while the box could fill (onePos slot free); a box blocked by an open position survives
    killFree=0,  # 1: only while slot free; 2: not if price first entered the box while blocked by a position; 3: only if the box is crossed within one bar from outside (prev close beyond z1)
    # ext: ovlNoFill — a filled (position) box does not block a new box by overlap
    ovlNoFill=False, ovlFast=False,
    # ext: reTouch — after the first fill, each new entry into the box from outside (a whole bar beyond z1 in between) adds one fill
    reAway=0.0,  # reTouch: the leaving bar must also reach reAway x R beyond z1
    reTouch=0,  # 1: always; 2: only before TP1
    # ext: ovlMin>0 — new box is blocked only if overlap >= ovlMin x narrower width (default rule: any touch within -10%)
    ovlMin=0.0,
    # ext: revivePiv>0 — a box removed by killThru comes back (new instance, fills 0, unarmed)
    # when a left/right-N pivot confirms beyond the box start line (swing high above top for
    # longs, swing low below bottom for shorts), unless price broke the wave end (L/H) meanwhile.
    revivePiv=0,
    # ext: apply useMerge only to levels >= mergeMin (0 = all levels, as in Pine)
    mergeMin=0,
    # ext: merge only when the rebound between the two lows (highs) is < mergeRet × prior wave R (0 = no limit)
    mergeRet=0.0,
    # ext: merge only when the new extreme extends past the old one by >= mergeExt × prior wave R (0 = no limit)
    mergeExt=0.0,
    # ext: merge only when the far end (old H for down, old L for up) is also the next-higher level's current pivot
    mergeHi=False,
    # ext: rangeAuto — range box length is time-based: rangeLen bars of 15m (rangeLen*15/tfMin bars)
    rangeAuto=False,
    # ext: regenEdge — on regen, the box left edge (born) is the pivot bar itself instead of the confirm bar
    regenEdge=False, zzRevExt=False,
    # ext: posGray — how an open position grays other boxes: 2 all (Pine), 1 same direction only, 0 never
    posGray=2,
    # ext: fastTpMid — fast boxes take TP from the box mid on every TF (tpMode 자동 uses the anchor at 15m+)
    fastTpMid=False,
    # ext: fastTpFix — tp2Auto leaves fast boxes alone (TP stays on the wave the box was built from)
    fastTpFix=False,
    # ext: posCool — extra bars after a position ends before another box may fill or arm (0 = Pine)
    posCool=0,
    # ext: rangeExpire — range box silently ends when its leg end (short: L, long: H) drops out of the range window
    rangeExpire=False,
    # ext: rangeExcl — range window = previous n bars, current bar excluded (ta.highest(high[1], n))
    rangeExcl=False,
    # ext: minimum wave size by TF — minLeg × max(1, tfMin)^minLegK, and for tfMin >= 60 at least minLeg60 (%)
    minLegK=0.0, minLeg60=0.0,
    # ext: sameEndBig — of unfilled boxes sharing the wave end (long: H, short: L) and fast flag, show only the biggest wave (1 hide, 2 remove)
    sameEndBig=False,
    # ext: '진입 신중' — cautionRef: gray ref boxes always 신중 (Pine), cautionFast: fast boxes always 신중
    cautionRef=True, cautionFast=False,
    # ext: zzBase — on charts below zzBase minutes, zigzag levels update only at zzBase-bar closes (base-bar high/low); 0 off
    zzBase=0, zzBaseSec=False, zzDevLb=0.0,
    # ext: minLegSec — minimum wave % on seconds charts (tfMin < 1); 0 = use minLeg. zzBaseMb — zzMinBars in base mode, counted in base bars; -1 = zzMinBars
    minLegSec=0.0, zzBaseMb=-1,
    # ext: minLegSecK — seconds charts: minimum wave % = minLeg × tfMin^k (no max(1, ·) clamp); 0 = off
    minLegSecK=0.0,
    # ext: zzBaseRaw — in base mode, the first N levels (1 = S, 2 = S+M) still update on every chart bar
    # ext: zzBaseLive — realtime emulation: inside a forming base bar, step base-mode levels on the partial base bar (then roll back);
    # a new leg found intrabar fires its boxes at once (as request.security on an unconfirmed bar would)
    zzBaseLive=False,
    posZoneHide=False,
    showSmallSec=False,  # ext: draw S-level (lvl0) boxes on seconds charts only
    regenHL=0,  # ext: when a level confirms a higher low (long) / lower high (short) after the box's wave, keep values/TP, move born to the confirm bar, reset arming+fills (1 unfilled only, 2 incl. filled)
    zzDevLb15=0.0,  # ext: lvl2 reversal % in base mode on charts <= 15s (0 = zzDevLb)
    zzRetM=0.0, zzRetOr=False, zzRetMin=0.2, zzRetAll=False,  # zzRetOr: reverse if (move >= zzDev%) OR (move >= zzRetM × current leg AND move >= zzRetMin%); zzRetAll: M level on every TF
     # ext: seconds charts, M level: a reversal also needs the counter move >= zzRetM × the current leg's size
    zzDevMSecK=0.0,  # ext: seconds charts M reversal % = zzDevM × tfMin^k (all tf < 1)
    zzDevMSec=0.0,  # ext: M-level reversal % on seconds charts (<= zzBaseRawTf if set); 0 = zzDevM
    zzBaseRaw=0, zzBaseRawTf=0.0,
    # ext (쿠엉 v0.9.8 설정창): minLoss — boxes whose loss width |mid − SL|/mid < minLoss % are excluded from entry
    # (minLossMode 1: drawn but never filled, 2: not drawn at all); tp1W — TP1 exit weight (no effect on boxes/fills, recorded only)
    minLoss=0.0, minLossMode=1, tp1W=0.0,
    # ext (12-21): tpAfterFill — 새 체결이 난 봉에서는 체결 뒤에 목표(TP1/TP2)에 닿았는지 1분봉(self.sub)으로 확인.
    # 그 봉에서 체결 전에 지나간 고/저점은 익절로 치지 않음. 체결과 목표가 같은 1분봉이면 순서 모름 → 손절.
    # self.sub(t, tfMin) -> (highs, lows) 1분봉 배열을 bt 스크립트가 넣어 줌.
    tpAfterFill=False,
    # ext (쿠엉 12-08 패널 '피벗 좌우 10, 작은 파동 3, 큰 파동 최대 단계 5'): cascade K>0 — wave engine = chart-TF pivots
    # (left/right cascN) -> K higher steps, each keeping the swing highs/lows of the step below that are more extreme than
    # cascM same-side neighbours on each side (highs/lows alternate; same side twice -> the more extreme stays).
    # Levels: 0 = small wave (cascS pivot, not drawn; TP1 via tpWave), 1 = base, 2..K+1 = steps. zigzag/zzBase are bypassed.
    # ext (cascade 계열 표시): pickLvl — unfilled boxes rank by level first (higher level ahead), then distance to price;
    # pickNormFirst — within one wave (same dir/H/L) the normal box ranks ahead of the fast box
    pickLvl=False, pickNormFirst=False,
    # ext (12-03 E): promote — once a wave's normal box is stopped out (손절), its fast box ranks first for display;
    # once the fast box is stopped, its ext box (extTier) does. redrawEnd — a box whose position ended comes back
    # (same values, fills 0, unarmed, left edge = now): 1 after 본절/TP2, 2 also after 손절
    promote=False, redrawEnd=0,
    # ext (12-03 E, v0.9.3 가설): lhWaves n>0 — chart-TF left/right-n pivot highs kept as a descending stack (a higher new high pops
    # the lower ones); when a pivot low confirms that is the lowest low since the stack's bottom high, every stacked high before it
    # makes a (high -> that low) wave and boxes (level lhLvl). Rising side symmetric (ascending pivot lows). lhMax N>0: only the N latest.
    lhWaves=0, lhMax=0, lhLvl=2,
    cascade=0, cascN=10, cascS=3, cascM=1, cascMin=1,
    # ext: cascTent — 잠정 극점: on each level >= 1, while its current leg runs (last confirmed swing = low → up leg), the highest
    # high since that low, once it confirms as a left/right cascS pivot, is a tentative vertex: it fires the leg (boxes, TP leg end,
    # breakeven) before the level's own pivot confirms; a more extreme one replaces it (unfilled boxes of the old one removed)
    cascTent=False,  # cascMin: lowest level that draws boxes  # zzBaseRawTf: apply zzBaseRaw only when tfMin <= this (0 = all)
    # ext: tpWave — after the first fill (before TP1), the TP leg end is the latest S-level pivot (short: low, long: high)
    # made before the reaction extreme since the box was born and not broken since; 0 = off (Pine tp2Auto on the box level), 2 = normal boxes only
    tpWave=0,
    # ext: extTier — when a fast box is stopped out (손절), a next box of the same wave is drawn at 1.27R..extK×R
    # (long: H − 1.27R .. H − extK·R, SL = bottom − slBuf%R), unarmed; 0 = off
    extTier=0, extK=1.414, extNeedPos=False,
    # ext: armClose — arming needs only the close beyond z1 (instead of the whole bar); armPct — arming line is z1 moved
    # armPct % of price further out (added to armK×R)
    armClose=False, armPct=0.0,
    histFire=0, loadT=0, fireDev=1.5, fireBase=3, fireNeedP=0,  # histFire 4: after a fill, price moving fireDev% from the extreme since the fill (judged at fireBase-minute closes) -> 3/3 불타기 (SL kept)
  # ext: on history bars (t < loadT, chart load time) a partial position becomes 3/3 '불타기' when 1: price reaches fireP (z1 -/+ width/3), 2: TP1 hit, 3: TP1 hit and SL stays
  # zzBaseSec: base mode only on second charts; zzDevLb: lvl2 reversal % while in base mode (0 = zzDevL)
    # ext: zzScale k>0 — above 15m, zigzag reversal % x (tf/15)^k
    zzScale=0.0, zzScaleX=False,  # zzScaleX: only the XL level
)

# Setting "Z" from the task sheet
Z = dict(useZigzag=True, useXL=True, useSplitHL=False, needOvl=False, useRange=False, showProv=False)


def pround(x):  # Pine math.round: half away from zero
    return int(math.floor(x + 0.5)) if x >= 0 else -int(math.floor(-x + 0.5))


def nz(x, d=0):
    return d if x is None else x


@dataclass
class Box:
    dir: int
    lvl: int
    H: float
    L: float
    z1: float
    z2: float
    mid: float
    sl: float
    tp1: float
    tp2: float
    rr: float
    caution: bool = False
    fast: bool = False
    stars: int = 0
    trend: str = ""
    fills: int = 0
    avg: float | None = None
    tp1Hit: bool = False
    done: bool = False
    broke: bool = False
    prov: bool = False
    sl0: float | None = None
    ref: bool = False
    fillBar: int | None = None
    drawId: int = 0
    qual: bool = True
    armed: bool = False
    touched: bool = False
    rearm: bool = False
    touchBlocked: bool = False
    # bookkeeping (not in Pine)
    born: int = 0          # creation bar time (ms) = box left edge
    fillT: int | None = None
    endT: int | None = None
    endTxt: str = ""
    Hb: int | None = None  # bar index of H / L (for regen)
    Lb: int | None = None

    @property
    def top(self):
        return max(self.z1, self.z2)

    @property
    def bot(self):
        return min(self.z1, self.z2)

    @property
    def kind(self):
        return self.lvl * 10 + (1 if self.fast else 0) + (100 if self.prov else 0)

    def lossPct(self):
        return abs(self.mid - self.sl0) / self.mid * 100


class Leg:
    """f_leg(len): one instance per call site (Pine function-local `var`)."""

    def __init__(self, sim, length):
        self.sim, self.len = sim, length
        self.lastH = self.lastHb = self.lastL = self.lastLb = None
        self.runMax = self.runMin = self.aMin = self.aMax = None
        self.zzDir = 0
        self.zzH = self.zzHb = self.zzL = self.zzLb = None
        self.pUpL = self.pUpH = self.pDnH = self.pDnL = None
        self.newLeg, self.legH, self.legL = 0, None, None
        self.eL = self.eLb = self.eH = self.eHb = None  # ext: extreme since last pivot (zzRevExt)

    def _pivots(self):
        s, n = self.sim, self.len
        i = s.bi
        ph = pl = None
        if i >= 2 * n:
            c = i - n
            hs, ls = s.hs, s.ls
            hc, lc = hs[c], ls[c]
            if all(hc > hs[j] for j in range(c - n, c)) and all(hc >= hs[j] for j in range(c + 1, i + 1)):
                ph = hc
            if all(lc < ls[j] for j in range(c - n, c)) and all(lc <= ls[j] for j in range(c + 1, i + 1)):
                pl = lc
        return ph, pl

    def step(self):
        s, c = self.sim, self.sim.cfg
        i, high, low = s.bi, s.high, s.low
        L = self.len
        newLeg = 0
        zzDev = (c["zzDevS"] if L == s.lenS else (c["zzDevMSec"] if (c["zzDevMSec"] and s.tfMin <= c["zzBaseRawTf"] if c["zzBaseRawTf"] else c["zzDevMSec"] and s.tfMin < 1) else c["zzDevM"]) if L == s.lenM
                 else c["zzDevL"] if L == s.lenL else c["zzDevX"]) / 100
        if c["zzDevMSecK"] and L == s.lenM and s.tfMin < 1:
            zzDev = c["zzDevM"] * s.tfMin ** c["zzDevMSecK"] / 100
        if c["zzScale"] and s.tfMin > 15 and (not c["zzScaleX"] or L == s.lenX):  # ext: reversal % grows with TF above 15m
            zzDev *= (s.tfMin / 15.0) ** c["zzScale"]
        rk = c["zzRetM"] if (c["zzRetM"] and L == s.lenM and (s.tfMin < 1 or c["zzRetAll"])) else 0.0
        ror, rmin = c["zzRetOr"], c["zzRetMin"] / 100
        zz = c["useZigzag"]
        if c["useCascade"]:
            raise NotImplementedError("useCascade not ported")
        if zz:
            mb = c["zzMinBars"]
            if self.zzDir == 0:
                if self.zzH is None:
                    self.zzH, self.zzHb, self.zzL, self.zzLb = high, i, low, i
                    self.runMax, self.runMin = high, low
                else:
                    if high > self.zzH:
                        self.zzH, self.zzHb, self.runMax = high, i, high
                if low < self.zzL:
                    self.zzL, self.zzLb, self.runMin = low, i, low
                    if high >= self.zzL * (1 + zzDev) and i - self.zzLb >= mb:
                        self.zzDir = 1
                        self.lastL, self.lastLb, self.aMin = self.zzL, self.zzLb, None
                    elif low <= self.zzH * (1 - zzDev) and i - self.zzHb >= mb:
                        self.zzDir = -1
                        self.lastH, self.lastHb, self.aMax = self.zzH, self.zzHb, None
            elif self.zzDir == 1:
                if high > self.zzH:
                    self.zzH, self.zzHb, self.runMax, self.aMin = high, i, high, None
                else:
                    self.aMin = low if self.aMin is None else min(self.aMin, low)
                if i == self.zzHb:
                    self.eL = self.eLb = None
                elif self.eL is None or low < self.eL:
                    self.eL, self.eLb = low, i
                ext = c["zzRevExt"] and self.eL is not None
                lowX, lowXb = (self.eL, self.eLb) if ext else (low, i)
                rcD = rk and self.lastL is not None and self.zzH - lowX >= rk * (self.zzH - self.lastL)
                pD = lowX <= self.zzH * (1 - zzDev)
                okD = (pD or (rcD and lowX <= self.zzH * (1 - rmin))) if (rk and ror) else (pD and (not rk or self.lastL is None or rcD))
                if okD and i - self.zzHb >= mb:
                    self.lastH, self.lastHb = self.zzH, self.zzHb
                    newLeg = 1
                    self.zzDir = -1
                    self.zzL, self.zzLb, self.runMin, self.aMax = lowX, lowXb, lowX, None
                    self.eH, self.eHb = (None, None) if lowXb == i else (high, i)
            else:
                if low < self.zzL:
                    self.zzL, self.zzLb, self.runMin, self.aMax = low, i, low, None
                else:
                    self.aMax = high if self.aMax is None else max(self.aMax, high)
                if i == self.zzLb:
                    self.eH = self.eHb = None
                elif self.eH is None or high > self.eH:
                    self.eH, self.eHb = high, i
                ext = c["zzRevExt"] and self.eH is not None
                highX, highXb = (self.eH, self.eHb) if ext else (high, i)
                rcU = rk and self.lastH is not None and highX - self.zzL >= rk * (self.lastH - self.zzL)
                pU = highX >= self.zzL * (1 + zzDev)
                okU = (pU or (rcU and highX >= self.zzL * (1 + rmin))) if (rk and ror) else (pU and (not rk or self.lastH is None or rcU))
                if okU and i - self.zzLb >= mb:
                    self.lastL, self.lastLb = self.zzL, self.zzLb
                    newLeg = -1
                    self.zzDir = 1
                    self.zzH, self.zzHb, self.runMax, self.aMin = highX, highXb, highX, None
                    self.eL, self.eLb = (None, None) if highXb == i else (low, i)
        else:
            ph, pl = self._pivots()
            hs, ls = s.hs, s.ls
            lo = max(0, i - L + 1)
            if ph is not None:
                self.lastH, self.lastHb = ph, i - L
                self.runMin = min(ls[lo:i + 1])
                mn = mxA = None
                for k in range(L - 1, -1, -1):
                    j = i - k
                    if j < 0:
                        continue
                    if mn is None or ls[j] <= mn:
                        mn, mxA = ls[j], None
                    else:
                        mxA = hs[j] if mxA is None else max(mxA, hs[j])
                self.aMax = mxA
                if self.lastL is not None and self.lastLb < self.lastHb:
                    newLeg = 1
            elif self.runMin is not None:
                if low <= self.runMin:
                    self.runMin, self.aMax = low, None
                else:
                    self.aMax = high if self.aMax is None else max(self.aMax, high)
            if pl is not None:
                self.lastL, self.lastLb = pl, i - L
                self.runMax = max(hs[lo:i + 1])
                mx = mnA = None
                for k in range(L - 1, -1, -1):
                    j = i - k
                    if j < 0:
                        continue
                    if mx is None or hs[j] >= mx:
                        mx, mnA = hs[j], None
                    else:
                        mnA = ls[j] if mnA is None else min(mnA, ls[j])
                self.aMin = mnA
                if self.lastH is not None and self.lastHb < self.lastLb:
                    newLeg = -1
            elif self.runMax is not None:
                if high >= self.runMax:
                    self.runMax, self.aMin = high, None
                else:
                    self.aMin = low if self.aMin is None else min(self.aMin, low)

        legH, legL = self.lastH, self.lastL
        mg = c["useMerge"] and self.sim.legs.index(self) >= c["mergeMin"] if self in self.sim.legs else c["useMerge"]
        if newLeg == 1:
            if mg and self.pUpH is not None and self.lastH > self.pUpH and self.lastL > self.pUpL:
                ret = (self.pUpH - self.lastL) / max(self.pUpH - self.pUpL, 1e-9)
                ml = getattr(self.sim, "mergeLog", None)
                if ml is not None: ml.append((self.sim.t, self.sim.legs.index(self), 1, self.lastH, self.pUpL, self.lastL, self.pUpH, ret))
                xr = (self.lastH - self.pUpH) / max(self.pUpH - self.pUpL, 1e-9)
                hi = self.sim.legs[self.sim.legs.index(self) + 1] if c["mergeHi"] and self in self.sim.legs[:-1] else None
                okHi = (not c["mergeHi"]) or (hi is not None and self.pUpL in (hi.lastL, hi.legL, hi.pUpL))
                if (not c["mergeRet"] or ret < c["mergeRet"]) and xr >= c["mergeExt"] and okHi:
                    legL = self.pUpL
            self.pUpL, self.pUpH = legL, self.lastH
        if newLeg == -1:
            if mg and self.pDnH is not None and self.lastL < self.pDnL and self.lastH < self.pDnH:
                ret = (self.lastH - self.pDnL) / max(self.pDnH - self.pDnL, 1e-9)
                ml = getattr(self.sim, "mergeLog", None)
                if ml is not None: ml.append((self.sim.t, self.sim.legs.index(self), -1, self.pDnH, self.lastL, self.lastH, self.pDnL, ret))
                xr = (self.pDnL - self.lastL) / max(self.pDnH - self.pDnL, 1e-9)
                hi = self.sim.legs[self.sim.legs.index(self) + 1] if c["mergeHi"] and self in self.sim.legs[:-1] else None
                okHi = (not c["mergeHi"]) or (hi is not None and self.pDnH in (hi.lastH, hi.legH, hi.pDnH))
                if (not c["mergeRet"] or ret < c["mergeRet"]) and xr >= c["mergeExt"] and okHi:
                    legH = self.pDnH
            self.pDnH, self.pDnL = legH, self.lastL
        self.newLeg, self.legH, self.legL = newLeg, legH, legL
        return self


class CLeg:
    """Level state for the cascade engine (same fields the box code reads from Leg)."""

    def __init__(self):
        self.lastH = self.lastHb = self.lastL = self.lastLb = None
        self.runMax = self.runMin = self.aMin = self.aMax = None
        self.zzDir = 0
        self.zzH = self.zzHb = self.zzL = self.zzLb = None
        self.pUpL = self.pUpH = self.pDnH = self.pDnL = None
        self.newLeg, self.legH, self.legL = 0, None, None


class Cascade:
    """Chart-TF pivots (left/right cascN) stacked into cascade higher steps; plus a small-wave pivot level (cascS)."""

    def __init__(self, sim):
        c = sim.cfg
        self.sim, self.K, self.m = sim, max(0, c["cascade"]), c["cascM"]  # cascade -1 = base pivot layer only (no steps)
        self.legs = [CLeg() for _ in range(self.K + 2)]  # 0 small, 1 base, 2.. steps
        self.sw = [[] for _ in range(self.K + 2)]
        self.ev = []
        self.tent = [None] * (self.K + 2)  # (typ, v, b, other end)
        self.kill = []  # (lvl, dir, H, L) of replaced tentative waves

    def _emit(self, k, typ, v, b):
        lg = self.legs[k]
        if typ == 1:
            lg.lastH, lg.lastHb = v, b
            if lg.lastL is not None and lg.lastLb < b:
                lg.legH, lg.legL = v, lg.lastL
                lg.pUpL, lg.pUpH = lg.lastL, v
                self.ev.append((k, 1, v, lg.lastL, b, lg.lastLb))
        else:
            lg.lastL, lg.lastLb = v, b
            if lg.lastH is not None and lg.lastHb < b:
                lg.legH, lg.legL = lg.lastH, v
                lg.pDnH, lg.pDnL = lg.lastH, v
                self.ev.append((k, -1, lg.lastH, v, lg.lastHb, b))

    def _add(self, k, typ, v, b):
        lst = self.sw[k]
        t = self.tent[k]
        if t is not None and k >= 1:
            if t[0] == typ and t[1] != v:  # the real vertex differs from the tentative one
                self.kill.append((k, typ, t[1], t[3]) if typ == 1 else (k, typ, t[3], t[1]))
            self.tent[k] = None
        if lst and lst[-1][0] == typ:
            if (v > lst[-1][1]) if typ == 1 else (v < lst[-1][1]):
                lst[-1] = (typ, v, b)
                self._emit(k, typ, v, b)
            return
        if lst and ((typ == 1 and v <= lst[-1][1]) or (typ == -1 and v >= lst[-1][1])):
            return  # a high not above the last low (or low not below the last high) is not a swing
        lst.append((typ, v, b))
        self._emit(k, typ, v, b)
        if 1 <= k < self.K + 1:
            self._check(k)

    def _check(self, k):
        lst, m = self.sw[k], self.m
        e = len(lst) - 1
        j = e - 2 * m
        if j - 2 * m < 0:
            return
        typ, v, b = lst[j]
        if typ != lst[e][0]:
            return
        left = [lst[j - 2 * i][1] for i in range(1, m + 1)]
        right = [lst[j + 2 * i][1] for i in range(1, m + 1)]
        ok = (all(v > x for x in left) and all(v >= x for x in right)) if typ == 1 else \
             (all(v < x for x in left) and all(v <= x for x in right))
        if ok:
            self._add(k + 1, typ, v, b)

    def step(self):
        s, c = self.sim, self.sim.cfg
        self.ev = []
        for k in range(len(self.legs)):
            self.legs[k].newLeg = 0
        for lvl, n in ((0, c["cascS"]), (1, c["cascN"])):
            ph, pl = s.piv(n)
            cb = s.bi - n
            if ph is not None and pl is not None:  # both on one bar: order by which side the bar came from
                first = 1 if (self.sw[lvl] and self.sw[lvl][-1][0] == -1) else -1
                for t in (first, -first):
                    self._add(lvl, t, ph if t == 1 else pl, cb)
            elif ph is not None:
                self._add(lvl, 1, ph, cb)
            elif pl is not None:
                self._add(lvl, -1, pl, cb)
        if c["cascTent"]:
            n = c["cascS"]
            ph, pl = s.piv(n)
            cb = s.bi - n
            for k in range(1, len(self.legs)):
                lst, lg = self.sw[k], self.legs[k]
                if not lst:
                    continue
                typ, v0, b0 = lst[-1]
                if typ == -1 and ph is not None and ph > v0 and ph == max(s.hs[b0:s.bi + 1]):
                    t = self.tent[k]
                    if t is None or ph > t[1]:
                        if t is not None:
                            self.kill.append((k, 1, t[1], v0))
                        self.tent[k] = (1, ph, cb, v0)
                        lg.legH, lg.legL, lg.pUpL, lg.pUpH = ph, v0, v0, ph
                        self.ev.append((k, 1, ph, v0, cb, b0))
                if typ == 1 and pl is not None and pl < v0 and pl == min(s.ls[b0:s.bi + 1]):
                    t = self.tent[k]
                    if t is None or pl < t[1]:
                        if t is not None:
                            self.kill.append((k, -1, v0, t[1]))
                        self.tent[k] = (-1, pl, cb, v0)
                        lg.legH, lg.legL, lg.pDnH, lg.pDnL = v0, pl, v0, pl
                        self.ev.append((k, -1, v0, pl, b0, cb))
        for k, nl, H, L, Hb, Lb in self.ev:
            self.legs[k].newLeg = nl
        return self.ev


class Sim:
    def __init__(self, cfg: dict | None, tf_min: float):
        self.cfg = c = {**DEFAULTS, **(cfg or {})}
        self.tfMin = tf_min
        fa = lambda base, minv: (max(minv, min(600, pround(base * 15.0 / tf_min))) if c["autoLen"] else base)
        self.lenS, self.lenM = c["lenSi"], c["lenMi"]
        self.lenL = max(self.lenM + 1, fa(c["lenLi"], 5))
        self.lenX = fa(c["lenXi"], 5)
        self.legs = [Leg(self, n) for n in (self.lenS, self.lenM, self.lenL, self.lenX)]
        self.casc = None
        if c["cascade"]:
            self.casc = Cascade(self)
            self.legs = self.casc.legs
        self.NL = max(4, len(self.legs))
        self.act: list[Box | None] = [None] * (6 * self.NL)
        self.pool: list[Box] = []
        self.pivots: list[float] = []
        self._liveEv, self._liveSeen = [], set()
        self.drawSeq = 0
        self.posSt = [0, -1]
        self.bi = -1
        self.hs, self.ls, self.cs, self.ts = [], [], [], []
        self._newFast = False
        self._agB = self._agH = self._agL = None
        self.ended: list[Box] = []  # positions (fills>0) that ended, in order
        self.boxes: list[Box] = []  # every box ever drawn (for tracing)
        self.killed: list[Box] = []  # boxes removed by killThru (revive candidates)
        self.sPivL: list = []  # S-level confirmed pivots (value, bar index) — for tpWave
        self.sPivH: list = []
        self.stopWave: set = set()
        self.lhH: list = []; self.lhL: list = []  # lhWaves stacks (value, bar index)  # (dir, H, L, tier) of boxes stopped out — promote

    # ---- helpers ----
    def ma52(self):
        if len(self.cs) < 52:
            return None
        return sum(self.cs[-52:]) / 52

    def minLegEff(self):
        c = self.cfg
        m = c["minLeg"] * max(1.0, self.tfMin) ** c["minLegK"]
        if self.tfMin < 1 and c["minLegSec"]:
            m = c["minLegSec"]
        if self.tfMin < 1 and c["minLegSecK"]:
            m = c["minLeg"] * self.tfMin ** c["minLegSecK"]
        if self.tfMin >= 60:
            m = max(m, c["minLeg60"])
        return m

    def f_make(self, d, lvl, H, L, fast, isDeep):
        c = self.cfg
        R = H - L
        if not (R > 0 and R / L >= self.minLegEff() / 100):
            return None
        for sk in c.get("_skip", ()):  # debug only: [dir, H, L, tfMin]
            if sk[0] == d and abs(sk[1] - H) < 0.5 and abs(sk[2] - L) < 0.5 and sk[3] == self.tfMin:
                return None
        slBuf = c["slBuf"] / 100
        ft = 0.99 if c["use11"] else c["fastTop"]
        fb = 1.01 if c["use11"] else 1.27
        if d == 1:
            if fast:
                z1, z2 = H - ft * R, H - fb * R
                sl = z2 - slBuf * R
                anchor = z2
            elif isDeep:
                z1, z2, sl, anchor = H - 0.886 * R, L, L - slBuf * R, L
            else:
                z1, z2, sl, anchor = H - 0.786 * R, H - 0.886 * R, L - slBuf * R, L
        else:
            if fast:
                z1, z2 = L + ft * R, L + fb * R
                sl = z2 + slBuf * R
                anchor = z2
            elif isDeep:
                z1, z2, sl, anchor = L + 0.886 * R, H, H + slBuf * R, H
            else:
                z1, z2, sl, anchor = L + 0.786 * R, L + 0.886 * R, H + slBuf * R, H
        mid = (z1 + z2) / 2
        legEnd = H if d == 1 else L
        useMid = c["tpMode"] == "박스중간" or (c["tpMode"] == "자동" and (self.tfMin < 15 or (fast and c["fastTpMid"])))
        base0 = mid if useMid else anchor
        tp1 = base0 + c["tp1Ratio"] * (legEnd - base0)
        tp2 = (base0 + c["tp2Ratio"] * (legEnd - base0)) * (1 - d * ((c["tpFrontS"] if useMid else c["tpFront"]) / 100))
        rr = abs(tp1 - mid) / max(abs(mid - sl), MINTICK)
        if c["minLoss"] and c["minLossMode"] == 2 and abs(mid - sl) / mid * 100 < c["minLoss"]:
            return None
        ma = self.ma52()
        trend = "순추세" if ma is not None and ((d == 1 and self.close > ma) or (d == -1 and self.close < ma)) else "역추세"
        return Box(dir=d, lvl=lvl, H=H, L=L, z1=z1, z2=z2, mid=mid, sl=sl, tp1=tp1, tp2=tp2, rr=rr,
                   fast=fast, trend=trend, sl0=sl, born=self.t)

    def f_draw(self, b: Box):
        self.drawSeq += 1
        b.drawId = self.drawSeq
        self.boxes.append(b)

    def f_stars(self, s: Box):
        n = 0
        top, bot = s.top, s.bot
        for o in self.act:
            if o is not None and not (o.lvl == s.lvl and o.fast == s.fast):
                if not o.done and o.dir == s.dir and o.bot <= top and o.top >= bot:
                    n += 1
        for o in self.pool:
            if not (o.lvl == s.lvl and o.fast == s.fast) and not o.done and o.dir == s.dir and o.bot <= top and o.top >= bot:
                n += 1
        tol = self.cfg["srTol"] / 100
        sr = any(p <= top * (1 + tol) and p >= bot * (1 - tol) and p != s.H and p != s.L for p in self.pivots)
        return n + (1 if sr else 0)

    def f_ovl(self, o, d, top, bot):
        if o is None or o.done or o.dir != d:
            return False
        if self.cfg["ovlNoFill"] and o.fills > 0:
            return False
        if self.cfg["ovlFast"] and o.fast and not self._newFast:  # existing fast box doesn't block a normal box
            return False
        ot, ob = o.top, o.bot
        ov = min(top, ot) - max(bot, ob)
        w = min(top - bot, ot - ob)
        if self.cfg["ovlMin"] > 0:
            return ov >= self.cfg["ovlMin"] * w
        return ov >= -0.1 * w and (ov <= 0 or ov >= self.cfg["ovPct"] / 100.0 * w)

    def f_dupOf(self, d, top, bot, exSlot):
        hit = any(i != exSlot and self.f_ovl(self.act[i], d, top, bot) for i in range(len(self.act)))
        return hit or any(self.f_ovl(o, d, top, bot) for o in self.pool)

    def f_dupPool(self, d, top, bot):
        return any(self.f_ovl(o, d, top, bot) for o in self.pool)

    def f_qual(self, s: Box):
        lg = self.legs[min(s.lvl, len(self.legs) - 1)]
        pul, puh, pdh, pdl = lg.pUpL, lg.pUpH, lg.pDnH, lg.pDnL
        top, bot = s.top, s.bot
        if s.dir == 1:
            return (puh is not None and pul is not None and puh > pul and puh - (puh - pul) >= bot
                    and puh - 1.272 * (puh - pul) <= top)
        return (pdh is not None and pdl is not None and pdh > pdl and pdl + (pdh - pdl) <= top
                and pdl + 1.272 * (pdh - pdl) >= bot)

    # ---- confirmed boxes ----
    def f_spawn(self, lvl, d, H, L, fast, ext):
        c = self.cfg
        if not (lvl > 0 or c["showSmall"] or (c["showSmallSec"] and self.tfMin < 1)):
            return
        n = self.f_make(d, lvl, H, L, fast, ext)
        self._newFast = fast
        if n is not None:
            n.qual = self.f_qual(n)
            if c["trimBox"] and not fast and n.qual:
                n.z1 = n.z2 + d * 0.1 * abs(n.z1 - n.z2)
        NL = self.NL
        slot = lvl + NL if fast else lvl
        p, q = self.act[slot + 2 * NL], self.act[slot + 4 * NL]
        dupP = p is not None and p.dir == d and p.H == H and p.L == L
        dupQ = q is not None and q.dir == d and q.H == H and q.L == L
        dup = dupP or dupQ
        if dupP and not p.done:
            p.prov = False
            self.pool.append(p)
            self.act[slot + 2 * NL] = None
        if dupQ and not q.done:
            q.prov = False
            self.pool.append(q)
            self.act[slot + 4 * NL] = None
        inPool = any(o.dir == d and o.H == H and o.L == L and o.fast == fast for o in self.pool)
        ovl = False
        if n is not None:
            ovl = (self.f_dupPool(d, n.top, n.bot) if c["ovlPoolOnly"] else self.f_dupOf(d, n.top, n.bot, -1))
        if n is not None and not dup and not inPool and not ovl:
            cnt = sum(1 for o in self.pool if not o.done and o.lvl == lvl and o.fast == fast)
            if cnt >= c["maxKeep"]:
                for o in self.pool:
                    if not o.done and o.lvl == lvl and o.fast == fast and o.fills == 0:
                        o.done = True
                        break
            n.stars = min(self.f_stars(n), 3)
            self.f_draw(n)
            self.pool.append(n)
            return n
        return None

    def f_onLeg(self, lvl, nl, H, L, Hb, Lb, rawH, rawL):
        c = self.cfg
        if nl == 0:
            return
        merged = (L != rawL) if nl == 1 else (H != rawH)
        if merged:
            for o in self.pool:
                if not o.done and o.fills == 0 and o.lvl == lvl and o.dir == nl and (o.L == L if nl == 1 else o.H == H):
                    o.done = True
        if c["regenHL"]:
            for o in self.pool:
                if o.done or o.lvl != lvl or (c["regenHL"] == 1 and o.fills > 0) or getattr(o, "ext", False) and False:
                    continue
                hit = (nl == -1 and o.dir == 1 and L > o.L and o.Hb is not None and Lb is not None and Lb > o.Hb and L < o.H) or \
                      (nl == 1 and o.dir == -1 and H < o.H and o.Lb is not None and Hb is not None and Hb > o.Lb and H > o.L)
                if hit:
                    if c["onePos"] and self.posSt[0] == o.drawId:
                        self.posSt = [0, self.bi]
                    o.fills, o.avg, o.tp1Hit, o.sl, o.armed = 0, None, False, o.sl0, False
                    o.fillBar = o.fillT = None
                    o.touched = False
                    o.born = self.t
        self.pivots.append(H if nl == 1 else L)
        if len(self.pivots) > 40:
            self.pivots.pop(0)
        if c["useDeep"]:
            raise NotImplementedError("useDeep not ported")
        for fast in ((False, True) if c["showFast"] else (False,)):
            b = self.f_spawn(lvl, nl, H, L, fast, False)
            if b is not None:
                b.Hb, b.Lb = Hb, Lb

    # ---- hypothesis 1 (ext) ----
    def piv(self, n):
        i = self.bi
        if i < 2 * n:
            return None, None
        c, hs, ls = i - n, self.hs, self.ls
        ph = hs[c] if all(hs[c] > hs[j] for j in range(c - n, c)) and all(hs[c] >= hs[j] for j in range(c + 1, i + 1)) else None
        pl = ls[c] if all(ls[c] < ls[j] for j in range(c - n, c)) and all(ls[c] <= ls[j] for j in range(c + 1, i + 1)) else None
        return ph, pl

    def f_lh(self):
        c = self.cfg
        n = c["lhWaves"]
        ph, pl = self.piv(n)
        cb = self.bi - n
        N, lvl = c["lhMax"], c["lhLvl"]
        if ph is not None:
            while self.lhH and self.lhH[-1][0] <= ph: self.lhH.pop()
            self.lhH.append((ph, cb))
        if pl is not None:
            while self.lhL and self.lhL[-1][0] >= pl: self.lhL.pop()
            self.lhL.append((pl, cb))
        evs = []
        if pl is not None and self.lhH and pl == min(self.ls[self.lhH[0][1]:self.bi + 1]):
            hs = [x for x in self.lhH if x[1] < cb]
            evs += [(-1, h, pl, hb, cb) for h, hb in (hs[-N:] if N else hs)]
        if ph is not None and self.lhL and ph == max(self.hs[self.lhL[0][1]:self.bi + 1]):
            ls = [x for x in self.lhL if x[1] < cb]
            evs += [(1, ph, l, cb, lb) for l, lb in (ls[-N:] if N else ls)]
        for d, H, L, Hb, Lb in evs:
            for fast in ((False, True) if c["showFast"] else (False,)):
                b = self.f_spawn(lvl, d, H, L, fast, False)
                if b is not None:
                    b.Hb, b.Lb = Hb, Lb

    def f_early(self):
        c = self.cfg
        if c["regen"]:
            n = c["regenPiv"]
            ph, pl = self.piv(n)
            cb = self.bi - n
            for b in self.pool:
                if b.done or (c["regen"] == 1 and b.fills > 0):
                    continue
                hit = (b.dir == 1 and ph is not None and b.Hb is not None and cb > b.Hb) or \
                      (b.dir == -1 and pl is not None and b.Lb is not None and cb > b.Lb)
                if hit:
                    if c["onePos"] and self.posSt[0] == b.drawId:
                        self.posSt = [0, self.bi]
                    b.fills, b.avg, b.tp1Hit, b.sl, b.armed = 0, None, False, b.sl0, False
                    b.fillBar = b.fillT = None
                    b.born = self.ts[cb] if c["regenEdge"] else self.t
        n = c["earlyPiv"]
        if not n or not c["useZigzag"]:
            return
        ph, pl = self.piv(n)
        cb = self.bi - n
        lvls = (1, 2, 3) if c["useXL"] else (1, 2)
        for lvl in lvls:
            lg = self.legs[lvl]
            if ph is not None and lg.zzDir == 1 and lg.zzHb == cb and lg.lastL is not None:
                for fast in ((False, True) if c["showFast"] else (False,)):
                    b = self.f_spawn(lvl, 1, lg.zzH, lg.lastL, fast, False)
                    if b is not None:
                        b.Hb, b.Lb = cb, lg.lastLb
            if pl is not None and lg.zzDir == -1 and lg.zzLb == cb and lg.lastH is not None:
                for fast in ((False, True) if c["showFast"] else (False,)):
                    b = self.f_spawn(lvl, -1, lg.lastH, lg.zzL, fast, False)
                    if b is not None:
                        b.Hb, b.Lb = lg.lastHb, cb

    def f_revive(self):
        n = self.cfg["revivePiv"]
        ph, pl = self.piv(n)
        cb = self.bi - n
        keep = []
        for b in self.killed:
            if (self.low < b.L) if b.dir == 1 else (self.high > b.H):
                continue  # wave end broken: gone for good
            hit = (b.dir == 1 and ph is not None and ph > b.top and cb > b.endBi) or \
                  (b.dir == -1 and pl is not None and pl < b.bot and cb > b.endBi)
            if not hit:
                keep.append(b)
                continue
            n2 = self.f_make(b.dir, b.lvl, b.H, b.L, b.fast, False)
            if n2 is None or any(o.dir == b.dir and o.H == b.H and o.L == b.L and o.fast == b.fast and not o.done
                                 for o in self.pool):
                continue
            n2.qual = self.f_qual(n2)
            n2.Hb, n2.Lb = b.Hb, b.Lb
            n2.stars = min(self.f_stars(n2), 3)
            self.f_draw(n2)
            self.pool.append(n2)
        self.killed = keep

    # ---- provisional boxes ----
    def f_provSpawn(self, lvl, d, H, L, fast, base, isRange=False):
        cslot = lvl + self.NL if fast else lvl
        slot = cslot + base
        old = self.act[slot]
        sameConf = any(o.dir == d and o.H == H and o.L == L and o.fast == fast for o in self.pool)
        oldLive = old is not None and not old.done
        oldSame = old is not None and old.dir == d and old.H == H and old.L == L
        oldFilled = oldLive and old.fills > 0
        if sameConf:
            if oldLive and not oldFilled:
                old.done = True
        elif not oldFilled and not oldSame:
            n = self.f_make(d, lvl, H, L, fast, False)
            self._newFast = fast
            if n is not None:
                n.qual = isRange or self.f_qual(n)
                n.isRange = isRange
                if self.cfg["trimBox"] and not fast and n.qual:
                    n.z1 = n.z2 + d * 0.1 * abs(n.z1 - n.z2)
            if n is not None and self.f_dupOf(d, n.top, n.bot, slot):
                if oldLive:
                    old.done = True
                self.act[slot] = None
            elif n is not None:
                if oldLive:
                    old.done = True
                n.prov = True
                n.stars = min(self.f_stars(n), 3)
                self.f_draw(n)
                self.act[slot] = n

    def f_prov(self, lvl):
        c = self.cfg
        lg = self.legs[lvl]
        if not (c["showProv"] and (lvl > 0 or c["showSmall"]) and lg.lastHb is not None and lg.lastLb is not None):
            return
        if c["useSplitHL"] or c["useMerge"]:
            raise NotImplementedError("useSplitHL/useMerge in f_prov not ported")
        d = 1 if lg.lastLb > lg.lastHb else -1
        H = lg.runMax if d == 1 else lg.lastH
        L = lg.lastL if d == 1 else lg.runMin
        if H is not None and L is not None:
            self.f_provSpawn(lvl, d, H, L, False, 2 * self.NL)
            if c["showFast"]:
                self.f_provSpawn(lvl, d, H, L, True, 2 * self.NL)
        H2 = lg.runMax if d == 1 else lg.aMax
        L2 = lg.aMin if d == 1 else lg.runMin
        if H2 is not None and L2 is not None and (H2 - L2) / L2 >= self.minLegEff() / 100:
            self.f_provSpawn(lvl, -d, H2, L2, False, 4 * self.NL)
            if c["showFast"]:
                self.f_provSpawn(lvl, -d, H2, L2, True, 4 * self.NL)

    def f_range(self):
        c = self.cfg
        n = c["rangeLen"]
        if c["rangeAuto"]:
            n = max(50, pround(n * 15.0 / self.tfMin))
            if n > 2900:  # Pine max_bars_back 3000: too long on this TF -> no range box
                return
        if not (c["useRange"] and self.bi >= n + (1 if c["rangeExcl"] else 0)):
            return
        hs, ls = (self.hs[-n - 1:-1], self.ls[-n - 1:-1]) if c["rangeExcl"] else (self.hs[-n:], self.ls[-n:])
        rgH, rgL = max(hs), min(ls)
        if c["rangeExpire"]:  # ext: a range box ends (no label) once its leg end leaves the range window
            for o in list(self.act) + list(self.pool):
                if o is not None and not o.done and getattr(o, "isRange", False) and \
                        ((o.dir == -1 and o.L < rgL) or (o.dir == 1 and o.H > rgH)):
                    o.done = True
                    o.expired = True
        # ta.highestbars/lowestbars: offset (<=0) of the extreme; ties -> most recent bar
        rgHb = -(n - 1 - max(j for j, v in enumerate(hs) if v == rgH))
        rgLb = -(n - 1 - max(j for j, v in enumerate(ls) if v == rgL))
        d = -1 if rgLb > rgHb else 1
        NL = self.NL
        self.f_provSpawn(3, d, rgH, rgL, False, 2 * NL, True)
        for k in (3 + 2 * NL, 3 + 3 * NL):
            o = self.act[k]
            if o is not None:
                o.prov = False

    # ---- fills / exits ----
    def f_ext(self, s: Box):
        c = self.cfg
        n = self.f_make(s.dir, s.lvl, s.H, s.L, True, False)
        if n is None:
            return
        R, d = s.H - s.L, s.dir
        n.z1 = (s.H - 1.27 * R) if d == 1 else (s.L + 1.27 * R)
        n.z2 = (s.H - c["extK"] * R) if d == 1 else (s.L + c["extK"] * R)
        n.sl = n.sl0 = n.z2 - d * c["slBuf"] / 100 * R
        n.mid = (n.z1 + n.z2) / 2
        legEnd = s.H if d == 1 else s.L
        n.tp1 = n.mid + c["tp1Ratio"] * (legEnd - n.mid)
        n.tp2 = (n.mid + c["tp2Ratio"] * (legEnd - n.mid)) * (1 - d * c["tpFrontS"] / 100)
        n.rr = abs(n.tp1 - n.mid) / max(abs(n.mid - n.sl), MINTICK)
        n.ext = True
        n.qual = self.f_qual(n)
        n.stars = min(self.f_stars(n), 3)
        self.f_draw(n)
        self.pool.append(n)

    def _tpAfter(self, d, fp, tp2, tp1):
        """새 체결 봉의 1분봉에서 체결가 첫 도달 뒤 tp2/tp1 도달 여부: 'ok' / 'amb'(같은 1분봉) / 'no'."""
        hs, ls = self.sub(self.t, self.tfMin)
        k = next((i for i in range(len(hs)) if (ls[i] <= fp if d == 1 else hs[i] >= fp)), None)
        def chk(tp):
            if tp is None or k is None: return "no"
            hit = lambda i: hs[i] >= tp if d == 1 else ls[i] <= tp
            if hit(k): return "amb"
            return "ok" if any(hit(i) for i in range(k + 1, len(hs))) else "no"
        return chk(tp2), chk(tp1)

    def f_step(self, s: Box | None):
        if s is None or s.done:
            return
        c = self.cfg
        high, low = self.high, self.low
        if s.fast and not s.broke and (high > s.H if s.dir == -1 else low < s.L):
            s.broke = True
        e1, e2, e3 = s.z1, s.mid, s.z2
        if c["tp2Auto"] and not s.prov and not (s.fast and c["fastTpFix"]):
            lg = self.legs[min(s.lvl, len(self.legs) - 1)]  # range box (lvl 3) on a cascade with fewer levels -> top level
            curH, curL = lg.legH, lg.legL
            if c["tpWave"] and s.fills > 0 and not s.tp1Hit and not (c["tpWave"] == 2 and s.fast):
                i0 = bisect.bisect_left(self.ts, s.born)
                seg = self.hs[i0:] if s.dir == -1 else self.ls[i0:]
                xv = max(seg) if s.dir == -1 else min(seg)
                xb = i0 + (len(seg) - 1 - seg[::-1].index(xv))
                piv = self.sPivL if s.dir == -1 else self.sPivH
                for v, pb in reversed(piv):
                    if pb >= xb: continue
                    rest = self.ls[pb + 1:] if s.dir == -1 else self.hs[pb + 1:]
                    if not rest or (min(rest) >= v if s.dir == -1 else max(rest) <= v):
                        if s.dir == -1: curL = v
                        else: curH = v
                        break
            if curH is not None and curL is not None:
                legEnd2 = curH if s.dir == 1 else curL
                anchor2 = s.z2 if s.fast else (curL if s.dir == 1 else curH)
                useMid2 = c["tpMode"] == "박스중간" or (c["tpMode"] == "자동" and (self.tfMin < 15 or (s.fast and c["fastTpMid"])))
                base02 = s.mid if useMid2 else anchor2
                ntp1 = base02 + c["tp1Ratio"] * (legEnd2 - base02)
                ntp2 = (base02 + c["tp2Ratio"] * (legEnd2 - base02)) * (1 - s.dir * ((c["tpFrontS"] if useMid2 else c["tpFront"]) / 100))
                if not s.tp1Hit and ntp1 != s.tp1 and (ntp1 > s.z1 if s.dir == 1 else ntp1 < s.z1):
                    s.tp1 = ntp1
                if ntp2 != s.tp2 and (ntp2 > s.z1 if s.dir == 1 else ntp2 < s.z1):
                    s.tp2 = ntp2
        before = s.fills
        allowed = (not c["onePos"]) or s.fills > 0 or (self.posSt[0] == 0 and self.bi > self.posSt[1] + c["posCool"])
        if c["minLoss"] and c["minLossMode"] == 1 and s.fills == 0 and s.lossPct() < c["minLoss"]:
            allowed = False
        canFill = allowed and ((not c["useArm"]) or s.armed or s.fills > 0)
        if canFill:
            if s.dir == 1:
                if s.fills < 1 and low <= e1: s.fills = 1
                if s.fills < 2 and low <= e2: s.fills = 2
                if s.fills < 3 and low <= e3: s.fills = 3
            else:
                if s.fills < 1 and high >= e1: s.fills = 1
                if s.fills < 2 and high >= e2: s.fills = 2
                if s.fills < 3 and high >= e3: s.fills = 3
        if not s.touched and (low <= e1 if s.dir == 1 else high >= e1):
            s.touched = True
            s.touchBlocked = not allowed
        if c["reTouch"] and canFill and 0 < before < 3 and not (c["reTouch"] == 2 and s.tp1Hit):
            # ext: re-entry after leaving the box (whole bar beyond z1) counts as the next fill
            if s.rearm and (low <= e1 if s.dir == 1 else high >= e1):
                s.fills = max(s.fills, before + 1)
                s.rearm = False
            elif (low > e1 if s.dir == 1 else high < e1) and (high >= e1 + c["reAway"] * (s.H - s.L) if s.dir == 1 else low <= e1 - c["reAway"] * (s.H - s.L)):
                s.rearm = True
        armLv = e1 + s.dir * (c["armK"] * (s.H - s.L) + c["armPct"] / 100 * e1)
        ax, ay = (self.close, self.close) if c["armClose"] else (low, high)
        if allowed and not s.armed and (ax > armLv if s.dir == 1 else ay < armLv):
            s.armed = True
        if c["histFire"] == 4 and s.fills > 0 and not getattr(s, "fire", False):
            ext = getattr(s, "fext", None)
            if ext is None or (high > ext if s.dir == -1 else low < ext):
                ext = high if s.dir == -1 else low
            s.fext = ext
            thr = ext * (1 - s.dir * -1 * c["fireDev"] / 100) if False else (ext * (1 - c["fireDev"] / 100) if s.dir == -1 else ext * (1 + c["fireDev"] / 100))
            if (low <= thr if s.dir == -1 else high >= thr):
                s.fireA = True
            fireP = e1 + s.dir * abs(e1 - e3) / 3
            if (low <= fireP if s.dir == -1 else high >= fireP):
                s.fireB = True
            if getattr(s, "fireA", False) and (c["fireNeedP"] == 0 or (c["fireNeedP"] == 1 and getattr(s, "fireB", False)) or (c["fireNeedP"] == 2 and s.tp1Hit)) and not getattr(s, "firePend", False):
                s.firePend, s.firePendBi = True, self.bi
            fb = c["fireBase"]
            # judged at a confirmed close: chart TF >= fireBase -> next bar (condition bar has closed); else the fireBase-minute close
            closeNow = (self.bi > getattr(s, "firePendBi", self.bi)) if self.tfMin >= fb else (self.t + int(round(self.tfMin * 60000))) % int(fb * 60000) == 0
            if getattr(s, "firePend", False) and closeNow:
                s.fire = True
                s.fills = 3
        if c["histFire"] in (1, 2, 3) and 0 < s.fills < 3 and self.t < c["loadT"]:
            fireP = e1 + s.dir * abs(e1 - e3) / 3
            if (c["histFire"] == 1 and (high >= fireP if s.dir == 1 else low <= fireP)) or (c["histFire"] >= 2 and s.tp1Hit):
                s.fills = 3; s.fire = True
        if s.fills != before:
            if not (c["histFire"] == 4 and getattr(s, "fire", False) and before > 0):  # 불타기 top-up: displayed 3/3, 평단 kept
                s.avg = e1 if s.fills == 1 else (e1 + e2) / 2 if s.fills == 2 else (e1 + e2 + e3) / 3
            if s.tp1Hit and c["histFire"] not in (3, 4):  # histFire 3: top-up to 3/3 keeps the SL (평단 at TP1 time)
                s.sl = s.avg
            if before == 0:
                s.fillT = self.t
            if c["onePos"] and before == 0:
                self.posSt[0] = s.drawId
        endTxt = ""
        side = "롱" if s.dir == 1 else "숏"
        if s.fills > 0:
            stopHit = low <= s.sl if s.dir == 1 else high >= s.sl
            tp2Hit = high >= s.tp2 if s.dir == 1 else low <= s.tp2
            tp1Hit = high >= s.tp1 if s.dir == 1 else low <= s.tp1
            if c["tpAfterFill"] and s.fills != before and not stopHit and (tp1Hit or tp2Hit):
                fp = (e1, e2, e3)[before]
                r2, r1 = self._tpAfter(s.dir, fp, s.tp2, s.tp1 if not s.tp1Hit else None)
                ok2 = tp2Hit and r2 == "ok"
                ok1 = tp1Hit and r1 == "ok"
                if not ok2 and not ok1 and ((tp2Hit and r2 == "amb") or (tp1Hit and r1 == "amb")):
                    stopHit = True  # 체결·목표 같은 1분봉: 순서 모름 → 손절
                    s.ambStop = True
                tp2Hit, tp1Hit = ok2, ok1
            if stopHit:
                endTxt = side + (" 종료: 평단(본절) 종료" if s.tp1Hit else " 종료: 손절")
            elif tp2Hit:
                endTxt = side + " 종료: TP2 익절 완료"
            elif tp1Hit and not s.tp1Hit:
                s.tp1Hit = True
                s.sl = s.avg
        else:
            if (high > s.H if s.dir == 1 else low < s.L):
                endTxt = "미체결 · 파동 갱신"
            elif c["killThru"] and (c["killThru"] == 2 or not s.armed) and (c["killFree"] == 0 or (c["killFree"] == 1 and allowed) or (c["killFree"] == 2 and not s.touchBlocked) or (c["killFree"] == 3 and len(self.cs) > 1 and (self.cs[-2] > e1 if s.dir == 1 else self.cs[-2] < e1))) and (low <= e3 if s.dir == 1 else high >= e3):
                endTxt = "미체결 · 박스 통과"
        if endTxt:
            s.done = True
            s.endT, s.endTxt = self.t, endTxt
            s.endBi = self.bi
            if endTxt == "미체결 · 박스 통과" and c["revivePiv"]:
                self.killed.append(s)
            if s.fills > 0:
                self.ended.append(s)
                if endTxt.endswith("손절"):
                    self.stopWave.add((s.dir, s.H, s.L, 2 if getattr(s, "ext", False) else 1 if s.fast else 0))
                if c["redrawEnd"] and (c["redrawEnd"] == 2 or not endTxt.endswith("손절")):
                    n = copy.copy(s)
                    n.done, n.fills, n.avg, n.tp1Hit, n.sl, n.armed = False, 0, None, False, s.sl0, False
                    n.fillBar = n.fillT = None
                    n.touched = False
                    n.endTxt, n.endT = "", None
                    for k in ("fire", "firePend", "rearm", "broke"):
                        if hasattr(n, k): setattr(n, k, False)
                    n.born = self.t
                    self.f_draw(n)
                    self.pool.append(n)
            if c["extTier"] and s.fast and not getattr(s, "ext", False) and endTxt.endswith("손절") and (before > 0 or not c["extNeedPos"]):
                self.f_ext(s)
            if c["onePos"] and self.posSt[0] == s.drawId:
                self.posSt = [0, self.bi]
        else:
            if s.fills > 0 and s.fillBar is None:
                s.fillBar = self.bi

    # ---- main bar step ----
    def step(self, t, o, h, l, cl):
        c = self.cfg
        self.bi += 1
        self.t, self.open, self.high, self.low, self.close = t, o, h, l, cl
        self.ts.append(t); self.hs.append(h); self.ls.append(l); self.cs.append(cl)
        if self.casc is not None:
            self._casc_step()
            return
        zb = c["zzBase"]
        nRaw = c["zzBaseRaw"] if (not c["zzBaseRawTf"] or self.tfMin <= c["zzBaseRawTf"]) else 0
        if zb and self.tfMin < zb and (not c["zzBaseSec"] or self.tfMin < 1):  # ext: zigzag updated only at closes of zb-minute base bars (base-bar high/low)
            bms = int(round(zb * 60000)); tms = int(round(self.tfMin * 60000))
            if self._agB != t // bms:
                self._agB, self._agH, self._agL = t // bms, h, l
            else:
                self._agH, self._agL = max(self._agH, h), min(self._agL, l)
            if (t + tms) % bms == 0:
                mb0, dl0 = c["zzMinBars"], c["zzDevL"]; c["zzMinBars"] = (mb0 if c["zzBaseMb"] < 0 else c["zzBaseMb"]) * max(1, int(round(zb / self.tfMin)))
                if c["zzDevLb"]: c["zzDevL"] = c["zzDevLb15"] if (c["zzDevLb15"] and self.tfMin <= 0.25) else c["zzDevLb"]
                self.high, self.low = self._agH, self._agL
                for lg in self.legs[nRaw:]:
                    lg.step()
                self.high, self.low = h, l; c["zzMinBars"], c["zzDevL"] = mb0, dl0
            else:
                for lg in self.legs[nRaw:]:
                    lg.newLeg = 0
                if c["zzBaseLive"] == 1 or (c["zzBaseLive"] == 2 and self.t >= c["loadT"]):  # 2: realtime only after chart load time
                    saved = [dict(lg.__dict__) for lg in self.legs[nRaw:]]
                    mb0, dl0 = c["zzMinBars"], c["zzDevL"]; c["zzMinBars"] = (mb0 if c["zzBaseMb"] < 0 else c["zzBaseMb"]) * max(1, int(round(zb / self.tfMin)))
                    if c["zzDevLb"]: c["zzDevL"] = c["zzDevLb15"] if (c["zzDevLb15"] and self.tfMin <= 0.25) else c["zzDevLb"]
                    self.high, self.low = self._agH, self._agL
                    for lg in self.legs[nRaw:]:
                        lg.step()
                    for k, lg in enumerate(self.legs):
                        if k >= nRaw and lg.newLeg:
                            key = (self._agB, k, lg.newLeg, lg.legH, lg.legL)
                            if key not in self._liveSeen:
                                self._liveSeen.add(key)
                                self._liveEv.append((k, lg.newLeg, lg.legH, lg.legL, lg.lastHb, lg.lastLb, lg.lastH, lg.lastL))
                    for lg, d0 in zip(self.legs[nRaw:], saved):
                        lg.__dict__.clear(); lg.__dict__.update(d0)
                    self.high, self.low = h, l; c["zzMinBars"], c["zzDevL"] = mb0, dl0
            for lg in self.legs[:nRaw]:
                lg.step()
        else:
            for lg in self.legs:
                lg.step()
        S, M, Lg, X = self.legs
        if c["tpWave"]:
            if S.lastLb is not None and (not self.sPivL or self.sPivL[-1][1] != S.lastLb): self.sPivL.append((S.lastL, S.lastLb))
            if S.lastHb is not None and (not self.sPivH or self.sPivH[-1][1] != S.lastHb): self.sPivH.append((S.lastH, S.lastHb))
        self.f_onLeg(0, S.newLeg, S.legH, S.legL, S.lastHb, S.lastLb, S.lastH, S.lastL)
        self.f_onLeg(1, M.newLeg, M.legH, M.legL, M.lastHb, M.lastLb, M.lastH, M.lastL)
        if c["useSplitHL"]:
            if Lg.newLeg == -1:
                self.f_onLeg(2, -1, M.legH, Lg.legL, M.lastHb, Lg.lastLb, M.lastH, Lg.lastL)
            if Lg.newLeg == 1:
                self.f_onLeg(2, 1, Lg.legH, M.legL, Lg.lastHb, M.lastLb, Lg.lastH, M.lastL)
        else:
            self.f_onLeg(2, Lg.newLeg, Lg.legH, Lg.legL, Lg.lastHb, Lg.lastLb, Lg.lastH, Lg.lastL)
        if c["useXL"]:
            self.f_onLeg(3, X.newLeg, X.legH, X.legL, X.lastHb, X.lastLb, X.lastH, X.lastL)
        while self._liveEv:
            k, nl, H, L, Hb, Lb, rH, rL = self._liveEv.pop(0)
            if k < 3 or c["useXL"]:
                self.f_onLeg(k, nl, H, L, Hb, Lb, rH, rL)
        if c["lhWaves"]:
            self.f_lh()
        if c["earlyPiv"] or c["regen"]:
            self.f_early()
        if c["revivePiv"] and self.killed:
            self.f_revive()
        self.f_range()
        for lv in (0, 1, 2):
            self.f_prov(lv)
        if c["useXL"]:
            self.f_prov(3)
        if c["sameEndBig"] == 2:
            self.live()  # removes smaller same-end unfilled boxes before fills
        for i in range(len(self.act)):
            self.f_step(self.act[i])
        for b in list(self.pool):  # Pine `for o in pool` iterates a snapshot of size at loop start
            self.f_step(b)
        self.pool = [b for b in self.pool if not b.done]
        if c["onePos"] and self.posSt[0] != 0:
            alive = any(o is not None and not o.done and o.drawId == self.posSt[0] for o in self.act)
            alive = alive or any(not o.done and o.drawId == self.posSt[0] for o in self.pool)
            if not alive:
                self.posSt = [0, self.bi]

    def _casc_step(self):
        c = self.cfg
        ev = self.casc.step()
        for k, d, H, L in self.casc.kill:  # replaced tentative vertex: its unfilled boxes go
            for o in self.pool:
                if not o.done and o.fills == 0 and o.lvl == k and o.dir == d and o.H == H and o.L == L:
                    o.done = True
        self.casc.kill = []
        S = self.legs[0]
        if c["tpWave"]:
            if S.lastLb is not None and (not self.sPivL or self.sPivL[-1][1] != S.lastLb): self.sPivL.append((S.lastL, S.lastLb))
            if S.lastHb is not None and (not self.sPivH or self.sPivH[-1][1] != S.lastHb): self.sPivH.append((S.lastH, S.lastHb))
        for lvl, nl, H, L, Hb, Lb in ev:
            if lvl == 0 or lvl >= c["cascMin"]:
                self.f_onLeg(lvl, nl, H, L, Hb, Lb, H, L)
        if c["revivePiv"] and self.killed:
            self.f_revive()
        self.f_range()
        if c["sameEndBig"] == 2:
            self.live()
        for i in range(len(self.act)):
            self.f_step(self.act[i])
        for b in list(self.pool):
            self.f_step(b)
        self.pool = [b for b in self.pool if not b.done]
        if c["onePos"] and self.posSt[0] != 0:
            alive = any(o is not None and not o.done and o.drawId == self.posSt[0] for o in self.act)
            alive = alive or any(not o.done and o.drawId == self.posSt[0] for o in self.pool)
            if not alive:
                self.posSt = [0, self.bi]

    # ---- display pick ----
    def live(self):
        nov = not self.cfg["needOvl"]
        lv = [o for o in self.act if o is not None and not o.done and (o.fills > 0 or nov or o.qual)]
        lv += [o for o in self.pool if not o.done and (o.fills > 0 or nov or o.qual)]
        if self.cfg["sameEndBig"]:
            def end(o): return o.H if o.dir == 1 else o.L
            keep = []
            for o in lv:
                small = o.fills == 0 and any(
                    o2 is not o and o2.dir == o.dir and o2.fast == o.fast and end(o2) == end(o) and (o2.H - o2.L) > (o.H - o.L)
                    for o2 in lv)
                if not small:
                    keep.append(o)
                elif self.cfg["sameEndBig"] == 2:  # 2: the smaller box is removed (cannot fill), not just hidden
                    o.done = True
            lv = keep
        return lv

    def f_pick(self):
        c = self.cfg
        lv = self.live()
        snap, snapM = [None, None], [0, 0]
        self.shown = []
        posS, posIdx = None, -1
        for i, o in enumerate(lv):
            if o.fills > 0 and (posS is None or nz(o.fillBar, -1) >= nz(posS.fillBar, -1)):
                posS, posIdx = o, i
        if c["posZoneHide"] and posS is not None and (c["posZoneHide"] != 2 or self.tfMin < 1):  # 2 = seconds charts only  # ext: hide unfilled same-dir boxes lying inside the open position's box..SL range
            zlo, zhi = (posS.bot, posS.sl0) if posS.dir == -1 else (posS.sl0, posS.top)
            keep = [o for o in lv if not (o.fills == 0 and o.dir == posS.dir and o.bot < zhi and o.top > zlo)]
            posIdx = keep.index(posS); lv = keep
        def tier(o): return 2 if getattr(o, "ext", False) else 1 if o.fast else 0
        def prom(o): return c["promote"] and tier(o) > 0 and (o.dir, o.H, o.L, tier(o) - 1) in self.stopWave
        def ahead(o2, o):
            if c["promote"] and prom(o2) != prom(o):
                return prom(o2)
            if c["pickNormFirst"] and o2.H == o.H and o2.L == o.L and o2.fast != o.fast:
                return not o2.fast
            if c["pickLvl"] and o2.lvl != o.lvl:
                return o2.lvl > o.lvl
            return abs(self.close - (o2.z1 + o2.z2) / 2) < abs(self.close - (o.z1 + o.z2) / 2)
        for i, o in enumerate(lv):
            rank = sum(1 for o2 in lv if o2 is not o and o2.dir == o.dir and o2.fills == 0 and ahead(o2, o))
            pg = c["posGray"]
            if posS is None or (o.fills == 0 and (pg == 0 or (pg == 1 and posS.dir != o.dir))):
                mode = 1 if rank < c["maxShow"] else 0
            elif o.fills > 0:
                mode = 1 if i == posIdx else 0
            else:
                mode = 2 if c["showRef"] and rank < c["maxShow"] else 0
            if mode > 0:
                self.shown.append((o, mode))
                si = 0 if o.dir == 1 else 1
                if snap[si] is None or (mode == 1 and snapM[si] == 2):
                    snap[si], snapM[si] = o, mode
        return snap, snapM, lv

    def text_flags(self, s: Box, mode):
        """Key phrases of f_text, as shown (mode 2 => ref)."""
        ref = mode == 2
        light = (s.fast and s.broke) or s.stars == 0
        c = self.cfg
        cau = s.caution or (ref and c["cautionRef"]) or s.lossPct() < c["cautionPct"] or (s.fast and c["cautionFast"])
        return dict(light=bool(light), hurried=bool(s.fast and s.broke), caution=bool(cau),
                    starTxt=s.stars if (s.qual and s.stars > 0) else 0)

    def snapshot(self):
        snap, snapM, lv = self.f_pick()
        out = {}
        for si, name in ((0, "long"), (1, "short")):
            o = snap[si]
            if o is None:
                out[name] = None
                continue
            out[name] = dict(top=o.top, bot=o.bot, sl=o.sl0, fills=o.fills, mode=snapM[si], kind=o.kind,
                             H=o.H, L=o.L, lossPct=o.lossPct(), rr=o.rr, stars=o.stars, born=o.born,
                             fillT=o.fillT, **self.text_flags(o, snapM[si]))
        out["shown"] = [dict(dir=o.dir, top=o.top, bot=o.bot, sl=o.sl0, fills=o.fills, mode=m, kind=o.kind,
                             H=o.H, L=o.L, lossPct=o.lossPct(), rr=o.rr, born=o.born, fillT=o.fillT,
                             **self.text_flags(o, m)) for o, m in self.shown]
        out["live"] = [dict(dir=o.dir, kind=o.kind, H=o.H, L=o.L, top=o.top, bot=o.bot, fills=o.fills,
                            born=o.born, fillT=o.fillT, drawId=o.drawId) for o in lv]
        last = self.ended[-1] if self.ended else None
        out["lastEnd"] = None if last is None else dict(txt=last.endTxt, endT=last.endT, H=last.H, L=last.L,
                                                        dir=last.dir, kind=last.kind)
        return out


# ---------------- data / runners ----------------
_cache: dict = {}
TF_MIN = {"1": 1, "2": 2, "3": 3, "5": 5, "15": 15, "30": 30, "60": 60, "240": 240, "1s": 1 / 60, "10s": 1 / 6, "15s": 0.25, "30s": 0.5, "1D": 1440}
TF_FILE = {"1": "1m", "2": "2m", "3": "3m", "5": "5m", "15": "15m", "30": "30m", "60": "1h", "240": "4h", "1s": "1s", "10s": "10s", "15s": "15s", "30s": "30s", "1D": "1d"}


def load(tf: str, sym: str = "BTCUSDT"):
    key = (str(tf), sym)
    if key not in _cache:
        with open(os.path.join(DATA, f"{sym}_{TF_FILE[str(tf)]}.csv")) as f:
            _cache[key] = [(int(r["t"]), float(r["o"]), float(r["h"]), float(r["l"]), float(r["c"]))
                           for r in csv.DictReader(f)]
    return _cache[key]


def ms(s: str) -> int:
    s = s.rstrip("Z")
    return int(datetime.fromisoformat(s).replace(tzinfo=timezone.utc).timestamp() * 1000)


def iso(t):
    return None if t is None else datetime.fromtimestamp(t / 1000, timezone.utc).strftime("%m-%d %H:%MZ")


def run_full(cfg, tf, T, start=None):
    """Server-style: process bars up to and including the bar starting at T (full bar)."""
    tf = str(tf)
    sim = Sim(cfg, TF_MIN[tf])
    for b in load(tf):
        if start is not None and b[0] < start:
            continue
        if b[0] > T:
            break
        sim.step(*b)
    return sim


def run_screen(cfg, tf, screen_t, start=None):
    """Broadcast-style: state at screen time. Bars before the current one are full;
    the current bar is built from 1m bars that completed before screen_t (Pine
    realtime recalculation of the open bar). The minute containing screen_t is excluded."""
    tf = str(tf)
    ms_tf = TF_MIN[tf] * 60_000
    cur = screen_t - screen_t % ms_tf
    sim = Sim(cfg, TF_MIN[tf])
    for b in load(tf):
        if start is not None and b[0] < start:
            continue
        if b[0] >= cur:
            break
        sim.step(*b)
    ones = [b for b in load("1") if cur <= b[0] and b[0] + 60_000 <= screen_t]
    if ones:
        o, h, l, c = ones[0][1], max(b[2] for b in ones), min(b[3] for b in ones), ones[-1][4]
    else:  # no completed minute yet: open-only bar
        nxt = next(b for b in load("1") if b[0] >= cur)
        o = h = l = c = nxt[1]
    sim.step(cur, o, h, l, c)
    return sim
