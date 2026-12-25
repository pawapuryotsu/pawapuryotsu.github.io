"""古書館ランキングの「ギミック貢献度」の計算式を、YouTube 動画用スライド1枚（1920×1080 PNG）にする（2026-11-30 管理人）。
ランキングスライドと同じデザイン。文章・式は src/ranking/parts/koshokan_gimmick.html（サイトの表の上の計算式と※注意書き）をそのまま使う。
使い方：python3 youtube-slides/gx_formula_slide.py [出力先フォルダ] → <出力先>/koshokan_guide/gx_formula.png
"""
import json, re, subprocess, shutil, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SITE = HERE.parent
DEST = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "out"
TITLE = json.load(open(SITE / "src/ranking/ranking.json"))["ranking"]["koshokan"]["title"]
part = (SITE / "src/ranking/parts/koshokan_gimmick.html").read_text(encoding="utf-8")
secs = []
for sid in ("deck", "here"):
    i = part.index(f'id="{sid}"')
    head = re.search(r">(.*?)</h3>", part[i:]).group(1)
    formula = re.search(r'<div class="xr-f">(.*?)</div>', part[i:], re.S).group(1)
    note = re.search(r'<p class="gx-note">(.*?)</p>', part[i:], re.S).group(1)
    if sid == "here":   # コツイベントボーナスを先に（「デッキに入れるだけで付く分」とそろえる。2026-12-25 管理人）
        parts = formula.split("<br>")
        if len(parts) == 3 and "基礎" in parts[1] and "コツ" in parts[2]:
            formula = parts[0] + "<br>" + parts[2].replace("＋", "", 1) + "<br>＋" + parts[1]
    secs.append((head, formula, note))
foot = re.findall(r'<p class="gx-note">(.*?)</p>', part)[-1]

RUIKA = Path("/mnt/project-files/youtube-slides/fonts/RUIKA-09.TTF")
FACE = f"@font-face{{font-family:'Ruika09';src:url('{RUIKA.as_uri()}')}}" if RUIKA.exists() else ""
FONT = '<link href="https://fonts.googleapis.com/css2?family=M+PLUS+1p:wght@500;700;800;900&display=swap" rel="stylesheet">'
CSS = FACE + """
*{box-sizing:border-box;margin:0;padding:0}
body{width:1920px;height:1080px;overflow:hidden;background:#eaeeea;font-family:'Ruika09','M PLUS 1p',sans-serif;font-synthesis:none;color:#14233a}
.title{position:absolute;left:0;right:0;top:8px;height:100px;text-align:center;font-weight:900;font-size:76px;line-height:100px;letter-spacing:2px;white-space:nowrap}
.panel{position:absolute;left:20px;top:118px;width:1880px;height:942px;background:#fff;border-radius:6px;box-shadow:0 2px 10px rgba(0,0,0,.08);padding:34px 44px;overflow:hidden;display:flex;flex-direction:column;font-size:var(--fs)}
.panel h2{font-weight:900;font-size:1.35em;line-height:1.2;padding-left:22px;border-left:14px solid #2e7d32;margin-bottom:.5em;white-space:nowrap}
.cols{display:flex;gap:40px;flex:1}
.col{flex:1;display:flex;flex-direction:column}
.col h3{font-weight:900;font-size:1.05em;padding-left:16px;border-left:10px solid #1a5fd0;margin-bottom:.4em;white-space:nowrap}
.f{border:4px solid #1a5fd0;border-radius:14px;padding:.4em .6em;font-weight:900;line-height:1.5}
.f b{color:#1a5fd0}.f small{font-size:.62em;color:#555;font-weight:800}
.note{margin-top:.6em;font-size:.62em;font-weight:800;line-height:1.5;color:#33415c}
.foot{margin-top:.5em;font-size:.62em;font-weight:800;color:#33415c}
"""
FIT_JS = """<script>window.fit=()=>{const pn=document.querySelector('.panel');let f=90;pn.style.setProperty('--fs',f+'px');
while((pn.scrollHeight>pn.clientHeight+1||pn.scrollWidth>pn.clientWidth+1||[...pn.querySelectorAll('h2,h3')].some(h=>h.scrollWidth>h.clientWidth))&&f>24){f-=1;pn.style.setProperty('--fs',f+'px')}};</script>"""
cols = "".join(f'<div class="col"><h3>{h}</h3><div class="f">{fm}</div><p class="note">{nt}</p></div>' for h, fm, nt in secs)
html = (f'<!doctype html><html><head><meta charset="utf-8">{FONT}<style>{CSS}</style>{FIT_JS}</head><body>'
        f'<div class="title">{TITLE}</div><div class="panel"><h2>ギミック貢献度の計算式</h2><div class="cols">{cols}</div><p class="foot">{foot}</p></div></body></html>')
WORK = Path(tempfile.mkdtemp())
OUT = DEST / "koshokan_guide"
OUT.mkdir(parents=True, exist_ok=True)
(WORK / "1.html").write_text(html)
(WORK / "jobs.json").write_text(json.dumps([[str(WORK / "1.html"), str(OUT / "gx_formula.png")]]))
subprocess.run(["node", str(HERE / "shot.js"), str(WORK / "jobs.json")], check=True)
shutil.rmtree(WORK)
print("できあがり:", OUT / "gx_formula.png")
