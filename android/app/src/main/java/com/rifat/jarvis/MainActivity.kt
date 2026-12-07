package com.rifat.jarvis

import android.content.Context
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import org.json.JSONObject

data class ChatMessage(val fromUser: Boolean, val text: String)

data class PendingApproval(val id: String, val action: String, val details: String)

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent {
            MaterialTheme {
                Surface(modifier = Modifier.fillMaxSize()) {
                    JarvisApp()
                }
            }
        }
    }
}

private fun prefs(ctx: Context) = ctx.getSharedPreferences("jarvis", Context.MODE_PRIVATE)

@Composable
fun JarvisApp() {
    val ctx = LocalContext.current
    val scope = rememberCoroutineScope()

    var serverUrl by remember { mutableStateOf(prefs(ctx).getString("url", "") ?: "") }
    var token by remember { mutableStateOf(prefs(ctx).getString("token", "") ?: "") }
    var showSettings by remember { mutableStateOf(serverUrl.isBlank()) }

    val messages = remember { mutableStateListOf<ChatMessage>() }
    var input by remember { mutableStateOf("") }
    var sending by remember { mutableStateOf(false) }
    var pending by remember { mutableStateOf<PendingApproval?>(null) }
    val listState = rememberLazyListState()

    // প্রতি ৩ সেকেন্ডে দেখে সার্ভার কোনো অনুমতি চাইছে কিনা
    LaunchedEffect(serverUrl, token) {
        while (serverUrl.isNotBlank()) {
            try {
                val res = withContext(Dispatchers.IO) {
                    Api.get(serverUrl, token, "/approvals/pending")
                }
                val arr = res.optJSONArray("pending")
                if (arr != null && arr.length() > 0 && pending == null) {
                    val o = arr.getJSONObject(0)
                    pending = PendingApproval(
                        o.getString("id"),
                        o.optString("action"),
                        o.optString("details")
                    )
                }
            } catch (_: Exception) {
                // সংযোগ না থাকলে চুপচাপ আবার চেষ্টা করবে
            }
            delay(3000)
        }
    }

    LaunchedEffect(messages.size) {
        if (messages.isNotEmpty()) listState.animateScrollToItem(messages.size - 1)
    }

    fun send() {
        val text = input.trim()
        if (text.isEmpty() || sending) return
        if (serverUrl.isBlank()) {
            showSettings = true
            return
        }
        messages.add(ChatMessage(true, text))
        input = ""
        sending = true
        scope.launch {
            val reply = try {
                withContext(Dispatchers.IO) {
                    Api.post(serverUrl, token, "/chat", JSONObject().put("message", text))
                        .optString("reply", "(খালি উত্তর)")
                }
            } catch (e: Exception) {
                "ত্রুটি: ${e.message}"
            }
            messages.add(ChatMessage(false, reply))
            sending = false
        }
    }

    fun decide(p: PendingApproval, allow: Boolean) {
        pending = null
        scope.launch {
            try {
                withContext(Dispatchers.IO) {
                    Api.post(serverUrl, token, "/approvals/${p.id}", JSONObject().put("allow", allow))
                }
            } catch (_: Exception) {
            }
        }
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .padding(12.dp)
    ) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically
        ) {
            Text("JARVIS", style = MaterialTheme.typography.titleLarge)
            TextButton(onClick = { showSettings = true }) { Text("সেটিংস") }
        }

        LazyColumn(
            state = listState,
            modifier = Modifier
                .weight(1f)
                .fillMaxWidth(),
            verticalArrangement = Arrangement.spacedBy(8.dp)
        ) {
            items(messages) { m ->
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = if (m.fromUser) Arrangement.End else Arrangement.Start
                ) {
                    Surface(
                        shape = RoundedCornerShape(12.dp),
                        color = if (m.fromUser) MaterialTheme.colorScheme.primaryContainer
                        else MaterialTheme.colorScheme.surfaceVariant
                    ) {
                        Text(m.text, modifier = Modifier.padding(10.dp))
                    }
                }
            }
            if (sending) {
                item { Text("ভাবছি…", style = MaterialTheme.typography.bodySmall) }
            }
        }

        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(top = 8.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            OutlinedTextField(
                value = input,
                onValueChange = { input = it },
                modifier = Modifier.weight(1f),
                placeholder = { Text("কিছু লিখুন…") },
                maxLines = 4
            )
            Box(modifier = Modifier.padding(start = 8.dp)) {
                Button(onClick = { send() }, enabled = !sending) { Text("পাঠান") }
            }
        }
    }

    if (showSettings) {
        var urlDraft by remember { mutableStateOf(serverUrl) }
        var tokenDraft by remember { mutableStateOf(token) }
        AlertDialog(
            onDismissRequest = { if (serverUrl.isNotBlank()) showSettings = false },
            title = { Text("সার্ভার সেটিংস") },
            text = {
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    OutlinedTextField(
                        value = urlDraft,
                        onValueChange = { urlDraft = it },
                        label = { Text("সার্ভারের ঠিকানা (https://...)") },
                        singleLine = true
                    )
                    OutlinedTextField(
                        value = tokenDraft,
                        onValueChange = { tokenDraft = it },
                        label = { Text("গোপন পাসওয়ার্ড (JARVIS_TOKEN)") },
                        singleLine = true,
                        visualTransformation = PasswordVisualTransformation()
                    )
                }
            },
            confirmButton = {
                TextButton(onClick = {
                    serverUrl = urlDraft.trim()
                    token = tokenDraft.trim()
                    prefs(ctx).edit()
                        .putString("url", serverUrl)
                        .putString("token", token)
                        .apply()
                    showSettings = false
                }) { Text("সংরক্ষণ") }
            },
            dismissButton = {
                if (serverUrl.isNotBlank()) {
                    TextButton(onClick = { showSettings = false }) { Text("বাতিল") }
                }
            }
        )
    }

    pending?.let { p ->
        AlertDialog(
            onDismissRequest = { },
            title = { Text("অনুমতি দরকার") },
            text = { Text("${p.action}\n\n${p.details}") },
            confirmButton = {
                TextButton(onClick = { decide(p, true) }) { Text("অনুমতি দিন") }
            },
            dismissButton = {
                TextButton(onClick = { decide(p, false) }) { Text("না") }
            }
        )
    }
}
