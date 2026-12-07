package com.rifat.jarvis

import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL

/** Backend সার্ভারের সঙ্গে যোগাযোগ। এই ফাংশনগুলো ব্যাকগ্রাউন্ড থ্রেডে (Dispatchers.IO) ডাকতে হবে। */
object Api {

    private fun call(
        baseUrl: String,
        token: String,
        method: String,
        path: String,
        body: JSONObject?
    ): JSONObject {
        val url = URL(baseUrl.trim().trimEnd('/') + path)
        val conn = url.openConnection() as HttpURLConnection
        try {
            conn.requestMethod = method
            conn.connectTimeout = 15_000
            conn.readTimeout = 90_000
            conn.setRequestProperty("Authorization", "Bearer ${token.trim()}")
            conn.setRequestProperty("Accept", "application/json")
            if (body != null) {
                conn.doOutput = true
                conn.setRequestProperty("Content-Type", "application/json; charset=utf-8")
                conn.outputStream.use { it.write(body.toString().toByteArray(Charsets.UTF_8)) }
            }
            val code = conn.responseCode
            val stream = if (code in 200..299) conn.inputStream else conn.errorStream
            val text = stream?.bufferedReader(Charsets.UTF_8)?.use { it.readText() } ?: ""
            if (code !in 200..299) {
                throw RuntimeException("সার্ভার $code: ${text.take(300)}")
            }
            return if (text.isBlank()) JSONObject() else JSONObject(text)
        } finally {
            conn.disconnect()
        }
    }

    fun get(baseUrl: String, token: String, path: String): JSONObject =
        call(baseUrl, token, "GET", path, null)

    fun post(baseUrl: String, token: String, path: String, body: JSONObject): JSONObject =
        call(baseUrl, token, "POST", path, body)
}
