import math
import re
import time
import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(
    page_title="DhanSathi — Multilingual Smart Farming & Financial Companion",
    layout="wide",
    page_icon="🌾",
)

# Authoritative 10 Maharashtra Crops from DhanSathi `crop_data.csv`
CROP_DB = {
    "Cotton (कापूस / कपास)": {"key": "Cotton", "region": "Vidarbha/Marathwada", "season": "Kharif", "yield_q_acre": 9.5, "cost_inr_acre": 24500, "msp_2025": 7521, "price_low": 6800, "price_high": 7900, "sowing": "June–July", "harvest": "Nov–Jan", "irrigation": "Rainfed / Supplemental Drip", "risk": "Pink bollworm and mid-season dry spell"},
    "Sugarcane (ऊस / गन्ना)": {"key": "Sugarcane", "region": "Western Maharashtra", "season": "Annual", "yield_q_acre": 420.0, "cost_inr_acre": 58000, "msp_2025": 340, "price_low": 315, "price_high": 360, "sowing": "Oct–Jan", "harvest": "Nov–Mar (12–16 mo)", "irrigation": "High Drip / Furrow", "risk": "Red rot, white grub, and water stress"},
    "Onion (कांदा / प्याज)": {"key": "Onion", "region": "Nashik", "season": "Rabi/Zaid", "yield_q_acre": 95.0, "cost_inr_acre": 38000, "msp_2025": 0, "price_low": 1100, "price_high": 2800, "sowing": "Nov–Dec", "harvest": "Mar–May", "irrigation": "Moderate Drip / Sprinkler", "risk": "Purple blotch, thrips, and post-harvest price volatility"},
    "Tur / Arhar (तूर / अरहर)": {"key": "Tur", "region": "Marathwada/Khandesh", "season": "Kharif", "yield_q_acre": 6.5, "cost_inr_acre": 15500, "msp_2025": 7550, "price_low": 7100, "price_high": 8400, "sowing": "June–July", "harvest": "Dec–Jan", "irrigation": "Rainfed / Protective", "risk": "Pod borer and Fusarium wilt"},
    "Gram / Chana (हरभरा / चना)": {"key": "Gram", "region": "Vidarbha/Rainfed", "season": "Rabi", "yield_q_acre": 7.0, "cost_inr_acre": 14000, "msp_2025": 5650, "price_low": 5300, "price_high": 6200, "sowing": "Oct–Nov", "harvest": "Feb–Mar", "irrigation": "1–2 Light Irrigations", "risk": "Gram pod borer (Helicoverpa) and collar rot"},
    "Maize (मका / मक्का)": {"key": "Maize", "region": "Central Maharashtra", "season": "Kharif", "yield_q_acre": 22.0, "cost_inr_acre": 18500, "msp_2025": 2225, "price_low": 2050, "price_high": 2450, "sowing": "June–July", "harvest": "Oct–Nov", "irrigation": "Moderate Critical-Stage", "risk": "Fall armyworm and waterlogging"},
    "Soybean (सोयाबीन)": {"key": "Soybean", "region": "Marathwada", "season": "Kharif", "yield_q_acre": 8.5, "cost_inr_acre": 17500, "msp_2025": 4892, "price_low": 4400, "price_high": 5100, "sowing": "June–July", "harvest": "October", "irrigation": "Rainfed / Protective", "risk": "Yellow mosaic virus, stem fly, and harvest rain"},
    "Groundnut (भुईमूग / मूंगफली)": {"key": "Groundnut", "region": "Western Maharashtra", "season": "Kharif/Rabi", "yield_q_acre": 9.0, "cost_inr_acre": 22000, "msp_2025": 6783, "price_low": 6300, "price_high": 7200, "sowing": "June / Jan", "harvest": "Oct / May", "irrigation": "Sprinkler / Light Furrow", "risk": "Tikka leaf spot and aflatoxin moisture damage"},
    "Jowar (ज्वारी / ज्वार)": {"key": "Jowar", "region": "Marathwada", "season": "Kharif/Rabi", "yield_q_acre": 10.0, "cost_inr_acre": 12500, "msp_2025": 3371, "price_low": 3100, "price_high": 3850, "sowing": "Sept–Oct (Rabi)", "harvest": "Feb–Mar", "irrigation": "Low / Dryland", "risk": "Shoot fly and grain mold"},
    "Pomegranate (डाळिंब / अनार)": {"key": "Pomegranate", "region": "Nashik", "season": "Perennial", "yield_q_acre": 48.0, "cost_inr_acre": 95000, "msp_2025": 0, "price_low": 4500, "price_high": 9200, "sowing": "Bahar Mgmt", "harvest": "Year-round Bahar", "irrigation": "Precision Drip", "risk": "Bacterial blight (Telya) and fruit cracking"},
}

# Authoritative 7 Statutory Welfare Schemes from `schemes.json`
SCHEMES_DB = [
    {"id": "PM_KISAN", "name": "PM-KISAN Samman Nidhi", "states": {"Maharashtra", "ALL"}, "min_ha": 0.01, "max_ha": 2.0, "max_income_inr": 250000, "crops": "ALL", "benefit": "₹6,000/year in three ₹2,000 DBT installments", "docs": "Aadhaar Card, 7/12 Land Extract (Satbara), DBT-linked Bank Passbook"},
    {"id": "PMFBY", "name": "Pradhan Mantri Fasal Bima Yojana (PMFBY)", "states": {"Maharashtra", "ALL"}, "min_ha": 0.10, "max_ha": 25.0, "max_income_inr": 1000000, "crops": "ALL", "benefit": "Crop loss insurance at 2% Kharif / 1.5% Rabi farmer premium", "docs": "Aadhaar Card, 7/12 Extract, Crop Sowing Certificate, Bank Account"},
    {"id": "MH_FARM_POND", "name": "Maharashtra Magel Tyala Shettale (Farm Pond)", "states": {"Maharashtra"}, "min_ha": 0.60, "max_ha": 10.0, "max_income_inr": 500000, "crops": "ALL", "benefit": "Up to ₹75,000 subsidy for on-farm rainwater harvesting pond", "docs": "Maharashtra Domicile, 7/12 & 8A Extract, Aadhaar, Soil Report"},
    {"id": "PMKSY_DRIP", "name": "PMKSY Per Drop More Crop (Micro-Irrigation)", "states": {"Maharashtra", "ALL"}, "min_ha": 0.20, "max_ha": 5.0, "max_income_inr": 600000, "crops": "ALL", "benefit": "55%–80% subsidy on drip and sprinkler micro-irrigation systems", "docs": "Aadhaar Card, 7/12 & 8A Extract, Quotation, Water Source Proof"},
    {"id": "AGRI_MECH", "name": "Sub-Mission on Agricultural Mechanization (SMAM)", "states": {"Maharashtra", "ALL"}, "min_ha": 0.50, "max_ha": 8.0, "max_income_inr": 600000, "crops": "ALL", "benefit": "40%–50% subsidy on tractors, power tillers, and sprayers", "docs": "Aadhaar Card, 7/12 Extract, Dealer Quotation"},
    {"id": "INTEREST_SUBV", "name": "Modified Interest Subvention (KCC Crop Loan)", "states": {"Maharashtra", "ALL"}, "min_ha": 0.20, "max_ha": 15.0, "max_income_inr": 800000, "crops": "ALL", "benefit": "3% prompt-repayment interest rebate on KCC loans up to ₹3 lakh", "docs": "Kisan Credit Card, Aadhaar, 7/12 Record, Loan Sanction Letter"},
    {"id": "MH_ONION_HORT", "name": "Maharashtra Onion Storage & Horticulture (Kanda Chawl)", "states": {"Maharashtra"}, "min_ha": 0.40, "max_ha": 6.0, "max_income_inr": 700000, "crops": {"Onion", "Pomegranate"}, "benefit": "50% capital subsidy up to ₹87,500 for 25 MT storage structure", "docs": "Maharashtra 7/12 with Onion/Horticulture entry, Aadhaar, Blueprint"},
]

LANG = {
    "English": {
        "title": "🌾 DhanSathi: Multilingual Smart Farming & Financial Companion",
        "subtitle": "Deterministic Statutory Rule Gate (IS-1), Grounded Crop Economics, and Integer-Paise Cash Diary (EN / HI / MR)",
        "author": "Author: Bhavik Mahesh Achotani | SSRN: 7670799 | ORCID: 0009-0006-3098-6175",
    },
    "मराठी (Marathi)": {
        "title": "🌾 धनसाथी: बहुभाषिक स्मार्ट शेती आणि आर्थिक साथी",
        "subtitle": "शासकीय योजना पात्रता पडताळणी, १० प्रमुख पिकांचे अर्थशास्त्र आणि अचूक जमा-खर्च खातेवही",
        "author": "लेखक: भाविक महेश अचोतानी | SSRN: 7670799 | ORCID: 0009-0006-3098-6175",
    },
    "हिंदी (Hindi)": {
        "title": "🌾 धनसाथी: बहुभाषी स्मार्ट कृषि और वित्तीय साथी",
        "subtitle": "सरकारी योजना पात्रता सत्यापन, फसल अर्थशास्त्र और सटीक आय-व्यय बहीखाता",
        "author": "लेखक: भाविक महेश अचोतानी | SSRN: 7670799 | ORCID: 0009-0006-3098-6175",
    },
}

lang_choice = st.sidebar.radio("🌐 Language / भाषा", list(LANG.keys()))
ui = LANG[lang_choice]

st.title(ui["title"])
st.markdown(f"**{ui['subtitle']}**")
st.caption(ui["author"])
st.divider()

col1, col2 = st.columns([1, 1.55])

with col1:
    st.subheader("🚜 Farmer Profile & Land Inputs")
    crop_label = st.selectbox("Crop (10 Maharashtra Crops)", list(CROP_DB.keys()))
    state = st.selectbox("State Residency", ["Maharashtra", "Madhya Pradesh", "Gujarat", "Karnataka"])
    acres = st.slider("Farm Landholding (Acres)", 0.25, 30.0, 3.5, 0.25)
    land_ha = round(acres * 0.404686, 2)
    annual_income = st.number_input("Annual Household Income (INR)", min_value=0, max_value=2500000, value=180000, step=10000)
    st.info(f"**Converted Statutory Landholding:** `{land_ha:.2f} Ha` (`1 Acre = 0.4047 Ha`)")

meta = CROP_DB[crop_label]
t_start = time.perf_counter()

# Deterministic Statutory Eligibility Evaluation (IS-1)
eligible_schemes = []
excluded_schemes = []
for sc in SCHEMES_DB:
    state_ok = ("ALL" in sc["states"]) or (state in sc["states"])
    land_ok = sc["min_ha"] <= land_ha <= sc["max_ha"]
    inc_ok = annual_income <= sc["max_income_inr"]
    crop_ok = (sc["crops"] == "ALL") or (meta["key"] in sc["crops"])
    if state_ok and land_ok and inc_ok and crop_ok:
        eligible_schemes.append(sc)
    else:
        reasons = []
        if not state_ok:
            reasons.append(f"Requires {sorted(sc['states'])} residency")
        if not land_ok:
            reasons.append(f"Land {land_ha:.2f} Ha outside [{sc['min_ha']}, {sc['max_ha']}] Ha")
        if not inc_ok:
            reasons.append(f"Income ₹{annual_income:,} > ₹{sc['max_income_inr']:,}")
        if not crop_ok:
            reasons.append(f"Requires crop in {sorted(sc['crops'])}")
        excluded_schemes.append((sc["name"], "; ".join(reasons)))

eval_us = (time.perf_counter() - t_start) * 1e6

with col2:
    tab_adv, tab_sub, tab_led = st.tabs(["🌾 Grounded Crop Economics", "🏛️ Deterministic Scheme Gate (IS-1)", "💰 Integer-Paise Voice Ledger (IS-3)"])

    with tab_adv:
        total_yield_q = round(meta["yield_q_acre"] * acres, 2)
        total_cost = round(meta["cost_inr_acre"] * acres, 2)
        rev_mid = round(total_yield_q * ((meta["price_low"] + meta["price_high"]) / 2.0), 2)
        net_mid = round(rev_mid - total_cost, 2)

        c1, c2, c3 = st.columns(3)
        c1.metric("Expected Total Yield", f"{total_yield_q:.1f} q", f"{meta['yield_q_acre']} q/acre")
        c2.metric("Cultivation Cost", f"₹{total_cost:,.0f}", f"₹{meta['cost_inr_acre']:,}/acre")
        c3.metric("Midpoint Net Return", f"₹{net_mid:,.0f}", f"Corridor ₹{meta['price_low']}–₹{meta['price_high']}/q")

        st.markdown(
            f"""
            - **Region & Season:** `{meta['region']}` | `{meta['season']}` (`Sowing: {meta['sowing']}`, `Harvest: {meta['harvest']}`)
            - **2025 Statutory MSP:** {"`₹" + str(meta['msp_2025']) + " / quintal`" if meta['msp_2025'] > 0 else "`Market-linked (No statutory MSP; eligible under Kanda Chawl / horticulture support)`"}
            - **Irrigation Regime:** {meta['irrigation']}
            - **Key Agronomic & Climate Risks:** {meta['risk']}
            """
        )

    with tab_sub:
        st.caption(f"Deterministic Python rule gate executed across 7 schemes in **{eval_us:.1f} µs** (zero generative hallucination).")
        st.success(f"**Eligible Schemes ({len(eligible_schemes)} / {len(SCHEMES_DB)}):**")
        for sc in eligible_schemes:
            st.markdown(f"- **{sc['name']}** — {sc['benefit']}  \n  *Documents:* `{sc['docs']}`")
        if excluded_schemes:
            with st.expander(f"Excluded Schemes ({len(excluded_schemes)}) — Exact Statutory Boundary Reasons"):
                for s_name, reason in excluded_schemes:
                    st.markdown(f"- **{s_name}:** {reason}")

    with tab_led:
        sample_utt = st.text_input(
            "Test Multilingual Voice/Text Utterance (English, Hindi, or Marathi):",
            value="आज कांदा विक्रीतून १२५०० रुपये मिळाले",
        )
        norm_utt = sample_utt.translate(str.maketrans("०१२३४५६७८९", "0123456789"))
        nums = re.findall(r"(\d[\d,]*(?:\.\d+)?)", norm_utt)
        amt = float(nums[-1].replace(",", "")) if nums else 0.0
        paise = int(math.floor(amt * 100.0 + 0.5))
        tx_type = "INCOME" if any(k in norm_utt.lower() for k in ["sold", "received", "विक्री", "विकले", "मिळाले", "बेचा", "मिले"]) else "EXPENSE"
        st.json({"type": tx_type, "amountINR": paise / 100.0, "amountPaise": paise, "normalizedUtterance": norm_utt})

        df_costs = pd.DataFrame({
            "Component": ["Cultivation Cost", "Projected Net Surplus"],
            "INR": [max(0.0, total_cost), max(0.0, net_mid)],
        })
        fig = px.pie(df_costs, values="INR", names="Component", hole=0.45, color_discrete_sequence=["#EF4444", "#10B981"])
        fig.update_layout(height=240, margin=dict(l=10, r=10, t=10, b=10))
        st.plotly_chart(fig, use_container_width=True)

st.divider()
st.caption("Informational decision support only; verify final statutory eligibility on official portals (pmkisan.gov.in / mahadbt.maharashtra.gov.in).")
