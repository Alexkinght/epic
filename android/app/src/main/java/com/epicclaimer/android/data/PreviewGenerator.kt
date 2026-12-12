package com.epicclaimer.android.data

import android.content.Context
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import kotlinx.serialization.encodeToString
import kotlinx.serialization.json.Json
import okhttp3.Request
import java.io.File
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

object PreviewGenerator {
    private val json = Json {
        ignoreUnknownKeys = true
        prettyPrint = true
        encodeDefaults = true
    }

    fun previewsRoot(context: Context): File {
        val base = context.getExternalFilesDir(null) ?: context.filesDir
        return File(base, "claim_previews").apply { mkdirs() }
    }

    suspend fun generateBatchPreview(
        context: Context,
        games: List<FreeGame>,
        results: List<ClaimAccountResult> = emptyList(),
        mode: String = "claim",
        customTitle: String? = null
    ): PreviewBatchRecord = withContext(Dispatchers.IO) {
        val now = Date()
        val batchId = SimpleDateFormat("yyyy-MM-dd_HHmmss", Locale.US).format(now) + "_$mode"
        val createdAt = SimpleDateFormat("yyyy-MM-dd HH:mm:ss", Locale.CHINA).format(now)
        val batchDir = File(previewsRoot(context), batchId).apply { mkdirs() }
        val imgDir = File(batchDir, "images").apply { mkdirs() }

        val entries = games.mapIndexed { idx, g ->
            val coverUrl = g.coverWide.ifBlank { g.coverTall }
            val coverLocal = downloadImage(coverUrl, File(imgDir, "g${idx + 1}_cover.jpg"))
            val shotsLocal = g.screenshots.take(4).mapIndexedNotNull { j, su ->
                downloadImage(su, File(imgDir, "g${idx + 1}_shot${j + 1}.jpg")).ifBlank { null }
            }
            PreviewGameEntry(
                title = g.title,
                url = g.url,
                developer = g.developer,
                description = g.description.ifBlank { "暂无官方中文简介，可前往 Epic 商店查看详情。" },
                originalPrice = g.originalPrice,
                start = g.start,
                end = g.end,
                platforms = g.platforms,
                coverUrl = coverUrl,
                coverLocal = coverLocal,
                screenshotsUrl = g.screenshots.take(4),
                screenshotsLocal = shotsLocal,
                isUpcoming = g.isUpcoming
            )
        }

        val title = customTitle ?: run {
            val prefix = when (mode) {
                "claim" -> "领取报告"
                "spotlight" -> "本周限免预览"
                "single" -> "游戏介绍"
                else -> "游戏预览"
            }
            val names = entries.take(2).joinToString("、") { it.title }
            if (names.isNotBlank()) "$prefix：$names" else prefix
        }

        val htmlFile = File(batchDir, "index.html")
        val mdFile = File(batchDir, "report.md")
        val metaFile = File(batchDir, "meta.json")

        htmlFile.writeText(renderHtml(title, createdAt, mode, entries, results), Charsets.UTF_8)
        mdFile.writeText(renderMarkdown(title, createdAt, entries, results), Charsets.UTF_8)

        val record = PreviewBatchRecord(
            batchId = batchId,
            createdAt = createdAt,
            mode = mode,
            title = title,
            folderPath = batchDir.absolutePath,
            htmlPath = htmlFile.absolutePath,
            mdPath = mdFile.absolutePath,
            games = entries,
            results = results
        )
        metaFile.writeText(json.encodeToString(record), Charsets.UTF_8)
        record
    }

    fun listRecords(context: Context): List<PreviewBatchRecord> {
        val root = previewsRoot(context)
        return root.listFiles()
            ?.filter { it.isDirectory }
            ?.sortedByDescending { it.name }
            ?.mapNotNull { dir ->
                val meta = File(dir, "meta.json")
                if (!meta.exists()) null
                else runCatching { json.decodeFromString<PreviewBatchRecord>(meta.readText(Charsets.UTF_8)) }.getOrNull()
            }.orEmpty()
    }

    private fun downloadImage(url: String, dst: File): String {
        if (url.isBlank()) return ""
        return runCatching {
            val req = Request.Builder().url(url).get().build()
            EpicAuth.httpClient.newCall(req).execute().use { resp ->
                if (!resp.isSuccessful) return@use ""
                val bytes = resp.body?.bytes() ?: return@use ""
                dst.writeBytes(bytes)
                "images/${dst.name}"
            }
        }.getOrDefault("")
    }

    private fun esc(s: String): String = s
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace("\"", "&quot;")

    private fun renderMarkdown(
        title: String,
        createdAt: String,
        games: List<PreviewGameEntry>,
        results: List<ClaimAccountResult>
    ): String = buildString {
        appendLine("# $title")
        appendLine()
        appendLine("- **生成时间**：$createdAt")
        appendLine("- **游戏数量**：${games.size} 款")
        appendLine()
        if (results.isNotEmpty()) {
            appendLine("## 账号领取汇总")
            appendLine()
            appendLine("| 账号 | 状态 | 本次入库 | 已在库 | 说明 |")
            appendLine("| --- | --- | --- | --- | --- |")
            results.forEach { r ->
                val st = if (r.ok) "成功" else "失败"
                appendLine("| ${r.alias} | $st | ${r.claimed.joinToString("、").ifBlank { "-" }} | ${r.owned.joinToString("、").ifBlank { "-" }} | ${r.detail} |")
            }
            appendLine()
        }
        appendLine("## 游戏介绍与预览")
        appendLine()
        games.forEachIndexed { i, g ->
            appendLine("### ${i + 1}. ${g.title}")
            if (g.coverLocal.isNotBlank()) appendLine("\n![${g.title}](${g.coverLocal})\n")
            if (g.developer.isNotBlank()) appendLine("- **开发/发行**：${g.developer}")
            if (g.originalPrice.isNotBlank()) appendLine("- **原价**：~~${g.originalPrice}~~ → **免费**")
            if (g.start.isNotBlank() || g.end.isNotBlank()) appendLine("- **限免窗口**：${g.start} ~ ${g.end}")
            appendLine("\n${g.description}\n")
            if (g.url.isNotBlank()) appendLine("- Epic 商店：[${g.url}](${g.url})\n")
        }
    }

    private fun renderHtml(
        title: String,
        createdAt: String,
        mode: String,
        games: List<PreviewGameEntry>,
        results: List<ClaimAccountResult>
    ): String {
        val resultHtml = if (results.isEmpty()) "" else buildString {
            append("<section class='panel'><h2>账号领取结果</h2>")
            results.forEach { r ->
                val cls = if (r.ok) "ok" else "err"
                append("<div class='res-row'><span class='pill $cls'>${if (r.ok) "成功" else "失败"}</span> ")
                append("<b>${esc(r.alias)}</b> · ${esc(r.detail)}")
                if (r.claimed.isNotEmpty()) append(" <span class='ok-txt'>新入库：${esc(r.claimed.joinToString("、"))}</span>")
                append("</div>")
            }
            append("</section>")
        }

        val cards = games.joinToString("\n") { g ->
            val imgSrc = g.coverLocal.ifBlank { g.coverUrl }
            val coverTag = if (imgSrc.isNotBlank()) "<img class='cover' src='${esc(imgSrc)}' alt='${esc(g.title)}'>" else ""
            val shots = (g.screenshotsLocal.ifEmpty { g.screenshotsUrl }).joinToString("") { s ->
                "<img class='shot' src='${esc(s)}' alt='preview'>"
            }
            val gallery = if (shots.isNotBlank()) "<div class='gallery'>$shots</div>" else ""
            val price = if (g.originalPrice.isNotBlank()) "<span class='price'><s>${esc(g.originalPrice)}</s> <b>免费</b></span>" else ""
            val btn = if (g.url.isNotBlank()) "<a class='btn' href='${esc(g.url)}'>前往 Epic 商店 ↗</a>" else ""
            """
            <article class="card">
              $coverTag
              <div class="body">
                <h3>${esc(g.title)}</h3>
                <div class="meta">${esc(g.developer)} $price</div>
                ${if (g.start.isNotBlank() || g.end.isNotBlank()) "<div class='meta'>限免：${esc(g.start)} ~ ${esc(g.end)}</div>" else ""}
                <p class="desc">${esc(g.description)}</p>
                $gallery
                $btn
              </div>
            </article>
            """.trimIndent()
        }

        return """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>${esc(title)}</title>
<style>
  body { margin:0; padding:16px; background:#080c12; color:#e6eef8; font-family:system-ui,sans-serif; line-height:1.6; }
  h1 { margin:0 0 6px; font-size:20px; }
  .sub { color:#94a6ba; font-size:12px; margin-bottom:16px; }
  .panel, .card { background:#0f1520; border:1px solid #263241; border-radius:14px; margin-bottom:16px; overflow:hidden; }
  .panel { padding:14px; }
  .panel h2 { margin:0 0 10px; font-size:15px; }
  .res-row { font-size:13px; padding:6px 0; border-top:1px solid #1a2433; }
  .pill { padding:2px 8px; border-radius:999px; font-size:11px; font-weight:700; }
  .pill.ok { background:#0f2e24; color:#34d399; }
  .pill.err { background:#3b141a; color:#f87171; }
  .ok-txt { color:#34d399; }
  .cover { width:100%; aspect-ratio:16/9; object-fit:cover; display:block; }
  .body { padding:14px; }
  h3 { margin:0 0 6px; font-size:17px; }
  .meta { color:#94a6ba; font-size:12px; margin-bottom:6px; }
  .price b { color:#34d399; }
  .desc { font-size:13.5px; color:#cbd5e1; white-space:pre-line; margin:10px 0 12px; }
  .gallery { display:grid; grid-template-columns:repeat(2,1fr); gap:8px; margin-bottom:12px; }
  .shot { width:100%; aspect-ratio:16/9; object-fit:cover; border-radius:8px; border:1px solid #263241; }
  .btn { display:inline-block; background:#38bdf8; color:#04131c; text-decoration:none; font-weight:700; font-size:13px; padding:8px 14px; border-radius:8px; }
</style>
</head>
<body>
  <h1>${esc(title)}</h1>
  <div class="sub">生成时间：${esc(createdAt)} · 模式：${esc(mode)} · 共 ${games.size} 款游戏</div>
  $resultHtml
  $cards
</body>
</html>"""
    }
}
