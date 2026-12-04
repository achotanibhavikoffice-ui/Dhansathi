"""Bounded Groq LPU (Llama 3.3 70B) Summarizer with Deterministic Multilingual Grounding."""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any

NON_ADVISORY_DISCLAIMER = (
    "Informational decision support only; verify final subsidy eligibility on official portals "
    "(pmkisan.gov.in / mahadbt.maharashtra.gov.in) and consult certified agricultural extension officers."
)


def call_groq_or_fallback(
    system_prompt: str,
    user_prompt: str,
    fallback_text: str,
    temperature: float = 0.2,
    max_tokens: int = 768,
) -> str:
    """Invoke Groq LPU (`llama-3.3-70b-versatile`) if GROQ_API_KEY is set; otherwise return deterministic grounded text."""
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        return fallback_text

    body = json.dumps(
        {
            "model": "llama-3.3-70b-versatile",
            "temperature": temperature,
            "max_tokens": max_tokens,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
    ).encode("utf-8")

    req = urllib.request.Request(
        "https://api.groq.com/openai/v1/chat/completions",
        data=body,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=8.0) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
            content = payload["choices"][0]["message"]["content"].strip()
            return content if content else fallback_text
    except (urllib.error.URLError, KeyError, json.JSONDecodeError, TimeoutError):
        return fallback_text


def format_scheme_summary(matched_details: list[dict[str, Any]], language: str) -> str:
    if not matched_details:
        if language == "marathi":
            return "दिलेल्या जमीन व उत्पन्न मर्यादेनुसार सध्या कोणतीही शासकीय योजना लागू होत नाही."
        if language == "hindi":
            return "दी गई भूमि और आय सीमा के अनुसार वर्तमान में कोई सरकारी योजना पात्र नहीं है।"
        return "No statutory welfare scheme matched the submitted state, landholding, income, and crop profile."

    names = ", ".join(d["name"] for d in matched_details)
    if language == "marathi":
        fallback = f"पात्र योजना ({len(matched_details)}): {names}. कृपया सातबारा (7/12) आणि आधार बँक लिंक कागदपत्रे तयार ठेवा."
    elif language == "hindi":
        fallback = f"पात्र योजनाएं ({len(matched_details)}): {names}। कृपया आधार कार्ड और भूमि रिकॉर्ड दस्तावेज़ तैयार रखें।"
    else:
        fallback = f"Verified {len(matched_details)} eligible scheme(s): {names}."

    return call_groq_or_fallback(
        system_prompt=(
            "You summarize ONLY the pre-verified eligible schemes provided below in concise, plain language. "
            "Never add or remove any scheme."
        ),
        user_prompt=f"Language: {language}\nVerified Schemes: {json.dumps(matched_details, ensure_ascii=False)}",
        fallback_text=fallback,
    )


def format_bilingual_chat_reply(query: str, context_texts: list[str], language: str) -> tuple[str, str]:
    joined_ctx = " | ".join(context_texts[:3]) if context_texts else "General Maharashtra smallholder farm support."
    en_fallback = f"Grounded guidance based on verified DhanSathi records: {joined_ctx}"
    if language == "hindi":
        vern_fallback = f"सत्यापित कृषि व योजना जानकारी के आधार पर मार्गदर्शन: {joined_ctx}"
    else:
        vern_fallback = f"तपासलेल्या कृषी व शासकीय माहितीच्या आधारे मार्गदर्शन: {joined_ctx}"

    en_reply = call_groq_or_fallback(
        system_prompt="Answer concisely in English strictly from the retrieved agricultural/scheme context.",
        user_prompt=f"Query: {query}\nContext: {joined_ctx}",
        fallback_text=en_fallback,
    )
    return en_reply, vern_fallback
