package com.dhansathi.data.local

import androidx.room.Dao
import androidx.room.Insert
import androidx.room.OnConflictStrategy
import androidx.room.Query
import kotlinx.coroutines.flow.Flow

@Dao
interface DhanSathiDao {

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun upsertTransaction(entry: TransactionEntity)

    @Query("SELECT * FROM transactions WHERE user_id = :userId ORDER BY norm_ts_ms DESC, uuid ASC")
    fun observeTransactions(userId: String): Flow<List<TransactionEntity>>

    @Query("SELECT COALESCE(SUM(CASE WHEN type = 'INCOME' THEN amount_paise ELSE -amount_paise END), 0) FROM transactions WHERE user_id = :userId")
    fun observeNetBalancePaise(userId: String): Flow<Long>

    @Query("SELECT * FROM transactions WHERE is_dirty = 1 ORDER BY norm_ts_ms ASC")
    suspend fun getDirtyTransactions(): List<TransactionEntity>

    /**
     * IS-5: Clear dirty flags strictly AFTER receiving durable server / Firestore ACK.
     */
    @Query("UPDATE transactions SET is_dirty = 0 WHERE uuid IN (:acknowledgedUuids)")
    suspend fun markAcknowledgedClean(acknowledgedUuids: List<String>)

    @Query("DELETE FROM transactions WHERE uuid = :uuid")
    suspend fun deleteTransaction(uuid: String)

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun upsertProfile(profile: FarmerProfileEntity)

    @Query("SELECT * FROM farmer_profiles WHERE user_id = :userId LIMIT 1")
    suspend fun getProfile(userId: String): FarmerProfileEntity?
}
