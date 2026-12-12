package com.epicclaimer.android

import android.content.Intent
import android.os.Bundle
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.padding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.CardGiftcard
import androidx.compose.material.icons.filled.Description
import androidx.compose.material.icons.filled.Palette
import androidx.compose.material.icons.filled.SportsEsports
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.core.content.FileProvider
import com.epicclaimer.android.data.*
import com.epicclaimer.android.ui.*
import kotlinx.coroutines.launch
import kotlinx.serialization.json.jsonPrimitive
import java.io.File
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val store = AccountStore(applicationContext)
        setContent {
            EpicClaimerAndroidApp(store)
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun EpicClaimerAndroidApp(store: AccountStore) {
    val ctx = LocalContext.current
    val scope = rememberCoroutineScope()

    var skin by remember { mutableStateOf(AppSkin.fromKey(store.loadSkin())) }
    var activeTab by remember { mutableIntStateOf(0) }
    var accounts by remember { mutableStateOf(store.loadAccounts()) }
    var selectedLibAccountId by remember { mutableStateOf(accounts.firstOrNull()?.accountId) }
    var freeGames by remember { mutableStateOf<List<FreeGame>>(emptyList()) }
    var upcomingGames by remember { mutableStateOf<List<FreeGame>>(emptyList()) }
    var loadingSpotlight by remember { mutableStateOf(false) }
    var syncingLibrary by remember { mutableStateOf(false) }
    var previewRecords by remember { mutableStateOf(PreviewGenerator.listRecords(ctx)) }

    // 模态与全屏覆盖状态
    var showLoginWebView by remember { mutableStateOf(false) }
    var claimSession by remember { mutableStateOf<Triple<AccountRecord, String, List<FreeGame>>?>(null) }
    var viewingHtml by remember { mutableStateOf<PreviewBatchRecord?>(null) }
    var inspectingFreeGame by remember { mutableStateOf<FreeGame?>(null) }
    var inspectingLibGame by remember { mutableStateOf<LibraryItem?>(null) }
    var showSkinMenu by remember { mutableStateOf(false) }

    fun refreshSpotlight() {
        scope.launch {
            loadingSpotlight = true
            runCatching {
                freeGames = EpicApi.fetchFreeGames(upcoming = false)
                upcomingGames = EpicApi.fetchFreeGames(upcoming = true)
            }.onFailure {
                Toast.makeText(ctx, "拉取限免失败：${it.message}", Toast.LENGTH_SHORT).show()
            }
            loadingSpotlight = false
        }
    }

    fun shareFile(path: String, mime: String = "text/html") {
        val file = File(path)
        if (!file.exists()) return
        val uri = FileProvider.getUriForFile(ctx, "${ctx.packageName}.fileprovider", file)
        val intent = Intent(Intent.ACTION_SEND).apply {
            type = mime
            putExtra(Intent.EXTRA_STREAM, uri)
            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        }
        ctx.startActivity(Intent.createChooser(intent, "分享领取预览文件"))
    }

    LaunchedEffect(Unit) {
        refreshSpotlight()
    }

    EpicClaimerTheme(skin = skin) {
        when {
            showLoginWebView -> {
                EpicLoginWebViewDialog(
                    onAuthorized = { code ->
                        showLoginWebView = false
                        scope.launch {
                            runCatching {
                                val tok = EpicAuth.tokenFromAuthorizationCode(code)
                                val aid = tok["account_id"]!!.jsonPrimitive.content
                                val at = tok["access_token"]!!.jsonPrimitive.content
                                val dname = tok["displayName"]?.jsonPrimitive?.content.orEmpty()
                                val email = EpicAuth.fetchAccountEmail(at, aid)
                                val exCode = EpicAuth.makeExchangeCode(at)
                                val devTok = EpicAuth.tokenFromExchange(exCode)
                                val da = EpicAuth.createDeviceAuth(devTok["access_token"]!!.jsonPrimitive.content, aid)
                                val expSec = tok["expires_in"]?.jsonPrimitive?.content?.toLongOrNull() ?: 3600L

                                val rec = AccountRecord(
                                    accountId = aid,
                                    displayName = dname,
                                    alias = email.ifBlank { dname },
                                    email = email,
                                    deviceAuth = da,
                                    accessToken = at,
                                    tokenExpiresAtMillis = System.currentTimeMillis() + expSec * 1000L
                                )
                                accounts = store.upsertAccount(rec)
                                if (selectedLibAccountId == null) selectedLibAccountId = aid
                                Toast.makeText(ctx, "已保存永久凭据：${rec.label}", Toast.LENGTH_LONG).show()
                            }.onFailure {
                                Toast.makeText(ctx, "授权失败：${it.message}", Toast.LENGTH_LONG).show()
                            }
                        }
                    },
                    onDismiss = { showLoginWebView = false }
                )
            }

            claimSession != null -> {
                val (acc, exCode, gamesToClaim) = claimSession!!
                ClaimWebViewScreen(
                    accountAlias = acc.label,
                    exchangeCode = exCode,
                    games = gamesToClaim,
                    onFinished = { claimed, owned, skipped ->
                        claimSession = null
                        val parts = buildList {
                            if (claimed.isNotEmpty()) add("入库 ${claimed.size} 款")
                            if (owned.isNotEmpty()) add("已在库 ${owned.size} 款")
                            if (skipped.isNotEmpty()) add("跳过 ${skipped.size} 款")
                        }
                        val detail = parts.joinToString("，").ifBlank { "已完成" }
                        val nowStr = SimpleDateFormat("yyyy-MM-dd HH:mm:ss", Locale.CHINA).format(Date())
                        accounts = store.upsertAccount(acc.copy(lastClaim = nowStr, lastResult = detail))

                        scope.launch {
                            val rec = PreviewGenerator.generateBatchPreview(
                                context = ctx,
                                games = gamesToClaim,
                                results = listOf(ClaimAccountResult(acc.label, true, detail, claimed, owned, skipped)),
                                mode = "claim"
                            )
                            previewRecords = PreviewGenerator.listRecords(ctx)
                            viewingHtml = rec
                        }
                    },
                    onCancel = { claimSession = null }
                )
            }

            viewingHtml != null -> {
                val rec = viewingHtml!!
                HtmlPreviewViewerScreen(
                    title = rec.title,
                    htmlPath = rec.htmlPath,
                    onShare = { shareFile(rec.htmlPath, "text/html") },
                    onBack = { viewingHtml = null }
                )
            }

            else -> {
                Scaffold(
                    topBar = {
                        TopAppBar(
                            title = { Text("Epic 免费游戏领取 v2.0") },
                            actions = {
                                Box {
                                    IconButton(onClick = { showSkinMenu = true }) {
                                        Icon(Icons.Default.Palette, contentDescription = "切换主题")
                                    }
                                    DropdownMenu(expanded = showSkinMenu, onDismissRequest = { showSkinMenu = false }) {
                                        AppSkin.entries.forEach { s ->
                                            DropdownMenuItem(
                                                text = { Text(s.label) },
                                                onClick = {
                                                    skin = s
                                                    store.saveSkin(s.key)
                                                    showSkinMenu = false
                                                }
                                            )
                                        }
                                    }
                                }
                            }
                        )
                    },
                    bottomBar = {
                        NavigationBar {
                            NavigationBarItem(
                                selected = activeTab == 0,
                                onClick = { activeTab = 0 },
                                icon = { Icon(Icons.Default.CardGiftcard, contentDescription = null) },
                                label = { Text("领取") }
                            )
                            NavigationBarItem(
                                selected = activeTab == 1,
                                onClick = { activeTab = 1 },
                                icon = { Icon(Icons.Default.SportsEsports, contentDescription = null) },
                                label = { Text("游戏库") }
                            )
                            NavigationBarItem(
                                selected = activeTab == 2,
                                onClick = {
                                    previewRecords = PreviewGenerator.listRecords(ctx)
                                    activeTab = 2
                                },
                                icon = { Icon(Icons.Default.Description, contentDescription = null) },
                                label = { Text("预览报告") }
                            )
                        }
                    }
                ) { padding ->
                    Box(modifier = Modifier.padding(padding)) {
                        when (activeTab) {
                            0 -> AccountsAndClaimTab(
                                freeGames = freeGames,
                                upcomingGames = upcomingGames,
                                accounts = accounts,
                                loadingSpotlight = loadingSpotlight,
                                onRefreshSpotlight = { refreshSpotlight() },
                                onExportSpotlight = {
                                    val all = freeGames + upcomingGames
                                    if (all.isEmpty()) {
                                        Toast.makeText(ctx, "请先刷新获取本周限免游戏", Toast.LENGTH_SHORT).show()
                                    } else {
                                        scope.launch {
                                            val rec = PreviewGenerator.generateBatchPreview(ctx, all, mode = "spotlight")
                                            previewRecords = PreviewGenerator.listRecords(ctx)
                                            viewingHtml = rec
                                        }
                                    }
                                },
                                onAddAccount = { showLoginWebView = true },
                                onClaimForAccount = { acc ->
                                    if (freeGames.isEmpty()) {
                                        Toast.makeText(ctx, "当前暂无免费游戏可领", Toast.LENGTH_SHORT).show()
                                    } else {
                                        scope.launch {
                                            runCatching {
                                                val (tok, updated) = store.getValidAccessToken(acc)
                                                val ex = EpicAuth.makeExchangeCode(tok)
                                                claimSession = Triple(updated, ex, freeGames)
                                            }.onFailure {
                                                Toast.makeText(ctx, "获取免密登录码失败：${it.message}", Toast.LENGTH_LONG).show()
                                            }
                                        }
                                    }
                                },
                                onPreviewLibrary = { acc ->
                                    selectedLibAccountId = acc.accountId
                                    activeTab = 1
                                },
                                onDeleteAccount = { acc ->
                                    accounts = store.removeAccount(acc.accountId)
                                },
                                onInspectFreeGame = { inspectingFreeGame = it }
                            )

                            1 -> LibraryPreviewTab(
                                accounts = accounts,
                                selectedAccountId = selectedLibAccountId,
                                syncing = syncingLibrary,
                                onSelectAccount = { selectedLibAccountId = it.accountId },
                                onSyncLibrary = { acc ->
                                    scope.launch {
                                        syncingLibrary = true
                                        runCatching {
                                            val (items, refreshed) = EpicApi.fetchLibraryForAccount(store, acc)
                                            val nowStr = SimpleDateFormat("yyyy-MM-dd HH:mm:ss", Locale.CHINA).format(Date())
                                            accounts = store.upsertAccount(
                                                refreshed.copy(
                                                    library = items,
                                                    libraryCount = items.size,
                                                    librarySynced = nowStr
                                                )
                                            )
                                            Toast.makeText(ctx, "已同步 ${items.size} 款游戏", Toast.LENGTH_SHORT).show()
                                        }.onFailure {
                                            Toast.makeText(ctx, "同步失败：${it.message}", Toast.LENGTH_LONG).show()
                                        }
                                        syncingLibrary = false
                                    }
                                },
                                onInspectGame = { inspectingLibGame = it }
                            )

                            2 -> PreviewsHistoryTab(
                                records = previewRecords,
                                onGenerateSpotlight = {
                                    val all = freeGames + upcomingGames
                                    if (all.isNotEmpty()) {
                                        scope.launch {
                                            val rec = PreviewGenerator.generateBatchPreview(ctx, all, mode = "spotlight")
                                            previewRecords = PreviewGenerator.listRecords(ctx)
                                            viewingHtml = rec
                                        }
                                    }
                                },
                                onOpenHtml = { viewingHtml = it },
                                onShareHtml = { shareFile(it.htmlPath, "text/html") }
                            )
                        }
                    }
                }
            }
        }

        inspectingFreeGame?.let { g ->
            GameDetailBottomSheet(
                title = g.title,
                subtitle = listOfNotNull(
                    g.developer.takeIf { it.isNotBlank() },
                    g.originalPrice.takeIf { it.isNotBlank() }?.let { "原价 $it → 免费" },
                    if (g.start.isNotBlank() || g.end.isNotBlank()) "限免 ${g.start} ~ ${g.end}" else null
                ).joinToString(" · "),
                coverUrl = g.coverWide.ifBlank { g.coverTall },
                description = g.description,
                platforms = g.platforms,
                screenshots = g.screenshots,
                storeUrl = g.url,
                onExportPreview = {
                    inspectingFreeGame = null
                    scope.launch {
                        val rec = PreviewGenerator.generateBatchPreview(ctx, listOf(g), mode = "single", customTitle = "游戏介绍：${g.title}")
                        previewRecords = PreviewGenerator.listRecords(ctx)
                        viewingHtml = rec
                    }
                },
                onDismiss = { inspectingFreeGame = null }
            )
        }

        inspectingLibGame?.let { it ->
            GameDetailBottomSheet(
                title = it.displayName(false),
                subtitle = listOfNotNull(
                    it.titleEn.takeIf { en -> en.isNotBlank() && en != it.title },
                    it.developer.takeIf { d -> d.isNotBlank() },
                    it.acquired.takeIf { a -> a.isNotBlank() }?.let { a -> "入库 $a" }
                ).joinToString(" · "),
                coverUrl = it.coverWide.ifBlank { it.cover },
                description = it.description,
                platforms = it.platformBadges(),
                screenshots = it.screenshots,
                storeUrl = it.storeUrl(),
                onExportPreview = {
                    inspectingLibGame = null
                    scope.launch {
                        val fg = FreeGame(
                            title = it.displayName(false),
                            url = it.storeUrl(),
                            gameId = it.catalogItemId,
                            platforms = it.platformBadges(),
                            description = it.description,
                            developer = it.developer,
                            coverWide = it.coverWide,
                            coverTall = it.cover,
                            screenshots = it.screenshots
                        )
                        val rec = PreviewGenerator.generateBatchPreview(ctx, listOf(fg), mode = "single", customTitle = "游戏介绍：${fg.title}")
                        previewRecords = PreviewGenerator.listRecords(ctx)
                        viewingHtml = rec
                    }
                },
                onDismiss = { inspectingLibGame = null }
            )
        }
    }
}
