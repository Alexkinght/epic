"""每次领取的游戏介绍与本地预览文件生成模块。

每次执行领取 / 预演 / 手动导出限免预览时，在 data/claim_previews/<时间戳>/ 生成：
  - index.html  精美暗色可视化领取报告与游戏预览页（含点击大图灯箱，支持离线查看）
  - report.md   Markdown 格式的游戏介绍与领取汇总
  - meta.json   结构化元数据（供软件「领取介绍与预览」页签直接浏览）
  - images/     本地缓存的封面与预览截图
"""

from __future__ import annotations

import html
import json
import re
import shutil
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from . import covers, store


def previews_root() -> Path:
    d = store.DATA_DIR / "claim_previews"
    d.mkdir(parents=True, exist_ok=True)
    return d


@dataclass
class PreviewGameInfo:
    title: str
    url: str = ""
    developer: str = ""
    description: str = ""
    original_price: str = ""
    start: str = ""
    end: str = ""
    platforms: list[str] = field(default_factory=list)
    cover_url: str = ""
    cover_local: str = ""
    screenshots_url: list[str] = field(default_factory=list)
    screenshots_local: list[str] = field(default_factory=list)
    is_upcoming: bool = False


@dataclass
class PreviewRecord:
    batch_id: str
    created_at: str
    mode: str  # "claim" | "dryrun" | "spotlight" | "single"
    title: str
    folder: str
    html_path: str
    md_path: str
    games: list[dict] = field(default_factory=list)
    results: list[dict] = field(default_factory=list)

    @classmethod
    def from_meta(cls, meta_path: Path) -> "PreviewRecord | None":
        try:
            d = json.loads(meta_path.read_text(encoding="utf-8"))
            folder = str(meta_path.parent)
            return cls(
                batch_id=d.get("batch_id", meta_path.parent.name),
                created_at=d.get("created_at", ""),
                mode=d.get("mode", "claim"),
                title=d.get("title", "领取预览"),
                folder=folder,
                html_path=str(meta_path.parent / "index.html"),
                md_path=str(meta_path.parent / "report.md"),
                games=d.get("games", []),
                results=d.get("results", []),
            )
        except Exception:
            return None


def _safe_slug(text: str) -> str:
    s = re.sub(r"[^\w\u4e00-\u9fff\-]+", "_", (text or "").strip())
    return s[:40].strip("_") or "game"


def _copy_image_to_batch(url: str, img_dir: Path, prefix: str, wide: bool = True) -> str:
    """下载或复用缓存图片到批次 images/ 目录，返回相对路径（失败返回空串）。"""
    if not url:
        return ""
    cached = covers.ensure_cover(url, wide=wide)
    if cached is None or not cached.exists():
        return ""
    dst = img_dir / f"{prefix}.jpg"
    try:
        shutil.copy2(cached, dst)
        return f"images/{dst.name}"
    except OSError:
        return ""


def _normalize_game(g: Any, img_dir: Path, idx: int) -> PreviewGameInfo:
    if isinstance(g, dict):
        title = g.get("title", "未命名游戏")
        url = g.get("url", "")
        dev = g.get("developer", "")
        desc = g.get("description", "")
        price = g.get("original_price", "")
        start = g.get("start", "")
        end = g.get("end", "")
        plats = g.get("platforms") or g.get("platform") or []
        cover_url = g.get("cover_wide") or g.get("cover") or g.get("cover_tall") or ""
        shots = g.get("screenshots") or []
        is_up = bool(g.get("is_upcoming", False))
    else:
        title = getattr(g, "title", "") or getattr(g, "name", lambda: "未命名游戏")()
        url = getattr(g, "url", "")
        if not url and getattr(g, "slug", ""):
            url = f"https://store.epicgames.com/zh-CN/p/{getattr(g, 'slug')}"
        dev = getattr(g, "developer", "")
        desc = getattr(g, "description", "")
        price = getattr(g, "original_price", "")
        start = getattr(g, "start", "")
        end = getattr(g, "end", "")
        plats = list(getattr(g, "platforms", None) or getattr(g, "platform", None) or [])
        cover_url = (
            getattr(g, "cover_wide", "")
            or getattr(g, "cover", "")
            or getattr(g, "cover_tall", "")
        )
        shots = list(getattr(g, "screenshots", None) or [])
        is_up = bool(getattr(g, "is_upcoming", False))

    slug = _safe_slug(title)
    cover_local = _copy_image_to_batch(cover_url, img_dir, f"{idx:02d}_{slug}_cover", wide=True)
    shots_local: list[str] = []
    for j, su in enumerate(shots[:4], 1):
        loc = _copy_image_to_batch(su, img_dir, f"{idx:02d}_{slug}_shot{j}", wide=True)
        if loc:
            shots_local.append(loc)

    return PreviewGameInfo(
        title=title,
        url=url,
        developer=dev,
        description=desc or "暂无官方中文简介，可点击下方按钮前往 Epic 商店查看详情。",
        original_price=price,
        start=start,
        end=end,
        platforms=plats,
        cover_url=cover_url,
        cover_local=cover_local,
        screenshots_url=shots[:4],
        screenshots_local=shots_local,
        is_upcoming=is_up,
    )


def _normalize_results(results: list[Any]) -> list[dict]:
    out: list[dict] = []
    for r in results or []:
        if isinstance(r, dict):
            out.append(r)
        else:
            out.append(
                {
                    "alias": getattr(r, "alias", ""),
                    "ok": bool(getattr(r, "ok", False)),
                    "detail": getattr(r, "detail", ""),
                    "claimed": list(getattr(r, "claimed", [])),
                    "owned": list(getattr(r, "owned", [])),
                    "skipped": list(getattr(r, "skipped", [])),
                }
            )
    return out


def _render_markdown(
    title: str,
    created_at: str,
    mode: str,
    games: list[PreviewGameInfo],
    results: list[dict],
) -> str:
    mode_label = {
        "claim": "正式领取",
        "dryrun": "预演检查",
        "spotlight": "限免游戏预览",
        "single": "游戏介绍预览",
    }.get(mode, mode)

    lines = [
        f"# {title}",
        "",
        f"- **生成时间**：{created_at}",
        f"- **模式**：{mode_label}",
        f"- **游戏数量**：{len(games)} 款",
        "",
    ]

    if results:
        lines.append("## 账号领取汇总")
        lines.append("")
        lines.append("| 账号 | 状态 | 本次入库 | 已在库 | 跳过 | 说明 |")
        lines.append("| --- | --- | --- | --- | --- | --- |")
        for r in results:
            st = "成功" if r.get("ok") else "失败"
            c_txt = "、".join(r.get("claimed") or []) or "-"
            o_txt = "、".join(r.get("owned") or []) or "-"
            s_txt = "、".join(r.get("skipped") or []) or "-"
            lines.append(
                f"| {r.get('alias', '-')} | {st} | {c_txt} | {o_txt} | {s_txt} | {r.get('detail', '-')} |"
            )
        lines.append("")

    lines.append("## 游戏介绍与预览")
    lines.append("")
    for idx, g in enumerate(games, 1):
        badge = "（即将免费）" if g.is_upcoming else ""
        lines.append(f"### {idx}. {g.title}{badge}")
        lines.append("")
        if g.cover_local:
            lines.append(f"![{g.title}]({g.cover_local})")
            lines.append("")
        meta_parts = []
        if g.developer:
            meta_parts.append(f"**开发/发行商**：{g.developer}")
        if g.original_price:
            meta_parts.append(f"**原价**：~~{g.original_price}~~ → **免费**")
        if g.platforms:
            meta_parts.append(f"**支持平台**：{' / '.join(g.platforms)}")
        if g.start or g.end:
            meta_parts.append(f"**限免时间**：{g.start} ~ {g.end}")
        if meta_parts:
            lines.append(" · ".join(meta_parts))
            lines.append("")
        lines.append(g.description)
        lines.append("")
        if g.url:
            lines.append(f"- Epic 商店页面：[{g.url}]({g.url})")
        if g.screenshots_local:
            lines.append("- 本地预览图：" + ", ".join(f"`{p}`" for p in g.screenshots_local))
        lines.append("")

    return "\n".join(lines)


def _render_html(
    title: str,
    created_at: str,
    mode: str,
    games: list[PreviewGameInfo],
    results: list[dict],
) -> str:
    mode_label = {
        "claim": "正式领取报告",
        "dryrun": "预演预览报告",
        "spotlight": "本周限免预览",
        "single": "单款游戏预览",
    }.get(mode, "领取预览")

    ok_cnt = sum(1 for r in results if r.get("ok"))
    fail_cnt = len(results) - ok_cnt
    claimed_total = sum(len(r.get("claimed") or []) for r in results)

    summary_html = ""
    if results:
        rows = []
        for r in results:
            ok = r.get("ok")
            pill_cls = "ok" if ok else "err"
            pill_txt = "成功" if ok else "失败"
            c_txt = html.escape("、".join(r.get("claimed") or []) or "—")
            o_txt = html.escape("、".join(r.get("owned") or []) or "—")
            rows.append(
                f"<tr>"
                f"<td><strong>{html.escape(r.get('alias', ''))}</strong></td>"
                f"<td><span class='pill {pill_cls}'>{pill_txt}</span></td>"
                f"<td>{c_txt}</td>"
                f"<td>{o_txt}</td>"
                f"<td class='dim'>{html.escape(r.get('detail', ''))}</td>"
                f"</tr>"
            )
        summary_html = f"""
        <section class="panel">
          <div class="section-head">
            <h2>账号领取结果</h2>
            <div class="kpis">
              <span class="kpi">处理账号 <b>{len(results)}</b></span>
              <span class="kpi ok">成功 <b>{ok_cnt}</b></span>
              <span class="kpi">新入库 <b>{claimed_total}</b> 次</span>
              {f"<span class='kpi err'>失败 <b>{fail_cnt}</b></span>" if fail_cnt else ""}
            </div>
          </div>
          <div class="table-wrap">
            <table>
              <thead><tr><th>账号</th><th>状态</th><th>本次入库</th><th>已在库</th><th>详情</th></tr></thead>
              <tbody>{''.join(rows)}</tbody>
            </table>
          </div>
        </section>
        """

    cards_html = []
    for g in games:
        cover_src = g.cover_local or g.cover_url
        cover_el = (
            f"<img class='hero-cover' src='{html.escape(cover_src)}' alt='{html.escape(g.title)}' onclick='openLightbox(this.src)'>"
            if cover_src
            else "<div class='hero-cover placeholder'>暂无封面图</div>"
        )
        plats_html = "".join(
            f"<span class='tag'>{html.escape(p)}</span>" for p in (g.platforms or ["Epic"])
        )
        price_html = (
            f"<span class='price'><s>{html.escape(g.original_price)}</s> <b>免费</b></span>"
            if g.original_price
            else "<span class='price'><b>限免</b></span>"
        )
        time_html = (
            f"<div class='meta-line'>限免窗口：{html.escape(g.start)} ~ {html.escape(g.end)}</div>"
            if (g.start or g.end)
            else ""
        )
        dev_html = (
            f"<div class='meta-line'>开发 / 发行：{html.escape(g.developer)}</div>"
            if g.developer
            else ""
        )
        shots = g.screenshots_local or g.screenshots_url
        gallery_html = ""
        if shots:
            thumbs = "".join(
                f"<img src='{html.escape(s)}' alt='screenshot' onclick='openLightbox(this.src)'>"
                for s in shots
            )
            gallery_html = f"<div class='gallery'>{thumbs}</div>"

        store_btn = (
            f"<a class='btn' href='{html.escape(g.url)}' target='_blank' rel='noopener'>前往 Epic 商店页面 ↗</a>"
            if g.url
            else ""
        )
        up_badge = "<span class='pill warn'>即将免费</span>" if g.is_upcoming else "<span class='pill ok'>当前限免</span>"

        cards_html.append(
            f"""
            <article class="game-card">
              <div class="game-media">{cover_el}</div>
              <div class="game-body">
                <div class="game-top">
                  <h3>{html.escape(g.title)}</h3>
                  {up_badge}
                </div>
                <div class="tags">{plats_html}{price_html}</div>
                {dev_html}
                {time_html}
                <p class="desc">{html.escape(g.description)}</p>
                {gallery_html}
                <div class="actions">{store_btn}</div>
              </div>
            </article>
            """
        )

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)} · Epic 免费游戏领取</title>
<style>
  :root {{
    --bg: #080c12; --surface: #0f1520; --surface2: #151e2c; --border: #243144;
    --text: #e6eef8; --dim: #94a6ba; --accent: #38bdf8; --ok: #34d399; --warn: #fbbf24; --err: #f87171;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; font-family: "Microsoft YaHei UI", "PingFang SC", system-ui, sans-serif;
    background: radial-gradient(circle at top right, #0e2239 0%, var(--bg) 45%);
    color: var(--text); line-height: 1.6;
  }}
  .wrap {{ max-width: 1120px; margin: 0 auto; padding: 32px 20px 64px; }}
  header {{
    display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end;
    gap: 12px; padding-bottom: 20px; border-bottom: 1px solid var(--border); margin-bottom: 26px;
  }}
  header h1 {{ margin: 0; font-size: 26px; letter-spacing: 0.4px; }}
  .sub {{ color: var(--dim); font-size: 13px; margin-top: 6px; }}
  .badge-mode {{
    background: rgba(56,189,248,0.14); color: var(--accent); border: 1px solid rgba(56,189,248,0.35);
    padding: 4px 12px; border-radius: 999px; font-size: 13px; font-weight: 600;
  }}
  .panel {{
    background: var(--surface); border: 1px solid var(--border); border-radius: 14px;
    padding: 20px; margin-bottom: 24px;
  }}
  .section-head {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 12px; margin-bottom: 14px; }}
  .section-head h2 {{ margin: 0; font-size: 17px; }}
  .kpis {{ display: flex; flex-wrap: wrap; gap: 10px; }}
  .kpi {{ background: var(--surface2); border: 1px solid var(--border); padding: 4px 10px; border-radius: 8px; font-size: 13px; color: var(--dim); }}
  .kpi b {{ color: var(--text); }}
  .kpi.ok b {{ color: var(--ok); }}
  .kpi.err b {{ color: var(--err); }}
  .table-wrap {{ overflow-x: auto; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13.5px; }}
  th, td {{ text-align: left; padding: 10px 12px; border-bottom: 1px solid var(--border); }}
  th {{ color: var(--dim); font-weight: 600; background: var(--surface2); }}
  .dim {{ color: var(--dim); }}
  .pill {{ display: inline-block; padding: 2px 10px; border-radius: 999px; font-size: 12px; font-weight: 600; }}
  .pill.ok {{ background: rgba(52,211,153,0.14); color: var(--ok); }}
  .pill.warn {{ background: rgba(251,191,36,0.16); color: var(--warn); }}
  .pill.err {{ background: rgba(248,113,113,0.16); color: var(--err); }}
  .game-card {{
    display: grid; grid-template-columns: 340px 1fr; gap: 22px;
    background: var(--surface); border: 1px solid var(--border); border-radius: 16px;
    padding: 20px; margin-bottom: 20px;
  }}
  @media (max-width: 820px) {{ .game-card {{ grid-template-columns: 1fr; }} }}
  .hero-cover {{
    width: 100%; aspect-ratio: 16/9; object-fit: cover; border-radius: 10px;
    cursor: zoom-in; background: var(--surface2); display: block;
  }}
  .hero-cover.placeholder {{ display: grid; place-items: center; color: var(--dim); }}
  .game-top {{ display: flex; justify-content: space-between; align-items: center; gap: 12px; }}
  .game-top h3 {{ margin: 0; font-size: 20px; }}
  .tags {{ display: flex; flex-wrap: wrap; align-items: center; gap: 8px; margin: 10px 0 12px; }}
  .tag {{
    background: var(--surface2); border: 1px solid var(--border); color: var(--dim);
    padding: 2px 9px; border-radius: 6px; font-size: 12px;
  }}
  .price {{ font-size: 13px; color: var(--dim); margin-left: 4px; }}
  .price b {{ color: var(--ok); font-size: 14px; }}
  .meta-line {{ font-size: 13px; color: var(--dim); margin-bottom: 4px; }}
  .desc {{ margin: 12px 0 14px; color: #cbd5e1; font-size: 14px; white-space: pre-line; }}
  .gallery {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(120px, 1fr)); gap: 8px; margin-bottom: 14px; }}
  .gallery img {{
    width: 100%; aspect-ratio: 16/9; object-fit: cover; border-radius: 8px;
    cursor: zoom-in; border: 1px solid var(--border); transition: transform .15s ease;
  }}
  .gallery img:hover {{ transform: scale(1.03); border-color: var(--accent); }}
  .btn {{
    display: inline-block; background: linear-gradient(180deg, #38bdf8, #0284c7);
    color: #04131c; font-weight: 700; text-decoration: none; font-size: 13px;
    padding: 8px 16px; border-radius: 8px;
  }}
  #lightbox {{
    position: fixed; inset: 0; background: rgba(4,8,14,0.88); display: none;
    place-items: center; z-index: 999; padding: 24px; cursor: zoom-out;
  }}
  #lightbox img {{ max-width: 94vw; max-height: 90vh; border-radius: 10px; box-shadow: 0 20px 60px rgba(0,0,0,0.6); }}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div>
      <h1>{html.escape(title)}</h1>
      <div class="sub">生成时间：{html.escape(created_at)} · 共 {len(games)} 款游戏</div>
    </div>
    <span class="badge-mode">{html.escape(mode_label)}</span>
  </header>
  {summary_html}
  <section>
    {''.join(cards_html) or '<div class="panel dim">本次没有可预览的游戏条目。</div>'}
  </section>
</div>
<div id="lightbox" onclick="this.style.display='none'"><img id="lb-img" src=""></div>
<script>
  function openLightbox(src) {{
    document.getElementById('lb-img').src = src;
    document.getElementById('lightbox').style.display = 'grid';
  }}
  document.addEventListener('keydown', e => {{
    if (e.key === 'Escape') document.getElementById('lightbox').style.display = 'none';
  }});
</script>
</body>
</html>
"""


def generate_claim_preview(
    games: list[Any],
    results: list[Any] | None = None,
    mode: str = "claim",
    title: str | None = None,
) -> PreviewRecord:
    """为一次领取 / 预演 / 限免快照生成本地 HTML + Markdown + 图片预览包。"""
    now = datetime.now()
    batch_id = now.strftime("%Y-%m-%d_%H%M%S")
    created_at = now.strftime("%Y-%m-%d %H:%M:%S")
    batch_dir = previews_root() / f"{batch_id}_{mode}"
    img_dir = batch_dir / "images"
    img_dir.mkdir(parents=True, exist_ok=True)

    norm_games = [_normalize_game(g, img_dir, i) for i, g in enumerate(games or [], 1)]
    norm_results = _normalize_results(results or [])

    if not title:
        names = "、".join(g.title for g in norm_games[:2])
        if len(norm_games) > 2:
            names += f" 等 {len(norm_games)} 款"
        prefix = {
            "claim": "领取报告",
            "dryrun": "预演报告",
            "spotlight": "本周限免预览",
            "single": "游戏介绍",
        }.get(mode, "游戏预览")
        title = f"{prefix}：{names}" if names else prefix

    md_text = _render_markdown(title, created_at, mode, norm_games, norm_results)
    html_text = _render_html(title, created_at, mode, norm_games, norm_results)

    md_path = batch_dir / "report.md"
    html_path = batch_dir / "index.html"
    meta_path = batch_dir / "meta.json"

    md_path.write_text(md_text, encoding="utf-8")
    html_path.write_text(html_text, encoding="utf-8")

    meta = {
        "batch_id": batch_dir.name,
        "created_at": created_at,
        "mode": mode,
        "title": title,
        "games": [asdict(g) for g in norm_games],
        "results": norm_results,
    }
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    return PreviewRecord(
        batch_id=batch_dir.name,
        created_at=created_at,
        mode=mode,
        title=title,
        folder=str(batch_dir),
        html_path=str(html_path),
        md_path=str(md_path),
        games=meta["games"],
        results=norm_results,
    )


def generate_single_game_preview(game: Any) -> PreviewRecord:
    """为单款游戏生成独立介绍与预览文件。"""
    g_title = (
        game.get("title", "游戏预览")
        if isinstance(game, dict)
        else (getattr(game, "title", "") or "游戏预览")
    )
    return generate_claim_preview(
        games=[game],
        results=[],
        mode="single",
        title=f"游戏介绍：{g_title}",
    )


def list_preview_records(limit: int = 50) -> list[PreviewRecord]:
    """按时间倒序列出所有历史领取预览记录。"""
    root = previews_root()
    records: list[PreviewRecord] = []
    for sub in sorted(root.iterdir(), reverse=True):
        if not sub.is_dir():
            continue
        meta = sub / "meta.json"
        if not meta.exists():
            continue
        rec = PreviewRecord.from_meta(meta)
        if rec is not None:
            records.append(rec)
        if len(records) >= limit:
            break
    return records
