"""古書館高校「ギミック詳細検証」ページ（src/pages/success-koshokan-gimmick-detail.html）の内容を
YouTube 動画用スライド（1920×1080 PNG）にする。画像主体・文章は短く。数値はページと同じ。
使い方：python3 youtube-slides/koshokan_exp_slides.py [出力先フォルダ] → <出力先>/koshokan_exp/kexp_01.png … と order.txt
"""
import json, subprocess, shutil, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SITE = HERE.parent
DEST = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "out"
IMG = (SITE / "src/img/success/koshokan_exp").as_uri() + "/"
DECO = (HERE / "img").as_uri() + "/"  # 背景画・ロゴ（管理人提供 2026-11-29）
TITLE = "古書館高校 練習経験点のしくみ"
# 管理人がいつも動画で使うフォント「ルイカ-09」（2026-11-29 提供、リポジトリには入れない）。無ければ M PLUS 1p
RUIKA = Path("/mnt/project-files/youtube-slides/fonts/RUIKA-09.TTF")
FACE = f"@font-face{{font-family:'Ruika09';src:url('{RUIKA.as_uri()}')}}" if RUIKA.exists() else ""

FONT = '<link href="https://fonts.googleapis.com/css2?family=M+PLUS+1p:wght@500;700;800;900&display=swap" rel="stylesheet">'
CSS = FACE + """
*{box-sizing:border-box;margin:0;padding:0}
body{width:1920px;height:1080px;overflow:hidden;background:#eaeeea url("""+DECO+"""koshokan_bg_white.png) center/cover no-repeat;font-family:'Ruika09','M PLUS 1p',sans-serif;font-synthesis:none;color:#14233a}
.title{position:absolute;left:0;right:0;top:8px;height:100px;text-align:center;font-weight:900;font-size:76px;line-height:100px;letter-spacing:2px;white-space:nowrap;text-shadow:0 0 6px #fff,0 0 14px #fff,0 0 24px rgba(255,255,255,.9)}
.logo{position:absolute;left:6px;top:2px;height:146px;z-index:5;filter:drop-shadow(0 3px 6px rgba(0,0,0,.25))}
.cover .logo{left:50%;top:150px;height:330px;transform:translateX(-50%)}
.panel{position:absolute;left:100px;top:118px;width:1720px;height:942px;background:rgba(255,255,255,.9);border-radius:10px;box-shadow:0 4px 18px rgba(0,0,0,.18);padding:36px 60px;overflow:hidden;display:flex;flex-direction:column}
.panel h2{font-weight:900;font-size:60px;line-height:1.2;padding-left:26px;border-left:14px solid #2e7d32;margin-bottom:26px;white-space:nowrap}
.b{color:#1a5fd0}.o{color:#e8730c}.r{color:#d6303a}.g{color:#2e7d32}.y{color:#a87900}
.row{flex:1;display:flex;gap:50px;align-items:center;min-height:0}
.shot{height:100%;max-height:760px;display:flex;flex-direction:column;align-items:center}
.shot img{height:100%;max-height:700px;width:auto;border:3px solid #d5dbe3;border-radius:6px;display:block}
.shot .cap{font-size:42px;font-weight:900;margin-top:14px;text-align:center;line-height:1.3;white-space:nowrap}
.pts{flex:1;display:flex;flex-direction:column;gap:30px;font-size:46px;font-weight:900;line-height:1.35}
.pt{padding:22px 30px;border-radius:12px;background:#f3f6f9;border-left:12px solid #2e7d32}
.pt small{display:block;font-size:36px;font-weight:800;color:#33415c;margin-top:6px}
.big{border:6px solid #1a5fd0;border-radius:14px;padding:22px 36px;text-align:center;font-size:56px;font-weight:900;line-height:1.4}
.big small{display:block;font-size:38px;color:#33415c}
table{border-collapse:collapse;font-weight:800}
th,td{border:3px solid #d5dbe3;padding:.16em .6em;text-align:center;line-height:1.25}
thead th{background:#24324a;color:#fff;font-size:.82em}
tbody th{background:#f3f6f9;text-align:left;white-space:nowrap}
td.n{color:#bbb}
table.wide{width:100%;table-layout:auto}tr.sum>*{border-top:6px solid #1f2d45 !important}table.wide td{white-space:nowrap}
.two{flex:1;display:flex;gap:60px;justify-content:center;align-items:flex-start;min-height:0}
.two .shot img{max-height:500px}.two .shot{height:auto}
.cover .panel{justify-content:flex-end;align-items:center;text-align:center;padding-bottom:80px}
.cover h1{font-size:118px;font-weight:900;line-height:1.3}.cover h1 small{display:block;font-size:64px;color:#2e7d32}
.cover p{font-size:52px;font-weight:800;margin-top:50px;line-height:1.6}
.cover .title{display:none}
.list{font-size:54px;font-weight:900;line-height:1.4;list-style:none}
.list li{padding:.35em 0 .35em 1.2em;border-top:3px solid #e3e6ea;position:relative}.list li:first-child{border-top:none}
.list li::before{content:"×";position:absolute;left:0;color:#d6303a}
.list li small{display:block;font-size:.66em;color:#33415c;font-weight:800}
"""
FIT_JS = """<script>window.fit=()=>{const h=document.querySelector('.panel h2');if(!h)return;let s=60;while(h.scrollWidth>h.clientWidth&&s>36){s-=2;h.style.fontSize=s+'px'}};</script>"""

def page(inner, head=None, cls=""):
    h = f"<h2>{head}</h2>" if head else ""
    return (f'<!doctype html><html><head><meta charset="utf-8">{FONT}<style>{CSS}</style>{FIT_JS}</head>'
            f'<body class="{cls}"><img class="logo" src="{DECO}koshokan_logo.png"><div class="title">{TITLE}</div><div class="panel">{h}{inner}</div></body></html>')

def shot(name, cap=""):
    c = f'<div class="cap">{cap}</div>' if cap else ""
    return f'<div class="shot"><img src="{IMG}{name}.jpg">{c}</div>'

def tbl(head, rows, fs=50):
    th = "".join(f"<th>{x}</th>" for x in head)
    tr = "".join("<tr><th>" + r[0] + "</th>" + "".join(f'<td class="n">―</td>' if v == "―" else f"<td>{v}</td>" for v in r[1:]) + "</tr>" for r in rows)
    return f'<table style="font-size:{fs}px"><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table>'

S = []
S.append(("表紙", page('<h1><small>パワプロアプリ 古書館高校</small>練習経験点のしくみ</h1><p>ギミック詳細検証</p>', cls="cover")))
S.append(("練習画面の見方", page('<div class="row">' + shot("screen", "肩力練習・メインデッキ無し") +
    '<div class="pts"><div class="pt"><span class="y">1つ目（黄）</span>＝素点<small>指南書と関係なくもらえる経験点</small></div>'
    '<div class="pt"><span class="o">2つ目（橙）</span>＝ギミック分<small>指南書などの効果で増える経験点</small></div>'
    '<div class="pt"><span class="o">ギミック分</span>は本が無くても入る<small>練習で元からもらえる経験点なら<br>例：筋力の本が無いのに 筋力 +2075</small></div></div></div>', "練習画面の見方")))
S.append(("計算式", page('<div class="row" style="flex-direction:column;justify-content:center;gap:50px">'
    '<div class="big" style="font-size:58px;white-space:nowrap">ギミック分 ＝<br>（<span class="g">本なしで入る量</span> ＋ <span class="b">指南書の+の合計</span> × +1あたりの量）<br>× 人数 × やる気 × 年中無キュン × 練習Lv<br>× <span class="o">デッキの倍率</span></div>'
    '</div>', "計算式（結論）")))
base = [["打撃","820","―","2055","1230","4105"],["筋力","2055","―","―","2055","4110"],["走塁","2055","2055","―","―","4110"],
        ["肩力","2055","1230","820","―","4105"],["守備","―","820","2055","1230","4105"],["メンタル","―","―","410","2055",'<span class="r">2465</span>']]
baseT = [[["筋力","敏捷","技術","精神","合計"][j]] + [r[j+1] for r in base] for j in range(5)]
S.append(("本なしで入る量", page('<div style="flex:1;display:flex;flex-direction:column;justify-content:center;gap:36px"><div style="display:flex;flex-direction:column;gap:14px;align-items:center">' + tbl(["","打撃","筋力","走塁","肩力","守備","メンタル"], baseT, 46).replace("<table ", '<table class="wide" ').replace("<tr><th>合計", '<tr class="sum"><th>合計') + '<div style="font-size:34px;font-weight:800">本の総数8冊・誰もいない練習・やる気普通の時</div></div>'
    '<div class="pts" style="flex-direction:row;font-size:34px;gap:20px;flex:none"><div class="pt" style="flex:1">その練習でもらえる<br>経験点にだけ入る</div>'
    '<div class="pt" style="flex:1"><span class="r">メンタルだけ<br>ほかの約0.6倍</span></div><div class="pt" style="flex:1"><span class="b">指南書の精神経験点<br>アップなどの分は<br>メンタルでも下がらない</span></div></div></div>', "本なしで入る量")))
S.append(("本なしで入る量（例）", page('<div class="row">' + shot("base", "走塁練習・0人・8冊") +
    '<div class="pts"><div class="pt">筋力 <span class="g">2055</span><small>本が無い → 本なしで入る量そのまま</small></div>'
    '<div class="pt">敏捷 2055＋1781＝<span class="b">3836</span><small>敏捷+1の本がある</small></div></div></div>', "本なしで入る量（例）")))
sousu = [["8冊（初期）","約4110","―"],["20冊","約4501","約+9.5%"],["30冊","約4826","約+17%"],["40冊","約5152",'<span class="b">約+25%</span>']]
S.append(("本の総数", page('<div class="row">' + tbl(["本の総数","本なしで入る量<br>（メンタル以外の<br>練習1回の合計）","8冊と比べて"], sousu, 46) +
    '<div class="pts" style="font-size:40px;flex:0 0 470px"><div class="pt">練習1回の合計で<br><span class="b">1冊ごとに約32</span><br>増える<small>40冊まで上限なし</small></div>'
    '<div class="pt">書庫＋ポストの<br>合計だけ<small>3/17 と 20/0 で同じ</small></div></div></div>', "本の総数で本なしで入る量が増える")))
S.append(("本の総数経験点アップ", page('<div class="row">' + shot("sousu_only", "熱狂フィーバー+12・42冊<br>筋力練習（5人）").replace(IMG + "sousu_only", DECO + "sousu_only").replace("<img ", "<img style=\"max-height:640px\" ") +
    '<div style="flex:1;display:flex;flex-direction:column;gap:18px;justify-content:center"><div class="pt" style="font-size:36px">本の総数で増える分を<br>何倍にもする<small>メンタル以外の練習1回で増える量</small></div>' +
    tbl(["本の総数","+12の本","+18の本"], [['8冊（初期）', '約+3124', '約+4686'], ['20冊', '約+7810', '約+11714'], ['30冊', '約+11714', '約+17572'], ['40冊', '約+15619', '<span class="b">約+23429</span>']], 36) + '</div></div>', "本の総数経験点アップ").replace("<td>", '<td style="white-space:nowrap">')))
S.append(("一致・不一致", page('<div class="two">' + shot("match_ok", "守備で技術+6（<span class=\"b\">一致</span>）<br>技術 +13249<br><small style=\"font-size:32px\">本なしの分 2137 ＋ <span class=\"b\">本の分 11112</span></small>").replace(IMG + "match_ok", DECO + "match_ok").replace("<img ", "<img style=\"max-height:420px\" ") +
    shot("match_non", "守備で筋力+6（<span class=\"r\">不一致</span>）<br>筋力 +5554<br><small style=\"font-size:32px\">本なしの分 0 ＋ <span class=\"r\">本の分 5554</span></small>").replace(IMG + "match_non", DECO + "match_non").replace("<img ", "<img style=\"max-height:420px\" ") + '</div>'
    '<div class="big" style="margin-top:10px;font-size:48px">本の分 一致 11112 ／ <span class="r">不一致 5554（半分）</span></div>', "稼げない経験点は指南書の経験点が半分")))
S.append(("指南書の補足", page('<div class="two">' +
    shot("add_same", "同じ経験点の本は足す<br>精神+1と精神+6で<span class=\"b\">+7</span>").replace(IMG + "add_same", DECO + "add_same").replace("<img ", "<img style=\"max-height:600px\" ") +
    shot("all_types", "「ALL+3」＝全部の経験点に<span class=\"b\">+3</span><br>本の無い敏捷・技術にも +2830").replace(IMG + "all_types", DECO + "all_types").replace("<img ", "<img style=\"max-height:600px\" ") +
    '</div>', "指南書の+の数え方")))
S.append(("人数", page('<div class="two">' + shot("ppl1", "1人　筋力 +2075") + shot("ppl5", "5人　筋力 +2157") + '</div>'
    '<div class="big" style="margin-top:10px;font-size:48px"><span class="b">1人につき +1%</span>（監督・スカウトも数える／Supportは数えない）</div>', "練習に来ている人数")))
bai = [["絶不調","約0.98倍"],["不調","約0.99倍"],["普通","1倍"],["好調","約1.01倍"],["絶好調","約1.02倍"]]
S.append(("やる気", page('<div class="row" style="flex-direction:column;justify-content:center;gap:30px">' + tbl(["やる気","ギミック分の倍率"], bai, 50) +
    '<div style="font-size:36px;font-weight:800;line-height:1.5"><span class="r">終盤は1ターン10万点以上 → 累積で数万点の差／不眠症・サボりぐせは1回で2段階ダウン</span></div></div>', "やる気")))
lv = [["Lv1","1倍"],["Lv2〜5","1Lvごとに+0.01倍（Lv5で1.04倍）"]]
S.append(("練習Lv", page('<div class="row" style="justify-content:center">' + tbl(["練習Lv","ギミック分の倍率"], lv, 60) + '</div>', "練習Lv")))
S.append(("年中無キュン", page('<div class="two">' +
    shot("kyun_off", "年中無キュンを読んだターン<br>精神 +2345").replace(IMG + "kyun_off", DECO + "kyun_off").replace("<img ", "<img style=\"max-height:470px\" ") +
    shot("kyun_on", "<span class=\"b\">次のターン</span>（練習効果アップ中）<br>精神 +3072").replace(IMG + "kyun_on", DECO + "kyun_on").replace("<img ", "<img style=\"max-height:470px\" ") + '</div>'
    '<div class="big" style="margin-top:10px;font-size:48px">年中無キュン（練習効果アップ）　ギミック分 <span class="b">約1.30倍</span></div>', "年中無キュンは非常に強力")))
S.append(("練習改革", page('<div class="row">' + shot("kaikaku", "練習改革した筋力練習・8冊・1人") +
    '<div class="pts" style="font-size:46px"><div class="pt">改の経験点にもギミック分<small>筋力練習の敏捷・走塁練習の精神（値6）</small></div>'
    '<div class="pt">本なしで入る量は約0.1倍<small>8冊なら約200 → 改の敏捷 +202</small></div>'
    '<div class="pt">本は<span class="b">「一致」扱い</span><br>（+1あたり 約1781）<small>本の効果を受けられるのがメリット</small></div></div></div>', "練習改革")))
S.append(("影響しない効果", page('<ul class="list"><li>知恵アップ <small>失敗の軌跡</small></li>'
    '<li>コツ獲得・得意練習率アップ <small>模写と観察力・団結！応援団</small></li>'
    '<li>本の補充・返却・除外 <small>新陳代謝の原理・UFO式求心力・国外脱出録・捨てる覚悟など</small></li>'
    '<li>ケガ率ダウン・能力アップ <small>魔物ｏｆ甲子園</small></li><li>知恵Lv・スペシャルタッグ</li></ul>', "練習経験点に影響しない効果")))

# --- メインデッキ ---
S.append(("デッキの倍率", page('<div class="row">' + shot("deck_hen", "基礎平均 約28・コツ平均 約231%") +
    '<div class="pts" style="font-size:38px;flex:0 0 440px"><div class="pt">デッキの倍率 ＝ 1<br>＋ <span class="b">デッキ全体の分</span><br>＋ <span class="o">練習に来た<br>キャラの分</span></div>'
    '<div class="pt">デッキ無しなら 1倍</div></div></div>', "メインデッキ（基礎・コツイベントボーナス）")))
kotsu = [["150%以下","0"],["155%","+4%"],["160%","+8%"],["180%","+25%"],["200%",'<span class="b">+41%</span>']]
kiso = [["23以下","0"],["25","+5.5%"],["30","+20%"],["35",'<span class="b">+35%</span>']]
S.append(("デッキ全体の分", page('<div class="two" style="gap:80px">' + tbl(["コツ平均","全体の分"], kotsu, 50) + tbl(["基礎平均","全体の分"], kiso, 50) + '</div>'
    '<div class="big" style="font-size:38px;margin-top:10px">コツ平均 150%超え 1%ごとに <span class="b">+0.81%</span>／基礎平均 約23超え 1ごとに <span class="b">+2.95%</span><small>デッキ6人の平均（基礎は小数点以下切り捨て）・キャラがいない練習にも付く</small></div>', "デッキ全体の分（6人の平均）")))
S.append(("足し算", page('<div class="row">' + shot("deck_none", "誰もいない走塁　筋力 2055 → 3695") +
    '<div class="pts" style="font-size:46px"><div class="pt">コツと基礎は<span class="b">足し算</span><small>掛け算ではない</small></div>'
    '<div class="pt">コツ平均約231% → +65%<br>基礎平均28 → +14%<br>合計 <span class="b">+80%（約1.80倍）</span></div></div></div>', "コツと基礎は足し算")))
chara = [["基礎ボーナス","20超え 1ごとに +0.55%"],
         ["コツ 140%","+1.8%"],["コツ 160%","+4.3%"],["コツ 200%","+9.8%"],["コツ 250%",'<span class="b">+17%</span>'],
         ["いるだけ","1人目 +0.6%<br>2人目から +1.25%ずつ"]]
S.append(("キャラの分", page('<div class="row">' + shot("deck_one", "曙（基礎30・コツ260%） 約+24%").replace('class="shot"','class="shot" style="max-height:640px"').replace('<img ','<img style="max-height:560px" ') +
    '<div style="flex:1;min-width:0">' + tbl(["来たキャラ1人","上乗せ"], chara, 40).replace("<table ", '<table class="wide" ') + '</div></div>'
    '<div style="font-size:38px;font-weight:800;text-align:center">2人以上そろうと計算より少し下がる／Supportは数えない</div>', "練習に来たデッキキャラの分")))
S.append(("まとめ", page('<div class="pts" style="justify-content:center;font-size:42px;gap:14px">'
    '<div class="pt">コツ平均 <span class="b">150%超え</span>で大きく増える</div>'
    '<div class="pt">基礎平均 <span class="b">24以上</span>でも増える</div>'
    '<div class="pt">デッキキャラが練習に来ると<span class="b">さらに上乗せ</span></div>'
    '<div class="pt">もともと稼げない経験点は<span class="r">指南書の精神経験点アップなどの分が半分</span></div>'
    '<div class="pt">年中無キュン <span class="b">約1.30倍</span></div></div>', "まとめ")))

WORK = Path(tempfile.mkdtemp())
OUT = DEST / "koshokan_exp"
OUT.mkdir(parents=True, exist_ok=True)
for f in OUT.glob("*.png"): f.unlink()
jobs, order = [], []
for n, (head, html) in enumerate(S, 1):
    fn = WORK / f"{n}.html"; fn.write_text(html, encoding="utf-8")
    jobs.append([str(fn), str(OUT / f"kexp_{n:02d}.png")]); order.append(f"kexp_{n:02d}.png  {head}")
(WORK / "jobs.json").write_text(json.dumps(jobs))
subprocess.run(["node", str(HERE / "shot.js"), str(WORK / "jobs.json")], check=True)
(OUT / "order.txt").write_text("\n".join(order) + "\n", encoding="utf-8")
import os
if os.environ.get("KEEPWORK"): print("WORK", WORK)
else: shutil.rmtree(WORK)
print("\n".join(order)); print("できあがり:", OUT)
