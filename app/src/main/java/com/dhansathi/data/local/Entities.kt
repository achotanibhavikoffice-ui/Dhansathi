package com.dhansathi.data.local

import androidx.room.ColumnInfo
import androidx.room.Entity
import androidx.room.Index
import androidx.room.PrimaryKey
import java.util.UUID

/**
 * Offline-first Room SQLite ledger entity enforcing integer-paise precision (IS-3),
 * normalized server-skew timestamps (IS-4), and post-ACK dirty-flag clearing (IS-5).
 */
@Entity(
    tableName = "transactions",
    indices = [Index(value = ["user_id", "norm_ts_ms"]), Index(value = ["is_dirty"])]
)
data class TransactionEntity(
    @PrimaryKey
    @ColumnInfo(name = "uuid")
    val uuid: String = UUID.randomUUID().toString(),

    @ColumnInfo(name = "user_id")
    val userId: String,

    @ColumnInfo(name = "type")
    val type: String, // "INCOME" | "EXPENSE"

    @ColumnInfo(name = "category")
    val category: String,

    @ColumnInfo(name = "amount_paise")
    val amountPaise: Long,

    @ColumnInfo(name = "note")
    val note: String = "",

    @ColumnInfo(name = "device_ts_ms")
    val deviceTimestampMs: Long,

    @ColumnInfo(name = "norm_ts_ms")
    val normTimestampMs: Long,

    @ColumnInfo(name = "replica_id")
    val replicaId: String,

    @ColumnInfo(name = "is_dirty")
    val isDirty: Boolean = true
)

@Entity(tableName = "farmer_profiles")
data class FarmerProfileEntity(
    @PrimaryKey
    @ColumnInfo(name = "user_id")
    val userId: String,

    @ColumnInfo(name = "name")
    val name: String,

    @ColumnInfo(name = "state")
    val state: String,

    @ColumnInfo(name = "land_ha")
    val landHa: Double,

    @ColumnInfo(name = "annual_income_inr")
    val annualIncomeInr: Double,

    @ColumnInfo(name = "crops_csv")
    val cropsCsv: String,

    @ColumnInfo(name = "language")
    val language: String = "marathi",

    @ColumnInfo(name = "updated_at_ms")
    val updatedAtMs: Long = System.currentTimeMillis()
)
