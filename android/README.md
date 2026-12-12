# Epic 免费游戏领取 v2.0.0（Android 安卓原生版）

采用 **Kotlin + Jetpack Compose (Material 3) + Android Chromium WebView + OkHttp + EncryptedSharedPreferences** 构建，适配 Android 8.0 (API 26) 及以上设备。

## 核心功能

1. **现代 Material 3 界面与四套主题**
   - 底部三栏导航（领取 / 游戏库 / 预览报告），支持深海蓝、暗夜紫、极曜黑、极简浅 4 套配色实时切换。
   - 首页展示**本周限免游戏速览卡片**（封面、原价、截止时间、简介），点击弹出游戏介绍与预览截图抽屉。

2. **Device Auth 永久免密 + WebView 真实浏览器领取**
   - 首次通过内置 WebView 登录 Epic 后自动创建永久 `deviceAuth` 凭据，使用 Android Keystore (`EncryptedSharedPreferences`) 加密存储。
   - 领取时自动生成一次性 `exchangeCode` 免密进入 Epic 商店页面并自动点击获取；如遇 hCaptcha 人机验证，可直接在当前页面手动点选完成。

3. **登录账户游戏库预览**
   - 一键同步已登录账号的 Epic 游戏库（中英文标题、开发商、入库日期、支持平台、游戏简介与多张预览截图）。
   - 支持实时搜索、分类筛选（全部 / 电脑 / 手游）、平台筛选（Windows / Mac / Android / iOS）与中英文名切换；点击卡片即可查看详情。

4. **每次领取的游戏介绍与离线预览文件**
   - 每次领取或导出限免后，自动在 `Android/data/com.epicclaimer.android/files/claim_previews/<时间戳>/` 生成 `index.html`、`report.md`、`meta.json` 和本地缓存图片。
   - 支持在 App 内置「预览报告」页直接打开图文 HTML 报告，或通过系统分享菜单（`FileProvider`）发送给好友或浏览器打开。

## 编译安装 APK

### 方式一：Android Studio（推荐）
1. 用 **Android Studio (Ladybug / Koala 或更新版本)** 打开本文件夹。
2. 等待 Gradle 自动同步依赖（需 JDK 17）。
3. 连接安卓手机或点击顶部菜单 `Build -> Build Bundle(s) / APK(s) -> Build APK(s)` 即可生成安装包。

### 方式二：命令行构建
在已配置 Android SDK 与 Gradle 的环境中运行：
- Windows：双击 `build_apk.bat`
- macOS / Linux：`chmod +x build_apk.sh && ./build_apk.sh`

生成的安装包位于 `app/build/outputs/apk/debug/app-debug.apk`。
