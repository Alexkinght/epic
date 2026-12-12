# Epic 免费游戏领取 v2.0.0（GitHub 云端一键自动出 `.exe` 与 `.apk` 安装包）

无需在自己电脑安装任何编程环境，只需 3 分钟把本仓库上传到 GitHub，即可免费自动编译下载：
- **Windows 安装程序**：`Epic免费游戏领取-安装程序-2.0.0.exe`
- **Windows 绿色免安装版**：`Epic免费游戏领取-Windows绿色版-2.0.0.zip`
- **Android 手机安装包**：`Epic免费游戏领取-Android-2.0.0.apk`

## 操作步骤（全程网页点几下即可）

1. 登录 [GitHub](https://github.com)（没有账号可免费注册），点击右上角 **+** → **New repository**，仓库名随便填（例如 `epic-claimer`），点 **Create repository**。
2. 在新建仓库页面，点击蓝字 **uploading an existing file**（或用 GitHub Desktop / `git push`）。
3. **先解压本压缩包**，把里面的 **`.github`、`desktop`、`android`、`README.md`、`.gitignore`** 全部拖进网页上传（注意：如果网页拖拽没带出隐藏文件夹 `.github`，请用 Git 命令行或 GitHub Desktop 推送，或者在 GitHub 网页手动新建文件 `.github/workflows/build.yml` 并把压缩包里的同名文件内容粘进去）。
4. 点击页面底部的 **Commit changes** 提交。
5. 点击仓库顶部的 **Actions** 标签页，等待 3～5 分钟左右（看到两个绿色对勾 ✔ 即构建完成）。
6. 点进这次运行记录，拉到最底部 **Artifacts** 区域，直接点击下载：
   - `Windows安装程序-Epic免费游戏领取-2.0.0`（解压出 `.exe` 双击安装）
   - `Android安装包-Epic免费游戏领取-2.0.0`（解压出 `.apk` 传手机安装）
