# イベントまとめ（/event/<id>/・/event/campaign/・/event/past/）を src/event/*.json から作る。build.py から呼ばれる。（2026-12-12 管理人）
# ・独立ページのイベント（ダイスチャレンジ・塔など）：src/event/<id>.json（"kind": "page"）→ /event/<id>/
# ・それ以外のキャンペーン：src/event/campaign.json の items にまとめる → /event/campaign/「現在開催中のキャンペーン」
# ・終わったもの：/event/past/「過去のイベント」に並べる（ガチャの「過去のガチャ」と同じ考え方）
# 期限で自動で外れる（2026-11-22 管理人ルール）：end（日本時間、この時刻から終了扱い）を過ぎたら
#   ・トップの「イベント」欄のカード、キャンペーンページの項目はページ内スクリプトで消える（ビルドし直さなくても消える）
#   ・過去のイベントの表の行はページ内スクリプトで出てくる
#   start を書いた項目（予告だけ出ているもの）は start の時刻まで出さない
# 中身はゲーム内のお知らせに書いてある値だけを書く（推測で書かない）。公式ページへのリンクは載せない。
import html as _h, json, re
from datetime import datetime, timedelta, timezone

e = _h.escape
JST = timezone(timedelta(hours=9))
PAST_PATH = "event/past/"
CAMP_PATH = "event/campaign/"


def _dt(s):
    return datetime.fromisoformat(s).replace(tzinfo=JST) if s else None


def _now():
    import os
    s = os.environ.get("BUILD_NOW_JST")   # build.py と同じ。BUILD_NOW_JST=2026-12-20T03:00 で時刻を指定して試せる
    return datetime.fromisoformat(s).replace(tzinfo=JST) if s else datetime.now(JST)


def _ended(x):
    return bool(x.get("end")) and _now() >= _dt(x["end"])


def _started(x):
    return not x.get("start") or _now() >= _dt(x["start"])


def _start_key(x):
    """トップ「イベント」欄の並び順に使う開始日時（2026-12-14 管理人：開始日時が新しいものほど左上）。
    start があればそれ、無ければ periods の1行目（開催期間）の「YYYY年M月D日 … H:MM ～」、それも無ければ past_period の「YYYY/M/D～」。
    「メンテナンス後」など時刻の書いていない日は、その日の 0:00 として扱う（同じ日に時刻つきの物があればそちらが新しい扱い）。"""
    if x.get("start"):
        return _dt(x["start"])
    if x.get("periods"):
        head = x["periods"][0][1].split("～")[0]
        m = re.search(r"(\d{4})年(\d{1,2})月(\d{1,2})日", head)
        if m:
            t = re.search(r"(\d{1,2}):(\d{2})", head[m.end():])
            return datetime(int(m[1]), int(m[2]), int(m[3]), int(t[1]) if t else 0, int(t[2]) if t else 0, tzinfo=JST)
    m = re.match(r"(\d{4})/(\d{1,2})/(\d{1,2})", x.get("past_period", ""))
    if m:
        return datetime(int(m[1]), int(m[2]), int(m[3]), tzinfo=JST)
    return datetime(2000, 1, 1, tzinfo=JST)   # 開始日の分からない物は一番後ろ


def _iso(s):
    return _dt(s).isoformat()


def _txt(s):
    """文字の色指定：{赤:…} {青:…} {太:…}（ほかのページと同じ書き方）"""
    import re
    s = e(s)
    s = re.sub(r"\{赤:(.*?)\}", r'<span class="ev-red">\1</span>', s)
    s = re.sub(r"\{青:(.*?)\}", r'<span class="ev-blue">\1</span>', s)
    s = re.sub(r"\{太:(.*?)\}", r"<b>\1</b>", s)
    return s.replace("\n", "<br>")


def _cell(c, nw=False):
    """表のマス。スマホで「パワストー/ン×1」「ストアメダ/ル×1,500」のように言葉の途中で割れないようにする"""
    import re
    c = str(c)
    if nw:
        return f'<td class="nw">{_txt(c)}</td>'
    m = re.fullmatch(r"(.+?)(×[\d,]+)", c) if "\n" not in c else None
    if m:   # 「アイテム名」と「×数」の間でだけ折り返す（長い名前は名前の中でも折り返す）
        name = _txt(m.group(1))
        name = f'<span class="cp-nw">{name}</span>' if len(m.group(1)) <= 9 else name
        return f'<td>{name}<wbr><span class="cp-nw">{_txt(m.group(2))}</span></td>'
    if c == "所持上限まで交換可":
        return '<td><span class="cp-nw">所持上限まで</span><wbr><span class="cp-nw">交換可</span></td>'
    m = re.fullmatch(r"(ダイスコインを)(累計[\d,]+コイン分)(獲得する)", c)
    if m:
        return "<td>" + "<wbr>".join(f'<span class="cp-nw">{_txt(x)}</span>' for x in m.groups()) + "</td>"
    return f"<td>{_txt(c)}</td>"


def _table(t):
    nwc = set(t.get("nw_cols", []))
    head = "".join(f'<th scope="col"{' class="nw"' if i in nwc else ""}>{_txt(h)}</th>' for i, h in enumerate(t["head"]))
    wdc = set(t.get("word_cols", []))   # 空白で区切った語の途中では改行しない列（「リアタイカップ 1stシリーズ」など）

    def cell(i, c):
        if i in wdc and " " in c:
            def word(w):   # 「2026年12月14日（月）」は曜日の前でだけ改行してよい（狭い画面用）
                return "<wbr>".join(f'<span class="cp-nw">{_txt(x)}</span>' for x in re.split(r"(?<=\d日)(?=（)", w) if x)
            def words(x):
                return "<wbr> ".join(word(w) for w in x.split(" "))
            if " ～ " in c:   # 期間は「開始 ～」と「終了」を別の行にする
                a, b = c.split(" ～ ", 1)
                return f"<td>{words(a)} ～<br>{words(b)}</td>"
            return f"<td>{words(c)}</td>"
        return _cell(c, i in nwc)
    rows = "".join("<tr>" + "".join(cell(i, c) for i, c in enumerate(r)) + "</tr>" for r in t["rows"])
    cls = "ev-t" + (" " + t["class"] if t.get("class") else "")
    return f'<div class="tablewrap"><table class="{cls}"><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div>'


def _blocks(bs, h="h2"):
    out = []
    for b in bs:
        if b.get("details"):   # 開閉ボタン（中に blocks を入れる。長い表を格納する時用）
            d = b["details"]
            out.append(f'<details class="rs-old ev-det"><summary>{_txt(d["summary"])}</summary><div class="rs-old-in">'
                       + _blocks(d["blocks"], h) + "</div></details>")
            continue
        if b.get("h"):
            out.append(f'<{h}{" id=" + chr(34) + b["id"] + chr(34) if b.get("id") else ""}>{_txt(b["h"])}</{h}>')
        if b.get("h3"):
            out.append(f'<h3>{_txt(b["h3"])}</h3>')
        for p in b.get("p", []):
            out.append(f"<p>{_txt(p)}</p>")
        if b.get("ul"):
            out.append("<ul>" + "".join(f"<li>{_txt(x)}</li>" for x in b["ul"]) + "</ul>")
        for p in b.get("p2", []):   # 箇条書きの後に続ける文
            out.append(f"<p>{_txt(p)}</p>")
        if b.get("table"):
            out.append(_table(b["table"]))
        if b.get("notes"):
            out.append('<ul class="ev-notes">' + "".join(f"<li>{_txt(x)}</li>" for x in b["notes"]) + "</ul>")
    return "\n".join(out)


def _pd(v):
    """「A ～ B」の A・B の途中で改行しない"""
    if " ～ " not in v:
        return _txt(v)
    a, b = v.split(" ～ ", 1)
    return f'<span class="cp-nw">{_txt(a)} ～</span><wbr> <span class="cp-nw">{_txt(b)}</span>'


def _periods(ps):
    rows = "".join(f'<tr><th scope="row">{e(k)}</th><td>{_pd(v)}</td></tr>' for k, v in ps)
    return f'<div class="tablewrap"><table class="ev-pd"><tbody>{rows}</tbody></table></div>'


SOURCE_NOTE = '<p class="muted ev-src">※ゲーム内のお知らせ（{d}時点）の内容をもとにまとめています。都合により内容や期間が変わることがあります。</p>'

# ページ内スクリプト：data-eend を過ぎたら消す・data-estart まで隠す・data-eshow を過ぎたら出す。
# 消した結果キャンペーンが1つも無くなったら「現在開催中のキャンペーンはありません」を出す（.ev-empty）。
EV_SCRIPT = ("<script>(function(){var n=Date.now();"
             "document.querySelectorAll('[data-eend]').forEach(function(x){if(n>=Date.parse(x.getAttribute('data-eend')))x.parentNode.removeChild(x)});"
             "document.querySelectorAll('[data-estart]').forEach(function(x){if(n>=Date.parse(x.getAttribute('data-estart')))x.removeAttribute('hidden')});"
             "document.querySelectorAll('[data-eshow]').forEach(function(x){if(n>=Date.parse(x.getAttribute('data-eshow')))x.removeAttribute('hidden')});"
             "document.querySelectorAll('.ev-empty').forEach(function(x){var s=document.querySelectorAll(x.getAttribute('data-of'));"
             "var v=0;s.forEach(function(y){if(!y.hidden)v++});if(!v)x.removeAttribute('hidden')})})();</script>")


def _page(ev):
    path = f'event/{ev["id"]}/'
    meta = (f'title: {ev["seo_title"]}｜パワプロアプリ攻略ベース\n'
            f'description: {ev["description"]}\n'
            f"path: {path}\nnav: home\ncrumb: {ev['title']}\n")
    toc = "".join(f'<li><a href="#{b["id"]}">{e(b["h"])}</a></li>' for b in ev["blocks"] if b.get("id"))
    ended = f'<p class="ev-endmsg" hidden data-eshow="{_iso(ev["end"])}">このイベントは終了しました。</p>' if ev.get("end") else ""
    body = (f'<section class="phead"><p class="eyebrow">イベント</p><h1><span class="mk"><i>{e(ev["title"])}</i></span></h1>'
            f'<p>{_txt(ev["lead"])}</p></section>\n{ended}\n<div class="prose">\n'
            + (f'<h2 id="period">開催期間</h2>\n{_periods(ev["periods"])}\n' if ev.get("periods") else "")
            + f'<nav class="toc" aria-label="このページの目次"><b>もくじ</b><ol>'
            + ('<li><a href="#period">開催期間</a></li>' if ev.get("periods") else "") + f'{toc}</ol></nav>\n'
            + _blocks(ev["blocks"]) + "\n" + SOURCE_NOTE.format(d=e(ev["as_of"])) + "\n</div>\n" + EV_SCRIPT + "\n")
    return path, f"<!--\n{meta}-->\n" + body


def _campaign_page(c):
    items = [x for x in c["items"] if not _ended(x)]
    meta = (f'title: 現在開催中のキャンペーンまとめ（概要・報酬）｜パワプロアプリ攻略ベース\n'
            f'description: {c["description"]}\n'
            f"path: {CAMP_PATH}\nnav: home\ncrumb: 現在開催中のキャンペーン\n")
    toc, secs = [], []
    for x in items:
        attr = f' data-eend="{_iso(x["end"])}"' if x.get("end") else ""
        if not _started(x):
            attr += f' hidden data-estart="{_iso(x["start"])}"'
        toc.append(f'<li{attr}><a href="#{x["id"]}">{e(x["title"])}</a></li>')
        secs.append(f'<section class="ev-c"{attr}>\n<h2 id="{x["id"]}">{_txt(x["title"])}</h2>\n{_periods(x["periods"])}\n'
                    + _blocks(x.get("blocks", []), "h3") + "\n</section>")
    body = (f'<section class="phead"><p class="eyebrow">イベント</p><h1><span class="mk"><i>現在開催中のキャンペーン</i></span></h1>'
            f'<p>{_txt(c["lead"])}</p></section>\n<div class="prose">\n'
            f'<nav class="toc" aria-label="このページの目次"><b>もくじ</b><ol>{"".join(toc)}</ol></nav>\n'
            + "\n".join(secs) + "\n"
            '<p class="ev-empty" hidden data-of=".ev-c">現在開催中のキャンペーンは<span class="cp-nw">ありません。</span></p>\n'
            + SOURCE_NOTE.format(d=e(c["as_of"])) + "\n</div>\n" + EV_SCRIPT + "\n")
    return f"<!--\n{meta}-->\n" + body


def _plabel(x):
    return x.get("past_period") or ""


def _past_page(rows):
    """rows＝［(終了日時, 名前, 期間の文字, リンク先 or None, まだ期間中か)］終了日時が新しい順"""
    shown = [r for r in rows if not r[4]]
    noindex = not shown   # 終わったイベントが1つも無い間は検索に出さない（中身の無いページになるため）＝ページを作らない
    meta = ("title: 過去のイベント（終了したイベント・キャンペーンまとめ）｜パワプロアプリ攻略ベース\n"
            "description: パワプロアプリで2026年12月以降に開催された、終了したイベント・キャンペーンをまとめています。\n"
            f"path: {PAST_PATH}\nnav: home\ncrumb: 過去のイベント\n" + ("noindex: yes\n" if noindex else ""))
    trs = []
    for end, name, pd, link, wait in rows:
        attr = f' hidden data-eshow="{end.isoformat()}"' if wait else ""
        nm = f'<a href="{{{{root}}}}{link}">{e(name)}</a>' if link else e(name)
        trs.append(f'<tr class="ev-pr"{attr}><td class="ev-pn">{nm}</td><td class="ev-pp">{_txt(pd)}</td></tr>')
    body = ('<section class="phead"><p class="eyebrow">イベント</p><h1><span class="mk"><i>過去のイベント</i></span></h1>'
            '<p><span class="cp-nw">2026年12月以降に</span><span class="cp-nw">開催された、</span><span class="cp-nw">終了したイベント・</span><span class="cp-nw">キャンペーンを</span>'
            '<span class="cp-nw">まとめています。</span></p></section>\n<div class="prose">\n'
            '<div class="tablewrap"><table class="ev-past"><thead><tr><th>イベント・キャンペーン</th><th>期間</th></tr></thead><tbody>\n'
            + "\n".join(trs) + "\n</tbody></table></div>\n"
            '<p class="ev-empty" hidden data-of=".ev-pr">まだ終了したイベントは<span class="cp-nw">ありません。</span></p>\n'
            '<p class="muted">独立したページのあるイベントは、名前を押すとそのページを開きます。</p>\n</div>\n' + EV_SCRIPT + "\n")
    return not noindex, f"<!--\n{meta}-->\n" + body


def generate(src):
    """戻り値：(ページの一覧, トップ「イベント」欄のカードのHTML)"""
    d = src / "event"
    if not d.exists():
        return [], ""
    pages, cards, past = [], [], []
    camp = None
    for f in sorted(d.glob("*.json")):
        ev = json.loads(f.read_text(encoding="utf-8"))
        if ev.get("kind") not in ("page", "campaigns"):   # news_state.json（お知らせの自動確認の記録）などはページではない
            continue
        if ev.get("kind") == "campaigns":
            camp = ev
            continue
        path, page = _page(ev)
        pages.append(page)
        end = _dt(ev.get("end"))
        if end:
            past.append((end, ev["title"], ev["past_period"], path, not _ended(ev)))
        if not _ended(ev):
            attr = f' data-eend="{end.isoformat()}"' if end else ""
            cards.append((_start_key(ev), ev.get("order", 50), f'<a class="scard ecard"{attr} href="{{{{root}}}}{path}">'
                                               + (f'<span class="th"><img src="{{{{root}}}}{ev["card_img"]}" alt="" loading="lazy"></span>' if ev.get("card_img") else "")
                                               + f'<h3>{ev["card_title"]}</h3><p>{ev["card"]}</p><span class="go" aria-hidden="true">→</span></a>'))
    if camp:
        pages.append(_campaign_page(camp))
        for x in camp["items"]:
            if x.get("end"):
                past.append((_dt(x["end"]), x["title"], x["past_period"], None, not _ended(x)))
        live = [_start_key(x) for x in camp["items"] if not _ended(x) and _started(x)]   # キャンペーンのカードは、開催中の項目のうち一番新しい開始日時で並べる
        cards.append((max(live) if live else datetime(2000, 1, 1, tzinfo=JST), camp.get("order", 90), f'<a class="scard" href="{{{{root}}}}{CAMP_PATH}"><h3><span class="cp-nw">現在開催中の</span><span class="cp-nw">キャンペーン</span></h3>'
                                             f'<p>{camp["card"]}</p><span class="go" aria-hidden="true">→</span></a>'))
    past.sort(key=lambda r: (r[0], r[1]), reverse=True)
    past_ok, past_page = _past_page(past)
    pages.append(past_page)
    cards.sort(key=lambda c: (-c[0].timestamp(), c[1]))   # 開始日時が新しい順（同じ日時なら order の小さい順）。今後足すイベントも自動でこの順に入る
    html = [c for _, _, c in cards]
    if past_ok:   # 検索に出すページから作りかけ（noindex）ページへはリンクしない（2026-11-29 管理人）
        html.append(f'<a class="scard" href="{{{{root}}}}{PAST_PATH}"><h3>過去のイベント</h3><p>終了したイベント・キャンペーンを<span class="cp-nw">まとめています。</span></p><span class="go" aria-hidden="true">→</span></a>')
    if any("data-eend" in c for c in html):
        html.append("<script>(function(){var n=Date.now();document.querySelectorAll('.ecard[data-eend]').forEach(function(x){"
                    "if(n>=Date.parse(x.getAttribute('data-eend')))x.parentNode.removeChild(x)})})();</script>")
    return pages, "\n  ".join(html)
