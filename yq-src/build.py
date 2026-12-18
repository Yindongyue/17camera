#!/usr/bin/env python3
"""《逸憩》展示站构建脚本

用法：python3 build.py
输入：《逸憩》.md（项目外，位于上级目录）
输出：public/ 下的静态站点
"""
import re
import html
import shutil
from pathlib import Path

try:
    from PIL import Image, ImageOps
except ImportError:  # 未安装 Pillow 时退化为直接复制原图
    Image = None
    ImageOps = None

BASE = Path(__file__).resolve().parent
SRC_MD = next(
    p for p in (BASE.parent / "《逸憩》.md", BASE / "《逸憩》.md") if p.exists()
)
PUBLIC = BASE / "public"
SRC = BASE / "src"

IMAGE_FILES = ["hero", "bulb", "bund", "bar", "lugu", "mountain", "er"]
IMAGE_KEYS = {name.upper(): name for name in IMAGE_FILES}
IMAGE_URLS: dict[str, str] = {}

# 真实照片放进 src/photos/，文件名用下面任一写法（扩展名支持 jpg / jpeg / png / webp）
PHOTO_ALIASES = {
    "hero": ["封面", "hero"],
    "bulb": ["序-煤油灯", "煤油灯", "bulb"],
    "bund": ["01-上海外滩", "上海外滩", "bund"],
    "bar": ["13-逸憩酒吧", "逸憩酒吧", "bar"],
    "lugu": ["27-泸沽湖", "泸沽湖", "lugu"],
    "mountain": ["47-四姑娘山", "四姑娘山", "mountain"],
    "er": ["60-急诊室", "急诊室", "er"],
}
PHOTO_EXTS = {".jpg", ".jpeg", ".png", ".webp"}


def save_resized(src: Path, dst: Path, max_side: int, ext: str, quality: int = 88) -> None:
    """按最长边等比缩放后写入目标文件；缺少 Pillow 或处理失败时复制原图。"""
    if Image is not None:
        try:
            with Image.open(src) as im:
                im = ImageOps.exif_transpose(im)
                im.thumbnail((max_side, max_side), Image.LANCZOS)
                fmt = {".jpg": "JPEG", ".jpeg": "JPEG", ".png": "PNG", ".webp": "WEBP"}.get(ext, "JPEG")
                if fmt == "JPEG" and im.mode not in ("RGB", "L"):
                    im = im.convert("RGB")
                dst.parent.mkdir(parents=True, exist_ok=True)
                kwargs = {"quality": quality, "optimize": True} if fmt in ("JPEG", "WEBP") else {"optimize": True}
                im.save(dst, fmt, **kwargs)
                return
        except Exception:
            pass
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(src.read_bytes())

# 五卷大纲
VOLUMES = [
    ("壹", "序与开端", "序 — 第 2 章", "从一只吹不灭的电灯泡讲起：网恋、奔现，两个城市之间的婚礼。"),
    ("贰", "裂痕与低谷", "第 3 — 10 章", "婚姻的失衡，离异与失业，在职场门口的最后一次转身。"),
    ("叁", "谋生与病痛", "第 11 — 20 章", "个体户的流水账：装修、开业、急诊、转让与退场。"),
    ("肆", "市井烟火", "第 21 — 39 章", "小城里的精明与仗义：合租、照相馆、茶楼，以及重逢的人。"),
    ("伍", "山河与告别", "第 40 — 60 章", "远行与归来，四姑娘山的高反，父亲最后的五个小时。"),
]

# 免费试读篇章（第几章，序记为 0）
FREE = [0, 1, 2, 13, 27, 60]

FREE_INTRO = {
    0: "一切的起点：一个两岁的孩子，和一只吹不灭的电灯泡。",
    1: "二〇〇〇年正月初四，上海虹桥。一年多的网恋，第一次见面。",
    2: "两边父母、一场婚礼、一套一百平米的婚房，日子正式开场。",
    13: "酒吧正在装修，调酒师、服务员和学妹们陆续出现。",
    27: "辞掉所有之后，他去了云南，在泸沽湖边住了三天。",
    60: "凌晨三点，救护车、担架和一场来不及告别的告别。",
}


def find_photo(key: str) -> Path:
    """优先取 src/photos/ 下的真实照片，找不到再用内置示意图。"""
    photo_dir = SRC / "photos"
    files = [p for p in photo_dir.iterdir() if p.suffix.lower() in PHOTO_EXTS] if photo_dir.exists() else []
    for exact in (True, False):
        for alias in PHOTO_ALIASES[key]:
            for p in sorted(files):
                if (p.stem == alias) if exact else p.stem.startswith(alias):
                    return p
    return SRC / "images" / f"{key}.jpg"


def build_image_url(key: str) -> str:
    return IMAGE_URLS[IMAGE_KEYS[key]]


# 相册分组：key, 页面 slug, 标题
ALBUM_DEFS = [
    ("chengdu_si", "chengdu-si", "成都 / 四姑娘山"),
    ("yiqibar", "yiqibar", "逸憩酒吧"),
    ("yunan", "yunnan", "云南"),
    ("old", "old", "老照片"),
    ("misc", "misc", "其他影像"),
]
ALBUM_TITLE = {k: t for k, _, t in ALBUM_DEFS}


def detect_album(stem: str) -> str:
    low = stem.lower()
    if "逸憩酒吧" in stem or "yiqibar" in low:
        return "yiqibar"
    for alias, key in (
        ("chengdu_si", "chengdu_si"),
        ("chengdu", "chengdu_si"),
        ("yunnan", "yunan"),
        ("yunan", "yunan"),
        ("old", "old"),
    ):
        if low.startswith(alias):
            return key
    return "misc"


def photo_caption(stem: str, album: str) -> str:
    """'chengdu_si_pics_100' -> '成都 / 四姑娘山 · 第 100 张'。"""
    title = ALBUM_TITLE[album]
    m = re.match(r"^([a-z]+(?:_[a-z]+)*?)_(?:pics?|pic|img|photo)s?_?(\d+)$", stem, re.I)
    if m:
        return f"{title} · 第 {int(m.group(2))} 张"
    m = re.match(r"^(\d+)\s*[-_－]\s*(.+)$", stem)
    if m:
        return f"第 {int(m.group(1))} 章 · {m.group(2).strip()}"
    m = re.match(r"^(.+?)[-_－](.+)$", stem)
    if m:
        return f"{m.group(1).strip()} · {m.group(2).strip()}"
    return stem


def photo_order(stem: str) -> tuple[int, str]:
    m = re.search(r"(\d+)\s*$", stem)
    return (int(m.group(1)) if m else 9999, stem)


def build_photos() -> dict[str, list[dict]]:
    """压缩照片、生成缩略图，并按相册分组返回。"""
    out = PUBLIC / "assets" / "photos"
    if out.exists():
        shutil.rmtree(out)
    (out / "thumbs").mkdir(parents=True, exist_ok=True)

    albums: dict[str, list[dict]] = {key: [] for key, _, _ in ALBUM_DEFS}
    photo_dir = SRC / "photos"
    files = sorted(
        [p for p in photo_dir.iterdir() if p.is_file() and p.suffix.lower() in PHOTO_EXTS]
    ) if photo_dir.exists() else []

    for p in files:
        album = detect_album(p.stem)
        slug_name = (re.sub(r"[^\w-]+", "", p.stem) or "photo").strip("-") or "photo"
        ext = ".jpg" if p.suffix.lower() == ".jpeg" else p.suffix.lower()

        full_path = out / f"{slug_name}{ext}"
        save_resized(p, full_path, 1920, ext, quality=90)

        thumb_path = out / "thumbs" / f"{slug_name}.jpg"
        save_resized(p, thumb_path, 760, ".jpg", quality=85)

        albums[album].append({
            "thumb": f"assets/photos/thumbs/{slug_name}.jpg",
            "full": f"assets/photos/{slug_name}{ext}",
            "caption": photo_caption(p.stem, album),
        })

    for key in albums:
        albums[key].sort(key=lambda it: photo_order(Path(it["full"]).stem))
    return albums


def flatten_photos(albums: dict[str, list[dict]]) -> list[dict]:
    seq: list[dict] = []
    for key, slug, title in ALBUM_DEFS:
        for it in albums.get(key) or []:
            seq.append({**it, "album": title})
    return seq


def render_projector(albums: dict[str, list[dict]]) -> tuple[str, str]:
    """老式幻灯片放映机：一次一张，滑动切换；下方片盒可点选。"""
    seq = flatten_photos(albums)
    if not seq:
        return '<p class="gallery-empty">照片整理中。</p>', ""
    slides, thumbs = [], []
    for i, it in enumerate(seq):
        cap = esc(it["caption"])
        slides.append(
            f'<div class="pj-slide" data-full="{it["full"]}" data-caption="{cap}">'
            f'<div class="pj-mount"><img src="{it["thumb"]}" alt="{cap}" loading="lazy" draggable="false">'
            f'<span class="pj-mount-no">{i + 1:02d}</span>'
            f'<span class="pj-mount-label">{esc(it["album"])}</span>'
            f'</div></div>'
        )
        thumbs.append(
            f'<button class="pj-thumb" type="button" aria-label="第 {i + 1} 张">'
            f'<img src="{it["thumb"]}" alt="" loading="lazy"></button>'
        )
    return "\n".join(slides), "".join(thumbs)


def render_album_links(albums: dict[str, list[dict]]) -> str:
    links = []
    for key, slug, title in ALBUM_DEFS:
        items = albums.get(key) or []
        if not items:
            continue
        links.append(
            f'<li><a href="albums/{slug}.html">{esc(title)}<span class="n">{len(items)}</span></a></li>'
        )
    return '<ul class="photo-index">' + "".join(links) + "</ul>" if links else ""


def render_album_pages(albums: dict[str, list[dict]], copy: dict[str, str]) -> None:
    out_dir = PUBLIC / "albums"
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    tpl = (SRC / "album.template.html").read_text(encoding="utf-8")
    live = [(k, s, t) for k, s, t in ALBUM_DEFS if albums.get(k)]

    for i, (key, slug, title) in enumerate(live):
        items = albums[key]
        parts = []
        for j, it in enumerate(items):
            cap = html.escape(it["caption"], quote=True)
            # 相册子页在 /albums/ 下，资源路径需要 ../ 前缀
            thumb = "../" + it["thumb"]
            full = "../" + it["full"]
            parts.append(
                f'<figure class="a-item a-{j % 6}">'
                f'<a class="a-link" href="{full}" data-full="{full}" data-caption="{cap}">'
                f'<img src="{thumb}" alt="{cap}" loading="lazy"></a>'
                f'<figcaption><span class="a-no">{j + 1:02d}</span>{cap}</figcaption></figure>'
            )
        prev_item = live[i - 1] if i > 0 else None
        next_item = live[i + 1] if i + 1 < len(live) else None
        prev_html = (
            f'<a class="pg-prev" href="{prev_item[1]}.html"><span>上一组</span>{esc(prev_item[2])}</a>'
            if prev_item else "<span></span>"
        )
        next_html = (
            f'<a class="pg-next" href="{next_item[1]}.html"><span>下一组</span>{esc(next_item[2])}</a>'
            if next_item else "<span></span>"
        )
        page = tpl
        for k, v in {
            "{{TITLE}}": esc(title),
            "{{ALBUM_DESC}}": esc(copy.get(f"ALBUM_{key.upper()}_DESC", "")),
            "{{COUNT}}": str(len(items)),
            "{{NO}}": f"{i + 1:02d}",
            "{{TOTAL_ALBUMS}}": f"{len(live):02d}",
            "{{ITEMS}}": "\n".join(parts),
            "{{PREV}}": prev_html,
            "{{NEXT}}": next_html,
        }.items():
            page = page.replace(k, v)
        (out_dir / f"{slug}.html").write_text(page, encoding="utf-8")


def parse_chapters() -> list[dict]:
    text = SRC_MD.read_text(encoding="utf-8")
    parts = re.split(r"^# ", text, flags=re.M)[1:]
    chapters = []
    for idx, part in enumerate(parts):
        lines = part.split("\n")
        raw_title = lines[0].strip()
        body = "\n".join(lines[1:])
        m = re.match(r"^(\d+)\s*(.*)$", raw_title)
        if m:
            num = int(m.group(1))
            title = m.group(2).strip()
        else:
            num = 0
            title = raw_title
        paragraphs = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()]
        chapters.append({
            "index": idx,
            "num": num,
            "title": title,
            "paragraphs": paragraphs,
            "chars": len(re.findall(r"[\u4e00-\u9fa5]", body)),
        })
    return chapters


def esc(s: str) -> str:
    return html.escape(s)


COPY_FILE = SRC / "site-copy.md"


def load_copy() -> dict[str, str]:
    """解析 src/site-copy.md：每个 `## KEY` 下的一行文字，对应模板里的 {{C_KEY}}。"""
    data: dict[str, str] = {}
    if not COPY_FILE.exists():
        return data
    key: str | None = None
    buf: list[str] = []

    def flush() -> None:
        nonlocal key, buf
        if key and (text := " ".join(x for x in buf if x).strip()):
            data[key] = text
        key, buf = None, []

    for line in COPY_FILE.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        m = re.match(r"^##\s+([A-Z0-9_]+)\s*$", s)
        if m:
            flush()
            key = m.group(1)
            continue
        if key is None or not s or s.startswith(">"):
            continue
        buf.append(s)
    flush()
    return data


def slug(ch: dict) -> str:
    return "xu" if ch["num"] == 0 else f"{ch['num']:02d}"


def label(ch: dict) -> str:
    return "序" if ch["num"] == 0 else f"第 {ch['num']} 章"


def render_toc(chapters: list[dict]) -> str:
    bands = [(0, 2), (3, 10), (11, 20), (21, 39), (40, 60)]
    out = []
    for (mark, name, span, desc), (lo, hi) in zip(VOLUMES, bands):
        items = [c for c in chapters if lo <= c["num"] <= hi]
        rows = []
        for c in items:
            free = c["num"] in FREE
            num_txt = "" if c["num"] == 0 else f"{c['num']:02d}"
            if free:
                rows.append(
                    f'<li><a class="toc-row is-free" href="chapters/{slug(c)}.html">'
                    f'<span class="toc-num">{num_txt}</span>'
                    f'<span class="toc-title">{esc(c["title"])}</span>'
                    f'<span class="toc-words">{c["chars"]:,} 字</span>'
                    f'<span class="toc-badge">试读</span></a></li>'
                )
            else:
                rows.append(
                    f'<li><div class="toc-row"><span class="toc-num">{num_txt}</span>'
                    f'<span class="toc-title">{esc(c["title"])}</span>'
                    f'<span class="toc-words">{c["chars"]:,} 字</span>'
                    f'<span class="toc-badge is-locked">正文</span></div></li>'
                )
        out.append(
            f'<details class="vol" {"open" if lo == 0 else ""}>'
            f'<summary><span class="vol-mark">{mark}</span>'
            f'<span class="vol-name">卷{mark.replace("壹", "一").replace("贰", "二").replace("叁", "三").replace("肆", "四").replace("伍", "五")}　{esc(name)}</span>'
            f'<span class="vol-span">{esc(span)}</span>'
            f'<span class="vol-desc">{esc(desc)}</span></summary>'
            f'<ol class="toc-list">{"".join(rows)}</ol></details>'
        )
    return "\n".join(out)


def render_read_cards(chapters: list[dict]) -> str:
    cards = []
    for num in FREE:
        c = chapters[num]
        cards.append(
            f'<a class="read-card" href="chapters/{slug(c)}.html">'
            f'<span class="read-card-num">{"序" if num == 0 else f"{num:02d}"}</span>'
            f'<h3>{esc(c["title"])}</h3>'
            f'<p>{esc(FREE_INTRO.get(num, ""))}</p>'
            f'<span class="read-card-meta">{c["chars"]:,} 字 · 免费全文</span></a>'
        )
    return "\n".join(cards)


def render_chapter(ch: dict, prev: dict | None, nxt: dict | None, total: int) -> str:
    tpl = (SRC / "read.template.html").read_text(encoding="utf-8")
    paras = "\n".join(f"<p>{esc(p)}</p>" for p in ch["paragraphs"])
    nav_prev = (
        f'<a class="cnav-link" href="{slug(prev)}.html"><span>上一篇</span>'
        f'{esc(prev["title"])}</a>'
        if prev else '<span class="cnav-link is-empty"></span>'
    )
    nav_next = (
        f'<a class="cnav-link is-next" href="{slug(nxt)}.html"><span>下一篇</span>'
        f'{esc(nxt["title"])}</a>'
        if nxt else '<span class="cnav-link is-empty"></span>'
    )
    out = tpl
    replacements = {
        "{{TITLE}}": esc(ch["title"]),
        "{{LABEL}}": label(ch),
        "{{CHARS}}": f'{ch["chars"]:,}',
        "{{BODY}}": paras,
        "{{PREV}}": nav_prev,
        "{{NEXT}}": nav_next,
        "{{TOTAL}}": str(total),
    }
    for k, v in replacements.items():
        out = out.replace(k, v)
    return out


def main():
    chapters = parse_chapters()
    assert len(chapters) == 61, f"章节数异常：{len(chapters)}"

    (PUBLIC / "chapters").mkdir(parents=True, exist_ok=True)
    (PUBLIC / "assets").mkdir(parents=True, exist_ok=True)

    for f in ["style.css", "site.js"]:
        (PUBLIC / "assets" / f).write_text((SRC / f).read_text(encoding="utf-8"), encoding="utf-8")

    img_out = PUBLIC / "assets" / "img"
    img_out.mkdir(parents=True, exist_ok=True)
    for name in IMAGE_FILES:
        src_img = find_photo(name)
        if not src_img.exists():
            raise SystemExit(f"缺少配图：{src_img}")
        ext = ".jpg" if src_img.suffix.lower() == ".jpeg" else src_img.suffix.lower()
        (img_out / f"{name}{ext}").write_bytes(src_img.read_bytes())
        IMAGE_URLS[name] = f"assets/img/{name}{ext}"
        for other in PHOTO_EXTS:
            stale = img_out / f"{name}{'.jpg' if other == '.jpeg' else other}"
            if stale.name != f"{name}{ext}":
                stale.unlink(missing_ok=True)
    (img_out / "wechat.png").write_bytes((SRC / "images" / "wechat.png").read_bytes())

    vid_out = PUBLIC / "assets" / "video"
    vid_out.mkdir(parents=True, exist_ok=True)
    (vid_out / "prologue.mp4").write_bytes((SRC / "video" / "prologue.mp4").read_bytes())
    (img_out / "prologue-poster.jpg").write_bytes((SRC / "video" / "prologue-poster.jpg").read_bytes())

    free_chs = [chapters[n] for n in FREE]
    for i, ch in enumerate(free_chs):
        prev = free_chs[i - 1] if i > 0 else None
        nxt = free_chs[i + 1] if i < len(free_chs) - 1 else None
        (PUBLIC / "chapters" / f"{slug(ch)}.html").write_text(
            render_chapter(ch, prev, nxt, len(free_chs)), encoding="utf-8"
        )

    albums = build_photos()

    index = (SRC / "index.template.html").read_text(encoding="utf-8")
    copy = load_copy()
    used = set(re.findall(r"\{\{C_([A-Z0-9_]+)\}\}", index))
    missing = sorted(used - copy.keys())
    if missing:
        raise SystemExit("src/site-copy.md 缺少这些字段：" + "、".join(missing))
    album_keys = {f"ALBUM_{k.upper()}_DESC" for k in ALBUM_TITLE}
    unused = sorted(set(copy) - used - album_keys)
    if unused:
        print("提示：site-copy.md 中这些字段未被使用：" + "、".join(unused))
    for k in used:
        index = index.replace("{{C_" + k + "}}", esc(copy[k]))
    index = index.replace("{{TOC}}", render_toc(chapters))
    index = index.replace("{{READ_CARDS}}", render_read_cards(chapters))
    photo_slides, photo_tray = render_projector(albums)
    index = index.replace("{{SLIDES}}", photo_slides)
    index = index.replace("{{TRAY}}", photo_tray)
    index = index.replace("{{PHOTO_INDEX}}", render_album_links(albums))
    index = index.replace("{{CHAPTER_COUNT}}", str(len(chapters)))
    index = index.replace("{{TOTAL_CHARS}}", f"{sum(c['chars'] for c in chapters):,}")
    for key in IMAGE_KEYS:
        index = index.replace("{{IMG_" + key + "}}", build_image_url(key))
    (PUBLIC / "index.html").write_text(index, encoding="utf-8")
    render_album_pages(albums, copy)

    # 供外部路由使用的简单 404
    (PUBLIC / "404.html").write_text(
        '<!doctype html><meta charset="utf-8"><title>页面未找到 · 逸憩</title>'
        '<body style="font-family:serif;background:#f6f2ea;color:#1e1b17;display:grid;'
        'place-items:center;height:100vh;margin:0"><div style="text-align:center">'
        '<h1 style="font-size:48px;margin:0 0 12px">逸憩</h1>'
        '<p style="color:#8a8175">这一页还没有写下。</p>'
        '<p><a href="/" style="color:#a2482f">返回首页</a></p></div>',
        encoding="utf-8",
    )

    print(f"built: index + {len(free_chs)} chapters, {len(chapters)} TOC entries")


if __name__ == "__main__":
    main()
