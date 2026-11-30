"""サムネイル用：Tier表のアイコンだけを詰めて並べた画像（キャラ名なし、黒背景・ランク名つき／アイコンだけの2種類）。2026-11-30 管理人
使い方：python3 youtube-slides/thumb_icons.py <ランキングのキー> [出力先フォルダ] → <キー>_thumb_tier.png（ランク名あり）・<キー>_thumb_icons.png（透明背景・アイコンだけ）
アイコンは pawa-data の event-chars/icons（PSR、無ければSR）。並びは ranking.json のまま。
"""
import json, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
SITE = HERE.parent
KEY = sys.argv[1] if len(sys.argv) > 1 else "koshokan"
DEST = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out"
ICONS = SITE.parent / "pawa-data/event-chars/icons"
CHARS = {c["name"]: c for c in json.load(open(SITE.parent / "pawa-data/event-chars/chars.json"))}
rank = json.load(open(SITE / "src/ranking/ranking.json"))["ranking"][KEY]["ランク"]
rows = [(t, [x["name"] for x in rank[t]]) for t in ("SS", "S", "A", "B", "C") if rank.get(t)]
COLORS = {"SS": "#ff7f7f", "S": "#ffbf7f", "A": "#ffdf7f", "B": "#ffff7f", "C": "#bfff7f"}   # 見本のTier表の色
RUIKA = Path("/mnt/project-files/youtube-slides/fonts/RUIKA-09.TTF")
IC, GAP, LAB = 128, 6, 150   # アイコンの大きさ・すき間・ランク名の幅


def icon(name):
    c = CHARS[name]
    base = f'{c["苗字"]}{c.get("名前") or ""}' + (f'_{c["二つ名"]}' if c.get("二つ名") else "")
    for rare in ("PSR", "SR"):
        f = ICONS / f"{base}_{rare}.png"
        if f.exists():
            return Image.open(f).convert("RGBA").resize((IC, IC), Image.LANCZOS)
    raise SystemExit(f"アイコンがありません：{name}")


maxn = max(len(n) for _, n in rows)
W = LAB + GAP + maxn * (IC + GAP)
H = len(rows) * (IC + GAP) + GAP
tier = Image.new("RGBA", (W, H), "#1b1b1b")
only = Image.new("RGBA", (maxn * (IC + GAP) - GAP, len(rows) * (IC + GAP) - GAP), (0, 0, 0, 0))
d = ImageDraw.Draw(tier)
font = ImageFont.truetype(str(RUIKA), 72) if RUIKA.exists() else ImageFont.load_default()
for i, (t, names) in enumerate(rows):
    y = GAP + i * (IC + GAP)
    d.rectangle([GAP, y, LAB, y + IC - 1], fill=COLORS[t])
    d.text(((GAP + LAB) / 2, y + IC / 2), t, fill="#1b1b1b", font=font, anchor="mm")
    for j, n in enumerate(names):
        im = icon(n)
        tier.alpha_composite(im, (LAB + GAP + j * (IC + GAP), y))
        only.alpha_composite(im, (j * (IC + GAP), i * (IC + GAP)))
DEST.mkdir(parents=True, exist_ok=True)
tier.save(DEST / f"{KEY}_thumb_tier.png", optimize=True)
only.save(DEST / f"{KEY}_thumb_icons.png", optimize=True)
print("できあがり:", DEST / f"{KEY}_thumb_tier.png", DEST / f"{KEY}_thumb_icons.png", tier.size)
