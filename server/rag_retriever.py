"""Hybrid Structured-Key + BM25 + Word/Char-Subword RRF Multilingual Retriever (IS-6)."""
from __future__ import annotations

import csv
import json
import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any

DATA_DIR = Path(__file__).resolve().parent.parent / "benchmarks" / "data"


@dataclass(frozen=True)
class DomainChunk:
    chunk_id: str
    entity_key: str
    domain: str
    title: str
    text: str
    metadata: dict[str, Any]


_ENTITY_ALIASES: dict[str, list[str]] = {
    "Cotton": ["cotton", "kapus", "kaapus", "कापूस", "कपास", "bt cotton", "bollworm"],
    "Sugarcane": ["sugarcane", "oos", "ऊस", "गन्ना", "red rot"],
    "Onion": ["onion", "kanda", "kaanda", "pyaaz", "pyaj", "कांदा", "प्याज", "kanda chawl"],
    "Tur": ["tur", "toor", "arhar", "तूर", "अरहर"],
    "Gram": ["gram", "chana", "harbhara", "हरभरा", "चना"],
    "Maize": ["maize", "corn", "maka", "makka", "मका", "मक्का", "armyworm"],
    "Soybean": ["soybean", "soyabean", "सोयाबीन", "yellow mosaic", "पिवळा मोझॅक"],
    "Groundnut": ["groundnut", "peanut", "bhuimug", "mungfali", "भुईमूग", "मूंगफली", "tikka"],
    "Jowar": ["jowar", "jwari", "sorghum", "ज्वारी", "ज्वार"],
    "Pomegranate": ["pomegranate", "dalimb", "anar", "डाळिंब", "अनार", "telya", "bahar"],
    "PM_KISAN": ["pm-kisan", "pm kisan", "samman nidhi", "6000", "पीएम किसान", "सन्मान निधी"],
    "PMFBY": ["pmfby", "fasal bima", "crop insurance", "पीक विमा", "फसल बीमा"],
    "MH_FARM_POND": ["farm pond", "shettale", "magel tyala", "शेततळे", "मागेल त्याला"],
    "PMKSY_DRIP": ["pmksy", "drip", "sprinkler", "micro irrigation", "ठिबक", "तुषार", "ड्रिप"],
    "AGRI_MECH": ["smam", "tractor", "mechanization", "tiller", "ट्रॅक्टर", "ट्रैक्टर", "यांत्रिकीकरण"],
    "INTEREST_SUBV": ["kcc", "kisan credit", "crop loan", "interest subvention", "पीक कर्ज", "किसान क्रेडिट"],
    "MH_ONION_HORT": ["kanda chawl", "onion storage", "कांदा चाळ", "प्याज भंडारण"],
    "nav_schemes": ["scheme", "subsidy", "योजना", "अनुदान", "सब्सिडी"],
    "nav_cash_diary": ["diary", "ledger", "expense", "income", "transaction", "हिशोब", "खातेवही", "बहीखाता", "खर्च"],
    "nav_farm_help": ["crop advice", "yield", "msp", "पीक सल्ला", "फसल सलाह"],
    "nav_seasonal_income": ["seasonal", "savings", "monthly budget", "हंगामी उत्पन्न", "बचत"],
    "nav_tickets": ["support", "ticket", "helpdesk", "तक्रार", "मदत", "शिकायत"],
    "nav_settings": ["language", "settings", "marathi", "hindi", "भाषा", "सेटिंग्ज"],
}


def _tokenize_words(text: str) -> list[str]:
    cleaned = re.sub(r"[^\w\u0900-\u097F]+", " ", text.lower())
    tokens = [t for t in cleaned.split() if len(t) >= 2]
    bigrams = [f"{tokens[i]}_{tokens[i+1]}" for i in range(len(tokens) - 1)]
    return tokens + bigrams


def _char_ngrams(text: str, n_min: int = 3, n_max: int = 5) -> Counter[str]:
    compact = re.sub(r"\s+", " ", text.lower().strip())
    counts: Counter[str] = Counter()
    length = len(compact)
    for n in range(n_min, n_max + 1):
        for i in range(max(0, length - n + 1)):
            counts[compact[i : i + n]] += 1
    return counts


class HybridMultilingualRetriever:
    """In-memory deterministic Hybrid Key + BM25 + Word/Char-Subword RRF engine (IS-6)."""

    def __init__(self) -> None:
        self.chunks: list[DomainChunk] = self._load_corpus()
        self.crops_by_name: dict[str, dict[str, Any]] = {}
        for ch in self.chunks:
            if ch.domain == "crop" and ch.entity_key not in self.crops_by_name:
                self.crops_by_name[ch.entity_key] = ch.metadata

        # Precompute BM25 & TF-IDF indices (zero external GPU/network dependency)
        self._bm25_tokens: list[Counter[str]] = []
        self._doc_lens: list[int] = []
        self._df_bm25: Counter[str] = Counter()

        self._word_vecs: list[dict[str, float]] = []
        self._char_vecs: list[dict[str, float]] = []
        self._df_word: Counter[str] = Counter()
        self._df_char: Counter[str] = Counter()

        raw_word_counts: list[Counter[str]] = []
        raw_char_counts: list[Counter[str]] = []

        for ch in self.chunks:
            unigrams = re.sub(r"[^\w\u0900-\u097F]+", " ", ch.text.lower()).split()
            c_uni = Counter(unigrams)
            self._bm25_tokens.append(c_uni)
            self._doc_lens.append(max(1, len(unigrams)))
            for term in c_uni:
                self._df_bm25[term] += 1

            w_counts = Counter(_tokenize_words(ch.text))
            raw_word_counts.append(w_counts)
            for term in w_counts:
                self._df_word[term] += 1

            ch_counts = _char_ngrams(ch.text)
            raw_char_counts.append(ch_counts)
            for gram in ch_counts:
                self._df_char[gram] += 1

        self._avgdl = sum(self._doc_lens) / max(1, len(self._doc_lens))
        n_docs = len(self.chunks)

        for w_counts in raw_word_counts:
            self._word_vecs.append(self._to_tfidf_unit(w_counts, self._df_word, n_docs))
        for ch_counts in raw_char_counts:
            self._char_vecs.append(self._to_tfidf_unit(ch_counts, self._df_char, n_docs))

    @staticmethod
    def _to_tfidf_unit(counts: Counter[str], df: Counter[str], n_docs: int) -> dict[str, float]:
        vec: dict[str, float] = {}
        norm_sq = 0.0
        for term, tf in counts.items():
            idf = math.log((1.0 + n_docs) / (1.0 + df.get(term, 0))) + 1.0
            val = (1.0 + math.log(tf)) * idf
            vec[term] = val
            norm_sq += val * val
        norm = math.sqrt(norm_sq) if norm_sq > 0.0 else 1.0
        return {k: v / norm for k, v in vec.items()}

    def _load_corpus(self) -> list[DomainChunk]:
        chunks: list[DomainChunk] = []

        # 1. Crop chunks from crop_data.csv
        with open(DATA_DIR / "crop_data.csv", encoding="utf-8") as fh:
            reader = csv.DictReader(fh)
            for row in reader:
                crop = row["crop"].strip()
                meta = {
                    "crop": crop,
                    "mr": row["mr"].strip(),
                    "hi": row["hi"].strip(),
                    "region": row["region"].strip(),
                    "season": row["season"].strip(),
                    "yield_q_acre": float(row["yield_q_acre"]),
                    "cost_inr_acre": float(row["cost_inr_acre"]),
                    "msp_2025": float(row["msp_2025"]),
                    "price_low": float(row["price_low"]),
                    "price_high": float(row["price_high"]),
                    "sowing": row["sowing"].strip(),
                    "harvest": row["harvest"].strip(),
                    "irrigation": row["irrigation"].strip(),
                    "risk": row["risk"].strip(),
                }
                chunks.append(
                    DomainChunk(
                        chunk_id=f"crop_{crop.lower()}_econ",
                        entity_key=crop,
                        domain="crop",
                        title=f"{crop} ({meta['mr']} / {meta['hi']}) Economics & MSP",
                        text=(
                            f"{crop} ({meta['mr']} {meta['hi']}) grown in {meta['region']} during {meta['season']}: "
                            f"average yield {meta['yield_q_acre']} quintals/acre, cultivation cost INR {meta['cost_inr_acre']:.0f}/acre, "
                            f"MSP 2025 INR {meta['msp_2025']:.0f}/quintal, market price corridor INR {meta['price_low']:.0f}-{meta['price_high']:.0f}/quintal."
                        ),
                        metadata=meta,
                    )
                )
                chunks.append(
                    DomainChunk(
                        chunk_id=f"crop_{crop.lower()}_agro",
                        entity_key=crop,
                        domain="crop",
                        title=f"{crop} ({meta['mr']} / {meta['hi']}) Agronomy & Risk",
                        text=(
                            f"{crop} ({meta['mr']} {meta['hi']}) sowing window {meta['sowing']}, harvest {meta['harvest']}, "
                            f"irrigation {meta['irrigation']}. Key pest and climate risks: {meta['risk']}."
                        ),
                        metadata=meta,
                    )
                )

        # 2. Statutory scheme chunks from schemes.json
        with open(DATA_DIR / "schemes.json", encoding="utf-8") as fh:
            schemes = json.load(fh)
            for sc in schemes:
                sid = sc["scheme_id"]
                chunks.append(
                    DomainChunk(
                        chunk_id=f"scheme_{sid.lower()}",
                        entity_key=sid,
                        domain="scheme",
                        title=sc["name"],
                        text=(
                            f"{sc['name']} ({sid}): states {', '.join(sc['states'])}, landholding {sc['min_ha']} to {sc['max_ha']} Ha, "
                            f"income cap INR {sc['max_income_inr']}, benefit {sc['benefit_inr']}. "
                            f"Documents: {', '.join(sc['documents'])}. Keywords: {sc['keywords']}."
                        ),
                        metadata=sc,
                    )
                )

        # 3. Navigation KB chunks from navigation_kb.json
        with open(DATA_DIR / "navigation_kb.json", encoding="utf-8") as fh:
            nav_items = json.load(fh)
            for item in nav_items:
                nid = f"nav_{item['id']}"
                chunks.append(
                    DomainChunk(
                        chunk_id=nid,
                        entity_key=nid,
                        domain="navigation",
                        title=item["title"],
                        text=f"{item['title']} ({item['route']}): {item['desc']}",
                        metadata=item,
                    )
                )

        return chunks

    def _detect_alias_keys(self, query: str) -> set[str]:
        low = query.lower()
        matched: set[str] = set()
        for key, aliases in _ENTITY_ALIASES.items():
            if any(alias in low or alias in query for alias in aliases):
                matched.add(key)
        return matched

    @staticmethod
    def _ranks_from_scores(scores: list[float]) -> list[int]:
        order = sorted(range(len(scores)), key=lambda idx: scores[idx], reverse=True)
        ranks = [0] * len(scores)
        for pos, doc_idx in enumerate(order, start=1):
            ranks[doc_idx] = pos
        return ranks

    def search(
        self,
        query: str,
        top_k: int = 5,
        domain_filter: str | None = None,
    ) -> list[DomainChunk]:
        """Rank domain chunks via IS-6 Hybrid Structured-Key + BM25 + Word/Char-Subword RRF."""
        n_docs = len(self.chunks)
        q_uni = re.sub(r"[^\w\u0900-\u097F]+", " ", query.lower()).split()
        q_word = self._to_tfidf_unit(Counter(_tokenize_words(query)), self._df_word, n_docs)
        q_char = self._to_tfidf_unit(_char_ngrams(query), self._df_char, n_docs)

        k1, b = 1.5, 0.75
        bm25_scores: list[float] = []
        word_scores: list[float] = []
        char_scores: list[float] = []

        for idx in range(n_docs):
            # BM25
            s_bm = 0.0
            dl = self._doc_lens[idx]
            doc_tf = self._bm25_tokens[idx]
            for term in q_uni:
                tf = doc_tf.get(term, 0)
                if tf == 0:
                    continue
                df = self._df_bm25.get(term, 0)
                idf = math.log(1.0 + (n_docs - df + 0.5) / (df + 0.5))
                denom = tf + k1 * (1.0 - b + b * dl / self._avgdl)
                s_bm += idf * (tf * (k1 + 1.0)) / denom
            bm25_scores.append(s_bm)

            # Word cosine
            d_w = self._word_vecs[idx]
            word_scores.append(sum(val * d_w.get(term, 0.0) for term, val in q_word.items()))

            # Char-subword cosine
            d_c = self._char_vecs[idx]
            char_scores.append(sum(val * d_c.get(gram, 0.0) for gram, val in q_char.items()))

        r_bm25 = self._ranks_from_scores(bm25_scores)
        r_word = self._ranks_from_scores(word_scores)
        r_char = self._ranks_from_scores(char_scores)
        alias_keys = self._detect_alias_keys(query)

        rrf_k = 60.0
        w_bm25, w_word, w_char, gamma = 1.0, 0.9, 1.2, 0.035

        candidates: list[tuple[float, DomainChunk]] = []
        for idx, chunk in enumerate(self.chunks):
            if domain_filter and chunk.domain != domain_filter:
                continue
            score = (
                w_bm25 / (rrf_k + r_bm25[idx])
                + w_word / (rrf_k + r_word[idx])
                + w_char / (rrf_k + r_char[idx])
            )
            if chunk.entity_key in alias_keys:
                score += gamma
            candidates.append((score, chunk))

        candidates.sort(key=lambda pair: pair[0], reverse=True)
        return [c for _, c in candidates[:top_k]]
