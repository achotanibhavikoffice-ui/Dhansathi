"""DhanSathi Asynchronous FastAPI Gateway & Contract Enforcement Server."""
from __future__ import annotations

import os
import sys
import time
from pathlib import Path

# Support running both `uvicorn server.main:app` from repo root and `uvicorn main:app` inside `server/`
if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from server.llm_gateway import (  # type: ignore
        NON_ADVISORY_DISCLAIMER,
        format_bilingual_chat_reply,
        format_scheme_summary,
    )
    from server.rag_retriever import HybridMultilingualRetriever  # type: ignore
    from server.rule_engine import (  # type: ignore
        analyze_seasonal_income,
        canonicalize_crop,
        evaluate_statutory_eligibility,
        parse_multilingual_voice_transaction,
    )
    from server.schemas import (  # type: ignore
        ChatRequest,
        ChatResponse,
        CropAdvisoryModel,
        EligibilityResultModel,
        FarmHelpRequest,
        FarmHelpResponse,
        LedgerSummaryResponse,
        MatchedSchemeDetail,
        NavigationChatRequest,
        NavigationChatResponse,
        ProfileRequest,
        ProfileResponse,
        SchemeEligibilityRequest,
        SchemesResponse,
        SeasonalIncomeRequest,
        SeasonalIncomeResponse,
        SyncBatchRequest,
        SyncBatchResponse,
        TicketCreateRequest,
        TicketRecord,
        TransactionCreateRequest,
        TransactionEntityModel,
        TransactionRecord,
        VoiceInputRequest,
        VoiceOutputRequest,
        VoiceTransactionRequest,
        VoiceTransactionResponse,
        validate_with_single_retry,
    )
    from server.storage import DhanSathiSQLiteStore  # type: ignore
else:
    from .llm_gateway import (
        NON_ADVISORY_DISCLAIMER,
        format_bilingual_chat_reply,
        format_scheme_summary,
    )
    from .rag_retriever import HybridMultilingualRetriever
    from .rule_engine import (
        analyze_seasonal_income,
        canonicalize_crop,
        evaluate_statutory_eligibility,
        parse_multilingual_voice_transaction,
    )
    from .schemas import (
        ChatRequest,
        ChatResponse,
        CropAdvisoryModel,
        EligibilityResultModel,
        FarmHelpRequest,
        FarmHelpResponse,
        LedgerSummaryResponse,
        MatchedSchemeDetail,
        NavigationChatRequest,
        NavigationChatResponse,
        ProfileRequest,
        ProfileResponse,
        SchemeEligibilityRequest,
        SchemesResponse,
        SeasonalIncomeRequest,
        SeasonalIncomeResponse,
        SyncBatchRequest,
        SyncBatchResponse,
        TicketCreateRequest,
        TicketRecord,
        TransactionCreateRequest,
        TransactionEntityModel,
        TransactionRecord,
        VoiceInputRequest,
        VoiceOutputRequest,
        VoiceTransactionRequest,
        VoiceTransactionResponse,
        validate_with_single_retry,
    )
    from .storage import DhanSathiSQLiteStore

from fastapi import FastAPI, HTTPException

DEFAULT_DB_PATH = os.getenv(
    "DHANSATHI_DB_PATH",
    str(Path(__file__).resolve().parent / "dhansathi_runtime.sqlite3"),
)


def create_app(db_path: str | None = None) -> FastAPI:
    app = FastAPI(
        title="DhanSathi API Gateway",
        description=(
            "Offline-first multilingual (English, Hindi, Marathi) agricultural decision-support, "
            "deterministic statutory welfare gating, and integer-paise financial ledger backend."
        ),
        version="1.0.0",
    )

    store = DhanSathiSQLiteStore(db_path or DEFAULT_DB_PATH)
    retriever = HybridMultilingualRetriever()

    @app.get("/")
    def health_check() -> dict[str, object]:
        return {
            "status": "healthy",
            "service": "DhanSathi FastAPI Contract Gateway",
            "version": "1.0.0",
            "server_time_ms": int(time.time() * 1000),
            "supported_languages": ["english", "hindi", "marathi"],
            "endpoints": [
                "GET /",
                "POST /profile",
                "GET /profile/{user_id}",
                "POST /schemes",
                "POST /farm-help",
                "POST /seasonal-income",
                "POST /chat",
                "POST /navigation-chat",
                "POST /transactions",
                "GET /transactions/{user_id}",
                "DELETE /transactions/{transaction_id}",
                "POST /voice-input",
                "POST /voice-output",
                "POST /parse-voice-transaction",
                "POST /tickets",
                "GET /tickets/{user_id}",
                "GET /tickets/admin/all",
                "POST /sync/lww",
            ],
        }

    # ------------------------------------------------------------------
    # User Profile Endpoints
    # ------------------------------------------------------------------
    @app.post("/profile", response_model=ProfileResponse)
    def upsert_profile(req: ProfileRequest) -> ProfileResponse:
        saved = store.upsert_profile(req.model_dump())
        return ProfileResponse.model_validate(saved)

    @app.get("/profile/{user_id}", response_model=ProfileResponse)
    def get_profile(user_id: str) -> ProfileResponse:
        found = store.get_profile(user_id)
        if found is None:
            raise HTTPException(status_code=404, detail=f"Profile '{user_id}' not found.")
        return ProfileResponse.model_validate(found)

    # ------------------------------------------------------------------
    # IS-1 & IS-2: Deterministic Statutory Scheme Eligibility
    # ------------------------------------------------------------------
    @app.post("/schemes", response_model=SchemesResponse)
    def check_schemes(req: SchemeEligibilityRequest) -> SchemesResponse:
        result = evaluate_statutory_eligibility(
            state=req.state,
            land_ha=req.land_ha,
            annual_income_inr=req.annual_income_inr,
            crops=req.crops,
        )
        elig_model = EligibilityResultModel(
            passed=result["passed"],
            matchedSchemes=result["matched_schemes"],
            reasons=result["reasons"],
        )
        details = [MatchedSchemeDetail.model_validate(d) for d in result["matched_details"]]
        summary = format_scheme_summary(result["matched_details"], req.language)
        return SchemesResponse(
            eligibilityResults=elig_model,
            matchedDetails=details,
            documentChecklist=result["document_checklist"],
            advisorySummary=summary,
            disclaimer=NON_ADVISORY_DISCLAIMER,
        )

    # ------------------------------------------------------------------
    # IS-2 & IS-6: Grounded Crop Advisory & Yield/Profit Planner
    # ------------------------------------------------------------------
    @app.post("/farm-help", response_model=FarmHelpResponse)
    def farm_help(req: FarmHelpRequest) -> FarmHelpResponse:
        canon = canonicalize_crop(req.crop)
        meta = retriever.crops_by_name.get(canon)
        if meta is None:
            raise HTTPException(
                status_code=404,
                detail=f"Unsupported crop '{req.crop}'. Supported crops: {sorted(retriever.crops_by_name.keys())}",
            )

        acres = float(req.land_acres)
        total_yield_q = round(meta["yield_q_acre"] * acres, 2)
        total_cost = round(meta["cost_inr_acre"] * acres, 2)
        rev_low = round(total_yield_q * meta["price_low"], 2)
        rev_high = round(total_yield_q * meta["price_high"], 2)
        profit_low = round(rev_low - total_cost, 2)
        profit_high = round(rev_high - total_cost, 2)

        search_q = f"{canon} {req.query}".strip()
        top_chunks = retriever.search(search_q, top_k=3, domain_filter="crop")

        advisory = CropAdvisoryModel(
            yieldPrediction=(
                f"Estimated {total_yield_q:.1f} quintals across {acres:.2f} acre(s) "
                f"({meta['yield_q_acre']} q/acre regional baseline in {meta['region']})."
            ),
            costEstimate=total_cost,
            riskAnalysis=f"Primary hazards: {meta['risk']}. Recommended irrigation: {meta['irrigation']}.",
        )
        roadmap = [
            f"1. Land Prep & Sowing ({meta['sowing']}): Select certified {canon} seed suited to {meta['region']}.",
            f"2. Irrigation Schedule: Maintain {meta['irrigation']} regime across critical flowering/pod stages.",
            f"3. Integrated Pest & Risk Control: Monitor actively for {meta['risk']}.",
            f"4. Harvest & Marketing ({meta['harvest']}): Compare mandi corridor INR {meta['price_low']:.0f}-{meta['price_high']:.0f}/q against 2025 MSP (INR {meta['msp_2025']:.0f}/q).",
        ]

        return FarmHelpResponse(
            crop=canon,
            region=meta["region"],
            season=meta["season"],
            cropAdvisory=advisory,
            expectedRevenueRangeINR=[rev_low, rev_high],
            projectedProfitRangeINR=[profit_low, profit_high],
            msp2025INR=float(meta["msp_2025"]),
            irrigationGuidance=meta["irrigation"],
            roadmap=roadmap,
            retrievedChunks=[c.chunk_id for c in top_chunks],
            disclaimer=NON_ADVISORY_DISCLAIMER,
        )

    # ------------------------------------------------------------------
    # Seasonal Income Analysis
    # ------------------------------------------------------------------
    @app.post("/seasonal-income", response_model=SeasonalIncomeResponse)
    def seasonal_income(req: SeasonalIncomeRequest) -> SeasonalIncomeResponse:
        analysis = analyze_seasonal_income(
            monthly_essential_expense_inr=req.monthly_essential_expense_inr,
            sources=[s.model_dump() for s in req.sources],
        )
        return SeasonalIncomeResponse.model_validate(analysis)

    # ------------------------------------------------------------------
    # IS-6: Bilingual AI Saathi Chat & In-App Navigation Chat
    # ------------------------------------------------------------------
    @app.post("/chat", response_model=ChatResponse)
    def ai_saathi_chat(req: ChatRequest) -> ChatResponse:
        hits = retriever.search(req.message, top_k=3)
        en_reply, vern_reply = format_bilingual_chat_reply(
            query=req.message,
            context_texts=[h.text for h in hits],
            language=req.language,
        )
        return ChatResponse(
            replyEnglish=en_reply,
            replyVernacular=vern_reply,
            retrievedContextIds=[h.chunk_id for h in hits],
            suggestedFollowUps=[
                "Check my PM-KISAN and PMKSY drip subsidy eligibility",
                "Compare cultivation cost and MSP for my crop",
                "Log today's mandi sale in the Cash Diary",
            ],
            disclaimer=NON_ADVISORY_DISCLAIMER,
        )

    @app.post("/navigation-chat", response_model=NavigationChatResponse)
    def navigation_chat(req: NavigationChatRequest) -> NavigationChatResponse:
        nav_hits = retriever.search(req.query, top_k=1, domain_filter="navigation")
        best = nav_hits[0]
        meta = best.metadata
        return NavigationChatResponse(
            screenId=str(meta["id"]),
            screenTitle=str(meta["title"]),
            targetRoute=str(meta["route"]),
            guidanceMessage=f"Navigate to '{meta['title']}' ({meta['route']}): {meta['desc']}",
            confidenceRank=1,
        )

    # ------------------------------------------------------------------
    # IS-3, IS-4, IS-5: Cash Diary Transactions & Offline LWW Sync
    # ------------------------------------------------------------------
    @app.post("/transactions", response_model=TransactionRecord)
    def create_transaction(req: TransactionCreateRequest) -> TransactionRecord:
        _, tx = store.upsert_transaction_lww(
            user_id=req.user_id,
            tx_type=req.type,
            category=req.category,
            amount_inr=req.amountINR,
            note=req.note,
            tx_uuid=req.uuid,
            device_ts_ms=req.client_timestamp_ms,
            clock_skew_ms=req.clock_skew_ms,
            replica_id=req.replica_id,
            is_dirty=False,
        )
        return TransactionRecord.model_validate(tx)

    @app.get("/transactions/{user_id}", response_model=LedgerSummaryResponse)
    def list_transactions(user_id: str) -> LedgerSummaryResponse:
        summary = store.get_user_ledger(user_id)
        return LedgerSummaryResponse.model_validate(summary)

    @app.delete("/transactions/{transaction_id}")
    def remove_transaction(transaction_id: str) -> dict[str, object]:
        deleted = store.delete_transaction(transaction_id)
        if not deleted:
            raise HTTPException(status_code=404, detail=f"Transaction '{transaction_id}' not found.")
        return {"deleted": True, "uuid": transaction_id}

    @app.post("/sync/lww", response_model=SyncBatchResponse)
    def sync_lww_batch(req: SyncBatchRequest) -> SyncBatchResponse:
        acked: list[str] = []
        winners = 0
        stale = 0
        for item in req.mutations:
            applied, _ = store.upsert_transaction_lww(
                user_id=item.user_id,
                tx_type=item.type,
                category=item.category,
                amount_inr=item.amountINR,
                note=item.note,
                tx_uuid=item.uuid,
                device_ts_ms=item.device_timestamp_ms,
                clock_skew_ms=item.clock_skew_ms,
                replica_id=item.replica_id,
                is_dirty=False,
            )
            acked.append(item.uuid)
            if applied:
                winners += 1
            else:
                stale += 1
        return SyncBatchResponse(
            acknowledgedUUIDs=acked,
            appliedWinners=winners,
            ignoredStale=stale,
            serverTimeMs=int(time.time() * 1000),
        )

    # ------------------------------------------------------------------
    # Voice Processing & IS-2 Voice-to-Ledger Transaction Parsing
    # ------------------------------------------------------------------
    @app.post("/voice-input")
    def voice_input(req: VoiceInputRequest) -> dict[str, str]:
        return {
            "recognized_text": req.transcript_hint.strip(),
            "language": req.language,
        }

    @app.post("/voice-output")
    def voice_output(req: VoiceOutputRequest) -> dict[str, object]:
        return {
            "spoken_text": req.text.strip(),
            "language": req.language,
            "tts_ready": True,
        }

    @app.post("/parse-voice-transaction", response_model=VoiceTransactionResponse)
    def parse_voice_tx(req: VoiceTransactionRequest) -> VoiceTransactionResponse:
        parsed = parse_multilingual_voice_transaction(req.utterance, req.language)
        if parsed["cancelled"]:
            return VoiceTransactionResponse(
                cancelled=True,
                detectedLanguage=parsed["detected_language"],
                transactionEntity=None,
                persistedRecord=None,
                gateStatus="ACCEPT",
            )
        if parsed["entity"] is None:
            return VoiceTransactionResponse(
                cancelled=False,
                detectedLanguage=parsed["detected_language"],
                transactionEntity=None,
                persistedRecord=None,
                gateStatus="FAIL_CLOSED",
            )

        gate_status, validated_entity = validate_with_single_retry(parsed["entity"], TransactionEntityModel)
        persisted_rec: TransactionRecord | None = None
        if validated_entity is not None and req.persist and req.user_id:
            _, saved = store.upsert_transaction_lww(
                user_id=req.user_id,
                tx_type=validated_entity.type,
                category=validated_entity.category,
                amount_inr=validated_entity.amountINR,
                note=req.utterance,
            )
            persisted_rec = TransactionRecord.model_validate(saved)

        return VoiceTransactionResponse(
            cancelled=False,
            detectedLanguage=parsed["detected_language"],
            transactionEntity=validated_entity,
            persistedRecord=persisted_rec,
            gateStatus=gate_status,
        )

    # ------------------------------------------------------------------
    # Support Tickets
    # ------------------------------------------------------------------
    @app.post("/tickets", response_model=TicketRecord)
    def create_ticket(req: TicketCreateRequest) -> TicketRecord:
        created = store.create_ticket(req.model_dump())
        return TicketRecord.model_validate(created)

    @app.get("/tickets/admin/all", response_model=list[TicketRecord])
    def list_all_tickets() -> list[TicketRecord]:
        return [TicketRecord.model_validate(t) for t in store.get_tickets(None)]

    @app.get("/tickets/{user_id}", response_model=list[TicketRecord])
    def list_user_tickets(user_id: str) -> list[TicketRecord]:
        return [TicketRecord.model_validate(t) for t in store.get_tickets(user_id)]

    return app


app = create_app()

if __name__ == "__main__":
    import uvicorn

    uvicorn.run("server.main:app", host="0.0.0.0", port=int(os.getenv("PORT", "8000")), reload=False)
