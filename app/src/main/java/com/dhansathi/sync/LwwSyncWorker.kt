package com.dhansathi.sync

import android.content.Context
import androidx.work.Constraints
import androidx.work.CoroutineWorker
import androidx.work.ExistingPeriodicWorkPolicy
import androidx.work.NetworkType
import androidx.work.PeriodicWorkRequestBuilder
import androidx.work.WorkManager
import androidx.work.WorkerParameters
import com.dhansathi.data.local.AppDatabase
import com.dhansathi.data.remote.ApiClient
import com.dhansathi.data.remote.SyncBatchRequestDto
import com.dhansathi.data.remote.SyncMutationDto
import java.util.concurrent.TimeUnit

/**
 * Background synchronization worker enforcing IS-4 (handshake clock-skew estimation)
 * and IS-5 (idempotent UUID batch upsert with strictly post-ACK dirty-flag clearing).
 */
class LwwSyncWorker(
    appContext: Context,
    params: WorkerParameters
) : CoroutineWorker(appContext, params) {

    override suspend fun doWork(): Result {
        val dao = AppDatabase.getInstance(applicationContext).dhanSathiDao()
        val dirtyRows = dao.getDirtyTransactions()
        if (dirtyRows.isEmpty()) return Result.success()

        return try {
            // IS-4: Estimate server clock offset delta_t_skew = t_server - t_client - RTT/2
            val t0 = System.currentTimeMillis()
            val handshake = ApiClient.service.handshakeHealth()
            val t1 = System.currentTimeMillis()
            val rttHalf = (t1 - t0) / 2L
            val estimatedSkewMs = handshake.server_time_ms - t0 - rttHalf

            val payload = dirtyRows.map { row ->
                SyncMutationDto(
                    uuid = row.uuid,
                    user_id = row.userId,
                    type = row.type,
                    category = row.category,
                    amountINR = row.amountPaise / 100.0,
                    note = row.note,
                    device_timestamp_ms = row.deviceTimestampMs,
                    clock_skew_ms = estimatedSkewMs,
                    replica_id = row.replicaId
                )
            }

            // IS-5: Idempotent UUID upsert; clear is_dirty = 0 strictly AFTER durable ACK
            val ack = ApiClient.service.pushLwwBatch(SyncBatchRequestDto(mutations = payload))
            if (ack.acknowledgedUUIDs.isNotEmpty()) {
                dao.markAcknowledgedClean(ack.acknowledgedUUIDs)
            }
            Result.success()
        } catch (_: Exception) {
            Result.retry()
        }
    }

    companion object {
        private const val WORK_NAME = "dhansathi_lww_periodic_sync"

        fun schedulePeriodicSync(context: Context) {
            val constraints = Constraints.Builder()
                .setRequiredNetworkType(NetworkType.CONNECTED)
                .build()

            val request = PeriodicWorkRequestBuilder<LwwSyncWorker>(15, TimeUnit.MINUTES)
                .setConstraints(constraints)
                .build()

            WorkManager.getInstance(context).enqueueUniquePeriodicWork(
                WORK_NAME,
                ExistingPeriodicWorkPolicy.KEEP,
                request
            )
        }
    }
}
