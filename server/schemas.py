"""Strict Pydantic v2 / JSON Schema Draft 2020-12 Contracts and Single-Retry Gate (IS-2)."""
from __future__ import annotations

import json
import re
from typing import Any, Literal, Type, TypeVar

from pydantic import BaseModel, ConfigDict, Field, ValidationError

T = TypeVar("T", bound=BaseModel)


class StrictContractModel(BaseModel):
    """Base contract enforcing closed schemas (additionalProperties: false) and strict typing."""

    model_config = ConfigDict(extra="forbid", strict=True)


# ---------------------------------------------------------------------------
# Normative Sub-Contracts (Appendix A / Listing A.1)
# ---------------------------------------------------------------------------
class EligibilityResultModel(StrictContractModel):
    passed: bool
    matchedSchemes: list[str]
    reasons: list[str] = Field(max_length=7)


class TransactionEntityModel(StrictContractModel):
    type: Literal["INCOME", "EXPENSE"]
    category: str = Field(min_length=1)
    amountINR: float = Field(ge=0.0)


class CropAdvisoryModel(StrictContractModel):
    yieldPrediction: str = Field(min_length=1)
    costEstimate: float = Field(ge=0.0)
    riskAnalysis: str = Field(min_length=1)


class DhanSathiCompositeContract(StrictContractModel):
    eligibilityResults: EligibilityResultModel
    transactionEntity: TransactionEntityModel
    cropAdvisory: CropAdvisoryModel
    documentChecklist: list[str]
    syncTimestamp: int = Field(ge=1700000000000)


# ---------------------------------------------------------------------------
# REST Endpoint Request & Response Contracts
# ---------------------------------------------------------------------------
class ProfileRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    user_id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    state: str = Field(min_length=1)
    land_ha: float = Field(gt=0.0)
    annual_income_inr: float = Field(ge=0.0)
    crops: list[str] = Field(min_length=1)
    language: Literal["english", "hindi", "marathi"] = "english"


class ProfileResponse(StrictContractModel):
    user_id: str
    name: str
    state: str
    land_ha: float
    annual_income_inr: float
    crops: list[str]
    language: str
    updated_at_ms: int


class SchemeEligibilityRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    state: str
    land_ha: float
    annual_income_inr: float
    crops: list[str]
    language: Literal["english", "hindi", "marathi"] = "english"


class MatchedSchemeDetail(StrictContractModel):
    scheme_id: str
    name: str
    benefit_inr: str
    documents: list[str]
    portal: str


class SchemesResponse(StrictContractModel):
    eligibilityResults: EligibilityResultModel
    matchedDetails: list[MatchedSchemeDetail]
    documentChecklist: list[str]
    advisorySummary: str
    disclaimer: str


class FarmHelpRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    crop: str = Field(min_length=1)
    land_acres: float = Field(gt=0.0)
    language: Literal["english", "hindi", "marathi"] = "english"
    query: str = ""


class FarmHelpResponse(StrictContractModel):
    crop: str
    region: str
    season: str
    cropAdvisory: CropAdvisoryModel
    expectedRevenueRangeINR: list[float]
    projectedProfitRangeINR: list[float]
    msp2025INR: float
    irrigationGuidance: str
    roadmap: list[str]
    retrievedChunks: list[str]
    disclaimer: str


class IncomeSourceItem(BaseModel):
    model_config = ConfigDict(extra="forbid")
    source_name: str = Field(min_length=1)
    annual_amount_inr: float = Field(ge=0.0)
    active_months: list[int] = Field(min_length=1)


class SeasonalIncomeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    user_id: str = "guest"
    monthly_essential_expense_inr: float = Field(ge=0.0)
    sources: list[IncomeSourceItem] = Field(min_length=1)
    language: Literal["english", "hindi", "marathi"] = "english"


class MonthlyProjection(StrictContractModel):
    month: int = Field(ge=1, le=12)
    projectedIncomeINR: float = Field(ge=0.0)
    safeSpendingLimitINR: float = Field(ge=0.0)
    recommendedSavingsINR: float = Field(ge=0.0)
    status: Literal["SURPLUS", "DEFICIT", "BALANCED"]


class SeasonalIncomeResponse(StrictContractModel):
    annualIncomeINR: float = Field(ge=0.0)
    recommendedAnnualSavingsINR: float = Field(ge=0.0)
    monthlyProjections: list[MonthlyProjection]
    planningSummary: str


class TransactionCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    uuid: str | None = None
    user_id: str = Field(min_length=1)
    type: Literal["INCOME", "EXPENSE"]
    category: str = Field(min_length=1)
    amountINR: float = Field(ge=0.0)
    note: str = ""
    client_timestamp_ms: int | None = None
    clock_skew_ms: int = 0
    replica_id: str = "android-local"


class TransactionRecord(StrictContractModel):
    uuid: str
    user_id: str
    type: Literal["INCOME", "EXPENSE"]
    category: str
    amountINR: float
    amountPaise: int
    note: str
    normTimestampMs: int
    replicaId: str
    isDirty: bool


class LedgerSummaryResponse(StrictContractModel):
    user_id: str
    totalIncomeINR: float
    totalExpenseINR: float
    netBalanceINR: float
    netBalancePaise: int
    transactions: list[TransactionRecord]


class VoiceTransactionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    utterance: str = Field(min_length=1)
    language: Literal["english", "hindi", "marathi", "auto"] = "auto"
    user_id: str | None = None
    persist: bool = False


class VoiceTransactionResponse(StrictContractModel):
    cancelled: bool
    detectedLanguage: str
    transactionEntity: TransactionEntityModel | None
    persistedRecord: TransactionRecord | None
    gateStatus: Literal["ACCEPT", "RECOVER", "FAIL_CLOSED"]


class VoiceInputRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    transcript_hint: str = Field(min_length=1)
    language: Literal["english", "hindi", "marathi"] = "english"


class VoiceOutputRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(min_length=1)
    language: Literal["english", "hindi", "marathi"] = "english"


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    message: str = Field(min_length=1)
    language: Literal["english", "hindi", "marathi"] = "english"


class ChatResponse(StrictContractModel):
    replyEnglish: str
    replyVernacular: str
    retrievedContextIds: list[str]
    suggestedFollowUps: list[str]
    disclaimer: str


class NavigationChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    query: str = Field(min_length=1)
    language: Literal["english", "hindi", "marathi"] = "english"


class NavigationChatResponse(StrictContractModel):
    screenId: str
    screenTitle: str
    targetRoute: str
    guidanceMessage: str
    confidenceRank: int


class TicketCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    user_id: str = Field(min_length=1)
    category: str = Field(min_length=1)
    priority: Literal["LOW", "MEDIUM", "HIGH"] = "MEDIUM"
    subject: str = Field(min_length=1)
    description: str = Field(min_length=1)


class TicketRecord(StrictContractModel):
    ticket_id: str
    user_id: str
    category: str
    priority: Literal["LOW", "MEDIUM", "HIGH"]
    status: Literal["OPEN", "IN_PROGRESS", "RESOLVED", "CLOSED"]
    subject: str
    description: str
    created_at_ms: int


class SyncMutationItem(BaseModel):
    model_config = ConfigDict(extra="forbid")
    uuid: str = Field(min_length=1)
    user_id: str = Field(min_length=1)
    type: Literal["INCOME", "EXPENSE"]
    category: str = Field(min_length=1)
    amountINR: float = Field(ge=0.0)
    note: str = ""
    device_timestamp_ms: int = Field(gt=0)
    clock_skew_ms: int = 0
    replica_id: str = Field(min_length=1)


class SyncBatchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mutations: list[SyncMutationItem]


class SyncBatchResponse(StrictContractModel):
    acknowledgedUUIDs: list[str]
    appliedWinners: int
    ignoredStale: int
    serverTimeMs: int


# ---------------------------------------------------------------------------
# IS-2 Validation Gate with Bounded Single-Retry Diagnostic Repair
# ---------------------------------------------------------------------------
_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)\s*```", re.DOTALL | re.IGNORECASE)
_CURRENCY_RE = re.compile(r"^(?:INR|Rs\.?|₹|\$)\s*([+-]?\d[\d,]*(?:\.\d+)?)$", re.IGNORECASE)


def _extract_json_substring(raw: str) -> str:
    fenced = _FENCE_RE.search(raw)
    if fenced:
        return fenced.group(1).strip()
    start = raw.find("{")
    end = raw.rfind("}")
    if start != -1 and end != -1 and end > start:
        return raw[start : end + 1]
    return raw.strip()


def _repair_payload_tree(obj: Any, allowed_keys_map: dict[str, set[str]] | None = None, path: str = "root") -> Any:
    if isinstance(obj, dict):
        allowed = allowed_keys_map.get(path) if allowed_keys_map else None
        cleaned: dict[str, Any] = {}
        for k, v in obj.items():
            if allowed is not None and k not in allowed:
                continue
            child_path = f"{path}.{k}"
            cleaned[k] = _repair_payload_tree(v, allowed_keys_map, child_path)
        return cleaned
    if isinstance(obj, list):
        return [_repair_payload_tree(item, allowed_keys_map, path) for item in obj]
    if isinstance(obj, str):
        stripped = obj.strip()
        m = _CURRENCY_RE.match(stripped)
        if m:
            num_str = m.group(1).replace(",", "")
            val = float(num_str)
            return val
        if stripped.upper() in {"INCOME", "EXPENSE", "SURPLUS", "DEFICIT", "BALANCED"}:
            return stripped.upper()
    return obj


def _collect_allowed_keys(model_cls: Type[BaseModel], prefix: str = "root") -> dict[str, set[str]]:
    mapping: dict[str, set[str]] = {prefix: set(model_cls.model_fields.keys())}
    for fname, finfo in model_cls.model_fields.items():
        ann = finfo.annotation
        if isinstance(ann, type) and issubclass(ann, BaseModel):
            mapping.update(_collect_allowed_keys(ann, f"{prefix}.{fname}"))
    return mapping


def validate_with_single_retry(
    raw_payload: str | dict[str, Any],
    model_cls: Type[T],
) -> tuple[Literal["ACCEPT", "RECOVER", "FAIL_CLOSED"], T | None]:
    """Enforce IS-2: first-pass strict validation -> 1 diagnostic repair -> fail-closed."""
    try:
        if isinstance(raw_payload, str):
            parsed = json.loads(raw_payload)
        else:
            parsed = raw_payload
        validated = model_cls.model_validate(parsed, strict=True)
        return ("ACCEPT", validated)
    except (json.JSONDecodeError, ValidationError, TypeError):
        pass

    # Bounded single-attempt repair: strip fences/preambles, normalize currency & enum casing, drop extra keys.
    # Never fabricates missing mandatory keys, never repairs truncated JSON, never flips negative numbers.
    try:
        if isinstance(raw_payload, str):
            candidate_str = _extract_json_substring(raw_payload)
            parsed_retry = json.loads(candidate_str)
        elif isinstance(raw_payload, dict):
            parsed_retry = raw_payload
        else:
            return ("FAIL_CLOSED", None)

        allowed_map = _collect_allowed_keys(model_cls)
        repaired = _repair_payload_tree(parsed_retry, allowed_map)
        validated_retry = model_cls.model_validate(repaired, strict=True)
        return ("RECOVER", validated_retry)
    except (json.JSONDecodeError, ValidationError, TypeError):
        return ("FAIL_CLOSED", None)
