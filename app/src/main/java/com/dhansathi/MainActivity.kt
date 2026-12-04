package com.dhansathi

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilterChip
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.dhansathi.data.local.AppDatabase
import com.dhansathi.data.local.TransactionEntity
import com.dhansathi.sync.LwwSyncWorker
import kotlinx.coroutines.launch

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        LwwSyncWorker.schedulePeriodicSync(this)
        val db = AppDatabase.getInstance(this)
        setContent {
            MaterialTheme {
                DhanSathiHomeScreen(db = db)
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun DhanSathiHomeScreen(db: AppDatabase) {
    val dao = remember { db.dhanSathiDao() }
    val scope = rememberCoroutineScope()
    var lang by remember { mutableStateOf("marathi") }
    val netPaise by dao.observeNetBalancePaise("local_farmer").collectAsState(initial = 0L)
    val txList by dao.observeTransactions("local_farmer").collectAsState(initial = emptyList())

    val title = when (lang) {
        "marathi" -> "धनसाथी — स्मार्ट कृषी व आर्थिक साथी"
        "hindi" -> "धनसाथी — स्मार्ट कृषि व वित्तीय साथी"
        else -> "DhanSathi — Smart Farming Companion"
    }

    Scaffold(
        topBar = { TopAppBar(title = { Text(title) }) }
    ) { padding ->
        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(padding)
                .padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                listOf("marathi" to "मराठी", "hindi" to "हिंदी", "english" to "English").forEach { (code, label) ->
                    FilterChip(
                        selected = lang == code,
                        onClick = { lang = code },
                        label = { Text(label) }
                    )
                }
            }

            Card(modifier = Modifier.fillMaxWidth()) {
                Column(modifier = Modifier.padding(16.dp)) {
                    Text(
                        text = "Offline Cash Diary Balance (Room WAL): ₹${"%.2f".format(netPaise / 100.0)}",
                        style = MaterialTheme.typography.titleMedium
                    )
                    Spacer(modifier = Modifier.height(6.dp))
                    Text(
                        text = "Pending / Synced Local Entries: ${txList.size} (Dirty: ${txList.count { it.isDirty }})",
                        style = MaterialTheme.typography.bodyMedium
                    )
                }
            }

            Button(
                onClick = {
                    val now = System.currentTimeMillis()
                    scope.launch {
                        dao.upsertTransaction(
                            TransactionEntity(
                                userId = "local_farmer",
                                type = "INCOME",
                                category = "Crop Sale",
                                amountPaise = 1250000L,
                                note = "Offline Onion Sale Entry",
                                deviceTimestampMs = now,
                                normTimestampMs = now,
                                replicaId = "android-edge-01",
                                isDirty = true
                            )
                        )
                    }
                },
                modifier = Modifier.fillMaxWidth()
            ) {
                Text("Log Offline Sample Crop Sale (+₹12,500)")
            }
        }
    }
}
