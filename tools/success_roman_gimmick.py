"""ロマン開花學園ランキング（/ranking/roman/）の「ギミック貢献度」の表（src/ranking/parts/roman_gimmick.html）を作る。charpages.py が解説欄の下に差し込む。
使い方： python3 tools/success_roman_gimmick.py [../pawa-data/event-chars/chars.json] → python3 build.py
- 計算はギミック経験点解説（/success/roman/gimmick_detail/ の3〜6章・8章、2026-12-10 管理人の検証）の式だけを使う（推測で式を足さない）。
  ・キャラポイント（練習）＝0.1655×練習効果アップ＋0.0475×タッグボーナス＋0.00414×(タッグ−150)×(練習効果−10)（最後は両方超えたキャラだけ）
    開花試合 ＝0.1892×練習効果＋0.0547×タッグ＋0.00484×(タッグ−150)×(練習効果−10)
    タッグ150未満は150、練習効果10未満は10として数える。デッキ全体の分＝6人の合計−64.17（開花試合は−73.28）、0未満は0。
  ・デッキに入れるだけで付く分（1人分）＝キャラポイント−64.17÷6（開花試合は−73.28÷6）。6人分を足すとデッキ全体の分（古書館の表と同じ考え方）。
  ・練習に来た時の分＝0.0095×(タッグ−112)＋0.034×(練習効果−10)＋0.0008×(タッグ−150)×(練習効果−10)（同じく150・10に引き上げ、最後は両方超えた時だけ）。
- 12/10アップデート前に測った式（アップデートで変わったと公式が書いているのは花・一致しない種類・完全開花・Bランク開花試合・やる気で、タッグ・練習効果の式は未確認）。
- Lv・キャラの選び方・表の形は tools/success_exp_ranking.py（古書館）と同じ。表に出すのはロマンランキングに載っているキャラだけ。"""
import hashlib, html, json, sys
from pathlib import Path
from PIL import Image

here = Path(__file__).resolve().parent.parent
e = html.escape
chars_path = Path(sys.argv[1]) if len(sys.argv) > 1 else here.parent / "pawa-data/event-chars/chars.json"
chars = json.loads(chars_path.read_text(encoding="utf-8"))
ICON_DIR = chars_path.resolve().parent / "icons"
IMG_OUT = here / "src/img/success/roman_rank"
PAGE = here / "src/ranking/parts/roman_gimmick.html"
TAG, EFF = "スペシャルタッグボーナス", "練習効果アップ"
ALL = "全部"
LVS = [("PSR50", "PSR", 50), ("SR45", "SR", 45), ("SR35", "SR", 35)]
AWAKE_LVS = [("PSR46", "PSR", 46), ("PSR40", "PSR", 40)]   # PSR覚醒でタッグ・練習効果が付くキャラだけ「全部」に入れる
LV_ORDER = ["PSR50", "PSR46", "PSR40", "SR45", "SR35"]
RANKED = {x["name"] for v in json.loads((here / "src/ranking/ranking.json").read_text(encoding="utf-8"))["ranking"]["roman"]["ランク"].values() for x in v}
DECK_TH, KAIKA_TH = 64.17, 73.28


def at(entry, rare, lv):
    """表示の値：指定Lv以下で一番高いLvの値（無ければ0）"""
    best, val = -1, 0
    for k, v in ((entry or {}).get("表示") or {}).get(rare, {}).items():
        if best < int(k) <= lv:
            best, val = int(k), v
    return val


def point(t, f, a, b, c):
    t, f = max(t, 150), max(f, 10)
    return a * f + b * t + (c * (t - 150) * (f - 10) if t > 150 and f > 10 else 0)


def deck_p(t, f):
    return point(t, f, 0.1655, 0.0475, 0.00414) - DECK_TH / 6


def deck_k(t, f):
    return point(t, f, 0.1892, 0.0547, 0.00484) - KAIKA_TH / 6


def here_p(t, f):
    t, f = max(t, 150), max(f, 10)
    return 0.0095 * (t - 112) + 0.034 * (f - 10) + (0.0008 * (t - 150) * (f - 10) if t > 150 and f > 10 else 0)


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
            return f'<img src="{{{{root}}}}img/success/roman_rank/{rid}.png" alt="" width="40" height="40" loading="lazy">'
    return '<span class="xr-noicon"></span>'


def name_cell(c, lvs=""):
    nick = f'<small>[{e(c["二つ名"])}]</small>' if c.get("二つ名") else ""
    return f'<div class="xr-nm">{icon(c)}<div>{nick}<span>{e(c["苗字"] + (c["名前"] or ""))}</span>{lvs}</div></div>'


def score_cell(scores):
    """上乗せの欄。開花試合の値があれば、練習の値の下に小さく出す（320pxで表がはみ出さないように1列にまとめる）"""
    sign = lambda v: f'{"+" if v >= 0 else "−"}{abs(v):.1f}%'
    sub = f'<small class="xr-kk{" xr-neg" if scores[1] < 0 else ""}">(試合{sign(scores[1])})</small>' if len(scores) > 1 else ""
    return f'<td class="xr-sc{" xr-neg" if scores[0] < 0 else ""}">{sign(scores[0])}{sub}</td>'


def raw(v, low):
    """ボーナスの値。下限より低い時は「→下限」も出す（ギミック経験点解説9章と同じ書き方）"""
    return f'{v}<small class="xr-up">→{low}</small>' if v < low else str(v)


def table(rows, heads, show_lv=False):
    body, rank, prev = "", 0, None
    for i, (scores, c, t, f, lab) in enumerate(rows, 1):
        if scores[0] != prev:
            rank, prev = i, scores[0]
        # 「全部」のLvはキャラ名の下に出す（Lvの列を作ると375pxで名前が1文字ずつ折り返すため）
        lvs = ('<div class="xr-lvs">' + "".join(f'<span class="xr-lv xr-lv-{x}">{x}</span>' for x in lab) + '</div>') if show_lv else ""
        body += (f'<tr><td class="xr-rk">{rank}</td><th>{name_cell(c, lvs)}</th><td>{raw(t, 150)}</td><td>{raw(f, 10)}</td>'
                 + score_cell(scores) + '</tr>')
    return ('<div class="cp-tbl-wrap"><table class="cp-tbl xr-tbl"><thead><tr><th>順位</th><th>キャラ</th>'
            + f'<th>タッグ</th><th>練習<br>効果</th><th>{heads}</th>' + f'</tr></thead><tbody>{body}</tbody></table></div>')


def ranking(score_fns):
    calc = lambda t, f: tuple(round(fn(t, f), 1) for fn in score_fns)
    vals = lambda c, rare, lv: (at((c.get("bonus") or {}).get(TAG), rare, lv), at((c.get("bonus") or {}).get(EFF), rare, lv))
    out, every = {}, []
    for label, rare, lv in LVS:
        rows = []
        for c in chars:
            if c["name"] in RANKED:
                t, f = vals(c, rare, lv)
                rows.append((calc(t, f), c, t, f, label))
        rows.sort(key=lambda r: (tuple(-s for s in r[0]), -r[2], -r[3], r[1]["読み"] or ""))
        out[label] = rows
        every += rows
    for label, rare, lv in AWAKE_LVS:
        for c in chars:
            b = c.get("bonus") or {}
            if c["name"] in RANKED and any((b.get(k) or {}).get("覚醒PSR") for k in (TAG, EFF)):
                t, f = vals(c, rare, lv)
                every.append((calc(t, f), c, t, f, label))
    every.sort(key=lambda r: (tuple(-s for s in r[0]), -r[2], -r[3], r[1]["読み"] or "", LV_ORDER.index(r[4])))
    merged, pos = [], {}   # 同じキャラでボーナスが同じLvは1行にまとめる
    for r in every:
        k = (r[1]["name"], r[2], r[3])
        if k in pos:
            merged[pos[k]][4].append(r[4])
        else:
            pos[k] = len(merged)
            merged.append((r[0], r[1], r[2], r[3], [r[4]]))
    out[ALL] = merged
    return out


deck = ranking([deck_p, deck_k])
come = ranking([here_p])


def section(sid, title, lead, formula, notes, data, heads):
    labs = [ALL] + [x[0] for x in LVS]
    tabs = "".join(f'<button type="button" class="xr-tab{" on" if i == 0 else ""}" data-lv="{lab}">{lab}</button>' for i, lab in enumerate(labs))
    panes = "".join(f'<div class="xr-pane" data-lv="{lab}"{"" if i == 0 else " hidden"}>{table(data[lab], heads, lab == ALL)}</div>' for i, lab in enumerate(labs))
    return (f'<h3 class="sm-h" id="{sid}">{title}</h3>\n<p>{lead}</p>\n<div class="xr-f">{formula}</div>\n<p class="gx-note">{notes}</p>\n'
            f'<div class="xr-box" data-sec="{sid}"><div class="xr-tabs">{tabs}</div>{panes}</div>\n')


nw = lambda s: f"<span class='cp-nw'>{s}</span>"
html_out = f"""<!-- 中身は tools/success_roman_gimmick.py が作る（手で書き換えない）。 -->
<style>.xr-tabs{{display:flex;gap:6px;margin:8px 0}}.xr-tab{{flex:1;padding:8px 0;border:2px solid #1f6f3a;background:#fff;color:#1f6f3a;font-weight:700;border-radius:6px;font-size:15px}}.xr-tab.on{{background:#1f6f3a;color:#fff}}
.xr-tbl td,.xr-tbl th{{text-align:center;vertical-align:middle;padding-left:3px;padding-right:3px}}.xr-tbl tbody th{{text-align:left}}.xr-nm{{display:flex;align-items:center;gap:6px}}.xr-nm img,.xr-noicon{{width:36px;height:36px;flex:none;border-radius:6px}}.xr-noicon{{display:inline-block;background:#e5e7eb}}
.xr-nm small{{display:block;font-size:11px;color:#555;line-height:1.2}}.xr-nm span{{font-weight:700;line-height:1.3}}.xr-rk{{font-weight:700;width:2.5em}}.xr-sc{{font-weight:700;color:#1e5bd8;white-space:nowrap}}.xr-sc.xr-neg{{color:#d22}}.xr-kk{{display:block;font-size:11px;color:#1e5bd8}}.xr-kk.xr-neg{{color:#d22}}.xr-tbl thead small{{font-size:10px;font-weight:400}}.xr-up{{display:block;font-size:11px;color:#555;white-space:nowrap}}.xr-lv{{display:inline-block;padding:1px 3px;border:2px solid;border-radius:5px;font-size:11px;font-weight:700;white-space:nowrap;background:#fff}}.xr-f{{border:2px solid #1a5fd0;border-radius:8px;padding:8px 12px;margin:8px 0 12px;background:#fff;line-height:1.6}}.xr-f b{{color:#1a5fd0}}.xr-f small{{font-size:12px;color:#555}}.xr-lvs{{display:flex;flex-wrap:wrap;gap:3px;margin-top:2px}}.xr-kk{{white-space:nowrap}}.xr-lv-PSR50{{border-color:#c48a00;color:#8a6100}}.xr-lv-PSR46{{border-color:#d2691e;color:#a24f12}}.xr-lv-PSR40{{border-color:#8b5a2b;color:#6e4520}}.xr-lv-SR45{{border-color:#7a3fc0;color:#5b2d94}}.xr-lv-SR35{{border-color:#1f6f3a;color:#1f6f3a}}@media (max-width:340px){{.xr-tbl{{font-size:12.5px}}.xr-tbl td,.xr-tbl th{{padding-left:2px;padding-right:2px}}.xr-nm{{gap:3px}}.xr-nm img,.xr-noicon{{width:28px;height:28px}}.xr-lv{{font-size:10px;padding:1px 2px}}}}.xr-warn{{border:2px solid #d32f2f;border-radius:8px;padding:10px 12px;margin:0 0 14px;background:#fff5f5;color:#d32f2f;font-weight:700}}</style>
<section class="cp-sec" id="gimmick"><h2>ギミック貢献度</h2>
<div class="prose">
<div class="xr-warn">12/10アップデート前の計算です。アップデート後の調整で変更されている可能性があります。</div>
<p>才能の種で増える練習の経験点と、開花試合の経験点に、それぞれのキャラがどれだけ貢献するかの表です。計算式は<a href="../../success/roman/gimmick_detail/">ギミック経験点解説</a>で検証したものです。</p>
{section("deck", "1.デッキに入れるだけで付く分", "デッキ全体の分（デッキ6人のキャラポイントの合計で決まる分）のうち、そのキャラ1人分です。6人分を足すと、デッキ全体の分になります。デッキキャラがいない練習にも付きます。",
         "<b>計算式</b><br>" + nw("キャラポイント") + nw("−10.70") + "<br>" + nw("キャラポイント＝") + nw("0.1655×練習効果") + nw("＋0.0475×タッグ") + nw("＋0.00414×（タッグ−150）") + nw("×（練習効果−10）") + "<br><small>（開花試合は 0.1892×練習効果＋0.0547×タッグ＋0.00484×（タッグ−150）×（練習効果−10）−12.21）</small>",
         "※タッグボーナス150未満は150、練習効果アップ10未満は10として計算します（表の「→」）。最後の掛け算は、タッグボーナス150超え・練習効果アップ10超えの両方を満たすキャラだけです。6人分の合計がマイナスの時は0です。",
         deck, "練習<br>上乗せ<br><small class='cp-nw'>(開花試合)</small>")}
{section("here", "2.練習に来た時の分", "そのキャラが練習に来た時に足される分です（練習の種の分だけ）。2人以上来た時は、そのまま足し算です。",
         "<b>計算式</b><br>" + nw("0.0095×（タッグ−112）") + nw("＋0.034×（練習効果−10）") + "<br>" + nw("＋0.0008×（タッグ−150）") + nw("×（練習効果−10）"),
         "※ここでもタッグボーナス150未満は150、練習効果アップ10未満は10として計算し、最後の掛け算は両方を超えたキャラだけです。",
         come, "上乗せ")}
  <p class="gx-note">※「タッグ」はスペシャルタッグボーナス（%）、「練習効果」は練習効果アップ（%）です。</p>
</div>
</section>
<script>document.querySelectorAll('.xr-box').forEach(function(b){{b.querySelectorAll('.xr-tab').forEach(function(t){{t.addEventListener('click',function(){{b.querySelectorAll('.xr-tab').forEach(function(x){{x.classList.toggle('on',x===t)}});b.querySelectorAll('.xr-pane').forEach(function(p){{p.hidden=p.getAttribute('data-lv')!==t.getAttribute('data-lv')}})}})}})}})</script>
"""
PAGE.parent.mkdir(parents=True, exist_ok=True)
PAGE.write_text(html_out, encoding="utf-8")
print("ok", PAGE.relative_to(here), {k: len(v) for k, v in deck.items()})
