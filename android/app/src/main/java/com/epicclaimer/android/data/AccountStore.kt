package com.epicclaimer.android.data

import android.content.Context
import android.content.SharedPreferences
import androidx.security.crypto.EncryptedSharedPreferences
import androidx.security.crypto.MasterKey
import kotlinx.serialization.encodeToString
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.jsonPrimitive

class AccountStore(context: Context) {
    private val json = Json {
        ignoreUnknownKeys = true
        encodeDefaults = true
    }

    private val prefs: SharedPreferences = runCatching {
        val masterKey = MasterKey.Builder(context)
            .setKeyScheme(MasterKey.KeyScheme.AES256_GCM)
            .build()
        EncryptedSharedPreferences.create(
            context,
            "epic_claimer_secure_prefs",
            masterKey,
            EncryptedSharedPreferences.PrefKeyEncryptionScheme.AES256_SIV,
            EncryptedSharedPreferences.PrefValueEncryptionScheme.AES256_GCM
        )
    }.getOrElse {
        context.getSharedPreferences("epic_claimer_fallback_prefs", Context.MODE_PRIVATE)
    }

    fun loadAccounts(): List<AccountRecord> {
        val raw = prefs.getString(KEY_ACCOUNTS, null) ?: return emptyList()
        return runCatching { json.decodeFromString<List<AccountRecord>>(raw) }.getOrDefault(emptyList())
    }

    fun saveAccounts(accounts: List<AccountRecord>) {
        prefs.edit().putString(KEY_ACCOUNTS, json.encodeToString(accounts)).apply()
    }

    fun upsertAccount(account: AccountRecord): List<AccountRecord> {
        val list = loadAccounts().toMutableList()
        val idx = list.indexOfFirst { it.accountId == account.accountId }
        if (idx >= 0) list[idx] = account else list.add(account)
        saveAccounts(list)
        return list
    }

    fun removeAccount(accountId: String): List<AccountRecord> {
        val list = loadAccounts().filterNot { it.accountId == accountId }
        saveAccounts(list)
        return list
    }

    fun loadSkin(): String = prefs.getString(KEY_SKIN, "abyss") ?: "abyss"

    fun saveSkin(skin: String) {
        prefs.edit().putString(KEY_SKIN, skin).apply()
    }

    suspend fun getValidAccessToken(account: AccountRecord): Pair<String, AccountRecord> {
        val now = System.currentTimeMillis()
        if (account.accessToken.isNotBlank() && account.tokenExpiresAtMillis > now + 120_000L) {
            return account.accessToken to account
        }
        val cred = account.deviceAuth ?: error("账号 ${account.label} 缺少永久凭据，请重新登录授权")
        val tok = EpicAuth.tokenFromDevice(cred)
        val at = tok["access_token"]!!.jsonPrimitive.content
        val expSec = tok["expires_in"]?.jsonPrimitive?.content?.toLongOrNull() ?: 3600L
        val dname = tok["displayName"]?.jsonPrimitive?.content ?: account.displayName
        val updated = account.copy(
            accessToken = at,
            tokenExpiresAtMillis = now + expSec * 1000L,
            displayName = dname
        )
        upsertAccount(updated)
        return at to updated
    }

    companion object {
        private const val KEY_ACCOUNTS = "accounts_json_v2"
        private const val KEY_SKIN = "skin_key"
    }
}
