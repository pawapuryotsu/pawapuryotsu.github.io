"""古書館高校の「練習経験点を増やすイベキャラ」ランキングのページ（src/pages/success-koshokan-exp-ranking.html）を作る。
使い方： python3 tools/success_exp_ranking.py [../pawa-data/event-chars/chars.json] → python3 build.py
- 計算はギミック詳細検証（/success/koshokan/gimmick_detail/ の12章）で測った値だけを使う（推測で式を足さない）。
  ・デッキに入れるだけで付く分：デッキ6人の平均で決まる「デッキ全体の分」のうち、そのキャラ1人が平均に足す分。
    コツイベントボーナス 1%につき 0.81%÷6、基礎ボーナス 1につき 2.95%÷6（平均がコツ150%・基礎23を超えている時）。コツ125%未満・基礎19未満は125・19として数える。
  ・練習に来た時の分：基礎ボーナス 19を超えた分 1につき 約+0.51%、コツイベントボーナスは測った表（下の KOTSU）。
    表の値の間は直線でつなぐ。いるだけで付く分（全員同じ）は入れない。
- 基礎ボーナスは筋力・敏捷・技術・精神・変化球の合計（変化球も等倍、2026-11-30 確認）。
- Lv：PSR50（覚醒すべて込み）・SR45・SR35（SR覚醒・固有は込み、PSR覚醒は含まない）。chars.json の「表示」の値。
- Lvごとの表は上位 TOP 人、「全部」は上位 TOP_ALL 人。アイコンは pawa-data の event-chars/icons から src/img/success/koshokan_rank/ にコピーする。"""
import hashlib, html, json, sys
from pathlib import Path
from PIL import Image

here = Path(__file__).resolve().parent.parent
e = html.escape
chars_path = Path(sys.argv[1]) if len(sys.argv) > 1 else here.parent / "pawa-data/event-chars/chars.json"
chars = json.loads(chars_path.read_text(encoding="utf-8"))
ICON_DIR = chars_path.resolve().parent / "icons"
IMG_OUT = here / "src/img/success/koshokan_rank"
PAGE = here / "src/pages/success-koshokan-exp-ranking.html"
BASE = ["筋力ボーナス", "敏捷ボーナス", "技術ボーナス", "精神ボーナス", "変化球ボーナス"]   # 変化球も等倍で入る（2026-11-30 フリーレン1人デッキで確認）
PITCH = {"球速", "コントロール", "スタミナ", "変化球", "メンタル(投手)", "守備(投手)"}   # 投手の練習しか持たないキャラは除外（2026-11-29 管理人）
ALL = "全部"   # PSR50・SR45・SR35 をまぜたランキングのボタン名
LVS = [("PSR50", "PSR", 50), ("SR45", "SR", 45), ("SR35", "SR", 35)]
# PSR覚醒で基礎・コツが付くキャラだけ、「全部」に PSR46・PSR40 も入れる（2026-11-29 管理人）
AWAKE_LVS = [("PSR46", "PSR", 46), ("PSR40", "PSR", 40)]
LV_ORDER = ["PSR50", "PSR46", "PSR40", "SR45", "SR35"]
TOP = 30       # Lvごとの表（2026-11-29 管理人）
TOP_ALL = 50   # 「全部」の表
# 練習に来た時のコツイベントボーナスの分（ギミック詳細検証で測った値。260%は曙緋緒の例）
KOTSU = [(120, 0.0), (140, 1.8), (150, 3.0), (160, 4.3), (175, 7.1), (200, 9.8), (250, 17.0), (260, 17.9)]


def at(entry, rare, lv):
    """表示の値：指定Lv以下で一番高いLvの値（無ければ0）"""
    best, val = -1, 0
    for k, v in ((entry or {}).get("表示") or {}).get(rare, {}).items():
        if best < int(k) <= lv:
            best, val = int(k), v
    return val


def kotsu_here(x):
    if x <= KOTSU[0][0]:
        return 0.0
    for (a, ya), (b, yb) in zip(KOTSU, KOTSU[1:]):
        if x <= b:
            return ya + (yb - ya) * (x - a) / (b - a)
    raise SystemExit(f"コツイベントボーナス {x}% は測った範囲（{KOTSU[-1][0]}%まで）を超えています。値を測ってから KOTSU に足してください")


def full(c):
    return (f'[{c["二つ名"]}]' if c.get("二つ名") else "") + c["苗字"] + (c["名前"] or "")


def icon(c):
    base = f'{c["苗字"]}{c.get("名前") or ""}' + (f'_{c["二つ名"]}' if c.get("二つ名") else "")
    rid = "r" + hashlib.md5(c["name"].encode("utf-8")).hexdigest()[:8]
    for rare in ("PSR", "SR"):
        f = ICON_DIR / f"{base}_{rare}.png"
        if f.exists():
            out = IMG_OUT / f"{rid}.png"
            if not out.exists():
                IMG_OUT.mkdir(parents=True, exist_ok=True)
                Image.open(f).convert("RGBA").resize((80, 80), Image.LANCZOS).quantize(colors=128, method=Image.FASTOCTREE).save(out, optimize=True)
            return f'<img src="{{{{root}}}}img/success/koshokan_rank/{rid}.png" alt="" width="40" height="40" loading="lazy">'
    return '<span class="xr-noicon"></span>'


def name_cell(c, tag=""):
    nick = f'<small>[{e(c["二つ名"])}]</small>' if c.get("二つ名") else ""
    return f'<div class="xr-nm">{icon(c)}<div>{nick}<span>{e(c["苗字"] + (c["名前"] or ""))}</span>{tag}</div></div>'


def table(rows, kind, show_lv=False):
    body = ""
    rank, prev = 0, None
    for i, (score, c, ki, ko, lab) in enumerate(rows, 1):
        if score != prev:
            rank, prev = i, score
        lvcell = ('<td><div class="xr-lvs">' + "".join(f'<span class="xr-lv xr-lv-{x}">{x}</span>' for x in lab) + '</div></td>') if show_lv else ""
        body += (f'<tr><td class="xr-rk">{rank}</td><th>{name_cell(c)}</th>{lvcell}<td>{ki}</td><td>{ko}%</td>'
                 f'<td class="xr-sc{" xr-neg" if score < 0 else ""}">{"+" if score >= 0 else "−"}{abs(score):.1f}%</td></tr>')
    return ('<div class="cp-tbl-wrap"><table class="cp-tbl xr-tbl"><thead><tr><th>順位</th><th>キャラ</th>' + ("<th>Lv</th>" if show_lv else "") + '<th>基礎</th><th>コツ</th>'
            f'<th>{kind}</th></tr></thead><tbody>{body}</tbody></table></div>')


def ranking(score_of):
    out, every = {}, []
    for label, rare, lv in LVS:
        rows = []
        for c in chars:
            if c.get("得意練習") and set(c["得意練習"]) <= PITCH:
                continue
            b = c.get("bonus") or {}
            ki = sum(at(b.get(k), rare, lv) for k in BASE)
            ko = at(b.get("コツイベントボーナス"), rare, lv)
            s = round(score_of(ki, ko), 1)
            if ki or ko:
                rows.append((s, c, ki, ko, label))
        rows.sort(key=lambda r: (-r[0], -r[3], -r[2], r[1]["読み"] or ""))
        out[label] = rows[:TOP]
        every += rows
    for label, rare, lv in AWAKE_LVS:
        for c in chars:
            if c.get("得意練習") and set(c["得意練習"]) <= PITCH:
                continue
            b = c.get("bonus") or {}
            if not any((b.get(k) or {}).get("覚醒PSR") for k in BASE + ["コツイベントボーナス"]):
                continue
            ki = sum(at(b.get(k), rare, lv) for k in BASE)
            ko = at(b.get("コツイベントボーナス"), rare, lv)
            if ki or ko:
                every.append((round(score_of(ki, ko), 1), c, ki, ko, label))
    # PSR50・SR45・SR35 を全部まぜたランキング（同じキャラがLv違いで何度も出る。2026-11-29 管理人）
    every.sort(key=lambda r: (-r[0], -r[3], -r[2], r[1]["読み"] or "", LV_ORDER.index(r[4])))
    # 同じキャラでボーナスが同じLvは1行にまとめて、Lvだけ並べる（2026-11-29 管理人）
    merged, pos = [], {}
    for r in every:
        k = (r[1]["name"], r[2], r[3])
        if k in pos:
            merged[pos[k]][4].append(r[4])
        else:
            pos[k] = len(merged)
            merged.append((r[0], r[1], r[2], r[3], [r[4]]))
    out[ALL] = merged[:TOP_ALL]
    return out


deck = ranking(lambda ki, ko: ((max(ko, 125) - 150) * 0.81 + (max(ki, 19) - 23) * 2.95) / 6)
here_ = ranking(lambda ki, ko: max(0, ki - 19) * 0.51 + kotsu_here(ko))   # 2026-11-30 見直し（基礎18〜42で確認）


def section(sid, title, lead, formula, notes, data, kind):
    labs = [ALL] + [x[0] for x in LVS]   # 「全部」を一番左・最初に選択（2026-11-29 管理人）
    tabs = "".join(f'<button type="button" class="xr-tab{" on" if i == 0 else ""}" data-lv="{lab}">{lab}</button>' for i, lab in enumerate(labs))
    panes = "".join(f'<div class="xr-pane" data-lv="{lab}"{"" if i == 0 else " hidden"}>{table(data[lab], kind, lab == ALL)}</div>' for i, lab in enumerate(labs))
    return (f'<h3 class="sm-h" id="{sid}">{title}</h3>\n<p>{lead}</p>\n<div class="xr-f">{formula}</div>\n<div class="xr-box" data-sec="{sid}"><div class="xr-tabs">{tabs}</div>{panes}</div>\n'
            f'<p class="gx-note">{notes}</p>\n')


html_out = f"""<!--
title: 古書館高校（こしょかん）で練習経験点を増やすイベキャラランキング｜メインデッキ・練習に来た時｜パワプロアプリ攻略ベース
description: パワプロアプリのサクセス「古書館高校」で、メインデッキに入れると練習経験点（ギミック分）を大きく増やすイベキャラのランキングです。デッキに入れるだけで付く分と、練習に来た時の分の2部門を、PSR50・SR45・SR35で比べられます。
path: success/koshokan/exp_ranking/
nav: koshokan
crumb: 練習経験点を増やすイベキャラ
noindex: yes
-->
<!-- 中身は tools/success_exp_ranking.py が作る（手で書き換えない）。 -->
<style>.xr-tabs{{display:flex;gap:6px;margin:8px 0}}.xr-tab{{flex:1;padding:8px 0;border:2px solid #1f6f3a;background:#fff;color:#1f6f3a;font-weight:700;border-radius:6px;font-size:15px}}.xr-tab.on{{background:#1f6f3a;color:#fff}}
.xr-tbl td,.xr-tbl th{{text-align:center;vertical-align:middle;padding-left:3px;padding-right:3px}}.xr-tbl tbody th{{text-align:left}}.xr-nm{{display:flex;align-items:center;gap:6px}}.xr-nm img,.xr-noicon{{width:36px;height:36px;flex:none;border-radius:6px}}.xr-noicon{{display:inline-block;background:#e5e7eb}}
.xr-nm small{{display:block;font-size:11px;color:#555;line-height:1.2}}.xr-nm span{{font-weight:700;line-height:1.3}}.xr-rk{{font-weight:700;width:2.5em}}.xr-sc{{font-weight:700;color:#1e5bd8;white-space:nowrap}}.xr-sc.xr-neg{{color:#d22}}.xr-lv{{display:inline-block;padding:1px 3px;border:2px solid;border-radius:5px;font-size:11px;font-weight:700;white-space:nowrap;background:#fff}}.xr-f{{border:2px solid #1a5fd0;border-radius:8px;padding:8px 12px;margin:8px 0 12px;background:#fff;line-height:1.6}}.xr-f b{{color:#1a5fd0}}.xr-f small{{font-size:12px;color:#555}}.xr-lvs{{display:flex;flex-direction:column;align-items:center;gap:3px}}.xr-lv-PSR50{{border-color:#c48a00;color:#8a6100}}.xr-lv-PSR46{{border-color:#d2691e;color:#a24f12}}.xr-lv-PSR40{{border-color:#8b5a2b;color:#6e4520}}.xr-lv-SR45{{border-color:#7a3fc0;color:#5b2d94}}.xr-lv-SR35{{border-color:#1f6f3a;color:#1f6f3a}}</style>
<section class="phead"><p class="eyebrow">サクセス 古書館高校</p><h1><span class="mk"><i>練習経験点を増やすイベキャラ</i></span></h1><p>古書館高校で、メインデッキに入れると<span class="cp-nw">練習経験点を大きく増やす</span><span class="cp-nw">イベキャラのランキングです。</span></p></section>
<div class="prose">
  <p>古書館高校では、メインデッキのイベキャラの<b>基礎ボーナス</b>と<b>コツイベントボーナス</b>で、練習のギミック分（指南書などの効果で増える経験点）が増えます。増え方は2つあるので、2部門に分けています。</p>
  <ul>
    <li><b>デッキに入れるだけで付く分</b>：デッキ6人の平均で決まる分です。どの練習にも付きます。</li>
    <li><b>練習に来た時の分</b>：そのキャラが練習に来た時だけ足される分です。</li>
  </ul>
  <p>最初は「全部」（PSR50・SR45・SR35 をまぜたランキング）を表示しています。PSR50（覚醒をすべて含む）・SR45・SR35 のボタンで、Lvごとのランキングに切り替えられます。「全部」には、PSR覚醒で基礎・コツが付くキャラの PSR46・PSR40 も入れています。同じキャラでLvが違ってもボーナスが同じ時は1行にまとめて、Lvを並べています。Lvごとの表は上位{TOP}人、「全部」は上位{TOP_ALL}人を載せています。投手の練習しか得意練習に持たないキャラは除いています。</p>
{section("deck", "1.デッキに入れるだけで付く分", "デッキ全体の分（デッキ6人の平均で決まる分）のうち、そのキャラ1人分です。6人分を足すと、デッキ全体の分になります。", "<b>計算式</b><br><span class='cp-nw'>（コツイベントボーナス※−150）</span><span class='cp-nw'>×0.81%÷6</span><br><span class='cp-nw'>＋（基礎ボーナス※−23）</span><span class='cp-nw'>×2.95%÷6</span>", "※コツイベントボーナスは125%、基礎ボーナスは19より低いキャラは、その値（125%・19）として計算します。デッキの平均がコツイベントボーナス150%・基礎ボーナス23以下の時は、その分は付きません。基礎ボーナスの平均は小数点以下切り捨てなので、実際の値は少しずれることがあります。", deck, "上乗せ")}
{section("here", "2.練習に来た時の分", "そのキャラが練習に来た時に足される分です。", "<b>計算式</b><br><span class='cp-nw'>（基礎ボーナス−19）</span><span class='cp-nw'>×約0.51%</span><br><span class='cp-nw'>＋コツイベントボーナスの分</span><br><small>（140%で+1.8%、200%で+9.8%、250%で+17%など、測った値）</small>", "※測った値の間のコツイベントボーナスは、前後の値を直線でつないで計算しています。基礎ボーナス19以下の分は0です。いるだけで付く分（1人目+0.6%など）は全員同じなので入れていません。2人以上そろうと、1人ずつ足した計算より少し下がります。", here_, "上乗せ")}
  <p class="gx-note">※基礎ボーナスは筋力・敏捷・技術・精神・変化球ボーナスの合計です。</p>
</div>
<script>document.querySelectorAll('.xr-box').forEach(function(b){{b.querySelectorAll('.xr-tab').forEach(function(t){{t.addEventListener('click',function(){{b.querySelectorAll('.xr-tab').forEach(function(x){{x.classList.toggle('on',x===t)}});b.querySelectorAll('.xr-pane').forEach(function(p){{p.hidden=p.getAttribute('data-lv')!==t.getAttribute('data-lv')}})}})}})}})</script>
"""
PAGE.write_text(html_out, encoding="utf-8")
print("ok", PAGE.relative_to(here), {k: len(v) for k, v in deck.items()})
