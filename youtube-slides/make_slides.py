"""YouTube動画用のランキングスライド（1920×1080 PNG）を作る。

データはサイトから取り出す（推測で値を入れない）：
  - Tier表・アイコン・目印 … docs/ranking/<キー>/index.html（先に build.py でサイトを作っておく）
  - 重要ボーナス・アイテム追加枠 … charpages.py と同じ計算（ページのあるキャラはページの表と一致するか確認する）
使い方は youtube-slides/README.md
"""
import json, re, subprocess, sys, shutil, tempfile, zipfile, html as H
from pathlib import Path

HERE = Path(__file__).resolve().parent
SITE = HERE.parent
# --full：キャラ別スライドの下を空けず、Tier表と重要ボーナスの枠を画面の下まで伸ばす版（出力は <キー>_full/。2026-11-30 管理人「試しに」）
FULL = "--full" in sys.argv
_args = [a for i, a in enumerate(sys.argv[1:], 1)
         if a not in ("--full", "--new", "--down") and sys.argv[i - 1] not in ("--new", "--down")]
KEY = _args[0] if _args else "roman"
DEST = Path(_args[1]) if len(_args) > 1 else HERE / "out"
CH_H = 942 if FULL else 740
TT_W = 1310 if FULL else 1158   # キャラ別のTier表の幅（下まで伸ばす版は右の枠を狭くして広げる。2026-11-30 管理人）
FULL_LINES = {"SS": 1, "S": 1, "A": 2, "B": 2}   # 下まで伸ばす版の段ごとの列数（2026-11-30 管理人「SSとSは1列、AとBは2列」）   # キャラ別スライドの Tier表・ボーナス枠の高さ（下を空ける時 740）
WORK = Path(tempfile.mkdtemp())

rank = json.load(open(SITE / "src/ranking/ranking.json"))["ranking"][KEY]
# スライドの重要ボーナスから外す項目（ランキングの「種別」ごと。キャラページには両方の学園用が出るが、動画では不要：管理人指示 2026-11-10）
#   投手（ロマン開花學園）…アンドロメダ用のコツイベントボーナス・試合経験点ボーナスを外す
#   野手（アンドロメダ学園）…ロマン用の練習効果アップ・スペシャルタッグボーナスを外す
# 基礎上限・練習改革は、そのシナリオの育成（野手／投手）に関係するものだけ出す（2026-11-30 管理人「野手シナリオの時は野手育成に関係する基礎上限と練習改革のみ、その逆も然り」）
_PITCH_ONLY = ["球速上限アップ", "コントロール上限アップ", "スタミナ上限アップ", "スタミナ練習改革(変化球)", "コントロール練習改革(変化球)"]
_BAT_ONLY = ["ミート上限アップ", "パワー上限アップ", "走力上限アップ", "肩力上限アップ", "守備力上限アップ", "捕球上限アップ", "筋力練習改革(敏捷)", "走塁練習改革(精神)"]
HIDE = {"投手": ["コツイベントボーナス", "試合経験点ボーナス"] + _BAT_ONLY,
        "野手": ["練習効果アップ", "スペシャルタッグボーナス"] + _PITCH_ONLY}.get(rank.get("種別"), [])
TITLE = rank["title"]
page = (SITE / f"docs/ranking/{KEY}/index.html").read_text()
table = page[page.find('<div class="tier-table">'):]

# Tier表：行ごとに (ランク, [キャラ]) を取り出す
rows = []
for part in table.split('<div class="tier-row">')[1:]:
    t, body = re.match(r'<div class="tier tier-(\w+)">\w+</div><div class="tier-ic">(.*)', part, re.S).groups()
    chars = []
    for m in re.finditer(r'<(?:a|div) class="rk-ic"(?: href="../../chars/(\d+)/")?>(.*?)</(?:a|div)>', body, re.S):
        pid, inner = m.group(1), m.group(2)
        img = re.search(r'src="../../img/chars/([^"]+)"', inner)
        small = re.search(r"<small>(.*?)</small>", inner)
        segs = re.findall(r"<b>(.*?)</b>", inner)
        name = "".join(segs)
        marks = re.findall(r'<em class="(rk-\w+)">(.*?)</em>', inner)
        chars.append(dict(pid=pid, img=(SITE / "docs/img/chars" / img.group(1)).as_uri() if img else None,
                          small=small.group(1) if small else "", name=name, segs=segs, marks=marks,
                          full=(small.group(1) if small else "") + name))
    rows.append((t, chars))

# ranking.json の並びと突き合わせ（取り出しミス防止）
for t, chars in rows:
    want = [x["name"] for x in rank["ランク"].get(t, [])]
    got = [H.unescape(c["full"]) for c in chars]
    assert want == got, (t, want, got)

# 1行の最大人数に合わせてアイコンの大きさを決める（折り返さない）
MAXN = max(len(c) for _, c in rows)
FW = min(151, (1720 - 138 - 20) // MAXN)
CW = min(115, (1158 - 104 - 20) // MAXN)

FONT = '<link href="https://fonts.googleapis.com/css2?family=M+PLUS+1p:wght@500;700;800;900&family=Zen+Kaku+Gothic+New:wght@700;900&display=swap" rel="stylesheet">'
# 管理人の動画フォント（ルイカ-09、2026-11-29 提供。リポジトリには入れない。無ければ M PLUS 1p）
RUIKA = Path("/mnt/project-files/youtube-slides/fonts/RUIKA-09.TTF")
FACE = f"@font-face{{font-family:'Ruika09';src:url('{RUIKA.as_uri()}')}}" if RUIKA.exists() else ""
CSS = FACE + """
*{box-sizing:border-box;margin:0;padding:0}
body{width:1920px;height:1080px;overflow:hidden;background:#eaeeea;font-family:'Ruika09','M PLUS 1p',sans-serif;font-synthesis:none;color:#14233a}
.title{position:absolute;left:0;right:0;top:8px;height:100px;text-align:center;font-weight:900;font-size:76px;line-height:100px;letter-spacing:2px;color:#14233a}
.tt{position:absolute;background:#fff;border-radius:6px;box-shadow:0 2px 10px rgba(0,0,0,.08);overflow:hidden;display:flex;flex-direction:column}
.row{display:flex;flex:1;border-top:2px solid #e3e6ea;min-height:0}
.row:first-child{border-top:0}
.tier{flex:none;display:flex;align-items:center;justify-content:center;font-weight:900;color:#14233a}
.tier-SS{background:#ff6b6b}.tier-S{background:#ffa94d}.tier-A{background:#ffe066}.tier-B{background:#a9e34b}
.ics{flex:1;display:flex;align-items:flex-start;padding:var(--pad) 10px 0}
.ic{position:relative;display:flex;flex-direction:column;align-items:center;width:var(--w);text-align:center;line-height:1.25;font-weight:700}
.ic img,.noimg{width:var(--icon);height:var(--icon);border-radius:10px;display:block;background:#f3e7c2}
.ic small{display:block;font-size:var(--sm);color:#666;white-space:nowrap;margin-top:6px;letter-spacing:-.5px;font-weight:500}
.ic span{display:block;font-size:var(--nm);white-space:nowrap;letter-spacing:-.5px}
.ic span b{font-weight:inherit;display:inline-block}
.ic span.ln{white-space:normal;font-size:calc(var(--nm)*.82)}
.ic img+span{margin-top:6px}
.ic em{font-style:normal;font-weight:800;font-size:var(--sm);white-space:nowrap;letter-spacing:-.5px}
.rk-school{color:#1565c0}.rk-supreme{color:#c62828}
.ic.new::before,.ic.down::before{content:"";position:absolute;left:-6px;right:-6px;top:-6px;bottom:-6px;border-radius:8px;z-index:-1}
.ic.new::before{background:#fff6c4;box-shadow:0 0 0 5px #ffe066}   /* 今回の新規ランクイン＝薄い黄色の枠（2026-12-25 管理人） */
.ic.down::before{background:#ffe3e3;box-shadow:0 0 0 5px #ffa8a8}   /* 今回ランクダウン＝薄い赤の枠 */
.ic{z-index:0}
.ic.sel::after{content:"";position:absolute;left:-7px;right:-7px;top:-8px;bottom:-10px;border:7px solid #e8000b;border-radius:4px}
.panel{position:absolute;left:""" + str(TT_W + 30) + """px;top:118px;width:""" + str(1900 - TT_W - 30) + """px;height:""" + str(CH_H) + """px;background:#fff;border-radius:6px;box-shadow:0 2px 10px rgba(0,0,0,.08);padding:26px 34px;overflow:hidden}
.panel h2{font-weight:900;font-size:46px;line-height:1.2;padding-left:22px;border-left:12px solid #2e7d32;margin-bottom:18px;white-space:nowrap}
.panel table{width:100%;border-collapse:collapse}
.panel th{text-align:left;font-weight:800;font-size:31px;color:#33415c;padding:14px 10px 14px 0;vertical-align:top;white-space:nowrap;width:1%}
.panel td{font-weight:900;font-size:40px;padding:10px 0 10px 18px;vertical-align:top;line-height:1.25}
.panel tr{border-top:2px solid #e3e6ea}
.panel tr:first-child{border-top:0}
.panel td .awk{white-space:nowrap;font-size:.62em;font-weight:800;color:#555;margin-left:4px}
.panel td .step{display:block;white-space:nowrap;color:#d62828;font-size:.88em}
.panel td .step.psr-awk,.panel td .psr-awk{color:#1a3d8f}   /* PSR覚醒は濃い青（キャラページと同じ） */
.panel td .step small{font-size:.62em;font-weight:800;margin-left:2px}
.panel td{white-space:nowrap}
.panel .gx{margin-top:22px;padding-top:20px;border-top:4px solid #33415c}   /* 上の線で基礎上限などと区切る（2026-11-30 管理人） */.panel .gx h3{font-weight:900;font-size:36px;padding-left:18px;border-left:10px solid #1a5fd0;margin-bottom:8px}
.panel .gx table th,.panel .gx table td{font-size:30px;padding:8px 6px;text-align:center;width:auto}
.panel .gx thead th{background:#33415c;color:#fff;font-size:24px}.panel .gx tbody th{color:#14233a}
.panel .gx td{color:#1a5fd0}.panel .gx td.neg{color:#d62828}
"""
FIT_JS = """
<script>
window.fit=()=>{
  // 折り返す版のTier表：はみ出さない一番大きいアイコンにする
  const tw=document.querySelector('.tt.wf');
  if(tw){for(let w=170;w>50;w-=2){const k=Math.min(1,w/115);tw.style.setProperty('--w',w+'px');tw.style.setProperty('--icon',(w-6)+'px');tw.style.setProperty('--nm',(21*k)+'px');tw.style.setProperty('--sm',(15*k)+'px');
    if([...tw.querySelectorAll('.row')].every(r=>{const i=r.querySelector('.wrapi'),c=r.querySelector('.ics');return i.offsetHeight<=r.clientHeight-8&&i.offsetWidth<=c.clientWidth-8}))break}
    // 右に余った幅はTier表から外して、右の枠を広げる（不自然な空白を作らない。2026-11-30 管理人）
    const need=Math.max(...[...tw.querySelectorAll('.row')].map(r=>r.querySelector('.tier').offsetWidth+r.querySelector('.wrapi').offsetWidth+24));
    if(need<tw.offsetWidth){tw.style.width=need+'px';const p2=document.querySelector('.panel');if(p2){const l=tw.offsetLeft+need+22;p2.style.left=l+'px';p2.style.width=(1900-l)+'px'}}}
  // ボーナス欄：はみ出すなら全体を小さくする
  const pn=document.querySelector('.panel');
  if(pn){const h=pn.querySelector('h2');let s=46;while(h.scrollWidth>h.clientWidth&&s>34){s-=2;h.style.fontSize=s+'px'}
    if(h.scrollWidth>h.clientWidth){h.style.whiteSpace='normal';h.style.fontSize='44px'}   // 長い名前は見出しだけ2行にする（表を小さくしない。2026-12-25）
    let z=tw?2.4:1;const tg=pn.querySelector('.pz')||pn.querySelector('table');if(tw){tg.style.zoom=z;const h2=pn.querySelector('h2');let hs=parseInt(h2.style.fontSize)||46;if(h2.style.whiteSpace==='normal')hs=64;while(h2.scrollWidth<=h2.clientWidth&&hs<64){hs+=2;h2.style.fontSize=hs+'px'}if(h2.scrollWidth>h2.clientWidth){hs-=2;h2.style.fontSize=hs+'px'}}
    // 横にはみ出す時は、まず（SR覚醒含む）などの注記を下の行に回す（表ごと小さくしない。2026-12-25）
    if(pn.scrollWidth>pn.clientWidth+1){pn.querySelectorAll('td .awk').forEach(a=>{a.style.display='block';a.style.marginLeft='0'})}
    while((pn.scrollHeight>pn.clientHeight+1||pn.scrollWidth>pn.clientWidth+1)&&z>0.5){z-=0.03;tg.style.zoom=z}}
};
</script>"""


def e(s):
    return H.escape(H.unescape(s))


# 今回の新規ランクイン（薄い黄色の枠）・ランクダウン（薄い赤の枠）：--new "名前,名前" --down "名前,名前"（2026-12-25 管理人）
def _opt(k):
    return [x for x in (sys.argv[sys.argv.index(k) + 1].split(",") if k in sys.argv else []) if x]
MARK_NEW, MARK_DOWN = set(_opt("--new")), set(_opt("--down"))
_all = {x["name"] for v in rank["ランク"].values() for x in v}
assert (MARK_NEW | MARK_DOWN) <= _all, (MARK_NEW | MARK_DOWN) - _all


def tier_html(sel=None, *, left, top, width, height, icon, w, tiercol, tierfont, nm, sm, pad, center=False, lines=None):
    out = [f'<div class="tt{" wf" if lines else ""}" style="left:{left}px;top:{top}px;width:{width}px;height:{height}px;'
           f'--icon:{icon}px;--w:{w}px;--nm:{nm}px;--sm:{sm}px;--pad:{pad}px">']
    for t, chars in rows:
        ics = ""
        for c in chars:
            img = f'<img src="{c["img"]}">' if c["img"] else '<span class="noimg"></span>'
            small = f"<small>{c['small']}</small>" if c["small"] else ""
            marks = "".join(f'<em class="{k}">{v}</em>' for k, v in c["marks"])
            cls = "ic sel" if c is sel else "ic"
            if H.unescape(c["full"]) in MARK_NEW: cls += " new"
            elif H.unescape(c["full"]) in MARK_DOWN: cls += " down"
            nm = "".join("<b>" + x + "</b>" for x in c["segs"])
            ln = ' class="ln"' if len(c["segs"]) > 1 or len(H.unescape(c["name"])) > 8 else ""
            ics += f'<div class="{cls}">{img}{small}<span{ln}>{nm}</span>{marks}</div>'
        ln_ = (lines or {}).get(t, 1)
        if center:   # 段の上下中央に置く（アイコンの上端はそろえる）。lines：段ごとの列数（折り返し）
            per = -(-len(chars) // ln_)
            ics = f'<div class="wrapi" style="display:flex;flex-wrap:wrap;align-items:flex-start;row-gap:10px;width:calc(var(--w)*{per})">{ics}</div>'
        st = ' style="align-items:center;padding:0 6px"' if center else ""
        rs = f' style="flex:{ln_}"' if lines else ""
        out.append(f'<div class="row"{rs}><div class="tier tier-{t}" style="width:{tiercol}px;font-size:{tierfont}px">{t}</div><div class="ics"{st}>{ics}</div></div>')
    out.append("</div>")
    return "".join(out)


def doc(body):
    return f'<!doctype html><html lang="ja"><head><meta charset="utf-8">{FONT}<style>{CSS}</style></head><body>{body}{FIT_JS}</body></html>'


sys.path.insert(0, str(SITE))
import charpages
CONFIG = json.load(open(SITE / "src/chars/config.json"))
# キャラページと同じく「重要ボーナスの予約」（日時を過ぎたもの）を当ててから使う（2026-11-26 古書館の切り替え）
for _r in CONFIG.get("重要ボーナスの予約", []):
    if charpages._now_jst() >= _r["日時"]:
        for _k in ("重要ボーナス", "タップ欄のボーナス"):
            CONFIG[_k].update(_r.get(_k, {}))
CHARS = {c["name"]: c for c in json.load(open(SITE.parent / "pawa-data/event-chars/chars.json"))}


def bonus_rows(full):
    """サイトのキャラページ（charpages.build_page）と同じ計算で、重要ボーナスの表とアイテム追加枠を作る"""
    c = CHARS[full]
    bonus = c["bonus"]
    ctype = charpages.char_type(c, CONFIG["種別の判定"])
    important = [(n, bonus[n]) for n in CONFIG["重要ボーナス"][ctype]
                 if n in bonus and (charpages.bonus_lines(bonus[n]) or bonus[n].get("固有文字"))]
    # 一番下に 追加枠／キャラ持参アイテム（キャラページと同じ）
    item_rows = "".join(f'<tr><th>{charpages.e(it.get("種類") or "アイテム")}</th><td><b>{charpages.e(it["名前"])}</b></td></tr>'
                        for it in c.get("アイテム") or [] if it.get("名前"))
    tb = charpages.bonus_table(important, item_rows, color=True)
    return re.search(r"<tbody>(.*)</tbody>", tb, re.S).group(1)


def page_rows(pid):
    """確認用：作成済みのキャラページから取り出した表"""
    p = (SITE / f"docs/chars/{pid}/index.html").read_text()
    i = p.find("の重要ボーナス・テーブル</span></h2>")
    if i < 0:
        i = p.find("の重要ボーナス</span></h2>")
    return re.search(r'<table class="cp-bonus"><tbody>(.*?)</tbody></table>', p[i:], re.S).group(1)


# 古書館ランキングだけ：重要ボーナスの下に「ギミック貢献度」（PSR50・SR45・SR35。2026-11-30 管理人）
# 式は tools/success_exp_ranking.py と同じ（サイトのギミック貢献度の表・ギミック経験点解説ページの式）
GX = bool(rank.get("ギミック貢献度"))
GX_BASE = ["筋力ボーナス", "敏捷ボーナス", "技術ボーナス", "精神ボーナス", "変化球ボーナス"]
GX_KOTSU = [(120, 0.0), (140, 1.8), (150, 3.0), (160, 4.3), (175, 7.1), (200, 9.8), (250, 17.0), (260, 17.9)]


def _gx_at(entry, rare, lv):
    best, val = -1, 0
    for k, v in ((entry or {}).get("表示") or {}).get(rare, {}).items():
        if best < int(k) <= lv:
            best, val = int(k), v
    return val


def _gx_kotsu(x):
    if x <= GX_KOTSU[0][0]:
        return 0.0
    for (a, ya), (b, yb) in zip(GX_KOTSU, GX_KOTSU[1:]):
        if x <= b:
            return ya + (yb - ya) * (x - a) / (b - a)
    raise SystemExit(f"コツイベントボーナス {x}% は測った範囲外です")


def gimmick_html(full):
    b = CHARS[full].get("bonus") or {}
    sc = lambda v: ("+" if v >= 0 else "−") + f"{abs(round(v, 1)):.1f}%"
    rows_ = ""
    for lab, rare, lv in (("PSR50", "PSR", 50), ("SR45", "SR", 45), ("SR35", "SR", 35)):
        ki = sum(_gx_at(b.get(k), rare, lv) for k in GX_BASE)
        ko = _gx_at(b.get("コツイベントボーナス"), rare, lv)
        deck = ((max(ko, 125) - 150) * 0.81 + (max(ki, 19) - 23) * 2.95) / 6
        here_ = max(0, ki - 19) * 0.51 + _gx_kotsu(ko)
        td = lambda v: f'<td{" class=neg" if round(v, 1) < 0 else ""}>{sc(v)}</td>'   # マイナスは赤（サイト全体の色ルール）
        rows_ += f"<tr><th>{lab}</th>{td(deck)}{td(here_)}</tr>"
    return ('<div class="gx"><h3>ギミック貢献度</h3><table><thead><tr><th></th><th>デッキに入れる<br>だけで付く分</th><th>練習に<br>来た時の分</th></tr></thead>'
            f"<tbody>{rows_}</tbody></table></div>")


def char_slide(c):
    base = c["name"]
    body = f'<div class="title">{e(TITLE)}</div>'
    if FULL:   # 下まで伸ばす版：アイコンの間を詰めて大きくし、段の上下中央に置く（2026-11-30 管理人「スカスカが気になる」）
        cw = min(130, (TT_W - 84 - 12) // MAXN)
        body += tier_html(c, left=8, top=118, width=TT_W, height=CH_H, icon=min(116, cw - 4), w=cw, tiercol=84, tierfont=50, nm=round(21 * min(1, cw / 115), 1), sm=round(15 * min(1, cw / 115), 1), pad=0, center=True, lines=FULL_LINES)
    else:
        body += tier_html(c, left=8, top=118, width=1158, height=CH_H, icon=min(94, CW - 14), w=CW, tiercol=104, tierfont=50, nm=round(19 * min(1, CW / 115), 1), sm=round(14 * min(1, CW / 115), 1), pad=12)
    rows = [r for r in re.findall(r"<tr[^>]*>.*?</tr>", bonus_rows(H.unescape(c["full"])), re.S)   # 色付きの行（<tr class="bn-bat">）も出す
            if re.match(r"<tr[^>]*><th>(.*?)</th>", r).group(1) not in HIDE]
    if GX:   # 古書館：投手練習・野手練習のキャラで並びがちがうので、基礎ボーナス→コツイベントボーナス→残りの順にそろえる（2026-11-30 管理人）
        nm = lambda r: re.match(r"<tr[^>]*><th>(.*?)</th>", r).group(1)
        rows.sort(key=lambda r: 0 if nm(r) in GX_BASE else 1 if nm(r) == "コツイベントボーナス" else 2)   # 同じグループ内は元の順
    rows_html = "".join(rows)
    gx = gimmick_html(H.unescape(c["full"])) if GX else ""
    body += f'<div class="panel"><h2>{base}の重要ボーナス</h2><div class="pz"><table>{rows_html}</table>{gx}</div></div>'
    return doc(body)


# 画面下は動画編集で文字を乗せるために空けておく（帯の文章はClaudeが作らない：管理人指示 2026-11-10）
# ファイル名は文字化けしないように英数字だけ（番号はTier表の左上から右下への順）
OUT = DEST / f"{KEY}_{'full' if FULL else 'notext'}"
OUT.mkdir(parents=True, exist_ok=True)
jobs = []
for f in OUT.glob("*.png"):
    f.unlink()
full = doc(f'<div class="title">{e(TITLE)}</div>' +
           tier_html(left=100, top=108, width=1720, height=962, icon=min(128, FW - 20), w=FW, tiercol=138, tierfont=72, nm=round(26 * min(1, FW / 151), 1), sm=round(18 * min(1, FW / 151), 1), pad=18))
(WORK / "00.html").write_text(full)
jobs.append([str(WORK / "00.html"), str(OUT / "00_tier.png")])
n = 0
order = []
for t, chars in rows:
    for c in chars:
        n += 1
        if c["pid"]:
            assert page_rows(c["pid"]) == bonus_rows(H.unescape(c["full"])), c["full"]
        fn = WORK / f"{n:02d}.html"
        fn.write_text(char_slide(c))
        jobs.append([str(fn), str(OUT / f"{n:02d}_{t}.png")])
        order.append(f"{n:02d}_{t}.png  {H.unescape(c['full'])}")

(WORK / "jobs.json").write_text(json.dumps(jobs, ensure_ascii=False))
subprocess.run(["node", str(HERE / "shot.js"), str(WORK / "jobs.json")], check=True)
(OUT / "order.txt").write_text("\n".join(order) + "\n", encoding="utf-8")
ZIP = DEST / f"{KEY}{'_full' if FULL else ''}_slides.zip"
with zipfile.ZipFile(ZIP, "w") as z:
    for f in sorted(OUT.glob("*.png")):
        z.write(f, f.name)
shutil.rmtree(WORK)
print("\n".join(order))
print(f"できあがり: {OUT}（{len(jobs)}枚）と {ZIP}")
