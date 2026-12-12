package com.epicclaimer.android.data

import android.util.Base64
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import okhttp3.FormBody
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import java.io.IOException
import java.util.concurrent.TimeUnit

object EpicAuth {
    private const val OAUTH = "https://account-public-service-prod03.ol.epicgames.com"
    const val LAUNCHER_ID = "34a02cf8f4414e29b15921876da36f9a"
    private const val LAUNCHER_SECRET = "daafbccc737745039dffe53d94fc76cf"
    private const val CLIENT_ID = "3f69e56c7649492c8cc29f1af08a8a12"
    private const val CLIENT_SECRET = "b51ee9cb12234f50a69efa67ef53812e"
    const val UA = "UELauncher/11.0.1-14907503+++Portal+Release-Live Windows/10.0.19041.1.256.64bit"

    val httpClient: OkHttpClient = OkHttpClient.Builder()
        .connectTimeout(20, TimeUnit.SECONDS)
        .readTimeout(25, TimeUnit.SECONDS)
        .build()

    private val json = Json { ignoreUnknownKeys = true }

    private fun basicHeader(id: String, secret: String): String {
        val raw = "$id:$secret".toByteArray(Charsets.UTF_8)
        return "basic " + Base64.encodeToString(raw, Base64.NO_WRAP)
    }

    private suspend fun tokenRequest(
        client: String = "device",
        params: Map<String, String>
    ): JsonObject = withContext(Dispatchers.IO) {
        val form = FormBody.Builder().add("token_type", "eg1")
        params.forEach { (k, v) -> form.add(k, v) }
        val authHdr = if (client == "launcher") {
            basicHeader(LAUNCHER_ID, LAUNCHER_SECRET)
        } else {
            basicHeader(CLIENT_ID, CLIENT_SECRET)
        }
        val req = Request.Builder()
            .url("$OAUTH/account/api/oauth/token")
            .header("Authorization", authHdr)
            .header("User-Agent", UA)
            .post(form.build())
            .build()
        httpClient.newCall(req).execute().use { resp ->
            val body = resp.body?.string().orEmpty()
            if (!resp.isSuccessful) throw IOException("Epic 认证失败 HTTP ${resp.code}: $body")
            json.parseToJsonElement(body).jsonObject
        }
    }

    suspend fun tokenFromAuthorizationCode(code: String): JsonObject =
        tokenRequest("launcher", mapOf("grant_type" to "authorization_code", "code" to code))

    suspend fun tokenFromExchange(exchangeCode: String): JsonObject =
        tokenRequest("device", mapOf("grant_type" to "exchange_code", "exchange_code" to exchangeCode))

    suspend fun tokenFromDevice(cred: DeviceAuthCredential): JsonObject =
        tokenRequest(
            "device",
            mapOf(
                "grant_type" to "device_auth",
                "account_id" to cred.accountId,
                "device_id" to cred.deviceId,
                "secret" to cred.secret
            )
        )

    suspend fun createDeviceAuth(accessToken: String, accountId: String): DeviceAuthCredential =
        withContext(Dispatchers.IO) {
            val req = Request.Builder()
                .url("$OAUTH/account/api/public/account/$accountId/deviceAuth")
                .header("Authorization", "bearer $accessToken")
                .header("User-Agent", UA)
                .post("{}".toRequestBody("application/json".toMediaType()))
                .build()
            httpClient.newCall(req).execute().use { resp ->
                val body = resp.body?.string().orEmpty()
                if (!resp.isSuccessful) throw IOException("创建 DeviceAuth 失败 HTTP ${resp.code}: $body")
                val obj = json.parseToJsonElement(body).jsonObject
                DeviceAuthCredential(
                    accountId = obj["accountId"]!!.jsonPrimitive.content,
                    deviceId = obj["deviceId"]!!.jsonPrimitive.content,
                    secret = obj["secret"]!!.jsonPrimitive.content
                )
            }
        }

    suspend fun makeExchangeCode(accessToken: String): String = withContext(Dispatchers.IO) {
        val req = Request.Builder()
            .url("$OAUTH/account/api/oauth/exchange")
            .header("Authorization", "bearer $accessToken")
            .header("User-Agent", UA)
            .get()
            .build()
        httpClient.newCall(req).execute().use { resp ->
            val body = resp.body?.string().orEmpty()
            if (!resp.isSuccessful) throw IOException("生成兑换码失败 HTTP ${resp.code}: $body")
            json.parseToJsonElement(body).jsonObject["code"]!!.jsonPrimitive.content
        }
    }

    suspend fun tokenFromLauncherExchange(accessToken: String): String {
        val code = makeExchangeCode(accessToken)
        val obj = tokenRequest(
            "launcher",
            mapOf("grant_type" to "exchange_code", "exchange_code" to code)
        )
        return obj["access_token"]!!.jsonPrimitive.content
    }

    suspend fun fetchAccountEmail(accessToken: String, accountId: String): String =
        withContext(Dispatchers.IO) {
            runCatching {
                val req = Request.Builder()
                    .url("$OAUTH/account/api/public/account/$accountId")
                    .header("Authorization", "bearer $accessToken")
                    .header("User-Agent", UA)
                    .get()
                    .build()
                httpClient.newCall(req).execute().use { resp ->
                    if (!resp.isSuccessful) return@use ""
                    val obj = json.parseToJsonElement(resp.body?.string().orEmpty()).jsonObject
                    obj["email"]?.jsonPrimitive?.content.orEmpty()
                }
            }.getOrDefault("")
        }

    fun browserLoginUrl(exchangeCode: String): String =
        "https://www.epicgames.com/id/exchange?exchangeCode=$exchangeCode"

    fun authRedirectUrl(): String =
        "https://www.epicgames.com/id/api/redirect?clientId=$LAUNCHER_ID&responseType=code"
}
