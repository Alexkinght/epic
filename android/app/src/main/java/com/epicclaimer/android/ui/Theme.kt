package com.epicclaimer.android.ui

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color

enum class AppSkin(val key: String, val label: String) {
    ABYSS("abyss", "深海蓝"),
    AMETHYST("amethyst", "暗夜紫"),
    OBSIDIAN("obsidian", "极曜黑"),
    DAYLIGHT("daylight", "极简浅");

    companion object {
        fun fromKey(k: String): AppSkin = entries.firstOrNull { it.key == k } ?: ABYSS
    }
}

@Composable
fun EpicClaimerTheme(skin: AppSkin, content: @Composable () -> Unit) {
    val colors = when (skin) {
        AppSkin.ABYSS -> darkColorScheme(
            primary = Color(0xFF38BDF8),
            onPrimary = Color(0xFF04131C),
            secondary = Color(0xFF34D399),
            background = Color(0xFF080C12),
            surface = Color(0xFF0F1520),
            surfaceVariant = Color(0xFF141C28),
            onBackground = Color(0xFFE6EEF8),
            onSurface = Color(0xFFE6EEF8),
            onSurfaceVariant = Color(0xFF94A6BA),
            outline = Color(0xFF263241),
            error = Color(0xFFF87171)
        )
        AppSkin.AMETHYST -> darkColorScheme(
            primary = Color(0xFFA78BFA),
            onPrimary = Color(0xFF130926),
            secondary = Color(0xFF34D399),
            background = Color(0xFF0C0A14),
            surface = Color(0xFF141122),
            surfaceVariant = Color(0xFF1B172E),
            onBackground = Color(0xFFF0ECFA),
            onSurface = Color(0xFFF0ECFA),
            onSurfaceVariant = Color(0xFFA39BBF),
            outline = Color(0xFF322B52),
            error = Color(0xFFFB7185)
        )
        AppSkin.OBSIDIAN -> darkColorScheme(
            primary = Color(0xFF26BBFF),
            onPrimary = Color(0xFF051218),
            secondary = Color(0xFF22C55E),
            background = Color(0xFF101014),
            surface = Color(0xFF18181C),
            surfaceVariant = Color(0xFF202026),
            onBackground = Color(0xFFF3F4F6),
            onSurface = Color(0xFFF3F4F6),
            onSurfaceVariant = Color(0xFFA1A1AA),
            outline = Color(0xFF34343E),
            error = Color(0xFFEF4444)
        )
        AppSkin.DAYLIGHT -> lightColorScheme(
            primary = Color(0xFF0284C7),
            onPrimary = Color.White,
            secondary = Color(0xFF059669),
            background = Color(0xFFF4F6F9),
            surface = Color.White,
            surfaceVariant = Color(0xFFEEF2F6),
            onBackground = Color(0xFF0F172A),
            onSurface = Color(0xFF0F172A),
            onSurfaceVariant = Color(0xFF475569),
            outline = Color(0xFFCBD5E1),
            error = Color(0xFFDC2626)
        )
    }

    MaterialTheme(
        colorScheme = colors,
        content = content
    )
}
