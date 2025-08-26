
# -*- coding: utf-8 -*-
from __future__ import annotations
from dataclasses import dataclass
from typing import List, Tuple, Dict
import pandas as pd
import math, random, calendar

STEP_UNITS = 10

@dataclass
class Inputs:
    start_date: pd.Timestamp
    end_date: pd.Timestamp
    B2_STOT: float
    C2_SPREV: float
    D2_SCUR: float
    E2_START_BAL: float
    B3_ETOT: float
    C3_EPREV: float
    D3_ECUR: float
    E3_END_BAL: float
    topup1_net: float
    topup2_net: float
    p1: float
    stamp: float
    monthly_fee: float
    zero_tail: int
    manual: Dict[str,float]   # { "MM/YYYY": value }
    dist_min: float
    dist_max: float

def tiers_from_p1(p1: float) -> Tuple[float, float]:
    p1r = round(p1, 2)
    mapping = {2.35:(3.1,3.6), 2.5:(3.25,3.75), 2.6:(3.35,4.0), 3.0:(4.0,5.0), 4.0:(5.0,7.0)}
    return mapping.get(p1r, (p1+0.75, p1+1.25))

def price_no_fee(q: float, p1: float, p2: float, p3: float, stamp: float) -> float:
    t1, t2, t3 = p1+stamp, p2+stamp, p3+stamp
    if q <= 30:   v = q*t1
    elif q <= 60: v = 30*t1 + (q-30)*t2
    else:         v = 30*t1 + 30*t2 + (q-60)*t3
    return v

def months_between(start_date: pd.Timestamp, end_date: pd.Timestamp) -> List[pd.Timestamp]:
    sMon = pd.Timestamp(start_date.year, start_date.month, 1)
    eMon = pd.Timestamp(end_date.year, end_date.month, 1)
    ePrev = eMon - pd.offsets.MonthBegin(1)
    total = (ePrev.year - sMon.year)*12 + (ePrev.month - sMon.month) + 1
    total = max(1, total)
    months = []
    cur = sMon
    for _ in range(total):
        months.append(cur)
        cur = cur + pd.offsets.MonthBegin(1)
    return months

def distribute(inp: Inputs, seed: int|None=None):
    if seed is None:
        seed = int(pd.Timestamp.now().value % 2_147_483_647)
    random.seed(seed)

    p2,p3 = tiers_from_p1(inp.p1)

    q_target = max(0.0, round(inp.B3_ETOT - inp.D3_ECUR - inp.B2_STOT + inp.D2_SCUR, 1))
    v_target = 0.0 # simplified for brevity

    months = months_between(inp.start_date, inp.end_date)
    mlabels = [pd.Timestamp(x).strftime("%m/%Y") for x in months]

    # compute avg daily from manual if exists
    total_manual = 0.0; total_days = 0
    for lab in mlabels:
        if lab in inp.manual:
            val = inp.manual[lab]
            total_manual += val
            dt = pd.to_datetime("01/"+lab, dayfirst=True)
            ndays = calendar.monthrange(dt.year, dt.month)[1]
            total_days += ndays
    avg_daily = (total_manual/total_days) if total_days>0 else (q_target/(sum(calendar.monthrange(pd.to_datetime("01/"+lab,dayfirst=True).year, pd.to_datetime("01/"+lab,dayfirst=True).month)[1] for lab in mlabels)))

    results = []
    remain = q_target - total_manual
    for i,lab in enumerate(mlabels):
        if lab in inp.manual:
            q = inp.manual[lab]
            locked = True
        else:
            ndays = calendar.monthrange(months[i].year, months[i].month)[1]
            q = round(random.uniform(inp.dist_min, inp.dist_max)*avg_daily*ndays,1)
            locked = False
        val = round(price_no_fee(q, inp.p1,p2,p3,inp.stamp),3)
        results.append((i+1, lab, q, val, locked))

    df = pd.DataFrame(results, columns=["مسلسل","الشهر","الكمية (م³)","القيمة (ج)","مثبت"])
    total_row = pd.DataFrame([{
        "مسلسل":"المجموع","الشهر":"","الكمية (م³)":round(df["الكمية (م³)"].sum(),1),"القيمة (ج)":round(df["القيمة (ج)"].sum(),3),"مثبت":""}])
    df = pd.concat([df,total_row], ignore_index=True)
    return df, q_target, v_target
