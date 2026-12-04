"""End-to-End Integration & Invariant Tests (IS-1..IS-6) for DhanSathi FastAPI Server."""
from __future__ import annotations

import math
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from server.main import create_app
from server.rule_engine import evaluate_statutory_eligibility
from server.schemas import DhanSathiCompositeContract, TransactionEntityModel, validate_with_single_retry


@pytest.fixture()
def client(tmp_path: Path) -> TestClient:
    db_file = tmp_path / "test_dhansathi.sqlite3"
    app = create_app(str(db_file))
    return TestClient(app)


def test_health_check_and_clock_handshake(client: TestClient) -> None:
    resp = client.get("/")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "healthy"
    assert isinstance(body["server_time_ms"], int)
    assert "POST /schemes" in body["endpoints"]


def test_is1_pm_kisan_exact_boundary_and_corrupted_inputs(client: TestClient) -> None:
    # Exact 2.00 Ha marginal Maharashtra farmer -> Eligible for PM_KISAN
    r_ok = client.post(
        "/schemes",
        json={
            "state": "Maharashtra",
            "land_ha": 2.00,
            "annual_income_inr": 180000,
            "crops": ["Onion", "Soybean"],
            "language": "marathi",
        },
    )
    assert r_ok.status_code == 200
    matched_ok = r_ok.json()["eligibilityResults"]["matchedSchemes"]
    assert "PM_KISAN" in matched_ok
    assert "MH_ONION_HORT" in matched_ok

    # 2.01 Ha farmer -> Strictly excluded from PM_KISAN (zero false awards)
    r_over = client.post(
        "/schemes",
        json={
            "state": "Maharashtra",
            "land_ha": 2.01,
            "annual_income_inr": 180000,
            "crops": ["Soybean"],
            "language": "english",
        },
    )
    assert r_over.status_code == 200
    matched_over = r_over.json()["eligibilityResults"]["matchedSchemes"]
    assert "PM_KISAN" not in matched_over
    assert "MH_ONION_HORT" not in matched_over  # Onion/Pomegranate not grown

    # Out-of-state farmer -> Strictly excluded from Maharashtra-only subsidies
    r_state = client.post(
        "/schemes",
        json={
            "state": "Gujarat",
            "land_ha": 1.5,
            "annual_income_inr": 150000,
            "crops": ["Onion"],
        },
    )
    matched_state = r_state.json()["eligibilityResults"]["matchedSchemes"]
    assert "MH_FARM_POND" not in matched_state
    assert "MH_ONION_HORT" not in matched_state
    assert "PM_KISAN" in matched_state

    # Direct NaN / negative landholding guard check
    nan_res = evaluate_statutory_eligibility("Maharashtra", math.nan, 100000, ["Cotton"])
    assert nan_res["passed"] is False
    assert nan_res["matched_schemes"] == []


def test_is2_strict_pydantic_gate_recovery_and_fail_closed() -> None:
    # 1. Clean first-pass ACCEPT
    status_ok, obj_ok = validate_with_single_retry(
        {"type": "INCOME", "category": "Crop Sale", "amountINR": 4500.0},
        TransactionEntityModel,
    )
    assert status_ok == "ACCEPT"
    assert obj_ok is not None and obj_ok.amountINR == 4500.0

    # 2. Syntactic defect (Markdown fences + currency string + lowercase enum + hallucinated extra key) -> RECOVER
    fenced_dirty = """Sure! Here is the JSON:
    ```json
    {
      "type": "income",
      "category": "Crop Sale",
      "amountINR": "INR 12,450.50",
      "llmConfidenceBonus": 0.99
    }
    ```"""
    status_rec, obj_rec = validate_with_single_retry(fenced_dirty, TransactionEntityModel)
    assert status_rec == "RECOVER"
    assert obj_rec is not None
    assert obj_rec.type == "INCOME"
    assert obj_rec.amountINR == 12450.50

    # 3. Semantic defect (negative amount) -> FAIL_CLOSED (never coerced!)
    status_neg, obj_neg = validate_with_single_retry(
        {"type": "EXPENSE", "category": "Seeds", "amountINR": -250.0},
        TransactionEntityModel,
    )
    assert status_neg == "FAIL_CLOSED"
    assert obj_neg is None

    # 4. Missing mandatory field / truncated JSON -> FAIL_CLOSED
    status_trunc, obj_trunc = validate_with_single_retry('{"type": "INCOME", "category": ', TransactionEntityModel)
    assert status_trunc == "FAIL_CLOSED"
    assert obj_trunc is None

    # 5. Full Appendix A composite contract check
    comp_status, comp_obj = validate_with_single_retry(
        {
            "eligibilityResults": {"passed": True, "matchedSchemes": ["PM_KISAN"], "reasons": ["<= 2.0 Ha"]},
            "transactionEntity": {"type": "INCOME", "category": "Subsidy", "amountINR": 2000.0},
            "cropAdvisory": {"yieldPrediction": "9.5 q/acre", "costEstimate": 24500.0, "riskAnalysis": "Pink bollworm"},
            "documentChecklist": ["Aadhaar Card"],
            "syncTimestamp": 1733000000000,
        },
        DhanSathiCompositeContract,
    )
    assert comp_status == "ACCEPT"
    assert comp_obj is not None


def test_is3_paise_ledger_conservation_and_multilingual_voice(client: TestClient) -> None:
    # Classic IEEE-754 floating drift trap: 0.1 + 0.2 - 0.3 != 0 in binary float, but 0 in integer paise!
    for amt, tx_type in [(1000.10, "INCOME"), (2000.20, "INCOME"), (3000.30, "EXPENSE")]:
        r = client.post(
            "/transactions",
            json={"user_id": "farmer_01", "type": tx_type, "category": "Test", "amountINR": amt},
        )
        assert r.status_code == 200

    summary = client.get("/transactions/farmer_01").json()
    assert summary["netBalancePaise"] == 0
    assert summary["netBalanceINR"] == 0.0

    # Marathi Devanagari digits voice entry
    r_mr = client.post(
        "/parse-voice-transaction",
        json={
            "utterance": "आज कांदा विक्रीतून १२५०० रुपये मिळाले",
            "user_id": "farmer_01",
            "persist": True,
        },
    )
    assert r_mr.status_code == 200
    body_mr = r_mr.json()
    assert body_mr["cancelled"] is False
    assert body_mr["detectedLanguage"] == "marathi"
    assert body_mr["transactionEntity"]["type"] == "INCOME"
    assert body_mr["transactionEntity"]["amountINR"] == 12500.0

    # Negated / cancelled utterance must NOT persist
    r_cancel = client.post(
        "/parse-voice-transaction",
        json={
            "utterance": "चूक झाली ५०० रुपये खर्च नोंद करू नका रद्द करा",
            "user_id": "farmer_01",
            "persist": True,
        },
    )
    assert r_cancel.status_code == 200
    assert r_cancel.json()["cancelled"] is True
    assert r_cancel.json()["persistedRecord"] is None


def test_is4_and_is5_clock_skew_lww_and_idempotent_uuid_sync(client: TestClient) -> None:
    shared_uuid = "550e8400-e29b-41d4-a716-446655440000"

    # Replica A has raw clock ahead by +4000ms (device=104000, skew=-4000 -> norm=100000), writes INR 500
    # Replica B writes truly later at norm=101000 (device=98000, skew=+3000 -> norm=101000), writes INR 950
    batch_1 = {
        "mutations": [
            {
                "uuid": shared_uuid,
                "user_id": "sync_user",
                "type": "EXPENSE",
                "category": "Seeds & Inputs",
                "amountINR": 500.0,
                "device_timestamp_ms": 104000,
                "clock_skew_ms": -4000,
                "replica_id": "device-a",
            },
            {
                "uuid": shared_uuid,
                "user_id": "sync_user",
                "type": "EXPENSE",
                "category": "Seeds & Inputs",
                "amountINR": 950.0,
                "device_timestamp_ms": 98000,
                "clock_skew_ms": 3000,
                "replica_id": "device-b",
            },
        ]
    }
    res1 = client.post("/sync/lww", json=batch_1)
    assert res1.status_code == 200

    # Replay out-of-order / duplicate retry due to simulated ACK drop (device-a retries stale write + device-b retries)
    res_retry = client.post(
        "/sync/lww",
        json={"mutations": list(reversed(batch_1["mutations"]))},
    )
    assert res_retry.status_code == 200

    ledger = client.get("/transactions/sync_user").json()
    # Exactly 1 row (zero duplicates under retry) and true causal winner (INR 950.0 from device-b) preserved!
    assert len(ledger["transactions"]) == 1
    assert ledger["transactions"][0]["amountINR"] == 950.0
    assert ledger["transactions"][0]["replicaId"] == "device-b"


def test_is6_multilingual_farm_help_chat_nav_and_tickets(client: TestClient) -> None:
    # Romanized Marathi 'kanda' -> resolves canonical 'Onion'
    r_farm = client.post(
        "/farm-help",
        json={"crop": "kanda", "land_acres": 2.0, "language": "marathi", "query": "thrips storage"},
    )
    assert r_farm.status_code == 200
    fb = r_farm.json()
    assert fb["crop"] == "Onion"
    assert fb["cropAdvisory"]["costEstimate"] == 76000.0

    # Bilingual chat over Marathi query
    r_chat = client.post(
        "/chat",
        json={"message": "सोयाबीन पिकावर पिवळा मोझॅक रोगाचा प्रादुर्भाव", "language": "marathi"},
    )
    assert r_chat.status_code == 200
    assert any("soybean" in cid for cid in r_chat.json()["retrievedContextIds"])

    # Navigation assistant
    r_nav = client.post("/navigation-chat", json={"query": "हिशोब खातेवही कुठे आहे", "language": "marathi"})
    assert r_nav.status_code == 200
    assert r_nav.json()["targetRoute"] == "/transactions"

    # Seasonal income & Profile & Tickets lifecycle
    r_prof = client.post(
        "/profile",
        json={
            "user_id": "u_mh_1",
            "name": "Ramesh Patil",
            "state": "Maharashtra",
            "land_ha": 1.6,
            "annual_income_inr": 160000,
            "crops": ["Soybean", "Gram"],
            "language": "marathi",
        },
    )
    assert r_prof.status_code == 200
    assert client.get("/profile/u_mh_1").json()["name"] == "Ramesh Patil"

    r_inc = client.post(
        "/seasonal-income",
        json={
            "user_id": "u_mh_1",
            "monthly_essential_expense_inr": 8000,
            "sources": [
                {"source_name": "Kharif Soybean", "annual_amount_inr": 90000, "active_months": [10, 11]},
                {"source_name": "Rabi Gram", "annual_amount_inr": 54000, "active_months": [3]},
            ],
        },
    )
    assert r_inc.status_code == 200
    assert len(r_inc.json()["monthlyProjections"]) == 12

    r_tkt = client.post(
        "/tickets",
        json={
            "user_id": "u_mh_1",
            "category": "Subsidy Portal",
            "priority": "HIGH",
            "subject": "7/12 upload issue",
            "description": "Unable to attach Satbara PDF",
        },
    )
    assert r_tkt.status_code == 200
    assert len(client.get("/tickets/u_mh_1").json()) == 1
    assert len(client.get("/tickets/admin/all").json()) >= 1
