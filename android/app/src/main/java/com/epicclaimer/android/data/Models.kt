package com.epicclaimer.android.data

import kotlinx.serialization.Serializable

@Serializable
data class DeviceAuthCredential(
    val accountId: String,
    val deviceId: String,
    val secret: String
)

@Serializable
data class LibraryItem(
    val title: String = "",
    val titleEn: String = "",
    val developer: String = "",
    val cover: String = "",
    val coverWide: String = "",
    val slug: String = "",
    val appName: String = "",
    val namespace: String = "",
    val catalogItemId: String = "",
    val acquired: String = "",
    val platform: List<String> = emptyList(),
    val description: String = "",
    val screenshots: List<String> = emptyList()
) {
    fun displayName(english: Boolean = false): String =
        if (english) titleEn.ifBlank { title.ifBlank { appName } }
        else title.ifBlank { titleEn.ifBlank { appName } }

    fun normalizedPlatforms(): Set<String> = platform.mapNotNull { raw ->
        when (raw.trim().lowercase()) {
            "win32", "windows" -> "windows"
            "mac", "macos" -> "mac"
            "android" -> "android"
            "ios" -> "ios"
            "" -> null
            else -> raw.trim().lowercase()
        }
    }.toSet()

    fun isMobileOnly(): Boolean {
        val ps = normalizedPlatforms()
        return ps.isNotEmpty() && ps.all { it == "android" || it == "ios" }
    }

    fun platformBadges(): List<String> {
        val ps = normalizedPlatforms()
        return buildList {
            if ("windows" in ps) add("Win")
            if ("mac" in ps) add("Mac")
            if ("android" in ps) add("And")
            if ("ios" in ps) add("iOS")
        }.take(3)
    }

    fun storeUrl(): String =
        if (slug.isNotBlank()) "https://store.epicgames.com/zh-CN/p/$slug" else ""
}

@Serializable
data class AccountRecord(
    val accountId: String,
    val displayName: String = "",
    val alias: String = "",
    val email: String = "",
    val deviceAuth: DeviceAuthCredential? = null,
    val accessToken: String = "",
    val tokenExpiresAtMillis: Long = 0L,
    val libraryCount: Int = 0,
    val librarySynced: String = "",
    val lastClaim: String = "",
    val lastResult: String = "",
    val library: List<LibraryItem> = emptyList()
) {
    val label: String
        get() = alias.ifBlank { email.ifBlank { displayName.ifBlank { accountId } } }

    val hasDeviceAuth: Boolean
        get() = deviceAuth != null
}

@Serializable
data class FreeGame(
    val title: String,
    val url: String,
    val gameId: String,
    val start: String = "",
    val end: String = "",
    val namespace: String = "",
    val catalogItemId: String = "",
    val platforms: List<String> = emptyList(),
    val description: String = "",
    val developer: String = "",
    val originalPrice: String = "",
    val coverWide: String = "",
    val coverTall: String = "",
    val screenshots: List<String> = emptyList(),
    val isUpcoming: Boolean = false
)

@Serializable
data class ClaimAccountResult(
    val alias: String,
    val ok: Boolean,
    val detail: String,
    val claimed: List<String> = emptyList(),
    val owned: List<String> = emptyList(),
    val skipped: List<String> = emptyList()
)

@Serializable
data class PreviewGameEntry(
    val title: String,
    val url: String = "",
    val developer: String = "",
    val description: String = "",
    val originalPrice: String = "",
    val start: String = "",
    val end: String = "",
    val platforms: List<String> = emptyList(),
    val coverUrl: String = "",
    val coverLocal: String = "",
    val screenshotsUrl: List<String> = emptyList(),
    val screenshotsLocal: List<String> = emptyList(),
    val isUpcoming: Boolean = false
)

@Serializable
data class PreviewBatchRecord(
    val batchId: String,
    val createdAt: String,
    val mode: String,
    val title: String,
    val folderPath: String,
    val htmlPath: String,
    val mdPath: String,
    val games: List<PreviewGameEntry> = emptyList(),
    val results: List<ClaimAccountResult> = emptyList()
)
