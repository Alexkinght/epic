package com.epicclaimer.android.data

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.async
import kotlinx.coroutines.awaitAll
import kotlinx.coroutines.coroutineScope
import kotlinx.coroutines.withContext
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.intOrNull
import kotlinx.serialization.json.jsonArray
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import okhttp3.Request

object EpicApi {
    private const val STORE = "https://store.epicgames.com"
    private const val FREE_API =
        "https://store-site-backend-static-ipv4.ak.epicgames.com/freeGamesPromotions?locale=zh-CN&country=CN&allowCountries=CN"
    private const val LIB_URL =
        "https://library-service.live.use1a.on.epicgames.com/library/api/public/items?includeMetadata=true"
    private const val CATALOG_BASE =
        "https://catalog-public-service-prod06.ol.epicgames.com/catalog/api/shared/namespace"

    private val json = Json { ignoreUnknownKeys = true }

    suspend fun fetchFreeGames(upcoming: Boolean = false): List<FreeGame> = withContext(Dispatchers.IO) {
        val req = Request.Builder()
            .url(FREE_API)
            .header("User-Agent", "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/131.0.0.0 Mobile Safari/537.36")
            .header("Accept", "application/json")
            .get()
            .build()
        EpicAuth.httpClient.newCall(req).execute().use { resp ->
            if (!resp.isSuccessful) return@withContext emptyList()
            val root = json.parseToJsonElement(resp.body?.string().orEmpty()).jsonObject
            val elements = root["data"]?.jsonObject
                ?.get("Catalog")?.jsonObject
                ?.get("searchStore")?.jsonObject
                ?.get("elements")?.jsonArray ?: return@withContext emptyList()

            val offerKey = if (upcoming) "upcomingPromotionalOffers" else "promotionalOffers"
            val result = mutableListOf<FreeGame>()

            for (elNode in elements) {
                val el = elNode.jsonObject
                val groups = el["promotions"]?.jsonObject?.get(offerKey)?.jsonArray ?: continue
                var matchedOffer: JsonObject? = null
                for (g in groups) {
                    val offers = g.jsonObject["promotionalOffers"]?.jsonArray ?: continue
                    for (off in offers) {
                        val disc = off.jsonObject["discountSetting"]?.jsonObject
                            ?.get("discountPercentage")?.jsonPrimitive?.intOrNull
                        if (disc == 0) {
                            matchedOffer = off.jsonObject
                            break
                        }
                    }
                    if (matchedOffer != null) break
                }
                if (matchedOffer == null) continue

                val slug = pickSlug(el)
                val url = if (slug.isNotBlank()) "$STORE/zh-CN/p/$slug" else "$STORE/zh-CN/free-games"
                val keyImages = el["keyImages"]?.jsonArray
                val (tall, wide, shots) = pickImages(keyImages)
                val items = el["items"]?.jsonArray
                val cid = items?.firstOrNull()?.jsonObject?.get("id")?.jsonPrimitive?.content
                    ?: el["id"]?.jsonPrimitive?.content.orEmpty()
                val price = el["price"]?.jsonObject
                    ?.get("totalPrice")?.jsonObject
                    ?.get("fmtPrice")?.jsonObject
                    ?.get("originalPrice")?.jsonPrimitive?.content.orEmpty()

                result.add(
                    FreeGame(
                        title = el["title"]?.jsonPrimitive?.content?.trim().orEmpty().ifBlank { "未命名游戏" },
                        url = url,
                        gameId = el["id"]?.jsonPrimitive?.content ?: cid,
                        start = matchedOffer["startDate"]?.jsonPrimitive?.content.orEmpty().take(16).replace("T", " "),
                        end = matchedOffer["endDate"]?.jsonPrimitive?.content.orEmpty().take(16).replace("T", " "),
                        namespace = el["namespace"]?.jsonPrimitive?.content.orEmpty(),
                        catalogItemId = cid,
                        description = el["description"]?.jsonPrimitive?.content?.trim().orEmpty(),
                        developer = el["seller"]?.jsonObject?.get("name")?.jsonPrimitive?.content.orEmpty(),
                        originalPrice = price,
                        coverWide = wide,
                        coverTall = tall,
                        screenshots = shots,
                        isUpcoming = upcoming
                    )
                )
            }
            result
        }
    }

    suspend fun fetchLibraryForAccount(
        store: AccountStore,
        account: AccountRecord
    ): Pair<List<LibraryItem>, AccountRecord> = coroutineScope {
        val (baseToken, refreshedAcc) = store.getValidAccessToken(account)
        val launcherToken = EpicAuth.tokenFromLauncherExchange(baseToken)

        val records = withContext(Dispatchers.IO) {
            val req = Request.Builder()
                .url(LIB_URL)
                .header("Authorization", "bearer $launcherToken")
                .header("User-Agent", EpicAuth.UA)
                .get()
                .build()
            EpicAuth.httpClient.newCall(req).execute().use { resp ->
                if (!resp.isSuccessful) error("拉取游戏库失败 HTTP ${resp.code}")
                val obj = json.parseToJsonElement(resp.body?.string().orEmpty()).jsonObject
                obj["records"]?.jsonArray ?: JsonArray(emptyList())
            }
        }

        val grouped = linkedMapOf<Pair<String, String>, LibraryItem>()
        for (node in records) {
            val rec = node.jsonObject
            val ns = rec["namespace"]?.jsonPrimitive?.content.orEmpty()
            val cid = rec["catalogItemId"]?.jsonPrimitive?.content.orEmpty()
            val appName = rec["appName"]?.jsonPrimitive?.content.orEmpty()
            if (ns.isBlank() || cid.isBlank()) continue
            val key = ns to cid
            val plats = rec["platform"]?.jsonArray?.map { it.jsonPrimitive.content }.orEmpty()
            val existing = grouped[key]
            if (existing == null) {
                grouped[key] = LibraryItem(
                    title = appName,
                    appName = appName,
                    namespace = ns,
                    catalogItemId = cid,
                    acquired = rec["acquisitionDate"]?.jsonPrimitive?.content.orEmpty().take(10),
                    platform = plats
                )
            } else {
                grouped[key] = existing.copy(platform = (existing.platform + plats).distinct())
            }
        }

        // 并发分批拉取 catalog 元数据（标题、开发商、介绍、封面、截图）
        val enriched = grouped.entries.chunked(6).flatMap { chunk ->
            chunk.map { (key, item) ->
                async(Dispatchers.IO) {
                    val zh = fetchCatalogItem(launcherToken, key.first, key.second, "zh-CN")
                    val en = fetchCatalogItem(launcherToken, key.first, key.second, "en-US")
                    val titleEn = en?.get("title")?.jsonPrimitive?.content?.trim().orEmpty()
                    val titleZhRaw = zh?.get("title")?.jsonPrimitive?.content?.trim().orEmpty()
                    val titleZh = cleanTitle(titleZhRaw, titleEn.ifBlank { item.appName })
                    val dev = zh?.get("developer")?.jsonPrimitive?.content?.trim()
                        ?: en?.get("developer")?.jsonPrimitive?.content?.trim().orEmpty()
                    val desc = zh?.get("longDescription")?.jsonPrimitive?.content?.trim()
                        ?: zh?.get("description")?.jsonPrimitive?.content?.trim()
                        ?: en?.get("longDescription")?.jsonPrimitive?.content?.trim()
                        ?: en?.get("description")?.jsonPrimitive?.content?.trim().orEmpty()

                    val imgs = JsonArray(
                        (zh?.get("keyImages")?.jsonArray ?: emptyList()) +
                            (en?.get("keyImages")?.jsonArray ?: emptyList())
                    )
                    val (tall, wide, shots) = pickImages(imgs)
                    val slug = (zh?.get("catalogNs") ?: en?.get("catalogNs"))
                        ?.jsonObject?.get("mappings")?.jsonArray
                        ?.firstOrNull()?.jsonObject?.get("pageSlug")?.jsonPrimitive?.content
                        ?.substringBefore("/").orEmpty()

                    item.copy(
                        title = titleZh,
                        titleEn = titleEn,
                        developer = dev,
                        description = desc,
                        cover = tall,
                        coverWide = wide,
                        screenshots = shots,
                        slug = slug
                    )
                }
            }.awaitAll()
        }.sortedBy { it.title.lowercase() }

        enriched to refreshedAcc
    }

    private fun fetchCatalogItem(token: String, ns: String, cid: String, locale: String): JsonObject? {
        val url = "$CATALOG_BASE/$ns/bulk/items?id=$cid&includeDLCDetails=true&includeMainGameDetails=true&country=CN&locale=$locale"
        val req = Request.Builder()
            .url(url)
            .header("Authorization", "bearer $token")
            .header("User-Agent", EpicAuth.UA)
            .get()
            .build()
        return runCatching {
            EpicAuth.httpClient.newCall(req).execute().use { resp ->
                if (!resp.isSuccessful) return@use null
                json.parseToJsonElement(resp.body?.string().orEmpty()).jsonObject[cid]?.jsonObject
            }
        }.getOrNull()
    }

    private fun pickSlug(el: JsonObject): String {
        val cands = mutableListOf<String>()
        el["catalogNs"]?.jsonObject?.get("mappings")?.jsonArray?.forEach {
            it.jsonObject["pageSlug"]?.jsonPrimitive?.content?.let { s -> cands.add(s) }
        }
        el["productSlug"]?.jsonPrimitive?.content?.let { cands.add(it) }
        el["urlSlug"]?.jsonPrimitive?.content?.let { cands.add(it) }
        return cands.map { it.substringBefore("/").trim() }
            .firstOrNull { it.isNotBlank() && it != "[]" && it != "null" }.orEmpty()
    }

    private fun pickImages(arr: JsonArray?): Triple<String, String, List<String>> {
        if (arr == null) return Triple("", "", emptyList())
        fun firstOf(types: List<String>): String {
            for (t in types) {
                val hit = arr.firstOrNull { it.jsonObject["type"]?.jsonPrimitive?.content == t }
                val u = hit?.jsonObject?.get("url")?.jsonPrimitive?.content
                if (!u.isNullOrBlank()) return u
            }
            return ""
        }
        val tall = firstOf(listOf("DieselGameBoxTall", "OfferImageTall", "DieselStoreFrontTall"))
        val wide = firstOf(listOf("OfferImageWide", "DieselStoreFrontWide", "DieselGameBox", "FeaturedMedia"))
        val shots = arr.mapNotNull { it.jsonObject["url"]?.jsonPrimitive?.content }.distinct().take(6)
        val fb = shots.firstOrNull().orEmpty()
        return Triple(tall.ifBlank { fb }, wide.ifBlank { fb }, shots)
    }

    private fun cleanTitle(raw: String, fallback: String): String {
        val t = raw.trim()
        if (t.startsWith("《") && t.endsWith("》")) {
            val inner = t.substring(1, t.length - 1).trim()
            return if (inner.any { it in '\u4e00'..'\u9fff' }) inner else fallback.ifBlank { inner }
        }
        return t.ifBlank { fallback }
    }
}
