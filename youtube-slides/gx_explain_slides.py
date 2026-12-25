"""古書館ランキングの「ギミック貢献度」の2つの値（デッキに入れるだけで付く分・練習に来た時の分）を説明するスライド5枚（式2枚・練習画面2枚・全体1枚）（2026-12-25 管理人）。
文章・式はギミック経験点解説ページ（src/pages/success-koshokan-gimmick-detail.html）と
ランキングの計算式（src/ranking/parts/koshokan_gimmick.html）の言い方そのまま。例の数字は曙緋緒 PSR50（コツ260%・基礎30、表の +18.3%・+23.7%）。
使い方：python3 youtube-slides/gx_explain_slides.py [出力先フォルダ] → <出力先>/koshokan_guide/gx_explain_1〜5.png
"""
import json, subprocess, shutil, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SITE = HERE.parent
DEST = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "out"
TITLE = json.load(open(SITE / "src/ranking/ranking.json"))["ranking"]["koshokan"]["title"]
ICON = (SITE / "docs/img/chars/0013.png").as_uri()   # 曙緋緒
IMG = lambda n: (SITE / f"docs/img/success/koshokan_exp/{n}.jpg").as_uri()   # ギミック経験点解説ページの練習画面（同じページの説明文を使う）
RUIKA = Path("/mnt/project-files/youtube-slides/fonts/RUIKA-09.TTF")
FACE = f"@font-face{{font-family:'Ruika09';src:url('{RUIKA.as_uri()}')}}" if RUIKA.exists() else ""
CSS = FACE + """
*{box-sizing:border-box;margin:0;padding:0}
body{width:1920px;height:1080px;overflow:hidden;background:#eaeeea;font-family:'Ruika09','M PLUS 1p',sans-serif;font-synthesis:none;color:#14233a}
.title{position:absolute;left:0;right:0;top:8px;height:100px;text-align:center;font-weight:900;font-size:76px;line-height:100px;letter-spacing:2px;white-space:nowrap}
.panel{position:absolute;left:20px;top:118px;width:1880px;height:942px;background:#fff;border-radius:6px;box-shadow:0 2px 10px rgba(0,0,0,.08);padding:36px 50px;overflow:hidden;display:flex;flex-direction:column;gap:20px}
h2{font-weight:900;font-size:62px;line-height:1.2;padding-left:24px;border-left:14px solid #2e7d32;white-space:nowrap}
.lead{font-weight:800;font-size:36px;line-height:1.45}
.lead b{color:#1a5fd0}
.f{border:5px solid #1a5fd0;border-radius:16px;padding:12px 28px;font-weight:900;font-size:40px;line-height:1.45}
.f .lb{display:block;font-size:30px;color:#1a5fd0;margin-bottom:4px}
.ex{display:flex;gap:50px;align-items:center;background:#f4f7fb;border-radius:16px;padding:22px 30px}
.ex img{width:210px;height:210px;border-radius:14px}
.ex .nm{font-weight:900;font-size:44px;margin-bottom:10px}.ex .nm small{font-size:32px;color:#555;margin-left:10px}
.ex table{border-collapse:collapse;font-weight:900;font-size:46px}
.ex td{padding:4px 40px 4px 0;white-space:nowrap}.ex td.v{color:#1a5fd0;text-align:right}
.ex tr.sum td{border-top:4px solid #33415c;padding-top:8px}.ex tr.sum td.v{font-size:58px}
.note{font-weight:800;font-size:28px;line-height:1.5;color:#33415c}
.big{display:flex;align-items:center;justify-content:center;gap:16px;font-weight:900;font-size:46px;white-space:nowrap;margin-top:6px}
.box{border:6px solid;border-radius:18px;padding:12px 26px;background:#fff}
.box.a{border-color:#1a5fd0;color:#1a5fd0}.box.b{border-color:#e07b00;color:#c56200}
.two{display:flex;gap:40px;flex:1}
.two>div{flex:1;border-radius:18px;padding:34px 38px;font-weight:800;font-size:40px;line-height:1.5;display:flex;flex-direction:column;justify-content:center}
.two .a{background:#eaf1fd;border:5px solid #1a5fd0}.two .b{background:#fff3e3;border:5px solid #e07b00}
.two h3{font-weight:900;font-size:62px;margin-bottom:18px;white-space:nowrap}.two .a h3{color:#1a5fd0}.two .b h3{color:#c56200}
.two .s{display:block;font-size:34px;color:#33415c;margin-bottom:10px}
"""
def ex(rows, total):
    tr = "".join(f'<tr><td>{a}</td><td class="v">{b}</td></tr>' for a, b in rows)
    return (f'<div class="ex"><img src="{ICON}"><div><p class="nm">例：曙緋緒 PSR50<small>コツイベントボーナス260%・基礎ボーナス30</small></p>'
            f'<table>{tr}<tr class="sum"><td>合計</td><td class="v">{total}</td></tr></table></div></div>')

CSS += """
.row{display:flex;gap:34px;align-items:stretch;flex:1;min-height:0}
.shot{display:flex;flex-direction:column;align-items:center;gap:10px}
.shot img{height:100%;max-height:520px;border-radius:12px;border:4px solid #33415c;object-fit:contain}
.shot p{font-weight:900;font-size:36px;text-align:center;white-space:nowrap}
.shot p b{color:#1a5fd0}.shot p .o{color:#e07b00}
.arrow{align-self:center;font-weight:900;font-size:90px;color:#1a5fd0}
.cap{font-weight:900;font-size:40px;line-height:1.5}.cap b{color:#1a5fd0}.cap .o{color:#c56200}
.side{flex:1;min-width:440px;display:flex;flex-direction:column;gap:20px;justify-content:center}
.deck img{width:100%;border-radius:12px;border:4px solid #33415c}
.calc{background:#f4f7fb;border-radius:16px;padding:18px 26px;font-weight:900;font-size:40px;line-height:1.6}
.calc b{color:#1a5fd0}.calc .o{color:#c56200}
"""
S1 = ('<h2>ギミック貢献度とは</h2>'
      '<p class="lead">練習画面のオレンジの数字（ギミック分）は、メインデッキのキャラによって<b>何倍かに増えます</b>。</p>'
      '<div class="big">ギミック分の倍率 ＝ 1 ＋ <span class="box a">デッキ全体の分</span> ＋ <span class="box b">練習に来ているデッキキャラの分</span></div>'
      '<div class="two"><div class="a"><span class="s">デッキ全体の分のうち、<br>そのキャラ1人分</span><h3>デッキに入れるだけで付く分</h3>どの練習にも付きます。</div>'
      '<div class="b"><span class="s">練習に来ているデッキキャラの分のうち、<br>そのキャラ1人分</span><h3>練習に来た時の分</h3>そのキャラが練習に来た時に足されます。</div></div>')
S2 = ('<h2>1.デッキに入れるだけで付く分</h2>'
      '<p class="lead">デッキ全体の分（デッキ6人の平均で決まる分）のうち、そのキャラ1人分です。<b>6人分を足すと、デッキ全体の分</b>になります。どの練習にも付きます。</p>'
      '<div class="f"><span class="lb">計算式</span>（コツイベントボーナス − 150）× 0.81% ÷ 6<br>＋（基礎ボーナス − 23）× 2.95% ÷ 6</div>'
      + ex([("（260 − 150）× 0.81% ÷ 6", "+14.9%"), ("（30 − 23）× 2.95% ÷ 6", "+3.4%")], "+18.3%") +
      '<p class="note">※コツイベントボーナスは125%、基礎ボーナスは19より低いキャラは、その値（125%・19）として計算します。<br>※デッキの平均がコツイベントボーナス150%・基礎ボーナス23以下の時は、その分は付きません。</p>')
S2b = ('<h2>1.デッキに入れるだけで付く分（練習画面）</h2>'
      '<div class="row"><div class="shot"><img src="'+IMG("base")+'"><p>デッキ無し：筋力 <span class="o">2055</span></p></div>'
      '<div class="arrow">→</div><div class="shot"><img src="'+IMG("deck_none")+'"><p>デッキあり：筋力 <span class="o">3695</span></p></div>'
      '<div class="side"><div class="deck"><img src="'+IMG("deck_hen")+'"></div>'
      '<p class="cap" style="font-size:34px">コツ平均約231%・基礎平均28のデッキ<br>→ +65%＋+14%＝<b>+80%</b><br>（ギミック分が約1.80倍）</p></div></div>'
      '<div class="calc">誰もいない走塁（8冊）：筋力 2055 × 約1.80 ＝ <b>3695</b><br><small style="font-size:30px;color:#33415c">※この+80%が、デッキ6人分を足したデッキ全体の分です</small></div>')
S3 = ('<h2>2.練習に来た時の分</h2>'
      '<p class="lead">そのキャラが<b>練習に来た時に足される分</b>です。来ていない練習には付きません。</p>'
      '<div class="f"><span class="lb">計算式</span>（コツイベントボーナス − 125）× 約0.134%<br>＋（基礎ボーナス − 19）× 約0.51%</div>'
      + ex([("（260 − 125）× 約0.134%", "約+18.1%"), ("（30 − 19）× 約0.51%", "約+5.6%")], "約+23.7%") +
      '<p class="note">※コツイベントボーナス125%以下・基礎ボーナス19以下の分は0です。<br>※いるだけで付く分（1人目+0.6%など）は全員同じなので入れていません。</p>')
S3b = ('<h2>2.練習に来た時の分（練習画面）</h2>'
      '<div class="row"><div class="shot"><img src="'+IMG("deck_one")+'" style="max-height:640px"><p>曙が来ている守備（8冊・5人）</p></div>'
      '<div class="side"><p class="cap">コツ平均約231%・基礎平均28のデッキで、<b>曙（コツ260%・基礎30）</b>が練習に来ている時</p>'
      '<div class="calc">曙の分：<br>練習に来た時の分 約+23.7%<br>＋ いるだけで付く分 +0.6%<br>＝ <span class="o">約+24%</span></div>'
      '<div class="calc">ギミック分が何倍になるか：<br>誰も来ていない練習 … 約1.80倍<br>曙が来た練習 … 約1.80 ＋ 0.24 ＝ <b>約2.04倍</b></div></div></div>')
FIT = "<script>window.fit=()=>{const p=document.querySelector('.panel'),t=document.querySelector('.ex table');let f=46;t&&(t.style.fontSize=f+'px');while(t&&p.scrollHeight>p.clientHeight+1&&f>30){f-=1;t.style.fontSize=f+'px'}}</script>"
WORK = Path(tempfile.mkdtemp())
OUT = DEST / "koshokan_guide"
OUT.mkdir(parents=True, exist_ok=True)
jobs = []
for i, body in enumerate([S1, S2, S2b, S3, S3b], 1):
    (WORK / f"{i}.html").write_text(f'<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style>{FIT}</head><body>'
                                    f'<div class="title">{TITLE}</div><div class="panel">{body}</div></body></html>')
    jobs.append([str(WORK / f"{i}.html"), str(OUT / f"gx_explain_{i}.png")])
(WORK / "jobs.json").write_text(json.dumps(jobs))
subprocess.run(["node", str(HERE / "shot.js"), str(WORK / "jobs.json")], check=True)
shutil.rmtree(WORK)
print("できあがり:", *[j[1] for j in jobs])
