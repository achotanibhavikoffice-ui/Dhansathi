"""SQLite WAL Persistence, Clock-Skew-Normalized LWW Ordering (IS-4), and UUID Upserts (IS-5)."""
from __future__ import annotations

import json
import sqlite3
import time
import uuid as uuid_lib
from pathlib import Path
from typing import Any

from .rule_engine import compute_paise_ledger_summary, inr_to_paise


def lww_is_newer(
    incoming_norm_ts: int,
    incoming_replica: str,
    existing_norm_ts: int,
    existing_replica: str,
) -> bool:
    """Strict total lexicographic order (IS-4): (t_a, r_a) > (t_b, r_b)."""
    if incoming_norm_ts != existing_norm_ts:
        return incoming_norm_ts > existing_norm_ts
    return incoming_replica > existing_replica


class DhanSathiSQLiteStore:
    """WAL-mode SQLite persistence layer supporting profiles, paise ledgers, LWW sync, and tickets."""

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = str(db_path)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=10.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS profiles (
                    user_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    state TEXT NOT NULL,
                    land_ha REAL NOT NULL,
                    annual_income_inr REAL NOT NULL,
                    crops_json TEXT NOT NULL,
                    language TEXT NOT NULL,
                    updated_at_ms INTEGER NOT NULL
                );

                CREATE TABLE IF NOT EXISTS transactions (
                    uuid TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    type TEXT NOT NULL CHECK(type IN ('INCOME', 'EXPENSE')),
                    category TEXT NOT NULL,
                    amount_paise INTEGER NOT NULL CHECK(amount_paise >= 0),
                    note TEXT NOT NULL DEFAULT '',
                    norm_ts_ms INTEGER NOT NULL,
                    replica_id TEXT NOT NULL,
                    is_dirty INTEGER NOT NULL DEFAULT 0
                );

                CREATE INDEX IF NOT EXISTS idx_tx_user ON transactions(user_id, norm_ts_ms DESC);

                CREATE TABLE IF NOT EXISTS tickets (
                    ticket_id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    category TEXT NOT NULL,
                    priority TEXT NOT NULL,
                    status TEXT NOT NULL,
                    subject TEXT NOT NULL,
                    description TEXT NOT NULL,
                    created_at_ms INTEGER NOT NULL
                );
                """
            )

    # ------------------------------------------------------------------
    # Profiles
    # ------------------------------------------------------------------
    def upsert_profile(self, payload: dict[str, Any]) -> dict[str, Any]:
        now_ms = int(time.time() * 1000)
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO profiles (user_id, name, state, land_ha, annual_income_inr, crops_json, language, updated_at_ms)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                    name = excluded.name,
                    state = excluded.state,
                    land_ha = excluded.land_ha,
                    annual_income_inr = excluded.annual_income_inr,
                    crops_json = excluded.crops_json,
                    language = excluded.language,
                    updated_at_ms = excluded.updated_at_ms
                """,
                (
                    payload["user_id"],
                    payload["name"],
                    payload["state"],
                    float(payload["land_ha"]),
                    float(payload["annual_income_inr"]),
                    json.dumps(payload["crops"], ensure_ascii=False),
                    payload.get("language", "english"),
                    now_ms,
                ),
            )
        return self.get_profile(payload["user_id"])  # type: ignore[return-value]

    def get_profile(self, user_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM profiles WHERE user_id = ?", (user_id,)).fetchone()
            if not row:
                return None
            return {
                "user_id": row["user_id"],
                "name": row["name"],
                "state": row["state"],
                "land_ha": float(row["land_ha"]),
                "annual_income_inr": float(row["annual_income_inr"]),
                "crops": json.loads(row["crops_json"]),
                "language": row["language"],
                "updated_at_ms": int(row["updated_at_ms"]),
            }

    # ------------------------------------------------------------------
    # Transactions + IS-3 Paise Math + IS-4 LWW + IS-5 UUID Upsert
    # ------------------------------------------------------------------
    def upsert_transaction_lww(
        self,
        *,
        user_id: str,
        tx_type: str,
        category: str,
        amount_inr: float,
        note: str = "",
        tx_uuid: str | None = None,
        device_ts_ms: int | None = None,
        clock_skew_ms: int = 0,
        replica_id: str = "android-local",
        is_dirty: bool = False,
    ) -> tuple[bool, dict[str, Any]]:
        """Insert or reconcile a transaction under IS-4 skew-normalized LWW and IS-5 UUID idempotency."""
        record_uuid = tx_uuid or str(uuid_lib.uuid4())
        raw_ts = device_ts_ms if device_ts_ms is not None else int(time.time() * 1000)
        norm_ts = int(raw_ts + int(clock_skew_ms))
        paise = inr_to_paise(amount_inr)
        dirty_int = 1 if is_dirty else 0

        applied = False
        with self._connect() as conn:
            existing = conn.execute(
                "SELECT norm_ts_ms, replica_id FROM transactions WHERE uuid = ?",
                (record_uuid,),
            ).fetchone()

            if existing is None:
                conn.execute(
                    """
                    INSERT INTO transactions (uuid, user_id, type, category, amount_paise, note, norm_ts_ms, replica_id, is_dirty)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (record_uuid, user_id, tx_type, category, paise, note, norm_ts, replica_id, dirty_int),
                )
                applied = True
            elif lww_is_newer(norm_ts, replica_id, int(existing["norm_ts_ms"]), str(existing["replica_id"])) or (
                norm_ts == int(existing["norm_ts_ms"]) and replica_id == str(existing["replica_id"])
            ):
                conn.execute(
                    """
                    UPDATE transactions
                    SET user_id = ?, type = ?, category = ?, amount_paise = ?, note = ?,
                        norm_ts_ms = ?, replica_id = ?, is_dirty = ?
                    WHERE uuid = ?
                    """,
                    (user_id, tx_type, category, paise, note, norm_ts, replica_id, dirty_int, record_uuid),
                )
                applied = True

            row = conn.execute("SELECT * FROM transactions WHERE uuid = ?", (record_uuid,)).fetchone()
        return applied, self._row_to_tx(row)

    @staticmethod
    def _row_to_tx(row: sqlite3.Row) -> dict[str, Any]:
        paise = int(row["amount_paise"])
        return {
            "uuid": str(row["uuid"]),
            "user_id": str(row["user_id"]),
            "type": str(row["type"]),
            "category": str(row["category"]),
            "amountINR": paise / 100.0,
            "amountPaise": paise,
            "note": str(row["note"]),
            "normTimestampMs": int(row["norm_ts_ms"]),
            "replicaId": str(row["replica_id"]),
            "isDirty": bool(row["is_dirty"]),
        }

    def get_user_ledger(self, user_id: str) -> dict[str, Any]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM transactions WHERE user_id = ? ORDER BY norm_ts_ms DESC, uuid ASC",
                (user_id,),
            ).fetchall()

        raw_for_math = [{"type": r["type"], "amount_paise": int(r["amount_paise"])} for r in rows]
        inc_inr, exp_inr, net_inr, net_paise = compute_paise_ledger_summary(raw_for_math)
        return {
            "user_id": user_id,
            "totalIncomeINR": inc_inr,
            "totalExpenseINR": exp_inr,
            "netBalanceINR": net_inr,
            "netBalancePaise": net_paise,
            "transactions": [self._row_to_tx(r) for r in rows],
        }

    def delete_transaction(self, tx_uuid: str) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM transactions WHERE uuid = ?", (tx_uuid,))
            return cur.rowcount > 0

    # ------------------------------------------------------------------
    # Support Tickets
    # ------------------------------------------------------------------
    def create_ticket(self, payload: dict[str, Any]) -> dict[str, Any]:
        tid = f"TKT-{uuid_lib.uuid4().hex[:8].upper()}"
        now_ms = int(time.time() * 1000)
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO tickets (ticket_id, user_id, category, priority, status, subject, description, created_at_ms)
                VALUES (?, ?, ?, ?, 'OPEN', ?, ?, ?)
                """,
                (
                    tid,
                    payload["user_id"],
                    payload["category"],
                    payload.get("priority", "MEDIUM"),
                    payload["subject"],
                    payload["description"],
                    now_ms,
                ),
            )
            row = conn.execute("SELECT * FROM tickets WHERE ticket_id = ?", (tid,)).fetchone()
        return self._row_to_ticket(row)

    def get_tickets(self, user_id: str | None = None) -> list[dict[str, Any]]:
        with self._connect() as conn:
            if user_id is None:
                rows = conn.execute("SELECT * FROM tickets ORDER BY created_at_ms DESC").fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM tickets WHERE user_id = ? ORDER BY created_at_ms DESC",
                    (user_id,),
                ).fetchall()
        return [self._row_to_ticket(r) for r in rows]

    @staticmethod
    def _row_to_ticket(row: sqlite3.Row) -> dict[str, Any]:
        return {
            "ticket_id": str(row["ticket_id"]),
            "user_id": str(row["user_id"]),
            "category": str(row["category"]),
            "priority": str(row["priority"]),
            "status": str(row["status"]),
            "subject": str(row["subject"]),
            "description": str(row["description"]),
            "created_at_ms": int(row["created_at_ms"]),
        }
