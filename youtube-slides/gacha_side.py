"""ガチャ動画の右枠（608×1080）に、1人分のボーナス情報を載せた画像を作る（2026-12-04 管理人）。
管理人は AviUtl で枠を左右2枚（frame_枠_1.png・frame_枠_2.png）に分けて置いていて、右の画像にこれを使う。
載せるもの（管理人指定）：コツイベントボーナス・基礎ボーナス合計（筋力/敏捷/技術/変化球/精神）・基礎上限・練習改革・追加枠・古書館高校のギミック貢献度。
値はキャラページと同じ計算（charpages.bonus_table）。推測で値を入れない。データが無い項目は出さない（足りない時は表示で知らせる）。
使い方： python3 youtube-slides/gacha_side.py "[サンタ]神良美砂" 出力.png [--frame 右枠の画像.png] [--side 野手|投手]
  --frame を付けないと透明背景のPNG（AviUtl で枠の上に重ねる用）。
"""
import json, re, subprocess, sys, tempfile, html as H
from pathlib import Path

HERE = Path(__file__).resolve().parent
SITE = HERE.parent
sys.path.insert(0, str(SITE))
import charpages

args = sys.argv[1:]
def opt(k):
    if k in args:
        i = args.index(k); v = args[i + 1]; del args[i:i + 2]; return v
FRAME, SIDE = opt("--frame"), opt("--side")
NAME, OUT = args[0], Path(args[1])
CHARS = {c["name"]: c for c in json.load(open(SITE.parent / "pawa-data/event-chars/chars.json"))}
c = CHARS[NAME]
b = c.get("bonus") or {}
if not SIDE:
    t = charpages.char_type(c, json.load(open(SITE / "src/chars/config.json"))["種別の判定"])
    SIDE = "投手" if t == "投手用" else "野手"
BASE = ["筋力ボーナス", "敏捷ボーナス", "技術ボーナス", "変化球ボーナス", "精神ボーナス"]
# 基礎上限・練習改革は、そのシナリオの育成（野手／投手）に関係するものだけ（make_slides.py と同じ、2026-11-30 管理人）
UP = {"野手": ["ミート上限アップ", "パワー上限アップ", "走力上限アップ", "肩力上限アップ", "守備力上限アップ", "捕球上限アップ"],
      "投手": ["球速上限アップ", "コントロール上限アップ", "スタミナ上限アップ"]}[SIDE]
KAI = {"野手": ["筋力練習改革(敏捷)", "走塁練習改革(精神)"], "投手": ["スタミナ練習改革(変化球)", "コントロール練習改革(変化球)"]}[SIDE]


def at(entry, rare, lv):
    best, val = -1, 0
    for k, v in ((entry or {}).get("表示") or {}).get(rare, {}).items():
        if best < int(k) <= lv:
            best, val = int(k), v
    return val


def base_total():
    """基礎ボーナス5つの合計を、ボーナス1つ分と同じ形（表示）にする"""
    shown = {}
    for rare in ("SR", "PSR"):
        lvs = sorted({int(k) for n in BASE for k in ((b.get(n) or {}).get("表示") or {}).get(rare, {})})
        if lvs:
            shown[rare] = {str(lv): sum(at(b.get(n), rare, lv) for n in BASE) for lv in lvs}
    return {"表示": shown, "単位": ""} if shown else None


def rows_html(items):
    return re.search(r"<tbody>(.*)</tbody>", charpages.bonus_table(items, ""), re.S).group(1)


def section(title, body):
    return f'<div class="sec"><h3>{title}</h3><table>{body}</table></div>' if body.strip() else ""


missing = []
top = []
if "コツイベントボーナス" in b:
    top.append(("コツボナ", b["コツイベントボーナス"]))
else:
    missing.append("コツイベントボーナス")
bt = base_total()
if bt:
    top.append(("基礎合計", bt))
else:
    missing.append("基礎ボーナス")
ups = [(n.replace("上限アップ", ""), b[n]) for n in UP if n in b]
kai = [(n, b[n]) for n in KAI if n in b]
items = "".join(f'<tr><th>{charpages.e(it.get("種類") or "アイテム")}</th><td><b>{charpages.e(it["名前"])}</b></td></tr>'
                for it in c.get("アイテム") or [] if it.get("名前"))

# 古書館高校のギミック貢献度（tools/success_exp_ranking.py と同じ式）
KOTSU = [(120, 0.0), (140, 1.8), (150, 3.0), (160, 4.3), (175, 7.1), (200, 9.8), (250, 17.0), (260, 17.9)]
def kh(x):
    if x <= KOTSU[0][0]:
        return 0.0
    for (a, ya), (bb, yb) in zip(KOTSU, KOTSU[1:]):
        if x <= bb:
            return ya + (yb - ya) * (x - a) / (bb - a)
    raise SystemExit(f"コツイベントボーナス {x}% は測った範囲外です")
gx = ""
if not missing:
    sc = lambda v: ("+" if v >= 0 else "−") + f"{abs(round(v, 1)):.1f}%"
    td = lambda v: f'<td{" class=neg" if round(v, 1) < 0 else ""}>{sc(v)}</td>'
    for lab, rare, lv in (("PSR50", "PSR", 50), ("SR45", "SR", 45), ("SR35", "SR", 35)):
        ki = sum(at(b.get(k), rare, lv) for k in BASE)
        ko = at(b.get("コツイベントボーナス"), rare, lv)
        gx += f"<tr><th>{lab}</th>{td(((max(ko, 125) - 150) * 0.81 + (max(ki, 19) - 23) * 2.95) / 6)}{td(max(0, ki - 19) * 0.51 + kh(ko))}</tr>"
    gx = ('<div class="sec gx"><h3>古書館高校 ギミック貢献度</h3><table><thead><tr><th></th><th>デッキに入れる<br>だけで付く分</th><th>練習に<br>来た時の分</th></tr></thead>'
          f"<tbody>{gx}</tbody></table></div>")

nick = f'<small>[{charpages.e(c["二つ名"])}]</small>' if c.get("二つ名") else ""
body = (f'<div class="nm">{nick}{charpages.e(c["苗字"] + (c["名前"] or ""))}</div>'
        + section("コツボナ・基礎ボーナス", rows_html(top) if top else "")
        + section("基礎上限", rows_html(ups) if ups else "")
        + section("練習改革", rows_html(kai) if kai else "")
        + section("追加枠", items) + gx)
if missing:
    print("データが無いので出していない：", "・".join(missing), "（古書館の貢献度も出せない）")

RUIKA = Path("/mnt/project-files/youtube-slides/fonts/RUIKA-09.TTF")
FACE = f"@font-face{{font-family:'Ruika09';src:url('{RUIKA.as_uri()}')}}" if RUIKA.exists() else ""
CSS = FACE + """
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:608px;height:1080px;overflow:hidden;background:transparent;font-family:'Ruika09','M PLUS 1p',sans-serif;font-synthesis:none;color:#14233a}   /* 太字の自動合成を止める（つぶれ防止、2026-12-04 管理人） */
.p{position:absolute;left:34px;top:24px;width:552px;height:1032px;background:#fff;border-radius:8px;box-shadow:0 2px 12px rgba(0,0,0,.18);padding:22px 26px;overflow:hidden}
.z{transform-origin:0 0}
.nm{font-weight:900;font-size:44px;line-height:1.15;padding-left:18px;border-left:12px solid #2e7d32;margin-bottom:10px;white-space:nowrap}
.nm small{display:block;font-size:.55em;color:#555}
.sec{margin-top:12px}
.sec+.sec:not(.gx){padding-top:12px;border-top:2px solid #c9d3e3}   /* 項目の境目に薄い線（2026-12-04 管理人） */
.sec h3{font-weight:900;font-size:28px;padding-left:14px;border-left:9px solid #1a5fd0;margin-bottom:4px}
table{width:100%;border-collapse:collapse}
tr{border-top:2px solid #e3e6ea}tr:first-child{border-top:0}
th{text-align:left;font-weight:800;font-size:28px;color:#33415c;padding:8px 8px 8px 0;vertical-align:top;white-space:nowrap;width:1%}
td{font-weight:900;font-size:36px;padding:4px 0 4px 14px;vertical-align:top;line-height:1.2;white-space:nowrap}
td .awk{font-size:.6em;font-weight:800;color:#555;margin-left:4px}
td .step{display:block;color:#d62828;font-size:.88em}
td .step small{font-size:.6em;font-weight:800;margin-left:2px}
.gx{margin-top:16px;padding-top:12px;border-top:4px solid #33415c}
.gx th,.gx td{font-size:28px;padding:6px 4px;text-align:center;width:auto}
.gx thead th{background:#33415c;color:#fff;font-size:20px;line-height:1.2}
.gx td{color:#1a5fd0}.gx td.neg{color:#d62828}
"""
FIT = """<script>window.fit=()=>{const p=document.querySelector('.p'),z=document.querySelector('.z');
let s=1.6;const W=p.clientWidth-52,Hh=p.clientHeight-44;
for(;s>0.5;s-=0.02){z.style.transform=`scale(${s})`;z.style.width=(W/s)+'px';if(z.scrollHeight*s<=Hh&&z.scrollWidth*s<=W+1)break}}</script>"""
doc = f'<!doctype html><html lang="ja"><head><meta charset="utf-8"><style>{CSS}</style></head><body><div class="p"><div class="z">{body}</div></div>{FIT}</body></html>'
work = Path(tempfile.mkdtemp())
(work / "s.html").write_text(doc)
(work / "s.js").write_text("""const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();
const p=await b.newPage({viewport:{width:608,height:1080},deviceScaleFactor:2});await p.goto('file://'+process.argv[2]);
await p.evaluate(async()=>{await document.fonts.ready;window.fit()});await p.screenshot({path:process.argv[3],omitBackground:true});await b.close()})()""")
tmp = work / "o.png"
subprocess.run(["node", str(work / "s.js"), str(work / "s.html"), str(tmp)], check=True, cwd="/tmp")
from PIL import Image
im = Image.open(tmp).convert("RGBA").resize((608, 1080), Image.LANCZOS)   # 2倍で描いて縮小（文字をくっきり）
if FRAME:
    fr = Image.open(FRAME).convert("RGBA")
    assert fr.size == (608, 1080), fr.size
    fr.alpha_composite(im)
    im = fr.convert("RGB")
OUT.parent.mkdir(parents=True, exist_ok=True)
im.save(OUT)
print("できあがり:", OUT)
