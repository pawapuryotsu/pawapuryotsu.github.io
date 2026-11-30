"""古書館ランキング動画の表紙スライド（1920×1080 PNG）。昨日の「練習経験点のしくみ」の表紙（koshokan_exp_slides.py）と同じ作り（2026-11-30 管理人）。
使い方：python3 youtube-slides/koshokan_rank_cover.py [出力先フォルダ] → <出力先>/koshokan_guide/cover.png
"""
import json, re, subprocess, shutil, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEST = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "out"
src = (HERE / "koshokan_exp_slides.py").read_text(encoding="utf-8")
g = {"__file__": str(HERE / "koshokan_exp_slides.py")}
exec(src.split("def shot(")[0].replace("DEST = Path(sys.argv[1])", "DEST = Path('/tmp')"), g)   # CSS と page() だけ使う
# ロゴを大きく（2026-11-30 管理人「もう少し大きく」）
g["CSS"] += ".cover .logo{top:135px;height:470px}.cover .panel{padding-bottom:60px}.cover p{margin-top:36px}"
html = g["page"]('<h1><small>パワプロアプリ 古書館高校</small>イベキャラランキング</h1><p>11月ランキング・ギミック貢献度</p>', cls="cover")
WORK = Path(tempfile.mkdtemp())
OUT = DEST / "koshokan_guide"
OUT.mkdir(parents=True, exist_ok=True)
(WORK / "1.html").write_text(html, encoding="utf-8")
(WORK / "jobs.json").write_text(json.dumps([[str(WORK / "1.html"), str(OUT / "cover.png")]]))
subprocess.run(["node", str(HERE / "shot.js"), str(WORK / "jobs.json")], check=True)
shutil.rmtree(WORK)
print("できあがり:", OUT / "cover.png")
