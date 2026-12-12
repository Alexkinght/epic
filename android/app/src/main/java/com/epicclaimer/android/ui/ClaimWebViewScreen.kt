package com.epicclaimer.android.ui

import android.annotation.SuppressLint
import android.webkit.CookieManager
import android.webkit.WebResourceRequest
import android.webkit.WebView
import android.webkit.WebViewClient
import androidx.compose.foundation.layout.*
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView
import com.epicclaimer.android.data.EpicAuth
import com.epicclaimer.android.data.FreeGame
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive

@OptIn(ExperimentalMaterial3Api::class)
@SuppressLint("SetJavaScriptEnabled")
@Composable
fun EpicLoginWebViewDialog(
    onAuthorized: (authorizationCode: String) -> Unit,
    onDismiss: () -> Unit
) {
    var statusText by remember { mutableStateOf("请在下方登录 Epic 账号（仅需首次授权）") }
    var fetchedCode by remember { mutableStateOf(false) }

    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text("授权添加 Epic 账号") },
                navigationIcon = {
                    IconButton(onClick = onDismiss) {
                        Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = "返回")
                    }
                }
            )
        }
    ) { padding ->
        Column(modifier = Modifier.fillMaxSize().padding(padding)) {
            Surface(color = MaterialTheme.colorScheme.surfaceVariant, modifier = Modifier.fillMaxWidth()) {
                Text(
                    text = statusText,
                    style = MaterialTheme.typography.bodySmall,
                    modifier = Modifier.padding(horizontal = 16.dp, vertical = 10.dp)
                )
            }
            AndroidView(
                modifier = Modifier.fillMaxSize(),
                factory = { ctx ->
                    CookieManager.getInstance().removeAllCookies(null)
                    CookieManager.getInstance().flush()
                    WebView(ctx).apply {
                        settings.javaScriptEnabled = true
                        settings.domStorageEnabled = true
                        webViewClient = object : WebViewClient() {
                            override fun onPageFinished(view: WebView, url: String?) {
                                val u = url.orEmpty()
                                val cookies = CookieManager.getInstance().getCookie("https://www.epicgames.com").orEmpty()
                                if (!fetchedCode && cookies.contains("EPIC_SSO") && !u.contains("/id/login")) {
                                    if (!u.contains("/id/api/redirect")) {
                                        statusText = "已登录，正在换取授权码..."
                                        view.loadUrl(EpicAuth.authRedirectUrl())
                                    } else {
                                        view.evaluateJavascript("document.body.innerText") { raw ->
                                            val cleaned = raw?.trim('"')
                                                ?.replace("\\\"", "\"")
                                                ?.replace("\\n", "")
                                                .orEmpty()
                                            runCatching {
                                                val obj = Json.parseToJsonElement(cleaned).jsonObject
                                                val code = obj["authorizationCode"]?.jsonPrimitive?.content.orEmpty()
                                                if (code.isNotBlank()) {
                                                    fetchedCode = true
                                                    statusText = "授权码获取成功，正在生成永久凭据..."
                                                    onAuthorized(code)
                                                }
                                            }
                                        }
                                    }
                                }
                            }
                        }
                        loadUrl("https://www.epicgames.com/id/login")
                    }
                }
            )
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@SuppressLint("SetJavaScriptEnabled")
@Composable
fun ClaimWebViewScreen(
    accountAlias: String,
    exchangeCode: String,
    games: List<FreeGame>,
    onFinished: (claimed: List<String>, owned: List<String>, skipped: List<String>) -> Unit,
    onCancel: () -> Unit
) {
    var currentIndex by remember { mutableIntStateOf(-1) } // -1 表示正在免密登录
    var statusText by remember { mutableStateOf("正在为 $accountAlias 免密登录 Epic...") }
    val claimed = remember { mutableStateListOf<String>() }
    val owned = remember { mutableStateListOf<String>() }
    val skipped = remember { mutableStateListOf<String>() }
    var webViewRef by remember { mutableStateOf<WebView?>(null) }

    fun moveToNextGame() {
        val next = currentIndex + 1
        if (next >= games.size) {
            onFinished(claimed.toList(), owned.toList(), skipped.toList())
        } else {
            currentIndex = next
            val g = games[next]
            statusText = "正在打开 (${next + 1}/${games.size})：${g.title}"
            webViewRef?.loadUrl(g.url)
        }
    }

    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text("自动领取 · $accountAlias") },
                navigationIcon = {
                    IconButton(onClick = onCancel) {
                        Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = "关闭")
                    }
                },
                actions = {
                    if (currentIndex >= 0) {
                        TextButton(onClick = {
                            games.getOrNull(currentIndex)?.let { g ->
                                if (g.title !in claimed && g.title !in owned) claimed.add(g.title)
                            }
                            moveToNextGame()
                        }) {
                            Text("下一款")
                        }
                    }
                }
            )
        }
    ) { padding ->
        Column(modifier = Modifier.fillMaxSize().padding(padding)) {
            Surface(color = MaterialTheme.colorScheme.surfaceVariant, modifier = Modifier.fillMaxWidth()) {
                Row(
                    modifier = Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 10.dp),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.SpaceBetween
                ) {
                    Text(statusText, style = MaterialTheme.typography.bodySmall, modifier = Modifier.weight(1f))
                    Text(
                        text = "若出现验证或下单弹窗，可直接点击完成",
                        style = MaterialTheme.typography.labelSmall,
                        color = MaterialTheme.colorScheme.primary
                    )
                }
            }
            AndroidView(
                modifier = Modifier.fillMaxSize(),
                factory = { ctx ->
                    CookieManager.getInstance().removeAllCookies(null)
                    CookieManager.getInstance().flush()
                    WebView(ctx).apply {
                        webViewRef = this
                        settings.javaScriptEnabled = true
                        settings.domStorageEnabled = true
                        webViewClient = object : WebViewClient() {
                            override fun shouldOverrideUrlLoading(view: WebView?, request: WebResourceRequest?): Boolean = false

                            override fun onPageFinished(view: WebView, url: String?) {
                                val u = url.orEmpty()
                                if (currentIndex == -1 && (u.contains("store.epicgames.com") || u.contains("epicgames.com/account"))) {
                                    moveToNextGame()
                                    return
                                }
                                if (currentIndex in games.indices) {
                                    // 自动跳过年龄门并点击获取/下订单按钮
                                    val autoJs = """
                                        (function(){
                                          var btns = Array.from(document.querySelectorAll('button'));
                                          var cont = btns.find(b => /继续|Continue/i.test(b.innerText || ''));
                                          if (cont) cont.click();
                                          var buy = document.querySelector('button[class*="sidebarBuyButton"], [data-testid="purchase-cta-button"]');
                                          if (!buy) return 'NO_BTN';
                                          var txt = (buy.innerText || '').trim();
                                          if (/在库中|已在库|In Library|Owned/i.test(txt)) return 'OWNED';
                                          if (/[¥\u0024€£]/.test(txt)) return 'NOT_FREE';
                                          if (/获取|Get/i.test(txt)) { buy.click(); return 'CLICKED_GET'; }
                                          return 'BTN:' + txt;
                                        })();
                                    """.trimIndent()
                                    view.postDelayed({
                                        view.evaluateJavascript(autoJs) { res ->
                                            val clean = res?.trim('"').orEmpty()
                                            val g = games.getOrNull(currentIndex) ?: return@evaluateJavascript
                                            when (clean) {
                                                "OWNED" -> {
                                                    if (g.title !in owned) owned.add(g.title)
                                                    statusText = "已在库：${g.title}"
                                                    moveToNextGame()
                                                }
                                                "NOT_FREE" -> {
                                                    if (g.title !in skipped) skipped.add("${g.title}(非免费)")
                                                    statusText = "跳过非免费：${g.title}"
                                                    moveToNextGame()
                                                }
                                                "CLICKED_GET" -> {
                                                    statusText = "已点击获取：${g.title}，等待订单确认（或点右上角下一款）"
                                                }
                                            }
                                        }
                                    }, 2200)
                                }
                            }
                        }
                        loadUrl(EpicAuth.browserLoginUrl(exchangeCode))
                    }
                }
            )
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@SuppressLint("SetJavaScriptEnabled")
@Composable
fun HtmlPreviewViewerScreen(
    title: String,
    htmlPath: String,
    onShare: () -> Unit,
    onBack: () -> Unit
) {
    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text(title, maxLines = 1) },
                navigationIcon = {
                    IconButton(onClick = onBack) {
                        Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = "返回")
                    }
                },
                actions = {
                    TextButton(onClick = onShare) { Text("分享文件") }
                }
            )
        }
    ) { padding ->
        AndroidView(
            modifier = Modifier.fillMaxSize().padding(padding),
            factory = { ctx ->
                WebView(ctx).apply {
                    settings.javaScriptEnabled = true
                    settings.allowFileAccess = true
                    loadUrl("file://$htmlPath")
                }
            }
        )
    }
}
