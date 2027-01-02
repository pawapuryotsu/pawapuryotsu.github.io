"""サクセスの新シナリオのトップ（src/pages/success-<キー>.html）と子ページの「カード型リンク欄」を作る。
西球記（tools/pawaque_saikyuki_top.py）と同じ形（2026-11-20 管理人「パワクエ西球記のような形」）。
設定は src/success_data/<ファイル>.json（名前・配信日・子ページ）。値は管理人が教えてくれたものだけを入れる（推測で書かない）。
使い方： python3 tools/success_scenario_top.py [src/success_data/new_scenario.json] → python3 build.py
- 子ページの「準備OK」が false のカードは出さない（中身が入ったら true に。そのページの noindex: yes も消す）。
- おすすめデッキ（decks/<キー>/）とイベキャラランキング（ranking/<キー>/）は、ロマン開花・アンドロメダと同じ仕組みのページにリンクする。
- カードは更新日（sk_updated、デッキまとめは一番新しい育成日も）か公開日の新しい方が新しいページから左上に並ぶ（2026-12-27 管理人）。サイトの外のリンクは一番後ろ。
- ページの先頭に sk_updated: YYYY-MM-DD を書くと、カードに緑太字「※○/○更新!」が出て7日後14時に消える（西球記と同じ）。
- ランキングのカードは ranking.json の各ランキングに "sk_updated": "YYYY-MM-DD" を書くと同じ緑太字が出る。
- カードの文字の途中で折り返したくない時は「表示名」に HTML（cp-nw の span）で書く。
- json の「概要」（実装日・空きイベント数・金特・所持経験点上限・所属キャラ）から、トップの <!-- SCABOUT:START/END --> に概要の表を作る。空欄は「調査中」。
- ページの <!-- SCTOP:START/END -->（トップ）と <!-- SKNAV:START/END -->（子ページ）の間を書き換える。"""
import datetime as _dt, html, json, re, subprocess, sys
from pathlib import Path

here = Path(__file__).resolve().parent.parent
e = html.escape
cfg_path = Path(sys.argv[1]) if len(sys.argv) > 1 else here / "src/success_data/new_scenario.json"
C = json.loads(cfg_path.read_text(encoding="utf-8"))
KEY = C["キー"]
NAME = C["名前"] or "新シナリオ"
page = here / f"src/pages/success-{KEY}.html"

JST = _dt.timezone(_dt.timedelta(hours=9))
UPD = {}
PUB = {}   # ページ先頭の published: （公開日を指定したページ）
for _f in (here / "src/pages").glob("*.html"):
    _h = _f.read_text(encoding="utf-8")[:1500]
    _p = re.search(r"^path: *(\S+)", _h, re.M)
    _u = re.search(r"^sk_updated: *(\d{4}-\d{2}-\d{2})", _h, re.M)
    _pb = re.search(r"^published: *(\d{4}-\d{2}-\d{2})", _h, re.M)
    if _p and _u:
        UPD[_p.group(1)] = _u.group(1)
    if _p and _pb:
        PUB[_p.group(1)] = _pb.group(1)
# デッキまとめ（decks/<キー>/）はデッキを足した日（いちばん新しい育成日）も更新日として並び順に使う（build.py の「最近の更新」と同じ）
DECK_DATE = {}
for _school, _block in re.findall(r"^  (\w+):\{title:(.*?)(?=^  \w+:\{title:|\Z)", (here / "src/decks.js").read_text(encoding="utf-8"), re.S | re.M):
    _d = re.findall(r'date:"(\d{4}-\d{2}-\d{2})"', _block)
    if _d:
        DECK_DATE[f"decks/{_school}/"] = max(_d)
# ランキング（ranking.json から作るページ）は各ランキングの "sk_updated": "YYYY-MM-DD" で同じ緑太字を出す（2026-12-10 管理人「12/10更新を入れて」）
for _r in json.loads((here / "src/ranking/ranking.json").read_text(encoding="utf-8"))["ranking"].values():
    if _r.get("sk_updated") and _r.get("path"):
        UPD[_r["path"]] = _r["sk_updated"]


def upd_tag(href):
    # デッキまとめは、デッキを足した日（一番新しい育成日）も更新日として「※○/○更新!」を出す（2027-01-02 管理人「デッキ更新しても更新日が出てない」）
    d = max(UPD.get(href, ""), DECK_DATE.get(href, ""))
    if not d:
        return ""
    day = _dt.date.fromisoformat(d)
    end = _dt.datetime.combine(day + _dt.timedelta(days=7), _dt.time(14, 0), JST)
    if _dt.datetime.now(JST) >= end:
        return ""
    return f'<span class="sk-upd" data-end="{end.isoformat()}">※{day.month}/{day.day}更新!</span>'


UPD_JS = ("  <script>(function(){var n=Date.now();document.querySelectorAll('.sk-upd[data-end]').forEach(function(e){"
          "if(n>=Date.parse(e.getAttribute('data-end')))e.parentNode.removeChild(e)})})();</script>")


def href_of(c):
    if c.get("リンク"):   # http で始まるものはサイトの外（例：ロマン開花のコスト計算ツール）   # 既にあるページへのリンク（例：有能キャラ予想 ranking/next_batter/、2026-11-22 管理人）
        return c["リンク"]
    if c["キー"] == "decks":
        return f"decks/{KEY}/"
    if c["キー"] == "ranking":
        return f"ranking/{KEY}/"
    return f"success/{KEY}/{c['キー']}/"


def pub_date(href):
    """公開日：published: があればその日、無ければ docs/<path>index.html を最初にコミットした日（build.py と同じ）。まだコミットしていないページは今日"""
    if href in PUB:
        return PUB[href]
    r = subprocess.run(["git", "log", "--diff-filter=A", "--format=%cs", "--", f"docs/{href}index.html"],
                       cwd=here, capture_output=True, text=True).stdout.split()
    return min(r) if r else _dt.date.today().isoformat()


def sort_date(c):
    """並び順に使う日：更新日（sk_updated）か公開日の新しい方。サイトの外のリンク（コスト計算ツールなど）は日付が無いので一番後ろ"""
    href = href_of(c)
    if href.startswith("http"):
        return ""
    return max(UPD.get(href, ""), DECK_DATE.get(href, ""), pub_date(href))


def ordered(cs):
    # リンク欄のカードは、更新日（無ければ公開日）が新しいページから左上に並べる。同じ日は json の順（2026-12-27 管理人、古書館・ロマン・今後のシナリオ全部）
    return sorted(cs, key=sort_date, reverse=True)


CUR = None


def card(c):
    if not c.get("準備OK"):
        # 準備中のページはカードごと出さない（2026-11-29 管理人：作りかけの表示を無くす。AdSense 対策）
        return None
    href = href_of(c)
    img = c.get("画像") or C.get("ロゴ画像")
    th = (f'<span class="sk-th sk-img"><img src="{{{{root}}}}{e(img)}" alt="{e(c["名前"])}" loading="lazy"></span>' if img
          else '<span class="sk-th"></span>')   # 画像が無い時は空の枠（2026-11-29）
    th += f'<span class="sk-l">{c.get("表示名") or e(c["名前"])}</span>{upd_tag(href)}<span class="sk-s">{c.get("説明", "")}</span>'
    if href == CUR:
        return f'    <span class="sk-c sk-cur" aria-current="page">{th}<span class="sk-now">表示中のページ</span></span>'
    if href.startswith("http"):
        return f'    <a class="sk-c" href="{e(href)}" target="_blank" rel="noopener">{th}</a>'
    return f'    <a class="sk-c" href="{{{{root}}}}{href}">{th}</a>'


def grid(cs):
    """スマホは横3列・PCなど広い画面は横4列（2026-11-22 管理人）。空きマスは白で埋める"""
    n = len(cs)
    mob, pcf = (3 - n % 3) % 3, (4 - n % 4) % 4   # スマホ3列・PC4列で最後の行の空き
    fill = []
    for i in range(max(mob, pcf)):
        cls = "sk-fill" + ("" if i < mob and i < pcf else (" sk-fill-sp" if i < mob else " sk-fill-pc"))
        fill.append(f'    <span class="{cls}" aria-hidden="true"></span>')
    return ['  <div class="sk-grid sk-sp3">'] + cs + fill + ['  </div>']


def nav(bottom=False):
    # 「過去」: true の子ページ（役目を終えたページ。例：実装前の有能キャラ予想）は、一覧の下の「過去のまとめページ」ボタンを押すと開く欄に入れる（2026-11-30 管理人）
    cs = [x for x in (card(c) for c in ordered([c for c in C["子ページ"] if not c.get("過去")])) if x]
    old = [x for x in (card(c) for c in ordered([c for c in C["子ページ"] if c.get("過去")])) if x]
    if not cs and not old:
        return '  <p class="muted">攻略ページは配信後に順に追加します。</p>' if not bottom else ""
    cls = "sk-nav sk-nav-btm" if bottom else "sk-nav"
    past = (['  <details class="rs-old sk-past">', '  <summary>過去のまとめページはコチラ</summary>', '  <div class="rs-old-in">']
            + grid(old) + ['  </div>', '  </details>']) if old else []
    return "\n".join([f'  <section class="{cls}" aria-label="{e(NAME)}の関連ページ">',
                      f'  <p class="sk-nav-h">{e(NAME)}の攻略ページ</p>'] + grid(cs) + past + [UPD_JS, '  </section>'])


def _POS_ORDER():
    """投手シナリオは投手の金特を上、野手シナリオは野手を上（json の「種別」、2026-11-25 管理人）"""
    return ("野手", "投手") if C.get("種別") == "野手" else ("投手", "野手")


# シナリオの概要の表（2026-11-24 管理人のテンプレ）。json の「概要」から <!-- SCABOUT:START/END --> の間を作る。
# 空欄は「調査中」。空きイベント数は 前＝黄色太字・後＝濃い青太字。金特は投手・野手で行を分ける。
def about_table():
    A = C.get("概要")
    if A is None:
        return None
    wait = '<span class="sa-wait">調査中</span>'
    def val(v):
        return e(str(v)) if str(v).strip() else wait
    def items(v):
        v = [x for x in (v or []) if str(x).strip()]
        if not v:
            return wait
        return '<span class="sa-list">' + "".join(f'<span class="sa-i">{e(str(x))}</span>' for x in v) + "</span>"
    mae, ato = val(A.get("空きイベント数_前", "")), val(A.get("空きイベント数_後", ""))
    _n = empty_counts()
    if _n is not None:
        mae, ato = str(_n["前"]), str(_n["後"])
    rows = [
        ("実装日", val(A.get("実装日", ""))),
        ("空き<span class=\"cp-nw\">イベント数</span>", f'<span class="sa-ev"><span class="cp-nw sa-mae">前：<b>{mae}</b></span>'
                           f'<span class="cp-nw sa-ato">後：<b>{ato}</b></span></span>'),
    ]
    out = ['  <table class="sa-t">', "  <tbody>"]
    for th, td in rows:
        out.append(f"    <tr><th>{th}</th><td>{td}</td></tr>")
    p1, p2 = _POS_ORDER()
    pc = lambda k: f'<span class="sa-pos{" sa-pos-p" if k == "投手" else ""}">{k}</span>'
    out.append(f'    <tr><th rowspan="2">取得可能な<span class="cp-nw">金特</span></th>'
               f'<td>{pc(p1)}{items(A.get("金特_" + p1))}</td></tr>')
    out.append(f'    <tr><td>{pc(p2)}{items(A.get("金特_" + p2))}</td></tr>')
    out.append(f'    <tr><th>所持経験点<span class="cp-nw">上限</span></th><td>{val(A.get("所持経験点上限", ""))}</td></tr>')
    out.append(f'    <tr><th>シナリオ<span class="cp-nw">所属キャラ</span></th><td>{items(A.get("所属キャラ"))}</td></tr>')
    out += ["  </tbody>", "  </table>"]
    return "\n".join(out)


# 固有イベントの表（2026-11-24 管理人の画像の形）。json の「固有イベント」から <!-- SCEVENT:START/END --> の間を作る。
# セクションごとに「週・前・後」の表。イベントのある欄は 前＝薄い黄色・後＝薄い青の背景。詳細は {青:…}{緑:…}{赤:…} で色。
_TXC = {"青": "tx-b", "緑": "tx-g", "赤": "tx-r", "青太": "tx-b tx-bold", "緑太": "tx-g tx-bold", "赤太": "tx-r tx-bold", "太": "tx-bold"}
def _deco(x):
    x = e(str(x))
    return re.sub(r"[{｛](青太|緑太|赤太|青|緑|赤|太)[:：](.*?)[}｝]", lambda m: f'<span class="{_TXC[m.group(1)]}">{m.group(2)}</span>', x)

def event_tables():
    V = C.get("固有イベント")
    if V is None:
        return None
    if not V.get("セクション"):
        return '  <p class="muted">準備中です。</p>'
    WS = V.get("週", {})
    out = []
    for sec in V["セクション"]:
        W = WS.get(sec["名前"], {})  # 週はセクションごと（8月1〜3週がセクション1と4にあるため）
        # セクションごとにタップで開く（2026-11-25 管理人「表の長さの割に内容が薄いので」）
        out.append(f'  <details class="se-d"><summary>{e(sec["名前"])}<span class="se-r">（{e(sec["週"][0])}〜{e(sec["週"][-1])}）</span></summary>')
        out.append('  <table class="se-t">')
        out.append('  <thead><tr><th class="se-w"></th><th class="se-mae">前</th><th class="se-ato">後</th></tr></thead>')
        out.append("  <tbody>")
        for wk in sec["週"]:
            cells = []
            for side, cls in (("前", "se-on-mae"), ("後", "se-on-ato")):
                evs = (W.get(wk) or {}).get(side) or []
                if not evs:  # 「色を塗る空欄」に書いた所は、空でも背景色を付ける
                    paint = side in V.get("色を塗る空欄", {}).get(sec["名前"], {}).get(wk, [])
                    cells.append(f'<td class="{cls}"></td>' if paint else "<td></td>")
                    continue
                body = "".join(f'<div class="se-ev"><b>{_deco(v["名前"])}</b>'
                               + "".join(f"<span>{_deco(x)}</span>" for x in v.get("詳細", [])) + "</div>" for v in evs)
                cells.append(f'<td class="{cls}">{body}</td>' if _colored(evs) else f"<td>{body}</td>")
            out.append(f'    <tr><th class="se-w">{e(wk)}</th>{"".join(cells)}</tr>')
        out += ["  </tbody>", "  </table>", "  </details>"]
    return "\n".join(out)



def _colored(evs):
    """セルに色を付けるか。イベント名を () か （） で囲んだものは「空きイベント扱い」で色を付けない（2026-11-24 管理人）"""
    return any(not re.match(r"^\s*[（(].*[）)]\s*$", str(v.get("名前", ""))) for v in (evs or []))

def empty_counts():
    """空きイベント数（前・後）。固有イベントの表で、色の付いていないセル（イベント無し、または名前を()で囲んだ空き扱いのイベント）を前・後ごとに数える。「数えない週」は除く"""
    V = C.get("固有イベント") or {}
    if not V.get("空きイベント数を数える") or not V.get("セクション"):
        return None
    WS, skip = V.get("週", {}), V.get("数えない週", {})
    n = {"前": 0, "後": 0}
    for sec in V["セクション"]:
        W = WS.get(sec["名前"], {})
        for wk in sec["週"]:
            if wk in skip.get(sec["名前"], []):
                continue
            for side in n:
                if not _colored((W.get(wk) or {}).get(side)):  # 色の付いていないセルを数える
                    n[side] += 1
    return n


# ランダムイベント（2026-11-24 管理人「イベキャラのイベント表の形を流用」）。charpages.py の event_detail で作る。
# 「前」「後」に分けて出す。並びは _rank の順（同じ順位は書いた順、2026-11-25 管理人）。
def _rows(x):
    rows = list(x.get("行", []))
    for s in x.get("小イベント", []):
        rows += s.get("行", [])
    return rows

def _rank(x):
    """並び順（2026-11-25 管理人）：1 体力+ → 2 体力最大値+ → 3 いいヤツ・世渡り上手・モテモテ → 4 やる気+ → 5 コツLv → 6 ○○評価+ → 7 なにもなし"""
    items = [str(i) for r in _rows(x) for k, v in r.items() if isinstance(v, list) for i in v]
    tests = (lambda i: re.match(r"^体力[+＋]", i),
             lambda i: re.match(r"^体力最大値[+＋]", i),
             lambda i: re.match(r"^(いいヤツ|世渡り上手|モテモテ)", i),
             lambda i: re.match(r"^やる気[+＋]", i),
             lambda i: "コツLv" in i,
             lambda i: re.search(r"評価[+＋]", i))
    for n, f in enumerate(tests):
        if any(f(i) for i in items):
            return n
    return len(tests)


def random_events():
    V = C.get("ランダムイベント")
    if V is None:
        return None
    sys.path.insert(0, str(here))
    import charpages as cp
    cp._CTYPE[0] = {"投手": "投手用", "野手": "野手用"}.get(C.get("種別", ""))
    out = []
    for side in ("前", "後"):
        evs = sorted(V.get(side, []), key=_rank)
        sc = "mae" if side == "前" else "ato"  # 前イベントは黄色系・後イベントは青系で統一（2026-11-25 管理人）
        out.append(f'  <h3 class="se-h se-h-{sc}">{side}イベント</h3>')
        if not evs:
            out.append('  <p class="muted">準備中です。</p>')
            continue
        ev = {}
        for x in evs:
            y = {k: v for k, v in x.items() if k not in ("名前", "行")}
            if x.get("行"):
                y["小イベント"] = [{"行": x["行"]}] + y.get("小イベント", [])
            ev[x["名前"]] = y
        out.append(f'  <section class="cp-sec sc-rnd sc-rnd-{sc}">{cp.event_detail(ev)}</section>')
    return "\n".join(out)

# シナリオ金特取得条件の表（2026-11-25 管理人）。json の「金特取得条件」から <!-- SCGOLD:START/END --> の間を作る。
def gold_table():
    V = C.get("金特取得条件")
    if V is None:
        return None
    if not V.get("行"):
        return ""   # 行が無い時は見出し・もくじごと出さない（2026-11-29 管理人）
    out = ['  <table class="sg-t">', '  <thead><tr><th>入手条件</th><th>入手金特</th></tr></thead>', "  <tbody>"]
    for r in V.get("行", []):
        g = "".join(f'<span class="sg-g"><span class="sa-pos{" sa-pos-p" if k == "投手" else ""}">{k}</span>{e(r[k])}</span>'
                    for k in _POS_ORDER() if r.get(k))
        cond = e(r["条件"]).replace("※", '<span class="sg-mark">※</span>')  # 条件の※は赤字（注記と対応、2026-11-25 管理人）
        out.append(f'    <tr><th>{cond}</th><td>{g}</td></tr>')
    out += ["  </tbody>", "  </table>"]
    out += [f'  <p class="sg-note">{e(x)}</p>' for x in V.get("注記", [])]  # 表の下の注記は赤文字（2026-11-25 管理人）
    return "\n".join(out)


# シナリオ所属キャラをデッキに入れた時の恩恵（2026-11-25 管理人）。json の「シナリオキャラの恩恵」から <!-- SCMERIT:START/END --> の間を作る。
def _merit_li(x):
    """恩恵の1行。{"文": "…", "画像": "img/…", "alt": "…"} と書くと、文の下に画像を出す（2026-11-26 管理人）"""
    if isinstance(x, dict):
        img = f'<img class="pq-img sk-howto" src="{{{{root}}}}{e(x["画像"])}" alt="{e(x.get("alt", ""))}" loading="lazy">' if x.get("画像") else ""
        note = "".join(f'<br><span class="sm-note">{_deco(n)}</span>' for n in x.get("注", []))
        ev = ""
        if x.get("イベント"):  # イベキャラのイベント表と同じ形（ランダムイベントと同じ書き方）
            sys.path.insert(0, str(here))
            import charpages as cp
            cp._CTYPE[0] = {"投手": "投手用", "野手": "野手用"}.get(C.get("種別", ""))
            evs = {}
            for y in x["イベント"]:
                z = {k: v for k, v in y.items() if k not in ("名前", "行")}
                if y.get("行"):
                    z["小イベント"] = [{"行": y["行"]}] + z.get("小イベント", [])
                evs[y["名前"]] = z
            ev = f'<section class="cp-sec sc-rnd sm-ev">{cp.event_detail(evs).replace(chr(60)+'h3 class="cp-ev">'+chr(60)+'/h3>', '')}</section>'  # 名前が空なら見出しを出さない
        return f"<li>{_deco(x['文'])}{note}{img}{ev}</li>"
    return f"<li>{_deco(x)}</li>"

def merit_html():
    V = C.get("シナリオキャラの恩恵")
    if V is None:
        return None
    if not (V.get("メインデッキ") or V.get("サポートデッキ")):
        return '  <p class="muted">準備中です。</p>'
    out = []
    for k in ("メインデッキ", "サポートデッキ"):
        if V.get(k):
            out.append(f'  <h3 class="sm-h">{k}に入れた時</h3>')
            out.append("  <ul class=\"sm-l\">" + "".join(_merit_li(x) for x in V[k]) + "</ul>")
            if k == "メインデッキ" and V.get("報酬の選択肢"):
                out.append('  <table class="sg-t sm-t"><thead><tr><th>キャラ</th><th>増える選択肢</th></tr></thead><tbody>'
                           + "".join(f"<tr><th>{e(a)}</th><td>{e(b)}</td></tr>" for a, b in V["報酬の選択肢"]) + "</tbody></table>")
    return "\n".join(out)


# トップ
s = page.read_text(encoding="utf-8")
assert "<!-- SCTOP:START -->" in s and "<!-- SCTOP:END -->" in s, "SCTOP の目印が見つからない"
s = re.sub(r"(<!-- SCTOP:START -->).*?(<!-- SCTOP:END -->)", lambda m: m.group(1) + "\n" + nav() + "\n  " + m.group(2), s, flags=re.S)
_ab = about_table()
if _ab is not None:
    assert "<!-- SCABOUT:START -->" in s, "SCABOUT の目印が見つからない"
    s = re.sub(r"(<!-- SCABOUT:START -->).*?(<!-- SCABOUT:END -->)", lambda m: m.group(1) + "\n" + _ab + "\n  " + m.group(2), s, flags=re.S)
_ev = event_tables()
if _ev is not None:
    assert "<!-- SCEVENT:START -->" in s, "SCEVENT の目印が見つからない"
    s = re.sub(r"(<!-- SCEVENT:START -->).*?(<!-- SCEVENT:END -->)", lambda m: m.group(1) + "\n" + _ev + "\n  " + m.group(2), s, flags=re.S)
_rn = random_events()
if _rn is not None:
    assert "<!-- SCRANDOM:START -->" in s, "SCRANDOM の目印が見つからない"
    s = re.sub(r"(<!-- SCRANDOM:START -->).*?(<!-- SCRANDOM:END -->)", lambda m: m.group(1) + "\n" + _rn + "\n  " + m.group(2), s, flags=re.S)
_gd = gold_table()
if _gd is not None:
    assert "<!-- SCGOLD:START -->" in s, "SCGOLD の目印が見つからない"
    s = re.sub(r"(<!-- SCGOLD:START -->).*?(<!-- SCGOLD:END -->)", lambda m: m.group(1) + "\n" + _gd + "\n  " + m.group(2), s, flags=re.S)
    # 表が無い時は見出しともくじの行を消し、表がある時は戻す（2026-11-29）
    # 2027-01-02 管理人「古書館高校を参考に」：見出しは「金特取得条件」、ページの SCGOLD の位置（ロマンは概要のすぐ下）に合わせて、もくじも概要の次に入れる
    _h2 = '  <h2 id="gold">金特取得条件</h2>\n'
    _li = '    <li><a href="#gold">金特取得条件</a></li>\n'
    for _o in (_h2, _li, '  <h2 id="gold">シナリオ金特取得条件</h2>\n', '    <li><a href="#gold">シナリオ金特取得条件</a></li>\n'):
        s = s.replace(_o, "")
    if _gd:
        s = s.replace("  <!-- SCGOLD:START -->", _h2 + "  <!-- SCGOLD:START -->", 1)
        _ab = '    <li><a href="#about">シナリオの概要（入手できる金特）</a></li>\n'
        if s.find("<!-- SCGOLD:START -->") < s.find('<h2 id="merit"') and _ab in s:
            s = s.replace(_ab, _ab + _li, 1)
        else:
            s = s.replace("  </ol>\n  </nav>", _li + "  </ol>\n  </nav>", 1)
_mr = merit_html()
if _mr is not None:
    assert "<!-- SCMERIT:START -->" in s, "SCMERIT の目印が見つからない"
    s = re.sub(r"(<!-- SCMERIT:START -->).*?(<!-- SCMERIT:END -->)", lambda m: m.group(1) + "\n" + _mr + "\n  " + m.group(2), s, flags=re.S)
page.write_text(s, encoding="utf-8")
print("ok トップ", NAME, sum(1 for c in C["子ページ"] if c.get("準備OK")), "枚")

# 子ページ（src/pages/success-<キー>-*.html）の一番下
for f in sorted((here / "src/pages").glob(f"success-{KEY}-*.html")):
    CUR = f"success/{KEY}/{f.stem.removeprefix(f'success-{KEY}-')}/"
    t = f.read_text(encoding="utf-8")
    assert "<!-- SKNAV:START -->" in t, f"{f.name}: SKNAV の目印が見つからない"
    t = re.sub(r"(<!-- SKNAV:START -->).*?(<!-- SKNAV:END -->)", lambda m: m.group(1) + "\n" + nav(True) + "\n  " + m.group(2), t, flags=re.S)
    f.write_text(t, encoding="utf-8")
# 既にある別の場所のページ（例：ロマン開花の decks/roman/・deckbuild/roman/）にも一番下のリンク欄を付ける。
# json の「リンク欄を付けるページ」に src/pages のファイル名を書く。ページに <!-- SKNAV:START/END --> の目印を置いておく。
for fn in C.get("リンク欄を付けるページ", []):
    f = here / "src/pages" / fn
    t = f.read_text(encoding="utf-8")
    CUR = re.search(r"^path: *(\S+)", t, re.M).group(1)
    assert "<!-- SKNAV:START -->" in t, f"{fn}: SKNAV の目印が見つからない"
    t = re.sub(r"(<!-- SKNAV:START -->).*?(<!-- SKNAV:END -->)", lambda m: m.group(1) + "\n" + nav(True) + "\n  " + m.group(2), t, flags=re.S)
    f.write_text(t, encoding="utf-8")
    print("ok リンク欄", fn)
# ランキングページ（charpages.py が ranking.json から作る）用は src/success_data/sknav_<ランキングのキー>.html に書き出し、charpages.py が一番下に付ける
for rk in C.get("リンク欄を付けるランキング", []):
    CUR = f"ranking/{rk}/"
    (here / f"src/success_data/sknav_{rk}.html").write_text(nav(True) + "\n", encoding="utf-8")
    print("ok ランキングのリンク欄", rk)
CUR = None
print("ok 子ページのリンク欄", len(list((here / "src/pages").glob(f"success-{KEY}-*.html"))), "ページ")
