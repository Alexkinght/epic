package com.epicclaimer.android.ui

import android.content.Intent
import android.net.Uri
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.grid.GridCells
import androidx.compose.foundation.lazy.grid.LazyVerticalGrid
import androidx.compose.foundation.lazy.grid.items
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import coil.compose.AsyncImage
import com.epicclaimer.android.data.*

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun GameDetailBottomSheet(
    title: String,
    subtitle: String,
    coverUrl: String,
    description: String,
    platforms: List<String>,
    screenshots: List<String>,
    storeUrl: String,
    onExportPreview: () -> Unit,
    onDismiss: () -> Unit
) {
    val ctx = LocalContext.current
    ModalBottomSheet(onDismissRequest = onDismiss) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .verticalScroll(rememberScrollState())
                .padding(horizontal = 20.dp)
                .padding(bottom = 28.dp)
        ) {
            if (coverUrl.isNotBlank()) {
                AsyncImage(
                    model = coverUrl,
                    contentDescription = title,
                    contentScale = ContentScale.Crop,
                    modifier = Modifier
                        .fillMaxWidth()
                        .height(190.dp)
                        .clip(RoundedCornerShape(14.dp))
                )
                Spacer(Modifier.height(14.dp))
            }
            Text(title, style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold)
            if (subtitle.isNotBlank()) {
                Spacer(Modifier.height(4.dp))
                Text(subtitle, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
            if (platforms.isNotEmpty()) {
                Spacer(Modifier.height(10.dp))
                Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    platforms.forEach { p ->
                        AssistChip(onClick = {}, label = { Text(p) })
                    }
                }
            }
            Spacer(Modifier.height(12.dp))
            Text("游戏介绍", style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.SemiBold)
            Spacer(Modifier.height(6.dp))
            Text(
                text = description.ifBlank { "暂无官方中文简介，可点击下方按钮前往 Epic 商店查看。" },
                style = MaterialTheme.typography.bodyMedium,
                color = MaterialTheme.colorScheme.onSurfaceVariant
            )

            if (screenshots.isNotEmpty()) {
                Spacer(Modifier.height(14.dp))
                Text("预览截图", style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.SemiBold)
                Spacer(Modifier.height(8.dp))
                LazyRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    items(screenshots.take(4)) { s ->
                        AsyncImage(
                            model = s,
                            contentDescription = null,
                            contentScale = ContentScale.Crop,
                            modifier = Modifier
                                .width(180.dp)
                                .height(102.dp)
                                .clip(RoundedCornerShape(10.dp))
                        )
                    }
                }
            }

            Spacer(Modifier.height(18.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp), modifier = Modifier.fillMaxWidth()) {
                Button(onClick = onExportPreview, modifier = Modifier.weight(1f)) {
                    Icon(Icons.Default.Description, contentDescription = null, modifier = Modifier.size(18.dp))
                    Spacer(Modifier.width(6.dp))
                    Text("生成预览文件")
                }
                if (storeUrl.isNotBlank()) {
                    OutlinedButton(
                        onClick = {
                            ctx.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(storeUrl)))
                        },
                        modifier = Modifier.weight(1f)
                    ) {
                        Text("Epic 商店 ↗")
                    }
                }
            }
        }
    }
}

@Composable
fun AccountsAndClaimTab(
    freeGames: List<FreeGame>,
    upcomingGames: List<FreeGame>,
    accounts: List<AccountRecord>,
    loadingSpotlight: Boolean,
    onRefreshSpotlight: () -> Unit,
    onExportSpotlight: () -> Unit,
    onAddAccount: () -> Unit,
    onClaimForAccount: (AccountRecord) -> Unit,
    onPreviewLibrary: (AccountRecord) -> Unit,
    onDeleteAccount: (AccountRecord) -> Unit,
    onInspectFreeGame: (FreeGame) -> Unit
) {
    LazyColumn(
        modifier = Modifier.fillMaxSize(),
        contentPadding = PaddingValues(16.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp)
    ) {
        item {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Text("本周限免速览", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                Row {
                    TextButton(onClick = onExportSpotlight) { Text("导出预览") }
                    TextButton(onClick = onRefreshSpotlight) { Text("刷新") }
                }
            }
            if (loadingSpotlight) {
                LinearProgressIndicator(modifier = Modifier.fillMaxWidth())
            }
            val combined = freeGames + upcomingGames
            if (combined.isEmpty() && !loadingSpotlight) {
                Text("暂未获取到限免游戏，点击刷新重试。", color = MaterialTheme.colorScheme.onSurfaceVariant)
            } else {
                LazyRow(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                    items(combined) { g ->
                        ElevatedCard(
                            modifier = Modifier
                                .width(248.dp)
                                .clickable { onInspectFreeGame(g) }
                        ) {
                            AsyncImage(
                                model = g.coverWide.ifBlank { g.coverTall },
                                contentDescription = g.title,
                                contentScale = ContentScale.Crop,
                                modifier = Modifier.fillMaxWidth().height(126.dp)
                            )
                            Column(modifier = Modifier.padding(12.dp)) {
                                Row(
                                    modifier = Modifier.fillMaxWidth(),
                                    horizontalArrangement = Arrangement.SpaceBetween,
                                    verticalAlignment = Alignment.CenterVertically
                                ) {
                                    Text(
                                        g.title,
                                        style = MaterialTheme.typography.titleSmall,
                                        fontWeight = FontWeight.Bold,
                                        maxLines = 1,
                                        overflow = TextOverflow.Ellipsis,
                                        modifier = Modifier.weight(1f)
                                    )
                                    Spacer(Modifier.width(6.dp))
                                    Text(
                                        if (g.isUpcoming) "即将免费" else "本周免费",
                                        style = MaterialTheme.typography.labelSmall,
                                        color = if (g.isUpcoming) MaterialTheme.colorScheme.tertiary else MaterialTheme.colorScheme.secondary
                                    )
                                }
                                Spacer(Modifier.height(4.dp))
                                Text(
                                    text = buildString {
                                        if (g.originalPrice.isNotBlank()) append("原价 ${g.originalPrice} · ")
                                        append(if (g.isUpcoming) "${g.start.take(10)} 起" else "截止 ${g.end.take(10)}")
                                    },
                                    style = MaterialTheme.typography.labelSmall,
                                    color = MaterialTheme.colorScheme.onSurfaceVariant
                                )
                                Spacer(Modifier.height(4.dp))
                                Text(
                                    g.description.ifBlank { "点击查看游戏介绍与截图预览" },
                                    style = MaterialTheme.typography.bodySmall,
                                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                                    maxLines = 2,
                                    overflow = TextOverflow.Ellipsis
                                )
                            }
                        }
                    }
                }
            }
        }

        item {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Text("已授权账号 (${accounts.size})", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                FilledTonalButton(onClick = onAddAccount) {
                    Icon(Icons.Default.Add, contentDescription = null, modifier = Modifier.size(18.dp))
                    Spacer(Modifier.width(4.dp))
                    Text("添加账号")
                }
            }
        }

        if (accounts.isEmpty()) {
            item {
                OutlinedCard(modifier = Modifier.fillMaxWidth()) {
                    Column(modifier = Modifier.padding(20.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                        Text("还没有登录的 Epic 账号", style = MaterialTheme.typography.titleSmall)
                        Spacer(Modifier.height(6.dp))
                        Text(
                            "点击右上角「添加账号」完成一次浏览器授权，即可永久免密领取并预览游戏库。",
                            style = MaterialTheme.typography.bodySmall,
                            color = MaterialTheme.colorScheme.onSurfaceVariant
                        )
                    }
                }
            }
        } else {
            items(accounts, key = { it.accountId }) { acc ->
                ElevatedCard(modifier = Modifier.fillMaxWidth()) {
                    Column(modifier = Modifier.padding(14.dp)) {
                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            horizontalArrangement = Arrangement.SpaceBetween,
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Column(modifier = Modifier.weight(1f)) {
                                Text(acc.label, style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.Bold)
                                Text(
                                    "显示名：${acc.displayName} · 游戏库 ${acc.libraryCount} 款",
                                    style = MaterialTheme.typography.bodySmall,
                                    color = MaterialTheme.colorScheme.onSurfaceVariant
                                )
                            }
                            IconButton(onClick = { onDeleteAccount(acc) }) {
                                Icon(Icons.Default.DeleteOutline, contentDescription = "删除")
                            }
                        }
                        if (acc.lastResult.isNotBlank()) {
                            Spacer(Modifier.height(4.dp))
                            Text(
                                "上次领取（${acc.lastClaim}）：${acc.lastResult}",
                                style = MaterialTheme.typography.labelSmall,
                                color = MaterialTheme.colorScheme.primary
                            )
                        }
                        Spacer(Modifier.height(10.dp))
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            Button(
                                onClick = { onClaimForAccount(acc) },
                                modifier = Modifier.weight(1f)
                            ) {
                                Text("领取本周限免")
                            }
                            OutlinedButton(
                                onClick = { onPreviewLibrary(acc) },
                                modifier = Modifier.weight(1f)
                            ) {
                                Text("预览游戏库")
                            }
                        }
                    }
                }
            }
        }
    }
}

@Composable
fun LibraryPreviewTab(
    accounts: List<AccountRecord>,
    selectedAccountId: String?,
    syncing: Boolean,
    onSelectAccount: (AccountRecord) -> Unit,
    onSyncLibrary: (AccountRecord) -> Unit,
    onInspectGame: (LibraryItem) -> Unit
) {
    val activeAcc = accounts.firstOrNull { it.accountId == selectedAccountId } ?: accounts.firstOrNull()
    var query by remember { mutableStateOf("") }
    var category by remember { mutableStateOf("all") } // all | pc | mobile
    var platFilter by remember { mutableStateOf<String?>(null) }
    var englishTitle by remember { mutableStateOf(false) }

    val visible = remember(activeAcc, query, category, platFilter, englishTitle) {
        val raw = activeAcc?.library.orEmpty()
        raw.filter { it ->
            val catOk = when {
                platFilter != null -> platFilter in it.normalizedPlatforms()
                category == "pc" -> !it.isMobileOnly()
                category == "mobile" -> it.isMobileOnly()
                else -> true
            }
            val kw = query.trim().lowercase()
            val kwOk = kw.isBlank() ||
                it.title.lowercase().contains(kw) ||
                it.titleEn.lowercase().contains(kw) ||
                it.developer.lowercase().contains(kw)
            catOk && kwOk
        }.sortedBy { it.displayName(englishTitle).lowercase() }
    }

    Column(modifier = Modifier.fillMaxSize().padding(horizontal = 14.dp, vertical = 10.dp)) {
        // 账号切换条
        if (accounts.isNotEmpty()) {
            Row(
                modifier = Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()),
                horizontalArrangement = Arrangement.spacedBy(8.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                accounts.forEach { acc ->
                    FilterChip(
                        selected = acc.accountId == activeAcc?.accountId,
                        onClick = { onSelectAccount(acc) },
                        label = { Text("${acc.label} (${acc.libraryCount})") }
                    )
                }
            }
        }

        Spacer(Modifier.height(8.dp))
        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            OutlinedTextField(
                value = query,
                onValueChange = { query = it },
                placeholder = { Text("搜索游戏名 / 开发商...") },
                singleLine = true,
                leadingIcon = { Icon(Icons.Default.Search, contentDescription = null) },
                modifier = Modifier.weight(1f)
            )
            if (activeAcc != null) {
                Button(onClick = { onSyncLibrary(activeAcc) }, enabled = !syncing) {
                    Text(if (syncing) "同步中" else "同步库")
                }
            }
        }

        if (syncing) {
            Spacer(Modifier.height(6.dp))
            LinearProgressIndicator(modifier = Modifier.fillMaxWidth())
        }

        Spacer(Modifier.height(8.dp))
        Row(
            modifier = Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()),
            horizontalArrangement = Arrangement.spacedBy(6.dp)
        ) {
            FilterChip(selected = category == "all" && platFilter == null, onClick = { category = "all"; platFilter = null }, label = { Text("全部") })
            FilterChip(selected = category == "pc" && platFilter == null, onClick = { category = "pc"; platFilter = null }, label = { Text("电脑") })
            FilterChip(selected = category == "mobile" && platFilter == null, onClick = { category = "mobile"; platFilter = null }, label = { Text("手游") })
            listOf("windows" to "Windows", "mac" to "Mac", "android" to "Android", "ios" to "iOS").forEach { (k, l) ->
                FilterChip(
                    selected = platFilter == k,
                    onClick = { platFilter = if (platFilter == k) null else k },
                    label = { Text(l) }
                )
            }
            FilterChip(selected = englishTitle, onClick = { englishTitle = !englishTitle }, label = { Text(if (englishTitle) "英文名" else "中文名") })
        }

        Spacer(Modifier.height(8.dp))
        if (activeAcc == null) {
            Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                Text("请先在「领取」页添加一个 Epic 账号", color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
        } else if (visible.isEmpty()) {
            Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                Text("暂无游戏数据，点击「同步库」拉取该账号的已拥有游戏。", color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
        } else {
            LazyVerticalGrid(
                columns = GridCells.Fixed(2),
                verticalArrangement = Arrangement.spacedBy(10.dp),
                horizontalArrangement = Arrangement.spacedBy(10.dp),
                modifier = Modifier.fillMaxSize()
            ) {
                items(visible, key = { "${it.namespace}_${it.catalogItemId}" }) { item ->
                    ElevatedCard(
                        modifier = Modifier.fillMaxWidth().clickable { onInspectGame(item) }
                    ) {
                        AsyncImage(
                            model = item.coverWide.ifBlank { item.cover },
                            contentDescription = item.displayName(englishTitle),
                            contentScale = ContentScale.Crop,
                            modifier = Modifier.fillMaxWidth().height(104.dp)
                        )
                        Column(modifier = Modifier.padding(10.dp)) {
                            Text(
                                item.displayName(englishTitle),
                                style = MaterialTheme.typography.titleSmall,
                                fontWeight = FontWeight.SemiBold,
                                maxLines = 1,
                                overflow = TextOverflow.Ellipsis
                            )
                            Text(
                                item.developer.ifBlank { item.acquired.ifBlank { "点击查看简介" } },
                                style = MaterialTheme.typography.labelSmall,
                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                                maxLines = 1,
                                overflow = TextOverflow.Ellipsis
                            )
                        }
                    }
                }
            }
        }
    }
}

@Composable
fun PreviewsHistoryTab(
    records: List<PreviewBatchRecord>,
    onGenerateSpotlight: () -> Unit,
    onOpenHtml: (PreviewBatchRecord) -> Unit,
    onShareHtml: (PreviewBatchRecord) -> Unit
) {
    LazyColumn(
        modifier = Modifier.fillMaxSize(),
        contentPadding = PaddingValues(16.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp)
    ) {
        item {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Text("领取介绍与预览报告", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                FilledTonalButton(onClick = onGenerateSpotlight) {
                    Text("生成本周预览")
                }
            }
        }
        if (records.isEmpty()) {
            item {
                OutlinedCard(modifier = Modifier.fillMaxWidth()) {
                    Column(modifier = Modifier.padding(20.dp)) {
                        Text("暂无本地预览报告", style = MaterialTheme.typography.titleSmall)
                        Spacer(Modifier.height(6.dp))
                        Text(
                            "每次领取免费游戏或点击「生成本周预览」后，会自动生成离线 HTML 报告、Markdown 介绍与本地预览图片。",
                            style = MaterialTheme.typography.bodySmall,
                            color = MaterialTheme.colorScheme.onSurfaceVariant
                        )
                    }
                }
            }
        } else {
            items(records, key = { it.batchId }) { rec ->
                ElevatedCard(modifier = Modifier.fillMaxWidth()) {
                    Column(modifier = Modifier.padding(14.dp)) {
                        Text(rec.title, style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.Bold)
                        Spacer(Modifier.height(4.dp))
                        Text(
                            "${rec.createdAt} · ${rec.games.size} 款游戏",
                            style = MaterialTheme.typography.labelSmall,
                            color = MaterialTheme.colorScheme.onSurfaceVariant
                        )
                        rec.games.take(3).forEach { g ->
                            Spacer(Modifier.height(6.dp))
                            Text(
                                "• ${g.title}：${g.description.replace("\n", " ").take(48)}",
                                style = MaterialTheme.typography.bodySmall,
                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                                maxLines = 2,
                                overflow = TextOverflow.Ellipsis
                            )
                        }
                        Spacer(Modifier.height(10.dp))
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            Button(onClick = { onOpenHtml(rec) }, modifier = Modifier.weight(1f)) {
                                Text("查看图文预览")
                            }
                            OutlinedButton(onClick = { onShareHtml(rec) }, modifier = Modifier.weight(1f)) {
                                Text("分享 HTML 报告")
                            }
                        }
                    }
                }
            }
        }
    }
}
