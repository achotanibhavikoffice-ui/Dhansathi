"""Deterministic Statutory Rule Gate (IS-1), Paise Ledger Math (IS-3), and Utterance Parser."""
from __future__ import annotations

import json
import math
import re
from pathlib import Path
from typing import Any

DATA_DIR = Path(__file__).resolve().parent.parent / "benchmarks" / "data"

_DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")

_CROP_CANONICAL_MAP: dict[str, str] = {
    "cotton": "Cotton",
    "bt cotton": "Cotton",
    "kapus": "Cotton",
    "kaapus": "Cotton",
    "कापूस": "Cotton",
    "कपास": "Cotton",
    "sugarcane": "Sugarcane",
    "oos": "Sugarcane",
    "us": "Sugarcane",
    "ऊस": "Sugarcane",
    "गन्ना": "Sugarcane",
    "onion": "Onion",
    "kanda": "Onion",
    "kaanda": "Onion",
    "pyaaz": "Onion",
    "pyaj": "Onion",
    "कांदा": "Onion",
    "प्याज": "Onion",
    "tur": "Tur",
    "arhar": "Tur",
    "toor": "Tur",
    "तूर": "Tur",
    "अरहर": "Tur",
    "gram": "Gram",
    "chana": "Gram",
    "harbhara": "Gram",
    "हरभरा": "Gram",
    "चना": "Gram",
    "maize": "Maize",
    "corn": "Maize",
    "maka": "Maize",
    "makka": "Maize",
    "मका": "Maize",
    "मक्का": "Maize",
    "soybean": "Soybean",
    "soyabean": "Soybean",
    "सोयाबीन": "Soybean",
    "groundnut": "Groundnut",
    "peanut": "Groundnut",
    "bhuimug": "Groundnut",
    "mungfali": "Groundnut",
    "भुईमूग": "Groundnut",
    "मूंगफली": "Groundnut",
    "jowar": "Jowar",
    "sorghum": "Jowar",
    "jwari": "Jowar",
    "ज्वारी": "Jowar",
    "ज्वार": "Jowar",
    "pomegranate": "Pomegranate",
    "dalimb": "Pomegranate",
    "anar": "Pomegranate",
    "डाळिंब": "Pomegranate",
    "अनार": "Pomegranate",
}


def load_schemes() -> list[dict[str, Any]]:
    with open(DATA_DIR / "schemes.json", encoding="utf-8") as fh:
        return json.load(fh)


def canonicalize_crop(raw_crop: str) -> str:
    cleaned = raw_crop.strip().lower()
    if cleaned in _CROP_CANONICAL_MAP:
        return _CROP_CANONICAL_MAP[cleaned]
    for alias, canon in _CROP_CANONICAL_MAP.items():
        if alias in cleaned:
            return canon
    return raw_crop.strip().title()


def input_integrity_guard(state: str, land_ha: float, annual_income_inr: float, crops: list[str]) -> bool:
    """Formal integrity guard Phi(u) preceding statutory predicate evaluation (IS-1)."""
    if not isinstance(state, str) or not state.strip():
        return False
    if not isinstance(land_ha, (int, float)) or isinstance(land_ha, bool):
        return False
    if not math.isfinite(land_ha) or land_ha <= 0.0:
        return False
    if not isinstance(annual_income_inr, (int, float)) or isinstance(annual_income_inr, bool):
        return False
    if not math.isfinite(annual_income_inr) or annual_income_inr < 0.0:
        return False
    if not crops or not any(isinstance(c, str) and c.strip() for c in crops):
        return False
    return True


def evaluate_statutory_eligibility(
    state: str,
    land_ha: float,
    annual_income_inr: float,
    crops: list[str],
    schemes: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Evaluate binary statutory predicate E(u, s) across all cataloged welfare schemes (IS-1)."""
    catalog = schemes if schemes is not None else load_schemes()
    if not input_integrity_guard(state, land_ha, annual_income_inr, crops):
        return {
            "passed": False,
            "matched_schemes": [],
            "matched_details": [],
            "reasons": ["Profile failed statutory input integrity guard (invalid state, landholding, income, or crops)."],
            "document_checklist": [],
        }

    norm_state = state.strip().lower()
    canon_crops = {canonicalize_crop(c) for c in crops if c.strip()}

    matched_ids: list[str] = []
    matched_details: list[dict[str, Any]] = []
    reasons: list[str] = []
    doc_set: list[str] = []

    for scheme in catalog:
        allowed_states = {s.lower() for s in scheme["states"]}
        state_ok = ("all" in allowed_states) or (norm_state in allowed_states)
        land_ok = float(scheme["min_ha"]) <= float(land_ha) <= float(scheme["max_ha"])
        income_ok = float(annual_income_inr) <= float(scheme["max_income_inr"])

        if scheme["crops"] == "ALL":
            crop_ok = True
        else:
            allowed_crops = {canonicalize_crop(c) for c in scheme["crops"]}
            crop_ok = bool(canon_crops & allowed_crops)

        if state_ok and land_ok and income_ok and crop_ok:
            matched_ids.append(scheme["scheme_id"])
            matched_details.append(
                {
                    "scheme_id": scheme["scheme_id"],
                    "name": scheme["name"],
                    "benefit_inr": scheme["benefit_inr"],
                    "documents": list(scheme["documents"]),
                    "portal": scheme["portal"],
                }
            )
            if len(reasons) < 7:
                reasons.append(
                    f"{scheme['scheme_id']}: Eligible ({land_ha:.2f} Ha within "
                    f"[{scheme['min_ha']}, {scheme['max_ha']}] Ha; income <= INR {scheme['max_income_inr']:,})."
                )
            for doc in scheme["documents"]:
                if doc not in doc_set:
                    doc_set.append(doc)

    if not matched_ids:
        reasons.append("No scheme matched exact residency, landholding, income, and crop thresholds.")

    return {
        "passed": len(matched_ids) > 0,
        "matched_schemes": matched_ids,
        "matched_details": matched_details,
        "reasons": reasons[:7],
        "document_checklist": doc_set,
    }


# ---------------------------------------------------------------------------
# IS-3 Integer-Paise Financial Conservation & Multilingual Utterance Parser
# ---------------------------------------------------------------------------
def inr_to_paise(amount_inr: float) -> int:
    if not math.isfinite(amount_inr) or amount_inr < 0.0:
        raise ValueError("Transaction amount must be finite and non-negative.")
    return int(math.floor(100.0 * float(amount_inr) + 0.5))


def compute_paise_ledger_summary(records: list[dict[str, Any]]) -> tuple[float, float, float, int]:
    """Compute (total_income_inr, total_expense_inr, net_balance_inr, net_balance_paise) exactly in integer paise."""
    inc_paise = sum(int(r["amount_paise"]) for r in records if r["type"] == "INCOME")
    exp_paise = sum(int(r["amount_paise"]) for r in records if r["type"] == "EXPENSE")
    net_paise = inc_paise - exp_paise
    return (inc_paise / 100.0, exp_paise / 100.0, net_paise / 100.0, net_paise)


_CANCEL_PATTERNS = [
    r"\bcancel\b",
    r"\bdo not log\b",
    r"\bdon't record\b",
    r"\bignore\b",
    r"\bmistake\b",
    r"रद्द",
    r"नोंद करू नका",
    r"मत लिखो",
    r"गलती से",
    r"नको",
]

_INCOME_KEYWORDS = [
    "sold",
    "sale",
    "received",
    "earned",
    "subsidy",
    "pm-kisan",
    "payment from",
    "विक्री",
    "विकले",
    "मिळाले",
    "जमा",
    "उत्पन्न",
    "अनुदान",
    "बेचा",
    "बेची",
    "मिले",
    "प्राप्त",
    "आमदनी",
    "कमाई",
    "becha",
    "vikle",
    "milale",
    "mila",
]

_CATEGORY_RULES: list[tuple[str, list[str]]] = [
    ("Seeds & Inputs", ["seed", "seeds", "fertilizer", "urea", "dap", "pesticide", "बियाणे", "खत", "औषध", "बीज", "खाद", "यूरिया"]),
    ("Labor & Machinery", ["labor", "labour", "wage", "tractor", "harvester", "मजुरी", "मजूर", "ट्रॅक्टर", "मजदूरी", "ट्रैक्टर"]),
    ("Government Subsidy", ["subsidy", "pm-kisan", "kisan", "grant", "अनुदान", "सन्मान निधी", "सब्सिडी", "सम्मान निधि"]),
    ("Crop Sale", ["sold", "mandi", "cotton", "onion", "soybean", "sugarcane", "wheat", "crop", "विकले", "विक्री", "कांदा", "कापूस", "सोयाबीन", "ऊस", "बेचा", "मंडी", "प्याज", "कपास"]),
    ("Transport", ["transport", "diesel", "petrol", "tempo", "भाडे", "डिझेल", "वाहतूक", "डीजल", "किराया"]),
    ("Household & Food", ["grocery", "ration", "food", "milk", "किराणा", "राशन", "जेवण"]),
    ("Medical", ["doctor", "medicine", "hospital", "दवाखाना", "औषधे", "अस्पताल"]),
]


def detect_utterance_language(text: str) -> str:
    if re.search(r"[\u0900-\u097F]", text):
        if any(tok in text for tok in ["आहे", "विकले", "मिळाले", "खर्च", "रुपये", "केले", "कांदा", "कापूस", "मजुरी", "नका"]):
            return "marathi"
        return "hindi"
    low = text.lower()
    if any(tok in low for tok in ["vikle", "milale", "kanda", "kapus", "majuri"]):
        return "marathi"
    if any(tok in low for tok in ["becha", "mila", "pyaaz", "khad", "majduri"]):
        return "hindi"
    return "english"


def parse_multilingual_voice_transaction(utterance: str, language_hint: str = "auto") -> dict[str, Any]:
    """Parse English, Hindi, or Marathi cash-diary utterance into a verified transaction dict."""
    norm_text = utterance.translate(_DEVANAGARI_DIGITS).strip()
    detected_lang = detect_utterance_language(utterance) if language_hint == "auto" else language_hint

    for pat in _CANCEL_PATTERNS:
        if re.search(pat, norm_text, flags=re.IGNORECASE):
            return {
                "cancelled": True,
                "detected_language": detected_lang,
                "entity": None,
            }

    # Extract numeric amount (supports commas and decimals)
    numbers = re.findall(r"(?<![A-Za-z])([+-]?\d[\d,]*(?:\.\d+)?)", norm_text)
    if not numbers:
        return {
            "cancelled": False,
            "detected_language": detected_lang,
            "entity": None,
        }

    # Handle explicit quantity * rate phrases when indicated ("5 quintals at 1400 per quintal")
    qty_rate = re.search(
        r"(\d+(?:\.\d+)?)\s*(?:quintal|quintals|qtl|kg|bags|क्विंटल|किलो|पोती|बोरी).*?(?:@|at|दर|प्रति|भावाने|के भाव)\s*(?:rs\.?|inr|₹)?\s*(\d[\d,]*(?:\.\d+)?)",
        norm_text,
        flags=re.IGNORECASE,
    )
    if qty_rate:
        amount = float(qty_rate.group(1)) * float(qty_rate.group(2).replace(",", ""))
    else:
        amount = float(numbers[-1].replace(",", ""))

    low = norm_text.lower()
    tx_type = "INCOME" if any(k in low or k in norm_text for k in _INCOME_KEYWORDS) else "EXPENSE"

    category = "Farm Income" if tx_type == "INCOME" else "Farm Expense"
    for cat_name, keywords in _CATEGORY_RULES:
        if any(kw in low or kw in norm_text for kw in keywords):
            category = cat_name
            break

    return {
        "cancelled": False,
        "detected_language": detected_lang,
        "entity": {
            "type": tx_type,
            "category": category,
            "amountINR": round(amount, 2),
        },
    }


def analyze_seasonal_income(
    monthly_essential_expense_inr: float,
    sources: list[dict[str, Any]],
) -> dict[str, Any]:
    """Compute deterministic 12-month cash-flow smoothing, safe spending limits, and surplus/deficit status."""
    monthly_incomes = [0.0] * 12
    for src in sources:
        active = [m for m in src["active_months"] if 1 <= m <= 12]
        if not active:
            continue
        per_active_month = float(src["annual_amount_inr"]) / len(active)
        for m in active:
            monthly_incomes[m - 1] += per_active_month

    annual_income = round(sum(monthly_incomes), 2)
    smoothed_monthly_budget = annual_income / 12.0
    safe_limit = round(min(smoothed_monthly_budget * 0.80, max(monthly_essential_expense_inr, smoothed_monthly_budget * 0.75)), 2)

    projections: list[dict[str, Any]] = []
    total_rec_savings = 0.0
    surplus_months = 0
    deficit_months = 0

    for idx in range(12):
        inc = round(monthly_incomes[idx], 2)
        if inc > monthly_essential_expense_inr * 1.05:
            status = "SURPLUS"
            rec_save = round(max(0.0, inc - safe_limit), 2)
            surplus_months += 1
        elif inc < monthly_essential_expense_inr * 0.95:
            status = "DEFICIT"
            rec_save = 0.0
            deficit_months += 1
        else:
            status = "BALANCED"
            rec_save = round(max(0.0, inc - monthly_essential_expense_inr), 2)
        total_rec_savings += rec_save
        projections.append(
            {
                "month": idx + 1,
                "projectedIncomeINR": inc,
                "safeSpendingLimitINR": safe_limit,
                "recommendedSavingsINR": rec_save,
                "status": status,
            }
        )

    summary = (
        f"Projected annual inflow is INR {annual_income:,.2f} across {surplus_months} harvest-surplus month(s) "
        f"and {deficit_months} lean-season deficit month(s). Reserving INR {total_rec_savings:,.2f}/year during "
        f"harvest months maintains a safe monthly spending ceiling of INR {safe_limit:,.2f}."
    )
    return {
        "annualIncomeINR": annual_income,
        "recommendedAnnualSavingsINR": round(total_rec_savings, 2),
        "monthlyProjections": projections,
        "planningSummary": summary,
    }
