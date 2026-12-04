package com.dhansathi.data.remote

import com.dhansathi.BuildConfig
import okhttp3.OkHttpClient
import okhttp3.logging.HttpLoggingInterceptor
import retrofit2.Retrofit
import retrofit2.converter.gson.GsonConverterFactory
import retrofit2.http.Body
import retrofit2.http.GET
import retrofit2.http.POST
import java.util.concurrent.TimeUnit

data class HealthHandshakeDto(
    val status: String,
    val server_time_ms: Long
)

data class SchemeCheckRequestDto(
    val state: String,
    val land_ha: Double,
    val annual_income_inr: Double,
    val crops: List<String>,
    val language: String = "marathi"
)

data class EligibilityResultDto(
    val passed: Boolean,
    val matchedSchemes: List<String>,
    val reasons: List<String>
)

data class SchemeCheckResponseDto(
    val eligibilityResults: EligibilityResultDto,
    val documentChecklist: List<String>,
    val advisorySummary: String,
    val disclaimer: String
)

data class SyncMutationDto(
    val uuid: String,
    val user_id: String,
    val type: String,
    val category: String,
    val amountINR: Double,
    val note: String,
    val device_timestamp_ms: Long,
    val clock_skew_ms: Long,
    val replica_id: String
)

data class SyncBatchRequestDto(val mutations: List<SyncMutationDto>)

data class SyncBatchResponseDto(
    val acknowledgedUUIDs: List<String>,
    val appliedWinners: Int,
    val ignoredStale: Int,
    val serverTimeMs: Long
)

interface DhanSathiApiService {
    @GET("/")
    suspend fun handshakeHealth(): HealthHandshakeDto

    @POST("/schemes")
    suspend fun checkSchemes(@Body body: SchemeCheckRequestDto): SchemeCheckResponseDto

    @POST("/sync/lww")
    suspend fun pushLwwBatch(@Body body: SyncBatchRequestDto): SyncBatchResponseDto
}

object ApiClient {
    val service: DhanSathiApiService by lazy {
        val logging = HttpLoggingInterceptor().apply {
            level = HttpLoggingInterceptor.Level.BASIC
        }
        val http = OkHttpClient.Builder()
            .connectTimeout(10, TimeUnit.SECONDS)
            .readTimeout(15, TimeUnit.SECONDS)
            .addInterceptor(logging)
            .build()

        Retrofit.Builder()
            .baseUrl(BuildConfig.API_BASE_URL)
            .client(http)
            .addConverterFactory(GsonConverterFactory.create())
            .build()
            .create(DhanSathiApiService::class.java)
    }
}
