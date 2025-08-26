
# -*- coding: utf-8 -*-
import streamlit as st, pandas as pd
from datetime import date
from core import Inputs, distribute

st.set_page_config(layout="wide", page_title="حساب استهلاكات السواقط")

st.markdown("<h2 style='text-align:center;'>حساب استهلاكات السواقط</h2>", unsafe_allow_html=True)

left,right = st.columns(2)
with left:
    card_q = st.empty()
with right:
    card_v = st.empty()

col_out,col_in = st.columns([1.2,1])
with col_in:
    st.markdown("### المعطيات")
    r,l = st.columns(2)
    with r:
        sdate = st.date_input("تاريخ قراءة بداية الفترة", value=date.today().replace(day=1))
        b2 = st.text_input("الاستهلاك الكلي (بداية)")
        d2 = st.text_input("الاستهلاك الحالي (بداية)")
    with l:
        edate = st.date_input("تاريخ قراءة نهاية الفترة", value=date.today())
        b3 = st.text_input("الاستهلاك الكلي (نهاية)")
        d3 = st.text_input("الاستهلاك الحالي (نهاية)")
    st.markdown("### تثبيت شهور يدوياً")
    manual_df = pd.DataFrame(columns=["الشهر","كمية يدوية (م³)","ثبت؟"])
    man_table = st.experimental_data_editor(manual_df,num_rows="dynamic")

    st.markdown("### مدى التوزيع العشوائي")
    dist_min,dist_max = st.slider("نسبة من المتوسط اليومي",0.5,2.0,(0.75,1.5),0.05)
    go = st.button("احسب", use_container_width=True)

with col_out:
    st.markdown("### المخرجات")
    grid_ph = st.empty()

def num(x, d=0.0):
    try:
        return float(str(x).strip())
    except: return d

if go:
    manual_dict = {}
    for _,row in man_table.iterrows():
        if row.get("ثبت؟") and row.get("كمية يدوية (م³)") not in ("",None):
            try:
                manual_dict[str(row["الشهر"])] = float(row["كمية يدوية (م³)"])
            except: pass

    inp = Inputs(start_date=pd.Timestamp(sdate), end_date=pd.Timestamp(edate),
                 B2_STOT=num(b2),C2_SPREV=0,D2_SCUR=num(d2),E2_START_BAL=0,
                 B3_ETOT=num(b3),C3_EPREV=0,D3_ECUR=num(d3),E3_END_BAL=0,
                 topup1_net=0,topup2_net=0,p1=2.5,stamp=0.036,monthly_fee=0,zero_tail=0,
                 manual=manual_dict,dist_min=dist_min,dist_max=dist_max)
    df,q_target,v_target = distribute(inp)
    card_q.markdown(f"<div style='background:#14532d;color:#fff;padding:12px;border-radius:12px;text-align:center;'>الكمية المستهدفة (م³): {q_target:.1f}</div>", unsafe_allow_html=True)
    card_v.markdown(f"<div style='background:#0f766e;color:#fff;padding:12px;border-radius:12px;text-align:center;'>القيمة المستهدفة (ج): {v_target:.3f}</div>", unsafe_allow_html=True)

    # Highlight locked rows
    def highlight_locked(row):
        if row["مثبت"]==True:
            return ["background-color: #ffebcc"]*len(row)
        else:
            return [""]*len(row)
    styled = df.style.apply(highlight_locked, axis=1)
    grid_ph.dataframe(styled, use_container_width=True, hide_index=True)
