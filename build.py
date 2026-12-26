# パワプロアプリ攻略ベース：src/ の部品から公開用の docs/ を作る
#   python3 build.py [chars.json の場所] [--allow-old]
# chars.json を省くと ../pawa-data/event-chars/chars.json を使う。
import json, pathlib, re, shutil, sys
from datetime import date

# ===== 設定（ここだけ書き換えればOK） =====
SITE_URL = "https://pawapuryotsu.com"   # 独自ドメインにしたら "https://example.com" のように変える
CUSTOM_DOMAIN = "pawapuryotsu.com"                          # 独自ドメインを使うときだけ "example.com" と書く（CNAME ファイルになる）
ADSENSE_CLIENT = "ca-pub-8546020269968696"                           # AdSense のサイト追加で出る "ca-pub-1234567890123456"
AD_SLOT = "1265136620"                                  # 広告ユニット（ディスプレイ広告・レスポンシブ）の data-ad-slot の番号。空なら広告枠は出さない。入れる場所は下の「広告枠」の所で自動で決まる
OPERATOR = "りょーつー"                       # 運営者名（ハンドルネーム）。ハンドルネーム以外は書かない
OPERATOR_INTRO = "パワプロアプリをプレイしながら、YouTube でデッキ解説や育成動画を投稿しています。"
CONTACT_FORM = "https://forms.gle/mXyapp3TYUPzyLAz6"                             # Googleフォームの URL（https://forms.gle/...）
GA_ID = "G-F98XGNW3LS"                                    # Googleアナリティクス4の測定ID（G-XXXXXXXXXX）。空なら解析なし
POLICY_DATE = "2026年10月"                    # プライバシーポリシーの制定日

# 上部タブ。トップへはロゴで、運営者情報へはフッターで行ける（2026-11-19 管理人：トップ・このサイトについてを外し、デッキは2行表記）
# 2026-11-26 古書館高校の配信で「アンドロメダ 野手」を外し、「古書館高校 野手」を一番左に（2026-11-22 管理人の指示。11/26 管理人の依頼で14時より前倒し）
NAV = [("koshokan", "success/koshokan/", "古書館高校<small>野手</small>"),
       ("roman", "success/roman/", "ロマン開花<small>投手</small>"),   # 2026-11-25 管理人：シナリオトップへ
       ("saikyuki", "pawaque/saikyuki/", "西球記"),   # 2026-11-26 管理人：「パワクエ」を「西球記」に改名し、リンクを西球記トップへ
       ("chars", "chars/", "イベキャラ")]            # 2026-11-26 管理人：西球記の横にイベキャラ一覧を追加

here = pathlib.Path(__file__).parent
src, out = here / "src", here / "docs"
# --allow-old を付けると、下の「古いデータ」チェックで止まらずに続ける（わざと古いデータで作る時だけ）
ALLOW_OLD = "--allow-old" in sys.argv
if ALLOW_OLD:
    sys.argv.remove("--allow-old")
chars = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else here.parent / "pawa-data" / "event-chars" / "chars.json"


def check_chars_fresh(chars_path):
    """古いキャラデータで作り直さないためのチェック（2026-12-24 管理人）。
    ① pawa-data の main に、手元に無い event-chars の変更（新キャラ・アイコンなど）があれば止める
    ② 今公開している docs/data/chars.json にいるキャラが、渡した chars.json にいなければ止める"""
    import subprocess
    problems = []
    repo_dir = pathlib.Path(chars_path).resolve().parent

    def git(*a, timeout=60):
        return subprocess.run(["git", "-C", str(repo_dir), *a], capture_output=True, text=True, timeout=timeout)
    try:
        top = git("rev-parse", "--show-toplevel")
        if top.returncode == 0:
            f = git("fetch", "-q", "origin", "main")
            if f.returncode != 0:
                print("※注意：pawa-data の最新（origin/main）を取れませんでした。最新かどうかは確かめていません。")
            else:
                behind = git("-c", "core.quotepath=false", "diff", "--name-only", "HEAD...FETCH_HEAD", "--", ".").stdout.splitlines()
                if behind:
                    problems.append("pawa-data の main に、手元に無い変更があります（" + "、".join(behind[:5])
                                    + (" ほか" if len(behind) > 5 else "") + "）。\n"
                                    "  → pawa-data で git fetch origin main して main を取り込む（または main を取り出す）と直ります。")
    except (OSError, subprocess.TimeoutExpired):
        print("※注意：git が使えないため、pawa-data が最新かは確かめていません。")
    pub_json = out / "data" / "chars.json"
    if pub_json.exists():
        try:
            old_names = {c.get("name") for c in json.loads(pub_json.read_text(encoding="utf-8"))}
            new_names = {c.get("name") for c in json.loads(pathlib.Path(chars_path).read_text(encoding="utf-8"))}
            lost = sorted(n for n in old_names - new_names if n)
            if lost:
                problems.append("今公開しているキャラが、渡した chars.json にいません：" + "、".join(lost[:10])
                                + (" ほか" if len(lost) > 10 else ""))
        except (ValueError, OSError):
            pass
    if problems:
        print("【止めました】古いキャラデータで作り直そうとしています。")
        for x in problems:
            print("・" + x)
        print("わざと古いデータで作る時だけ、最後に --allow-old を付けて実行してください。")
        sys.exit(1)


if not ALLOW_OLD:
    check_chars_fresh(chars)
pub = ADSENSE_CLIENT.replace("ca-", "")


# AdSense のコードを入れないページ（2026-11-29 管理人）：作りかけ・中身の無いページには広告コードを入れない。
# noindex のページ（準備中のイベキャラ・原稿待ち・過去のガチャなど）は自動で外し、noindex が外れれば自動で入る。
# 404 とお問い合わせは中身が無い・操作用のページなので常に外す。トップには残す（所有権の確認に使っている）。
NO_AD_PAGES = {"404.html", "contact/"}


def adsense_head():
    if not ADSENSE_CLIENT:
        return ""
    return (f'<meta name="google-adsense-account" content="{ADSENSE_CLIENT}">\n'
            f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={ADSENSE_CLIENT}" crossorigin="anonymous"></script>')


def ad_block():
    if not (ADSENSE_CLIENT and AD_SLOT):
        return ""
    return (f'<div class="ad-slot"><ins class="adsbygoogle" style="display:block" data-ad-client="{ADSENSE_CLIENT}" '
            f'data-ad-slot="{AD_SLOT}" data-ad-format="auto" data-full-width-responsive="true"></ins>'
            '<script>(adsbygoogle=window.adsbygoogle||[]).push({});</script></div>')


def ga_head():
    if not GA_ID:
        return ""
    return (f'<script async src="https://www.googletagmanager.com/gtag/js?id={GA_ID}"></script>\n'
            f"<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments)}}gtag('js',new Date());gtag('config','{GA_ID}');</script>")


def analytics_note():
    if not GA_ID:
        return "当サイトは現在、アクセス解析ツール（Google アナリティクスなど）を使っていません。導入する場合はこのページでお知らせします。"
    return ("当サイトは、アクセス状況を把握するために Google アナリティクス（GA4）を使っています。Google アナリティクスは Cookie を使って、個人を特定しない形でアクセス情報（閲覧ページ、おおよその地域、使用端末など）を収集します。"
            "収集を望まない場合は、ブラウザの設定で Cookie を無効にするか、<a href=\"https://tools.google.com/dlpage/gaoptout\" target=\"_blank\" rel=\"noopener\">Google アナリティクス オプトアウト アドオン</a>を利用してください。"
            "詳しくは <a href=\"https://policies.google.com/technologies/partner-sites?hl=ja\" target=\"_blank\" rel=\"noopener\">Google のポリシー</a>をご覧ください。")


def contact_block():
    if CONTACT_FORM:
        return f'<p><a class="btn" style="background:var(--field);color:var(--field-ink)" href="{CONTACT_FORM}" target="_blank" rel="noopener">お問い合わせフォームを開く</a></p>'
    return ""


# サイトマップの lastmod 用：作り直す前の各ページの中身と更新日を覚えておく（中身が変わったページだけ今日の日付にする）
_VER_RE = re.compile(r"\?v=[0-9a-f]{8}")
_DATE_RE = re.compile(r'<p class="pubdate">.*?</p>\n?|<script type="application/ld\+json">\{"@context": "https://schema.org", "@type": "Article".*?</script>\n?|<!--recent-->.*?<!--/recent-->'
                      r'|<nav class="gnav".*?</nav>', re.S)   # メニュー（全ページ共通）を変えただけで全ページの更新日が変わらないように
def _norm(html):
    """前回と中身を比べるとき、?v= の番号・公開日/更新日の行・トップの「最近の更新」欄・メニューは除いて比べる"""
    return _DATE_RE.sub("", _VER_RE.sub("", html))
_old_lastmod, _old_html = {}, {}
if (out / "sitemap.xml").exists():
    _old_lastmod = dict(re.findall(r"<loc>(.*?)</loc><lastmod>(.*?)</lastmod>", (out / "sitemap.xml").read_text(encoding="utf-8")))
    for _f in out.rglob("index.html"):
        _old_html[_f.relative_to(out).as_posix()] = _norm(_f.read_text(encoding="utf-8"))
if out.exists():
    shutil.rmtree(out)
shutil.copytree(src / "assets", out / "assets")
shutil.copytree(src / "img", out / "img")
(out / "data").mkdir()
# 公開する chars.json（デッキページ用）にはキャラページ専用の「プロフィール」を入れない（ファイルを軽く保つため）
_pub = [{k: v for k, v in c.items() if k != "プロフィール"} for c in json.loads(chars.read_text(encoding="utf-8"))]
(out / "data" / "chars.json").write_text(json.dumps(_pub, ensure_ascii=False, indent=1), encoding="utf-8")
shutil.copy(src / "decks.js", out / "assets" / "decks.js")
# Tier表メーカー（pawa-data の tools/build_tier_maker.py --site で src/tier/ に作る。ページ本体とアイコン画像）
if (src / "tier").exists():
    shutil.copytree(src / "tier", out / "tier")
    # layout.html を通らない単体ページにも、解析（GA4）のコードを入れる。
    # ツール単体ページには AdSense のコードを入れない（審査で「文章のないページに広告」と見られないため。2026-11-03 りょーつー指示）
    for page in (out / "tier").glob("*.html"):
        html = page.read_text(encoding="utf-8")
        if "googletagmanager" not in html:
            page.write_text(html.replace("</head>", ga_head() + "\n</head>", 1), encoding="utf-8")
# パワクエのページ（src/pawaque/ の下。契約書シミュレータは pawa-data の powaque/simulator/build_site.py で src/pawaque/contract_simulator/ に作る。1枚のHTML）
if (src / "pawaque").exists():
    shutil.copytree(src / "pawaque", out / "pawaque")
    for page in (out / "pawaque").rglob("*.html"):
        html = page.read_text(encoding="utf-8")
        if "googletagmanager" not in html:
            page.write_text(html.replace("</head>", ga_head() + "\n</head>", 1), encoding="utf-8")
    # 契約書シミュレータを軽くする（2026-11-12 管理人OK）：厳密計算の部品（HiGHS、約1.8MB）を highs.js に分けて、
    # 厳密計算を始めたときだけ読み込む。最初に開くときはこの分を読まない（見た目・計算結果は同じ）
    import hashlib
    sim = out / "pawaque" / "contract_simulator" / "index.html"
    if sim.exists():
        html = sim.read_text(encoding="utf-8")
        m = re.search(r"<script>(const HIGHS_SRC = .*?)</script>\n?", html, re.S)
        hook = "    ready = (async () => {\n"
        if m and html.count(hook) == 1:
            js = m.group(1)
            (sim.parent / "highs.js").write_text(js, encoding="utf-8")
            v = hashlib.md5(js.encode()).hexdigest()[:8]
            load = (f'      if (typeof HIGHS_SRC === "undefined") await new Promise((ok, ng) => {{ const sc = document.createElement("script"); '
                    f'sc.src = "highs.js?v={v}"; sc.onload = ok; sc.onerror = () => ng(new Error("厳密計算の部品を読み込めませんでした")); document.head.appendChild(sc); }});\n')
            html = (html[:m.start()] + html[m.end():]).replace(hook, hook + load, 1)
            sim.write_text(html, encoding="utf-8")
        # 見た目をサイトに合わせる（2026-11-13 管理人指示）：ほかのページと同じヘッダー・メニュー・フッターを付ける。
        # style.css をそのまま読むとシミュレータの表やボタンの見た目とぶつかるので、ヘッダー・フッター・パンくずの指定だけ取り出して入れる
        if '<header class="site">' not in html:
            _lay = (src / "layout.html").read_text(encoding="utf-8")
            _css = (src / "assets" / "style.css").read_text(encoding="utf-8")
            _root = "../../"
            _nav = "\n".join(f'    <a href="{_root}{p}"{' aria-current="page"' if k == "saikyuki" else ""}>{label}</a>' for k, p, label in NAV)
            _top = _lay[_lay.index('<svg width="0"'):_lay.index("</div></header>") + len("</div></header>")].replace("{{nav}}", _nav).replace("{{root}}", _root)
            _foot = _lay[_lay.index('<footer class="site">'):_lay.index("</footer>") + len("</footer>")].replace("{{root}}", _root)
            _vars = re.search(r":root\{.*?\}", _css, re.S).group(0)
            _keep = ("header.site", ".hrow", ".brand", ".sns", "nav.gnav", "footer", ".crumbs", "body::before", ".wrap", ".pq-more")
            _rules = [r for r in re.findall(r"[^{}]+\{[^{}]*\}", re.sub(r"/\*.*?\*/", "", _css, flags=re.S)) if r.strip().startswith(_keep)]
            _head = (_lay[_lay.index('<link rel="preconnect"'):_lay.index('<link rel="stylesheet" href="{{root}}assets/style.css">')]
                     + f'<link rel="icon" href="{_root}assets/favicon.svg" type="image/svg+xml">\n<meta name="theme-color" content="#1d5e43">\n'
                     + "<style>\n" + _vars + "\n" + "\n".join(r.strip() for r in _rules)
                     + "\nmain{max-width:860px;padding:8px max(16px,env(safe-area-inset-right,0px)) 48px max(16px,env(safe-area-inset-left,0px))}\n</style>\n")
            html = html.replace("</head>", _head + "</head>", 1).replace("<main>", _top + "\n<main>", 1).replace("</main>", "</main>\n" + _foot, 1)
            sim.write_text(html, encoding="utf-8")
# 古いCSS/JSがスマホに残らないよう、ファイルの中身から作った番号を ?v= で付ける
import hashlib
ver = {f: hashlib.md5((out / "assets" / f).read_bytes()).hexdigest()[:8] for f in ("style.css", "deck.js", "decks.js", "gacha.js")}

# サイトマップの lastmod は「本当に更新した日」だけ書く（毎回今日の日付だとGoogleに無視される）。
# デッキページ＝そのシナリオのデッキの一番新しい育成日。それ以外のページは書かない。
decks_js = (src / "decks.js").read_text(encoding="utf-8")
deck_dates = {}
for school, block in re.findall(r"^  (\w+):\{title:(.*?)(?=^  \w+:\{title:|\Z)", decks_js, re.S | re.M):
    d = re.findall(r'date:"(\d{4}-\d{2}-\d{2})"', block)
    if d:
        deck_dates[school] = max(d)

# デッキページの文章（デッキ名簿・育成のポイント）を、JavaScript なしでも読めるHTMLとして先に埋め込む。
# 検索エンジンや広告審査のロボットは JS を実行しないことがあり、「読み込み中…」だけに見えてしまうため。
# ブラウザでは deck.js が #deckapp を同じ内容の見やすい表示に置き換える。
import html as _html, json as _json, subprocess
_dump = subprocess.run(["node", "-e", "global.window={};require(process.argv[1]);console.log(JSON.stringify(window.DECKS))", str(src / "decks.js")],
                       capture_output=True, text=True, check=True).stdout
DECKS = _json.loads(_dump)
_e = _html.escape


def char_link(n):
    """デッキのキャラ名。キャラページがあればリンクにする（SEOの内部リンク。2026-11-12 管理人OK）"""
    p = charpages.CHAR_PATHS.get(n)
    return f'<a href="{{{{root}}}}{p}">{_e(n)}</a>' if p else _e(n)


def static_decks(school):
    d = DECKS[school]
    parts = [f'<div class="static-decks"><p>{_e(d["title"])}（{_e(d["kind"])}）で実際に育成したデッキの一覧です。</p>']
    for i, k in enumerate(d["list"], 1):
        mains = "、".join(f'{char_link(n)}（{_e(r)} Lv{lv}）' for n, r, lv, *_ in k["main"])
        subs = "、".join(f'{char_link(n)}（{_e(r)} Lv{lv}）' for n, r, lv, *_ in k["sub"])
        f2p = "・無課金" if k.get("f2p") else ""
        parts.append(f'<h2>デッキ{i}：{_e(k["pos"])}・選手ランク{k["rank"]}{f2p}・総経験点 {k["exp"]:,}</h2>'
                     f'<p>育成日：{_e(k["date"])}</p><p>メインデッキ：{mains}</p><p>サポートデッキ：{subs}</p>')
        if k.get("tips"):
            parts.append("<h3>育成のポイント</h3><ul>" + "".join(f"<li>{_e(t)}</li>" for t in k["tips"]) + "</ul>")
        if k.get("memo"):
            parts.append("<h3>育成メモ</h3><ul>" + "".join(f"<li>{_e(t)}</li>" for t in k["memo"]) + "</ul>")
    parts.append("</div>")
    return "\n".join(parts)


# デッキの入口ページ /decks/（2026-12-26 管理人「改良したい」）。「パワプロアプリ デッキ」などシナリオ名なしの検索の受け皿。
# 中身は decks.js から自動：今のシナリオ（DECK_HUB_PAST 以外、新しいデッキがあるシナリオが先）と過去のシナリオのカード、最近追加したデッキ。
# 新しいシナリオのデッキを decks.js に足せば自動で増える。シナリオが終わったら DECK_HUB_PAST に足す
DECK_HUB_PAST = ["andromeda"]
DECK_HUB_RECENT = 6
POS_NAME = {"先": "先発", "中": "中継ぎ", "抑": "抑え", "捕": "捕手", "一": "一塁手", "二": "二塁手", "三": "三塁手", "遊": "遊撃手", "外": "外野手"}


def _deck_latest(k):
    return max((x.get("date", "") for x in DECKS[k]["list"]), default="")


def _deck_hub_now():
    return sorted((k for k in DECKS if k not in DECK_HUB_PAST), key=_deck_latest, reverse=True)


def _deck_hub_card(k):
    d = DECKS[k]
    best = max(d["list"], key=lambda x: (x["rank"], x["exp"]))
    last = _deck_latest(k).replace("-", "/")
    return (f'  <a class="scard" href="{{{{root}}}}decks/{k}/"><span class="tag">{_e(d["kind"])}</span>'
            f'<h3>{_e(d["title"])}の<span class="cp-nw">おすすめデッキ</span></h3>'
            f'<p>{len(d["list"])}デッキ・最新の育成日 {last}</p>'
            f'<p>最高は選手ランク{best["rank"]}<span class="cp-nw">（総経験点 {best["exp"]:,}）</span></p><span class="go" aria-hidden="true">→</span></a>')


def decks_hub():
    now = _deck_hub_now()
    names = "・".join(DECKS[k]["title"] for k in now)
    parts = [f'<p>パワプロアプリのサクセスで、管理人が実際に育成したデッキをシナリオごとにまとめています。今のシナリオは{_e(names)}です。'
             'カードを押すと、そのシナリオのデッキ一覧（メイン・サポートデッキ、育成結果、育成のポイント）が開きます。</p>',
             '<h2 class="sec"><span class="mk"><i>今のシナリオのデッキ</i></span></h2>', '<div class="grid2">']
    parts += [_deck_hub_card(k) for k in now]
    parts.append('</div>')
    recent = sorted(((x, k) for k in now for x in DECKS[k]["list"]), key=lambda t: t[0].get("date", ""), reverse=True)[:DECK_HUB_RECENT]
    parts.append('<h2 class="sec"><span class="mk"><i>最近追加したデッキ</i></span></h2>')
    for x, k in recent:
        mains = "、".join(char_link(n) for n, *_ in x["main"])
        f2p = '・無課金' if x.get("f2p") else ""
        parts.append(f'<section class="cp-sec"><h3><a href="{{{{root}}}}decks/{k}/">{_e(DECKS[k]["title"])}・{_e(POS_NAME.get(x["pos"], x["pos"]))}'
                     f'（選手ランク{x["rank"]}{f2p}）</a></h3>'
                     f'<p><img src="{{{{root}}}}img/decks/{x["r"]}.jpg" width="242" height="52" loading="lazy" alt="選手ランク{x["rank"]}・総経験点{x["exp"]:,}"></p>'
                     f'<p>育成日：{x["date"].replace("-", "/")}</p><p>メインデッキ：{mains}</p></section>')
    past = [k for k in DECK_HUB_PAST if k in DECKS]
    if past:
        parts += ['<h2 class="sec"><span class="mk"><i>過去のシナリオのデッキ</i></span></h2>', '<div class="grid2">']
        parts += [_deck_hub_card(k) for k in past]
        parts.append('</div>')
    return "\n".join(parts)


layout = (src / "layout.html").read_text(encoding="utf-8")
urls = []
import charpages
_char_pages = charpages.generate(chars, src, DECKS)  # キャラページ（noindex は config「検索に出さないページ」と準備中のキャラだけ）
import gachapages
_gacha_pages, _gacha_cards = gachapages.generate(src)  # ガチャ記事（src/gacha/*.json）とトップの「ガチャ」欄のカード
import eventpages
_event_pages, _event_cards = eventpages.generate(src)  # イベントまとめ（src/event/*.json、2026-12-12 管理人）とトップの「イベント」欄のカード
(out / "img" / "chars").mkdir(exist_ok=True)
for _f, _dst in charpages.ICON_COPIES:                # 一覧に出すキャラのアイコン（130x130）
    shutil.copy(_f, out / _dst)
_all_pages = [p.read_text(encoding="utf-8") for p in sorted((src / "pages").glob("*.html"))] + _char_pages + _gacha_pages + _event_pages
_parsed = []
for text in _all_pages:
    meta_txt, body = re.match(r"<!--(.*?)-->\n(.*)", text, re.S).groups()
    _parsed.append((dict(re.findall(r"^(\w+):[ \t]*(.*)$", meta_txt, re.M)), body))
# 作りかけ（noindex）のページは、ファイル自体を作らない＝URLを開いても 404（2026-11-29 管理人「なんで今まだ残してんの」）。
# 準備中のイベキャラ・原稿待ちの記事など。データ・原稿の元ファイルは残るので、中身を入れて noindex が外れれば同じ URL で自動でできる。
# noindex_until（予約公開）のページも、その時刻までは作らない。例外：404 と、中身のある「過去のガチャ」一覧。
NOINDEX_KEEP = {"404.html", "gacha/past/"}
def _is_noindex(m):
    import datetime as _dt, os as _os
    _now = _os.environ.get("BUILD_NOW_JST") or _dt.datetime.now(_dt.timezone(_dt.timedelta(hours=9))).strftime("%Y-%m-%dT%H:%M")   # 下の _NOW_JST と同じ
    return m.get("noindex") == "yes" or (bool(m.get("noindex_until")) and _now < m["noindex_until"])
_skipped = [m["path"] for m, _ in _parsed if _is_noindex(m) and m["path"] not in NOINDEX_KEEP]
_parsed = [(m, b) for m, b in _parsed if not (_is_noindex(m) and m["path"] not in NOINDEX_KEEP)]
if _skipped:
    print(f"作りかけ（noindex）のため作らないページ {len(_skipped)}件：" + "、".join(_skipped))
# パンくずリスト：ページの名前（meta の crumb、無ければ title の「｜」より前）。上の階層のページがあればそこを通る（無い階層は飛ばす）
CRUMB = {m["path"]: m.get("crumb") or m["title"].split("｜")[0] for m, _ in _parsed}


# パワクエのページ一覧（2026-11-14 管理人OK）。入口ページ /pawaque/ とトップの「パワクエ」欄のカード（{{pawaque_cards}}）、
# パワクエの各ページの下の「パワクエのほかのページ」欄に自動で出す。src/pages/ のパワクエ記事は meta の card（カードの説明文）と
# pq_order（並び順。小さいほど先）で並ぶ。新しいパワクエのページを足せば、全部の所に自動で増える（noindex のページは出さない）
PQ_SIM = ("pawaque/contract_simulator/", "契約書シミュレータ", "契約書キャラの査定を、コーチ育成の最適な状態で計算。ランキング・比較・査定表つき。", 6, "")
# カードの画像（2026-12-04 管理人「トップのパワクエ欄にも画像を」）：ページの meta の card_img（img/ からのパス）。無いカードは画像なし
# 並び順（2026-11-19 管理人）：西球記(5)→契約書シミュレータ(6)→コーチ専用選手の作り方(7)→超基本まとめ(10)→ミッション報酬まとめ(20)


def pq_pages(skip_latest=False):
    # skip_latest：パワクエ入口の「お役立ち情報」欄では、「最新シナリオ」欄に出すページ（meta の pq_latest: yes）を出さない（2026-11-17 管理人）
    pages = [(m["path"], m.get("card_title") or CRUMB[m["path"]], m.get("card", ""), int(m.get("pq_order", 50)), m.get("card_img", ""))
             for m, _ in _parsed if m["path"].startswith("pawaque/") and m["path"] != "pawaque/" and m.get("noindex") != "yes"
             and not (skip_latest and m.get("pq_latest") == "yes")
             and m["path"].count("/") == 2]   # 西球記の下のページ（pawaque/saikyuki/feature/ など）は出さない。西球記トップから行く（2026-11-16 管理人）
    if (src / PQ_SIM[0] / "index.html").exists():
        pages.append(PQ_SIM)
    return sorted(pages, key=lambda x: (x[3], x[0]))


def pq_cards(skip_latest=False, with_img=False):
    # with_img：トップの「パワクエ」欄だけカードに画像（card_img）を出す（2026-12-04 管理人）
    def img(i):
        return f'<span class="th"><img src="{{{{root}}}}{i}" alt="" loading="lazy"></span>' if with_img and i else ""
    return "\n".join(f'  <a class="scard" href="{{{{root}}}}{p}">{img(i)}<span class="tag p">パワクエ</span><h3>{n}</h3><p>{c}</p><span class="go" aria-hidden="true">→</span></a>'
                     for p, n, c, _, i in pq_pages(skip_latest))


def pq_more(cur, root):
    li = [f'<li><a href="{root}pawaque/">パワクエ攻略まとめ（入口）</a></li>'] + [f'<li><a href="{root}{p}">{n}</a></li>' for p, n, _, _, _ in pq_pages() if p != cur]
    return f'<nav class="pq-more" aria-label="パワクエのほかのページ"><p class="pq-more-h">パワクエのほかのページ</p><ul>{"".join(li)}</ul></nav>\n'


def crumbs(path):
    if path in ("", "404.html"):
        return []
    parts = path.strip("/").split("/")
    chain = [("", "トップ")] + [(p, CRUMB[p]) for p in ("/".join(parts[:i]) + "/" for i in range(1, len(parts))) if p in CRUMB]
    return chain + [(path, CRUMB[path])]


def crumb_html(chain):
    _e2 = _html.escape
    li = "".join(f'<li><a href="{{{{root}}}}{p}">{_e2(n)}</a></li>' for p, n in chain[:-1]) + f'<li aria-current="page">{_e2(chain[-1][1])}</li>'
    return f'<nav class="crumbs" aria-label="パンくずリスト"><ol>{li}</ol></nav>\n'


def crumb_ld(chain):
    return json.dumps({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i, "name": n, "item": f"{SITE_URL}/{p}"} for i, (p, n) in enumerate(chain, 1)]}, ensure_ascii=False)


# SNSで共有したときの画像（og:image）。ページごとに docs/img/og/ に自動で作る（2026-11-12 管理人OK）
import ogimage
OG_LABEL = [("chars/", "イベキャラ"), ("gacha/", "ガチャ"), ("ranking/", "ランキング"), ("decks/", "デッキまとめ"),
            ("deckbuild/", "デッキの組み方"), ("guide/", "ガイド"), ("pawaque/", "パワクエ")]


def og_image(meta, path):
    if path == "404.html":
        return ""
    slug = path.strip("/").replace("/", "_") or "top"
    if path == "":
        title, label = "パワプロアプリ ガチ勢による最先端攻略サイト", ""
    else:
        title = meta.get("og_title") or (meta.get("crumb") if "{{" in meta["title"] else None) or meta["title"].split("｜")[0]
        label = next((l for pre, l in OG_LABEL if path.startswith(pre)), "")
    icon = meta.get("og_icon") or (f"img/chars/{path.split('/')[1]}.png" if re.fullmatch(r"chars/\d{4}/", path) else None)
    icon = out / icon if icon and (out / icon).exists() else None
    ogimage.make(out / "img" / "og" / f"{slug}.png", title, label, icon)
    u = f"{SITE_URL}/img/og/{slug}.png"
    return (f'<meta property="og:image" content="{u}">\n<meta property="og:image:width" content="1200">\n'
            f'<meta property="og:image:height" content="630">\n<meta name="twitter:image" content="{u}">')


import subprocess as _sp
REDIRECT_FROM = {"guide/how_to_read/": "guide/how-to-read/", "guide/cost_tool/": "guide/cost-tool/", "ranking/next_batter/": "ranking/next-batter/"}


def first_published(path):
    """公開日＝そのページ（URLを変えたページは古いURLも）を最初にコミットした日。まだコミットしていない新しいページは今日"""
    ds = []
    for p in filter(None, (path, REDIRECT_FROM.get(path))):
        r = _sp.run(["git", "log", "--diff-filter=A", "--format=%cs", "--", f"docs/{p}index.html"], cwd=here, capture_output=True, text=True).stdout.split()
        ds += r
    return min(ds) if ds else date.today().isoformat()


def ymd(d):
    return d.replace("-", "/")


# 公開日・更新日を出す記事（ページの見出しの下に表示＋Article の構造化データ。2026-11-12 管理人OK）
DATED = ("gacha/", "ranking/")
# トップの「最近の更新」欄（2026-11-12 管理人OK）。src/home_updates.json の「トップに出さないページ」に書いたページは出さない
_hu = json.loads((src / "home_updates.json").read_text(encoding="utf-8")) if (src / "home_updates.json").exists() else {}
HOME_SKIP = set(_hu.get("トップに出さないページ", [])) | {"", "404.html", "about/", "privacy/", "contact/"}
HOME_N = int(_hu.get("出す件数", 8))
# 「最近の更新」に出す期間（2026-11-17 管理人）。期間が決まっているページだけを出し、期間が過ぎたら外す。
#  ・ガチャ「引くべき？」記事：ガチャ期間が終わるまで（src/gacha/<id>.json の period の終わり）
#  ・新イベキャラのページ：公開日から2週間
#  ・サクセス・パワクエの新シナリオのトップ：公開日から3週間（ページ先頭に recent_scenario: yes）
#  ・ランキング・次期シナリオ予想（ranking/）：期限なし
#  ・サクセスの子ページ（success/○○/○○/）：公開日か更新日（sk_updated）の新しい方から「サクセスの子ページを出す日数」日。並び順もその日（2026-12-14 管理人）
#  ・デッキまとめ（decks/○○/）：デッキを追加した日（いちばん新しい育成日か sk_updated）から「サクセスの子ページを出す日数」日（2026-12-16 管理人）
#  ・ほかに出したいページ：ページ先頭に recent_days: 日数（公開日から、2026-12-14）
#  サイトを更新しない日でも消えるように、トップのページの中で日時を見て期限切れの行を消す（下の _RECENT_JS）
from datetime import datetime, timedelta, timezone
HOME_UNTIL = {}   # path → この日時（日本時間）から出さない "YYYY-MM-DDTHH:MM"
_CHAR_DAYS = int(_hu.get("イベキャラを出す日数", 14))
_SCENARIO_DAYS = int(_hu.get("新シナリオを出す日数", 21))
_SUCCESS_SUB_DAYS = int(_hu.get("サクセスの子ページを出す日数", 7))
_RECENT_SORT = {}   # 並び順に使う日（サクセスの子ページは公開日か更新日の新しい方）
_CHAR_PAGES = set()
try:
    _cfg = json.loads((src / "chars" / "config.json").read_text(encoding="utf-8"))
    _cj = {c["name"]: c for c in json.loads(chars.read_text(encoding="utf-8"))}
    # 実装日が「最近の更新に出すイベキャラの実装日」（2026/11/01）より前の昔のキャラは出さない（2026-11-16 管理人）
    _CHAR_FROM = _hu.get("最近の更新に出すイベキャラの実装日", "2026/11/01")
    for _pid, _nm in _cfg.get("公開するキャラ", {}).items():
        _CHAR_PAGES.add(f"chars/{_pid}/")
        # 実装日が古くても覚醒追加などで出したいキャラは「実装日が古くても出すイベキャラ」に番号を書く（2026-12-24 管理人、[バス停前]田中山太郎）
        if ((_cj.get(_nm) or {}).get("実装日") or "") < _CHAR_FROM and _pid not in _hu.get("実装日が古くても出すイベキャラ", []):
            HOME_SKIP.add(f"chars/{_pid}/")
    for _pid, _st in _cfg.get("準備中のキャラ", {}).items():   # 公開日時のある準備中キャラも、公開後は新イベキャラとして2週間出す（noindex の間は出ない）
        if _st.get("公開日時"):
            _CHAR_PAGES.add(f"chars/{_pid}/")
except Exception as _ex:
    print("警告: 最近の更新のイベキャラ判定に失敗", _ex)
# ランキングと次期シナリオ予想は期限なしで出す（2026-11-17 管理人）
_HOME_ALWAYS = tuple(_hu.get("期限なしで出すページ", ["ranking/"]))
for _gf in sorted((src / "gacha").glob("*.json")):
    if _gf.name.endswith(".tables.json"):
        continue
    try:
        _g = json.loads(_gf.read_text(encoding="utf-8"))
        _m = re.search(r"〜\s*(?:(\d{4})年)?(\d{1,2})月(\d{1,2})日[^0-9]*(\d{1,2}):(\d{2})", _g.get("period", ""))
        _y0 = int(_gf.stem[:4])
        _st = re.match(r"(\d{1,2})月", _g.get("period", "").split("年")[-1])
        _y = int(_m.group(1)) if _m.group(1) else _y0 + (1 if _st and int(_m.group(2)) < int(_st.group(1)) else 0)
        # ガチャの入れ替えは9時か14時なので、終わる日の14時（日本時間）に外す（9時までのガチャも14時でよい。2026-11-17 管理人）
        HOME_UNTIL[f"gacha/{_gf.stem}/"] = f"{_y:04d}-{int(_m.group(2)):02d}-{int(_m.group(3)):02d}T14:00"
    except Exception as _ex:
        print("警告: ガチャ期間が読めません", _gf.name, _ex)
_NOW_JST = __import__("os").environ.get("BUILD_NOW_JST") or datetime.now(timezone(timedelta(hours=9))).strftime("%Y-%m-%dT%H:%M")   # BUILD_NOW_JST=2026-11-26T14:00 で時刻を指定して試せる
_RECENT_JS = ("<script>(function(){var d=new Date(Date.now()+9*36e5).toISOString().slice(0,16),n=0;"
              "document.querySelectorAll('.news.recent li').forEach(function(li){var u=li.getAttribute('data-until');"
              f"if((u&&u<=d)||n>={HOME_N})li.remove();else n++;}});}})();</script>")
_page_info = []   # (path, 名前, 更新日, 公開日, 種類, アイコン, 横長ロゴか)
# 「最近の更新」の親ページ（例 西球記トップ）に出す「更新日」（2026-11-20 管理人）：
# そのページと子ページ（path がそのページの path で始まるページ。noindex は除く）の先頭の sk_updated のうち、いちばん新しい日
_SK_UPDATED = {}
for _m, _ in _parsed:
    # 毎日14時の周回記録の自動更新の日（sk_runs_updated、2026-11-23〜）も「更新」として数える
    _ds = [_m.get(k, "") for k in ("sk_updated", "sk_runs_updated")]
    _ds = [d for d in _ds if re.fullmatch(r"\d{4}-\d{2}-\d{2}", d)]
    if _m.get("noindex") != "yes" and _ds:
        _SK_UPDATED[_m["path"]] = max(_ds)


# ランキング（ranking.json から作るページ）は各ランキングの "sk_updated" を更新日として出し、並び順もその日にする（2026-12-25 管理人「トップページに更新したというのを表示したい」）
for _r in json.loads((src / "ranking" / "ranking.json").read_text(encoding="utf-8"))["ranking"].values():
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", _r.get("sk_updated") or "") and _r.get("path"):
        _SK_UPDATED[_r["path"]] = max(_SK_UPDATED.get(_r["path"], ""), _r["sk_updated"])
        _RECENT_SORT[_r["path"]] = _r["sk_updated"]


def sk_updated_of(path):
    _ds = [d for p, d in _SK_UPDATED.items() if p.startswith(path)]
    return max(_ds) if _ds else None


def _nice_break(name):
    """「…のガチャは引くべき？」「…のイベント・評価」の後ろ半分は途中で折り返さない（スマホで「あか／ねの」のように切れないように）"""
    m = re.match(r"(.*)(の(?:(?:復刻)?ガチャは引くべき？|イベント・評価|イベント))$", name)
    if not m:
        return _html.escape(name)
    return f'{_html.escape(m.group(1))}<wbr><span class="cp-nw">{_html.escape(m.group(2))}</span>'


def recent_html():
    # 新しく公開したページだけを公開日が新しい順に出す。すでにあるページの中身を更新しただけでは順番は上がらない（2026-11-17 管理人）
    # 出す期間が決まっているページ（HOME_UNTIL）だけ。期限切れは出さない（2026-11-17 管理人）
    items = sorted((x for x in _page_info if x[0] not in HOME_SKIP and HOME_UNTIL.get(x[0], "") > _NOW_JST), key=lambda x: (_RECENT_SORT.get(x[0]) or x[3] or "", x[0]), reverse=True)
    li = []
    for path, name, lm, pub, label, icon, wide in items:
        if icon and wide:
            img = f'<img class="news-icon news-logo" src="{{{{root}}}}{icon}" alt="" width="80" height="44" loading="lazy">'
        else:
            img = f'<img class="news-icon" src="{{{{root}}}}{icon}" alt="" width="44" height="44" loading="lazy">' if icon else ""
        _up = sk_updated_of(path)
        if path.startswith("decks/") and _RECENT_SORT.get(path):   # デッキまとめは追加した日を「更新」として出す
            _up = max(_up or "", _RECENT_SORT[path])
        # 子ページが更新されたら公開日の代わりに更新日を出す（更新された時は公開日を出さない。2026-11-20 管理人）
        _when = f"{ymd(_up)} 更新" if _up and pub and _up > pub else f"{ymd(pub)} 公開"
        li.append(f'<li{"" if icon else " class=rc-noimg"} data-until="{HOME_UNTIL[path]}"><a href="{{{{root}}}}{path}">{img}<span><small class="rc-meta">{_when}{"・" + _html.escape(label) if label else ""}</small><b>{_nice_break(name)}</b></span></a></li>')
    return "<!--recent-->" + '<ul class="news recent">' + "".join(li) + "</ul>" + _RECENT_JS + "<!--/recent-->"


_parsed.sort(key=lambda mb: mb[0]["path"] == "")   # トップは最後に作る（ほかのページの更新日を使うため）
for meta, body in _parsed:
    path = meta["path"]
    if path == "":
        body = body.replace("{{recent_updates}}", recent_html())
    if path.startswith("pawaque/") and path != "pawaque/":
        body += pq_more(path, "{{root}}")
    _chain = crumbs(path)
    if _chain:
        body = crumb_html(_chain) + body
    root = "/" if path == "404.html" else ("../" * path.count("/") or "./")
    cur = ' aria-current="page"'
    # 今いるページのタブ：西球記のページ（pawaque/saikyuki/ の下）は「西球記」、イベキャラのページ（chars/ の下）は「イベキャラ」（2026-11-26）
    _navk = "saikyuki" if path.startswith("pawaque/saikyuki/") else ("chars" if path.startswith("chars/") else meta.get("nav"))
    nav = "\n".join(f'    <a href="{root}{p}"{cur if k == _navk else ""}>{label}</a>' for k, p, label in NAV)
    scripts = "\n".join(f'<script src="{root}assets/{s}.js"></script>' for s in meta.get("scripts", "").split())
    # noindex_until: 2026-11-26T14:00（日本時間）と書くと、その時刻より前のビルドだけ noindex（2026-11-25 管理人「noindexは自動で外れるようにして」）
    noindex = meta.get("noindex") == "yes" or (bool(meta.get("noindex_until")) and _NOW_JST < meta["noindex_until"])
    rep = {"title": meta["title"], "description": meta["description"], "canonical": f"{SITE_URL}/{path}",
           "robots": '<meta name="robots" content="noindex">' if noindex else "", "adsense_head": "" if (noindex or path in NO_AD_PAGES) else adsense_head(),
           "analytics_note": analytics_note(), "head_extra": ga_head() + '<meta name="google-site-verification" content="ZgxID967oum-2Mm1F5BCX9gvQE_vNl2ZDbXXWfyYP10" />', "nav": nav, "scripts": scripts, "operator": OPERATOR, "operator_intro": OPERATOR_INTRO,
           "contact_block": contact_block(), "policy_date": POLICY_DATE, "ad": "", "gacha_cards": _gacha_cards, "event_cards": _event_cards, "pawaque_cards": pq_cards(with_img=True), "chars_new_icons": charpages.TOP_NEW_ICONS, "pawaque_tips_cards": pq_cards(True),
           "og_image": og_image(meta, path)}
    # トップのランキングカードの評価日は、ランキングページ（src/ranking/ranking.json）の評価日を自動で使う（管理人指示 2026-11-10）。{{rk_date_roman}} など
    _hub_now = _deck_hub_now()   # デッキの入口ページ /decks/ の中身・title（2026-12-26）
    _hub_m = max((_deck_latest(k) for k in _hub_now), default="")
    rep["decks_hub"] = decks_hub() if path == "decks/" else ""
    rep["deck_hub_names"] = "・".join(DECKS[k]["title"] for k in _hub_now)
    rep["deck_hub_month"] = f"【{int(_hub_m[5:7])}月最新】" if _hub_m else ""
    for _k, _d in DECKS.items():   # デッキページの title の「○選」（デッキの数。自動）
        rep["deck_count_" + _k] = str(len(_d["list"]))
        # title の「【○月最新】」：いちばん新しいデッキの日付（date）の月（自動。2026-11-20 管理人OK）
        _dates = [x.get("date", "") for x in _d["list"] if x.get("date")]
        rep["deck_month_" + _k] = f"【{int(max(_dates)[5:7])}月最新】" if _dates else ""
    for _k, _r in charpages._RANKING.get("ranking", {}).items():
        rep["rk_date_" + _k] = f'<span class="cp-nw">【評価日</span><span class="cp-nw">{_r["評価日"]}】</span>' if _r.get("評価日") else ""
    # 過去のランキングまとめ（/ranking/past/）：<div class="... rk-newest"> の中のカードを、{{rk_date_○○}} の評価日が新しい順（左・先頭が最新）に自動で並べる（2026-12-12 管理人）
    def _rk_newest(m):
        _rk = charpages._RANKING.get("ranking", {})
        def _d(line):
            k = re.search(r"\{\{rk_date_(\w+)\}\}", line)
            return (_rk.get(k.group(1), {}).get("評価日") or "") if k else ""
        lines = [l for l in m.group(2).split("\n") if l.strip()]
        return m.group(1) + "\n".join(sorted(lines, key=_d, reverse=True)) + "\n" + m.group(3)
    body = re.sub(r'(<div class="[^"]*\brk-newest\b[^"]*">\n)(.*?)\n?(</div>)', _rk_newest, body, flags=re.S)
    if meta.get("school") in DECKS:
        body = body.replace('<p class="muted">読み込み中…</p>', static_decks(meta["school"]))
        # deck.js がキャラ名をキャラページへのリンクにするための表（キャラ名→ページ）
        body += f'<script>window.CHAR_PAGES={_json.dumps(charpages.CHAR_PATHS, ensure_ascii=False)}</script>\n'
    html = layout.replace("{{content}}", body)
    for _ in range(2):  # 本文の中の {{root}} なども置き換える
        for k, v in rep.items():
            html = html.replace("{{" + k + "}}", v)
        html = html.replace("{{root}}", root)
    for f, v in ver.items():
        html = html.replace(f'assets/{f}"', f'assets/{f}?v={v}"')
    if meta.get("school"):
        html = html.replace('<body data-root=', f'<body data-school="{meta["school"]}" data-root=', 1)
    if _chain:
        html = html.replace("</head>", f'<script type="application/ld+json">{crumb_ld(_chain)}</script>\n</head>', 1)
    if path == "":
        site = {"@context": "https://schema.org", "@type": "WebSite", "name": "パワプロアプリ攻略ベース", "url": SITE_URL + "/"}
        html = html.replace("</head>", f'<script type="application/ld+json">{json.dumps(site, ensure_ascii=False)}</script>\n</head>', 1)
    dest = out / (path if path.endswith(".html") else path + "index.html")
    dest.parent.mkdir(parents=True, exist_ok=True)
    _rel = dest.relative_to(out).as_posix()
    _lm = None
    if not noindex:
        # lastmod：中身が前回と同じなら前回の日付のまま、変わっていたら今日（デッキページは育成日の方が新しければそちら）
        _u = f"{SITE_URL}/{path}"
        _lm = _old_lastmod.get(_u) if _old_html.get(_rel) == _norm(html) else date.today().isoformat()
        if not _lm:   # 中身は同じだが前回の日付が無い → そのページを最後にコミットした日
            _lm = _sp.run(["git", "log", "-1", "--format=%cs", "--", f"docs/{_rel}"], cwd=here, capture_output=True, text=True).stdout.strip() or None
        _dd = deck_dates.get(meta.get("school"))
        if _dd and (not _lm or _dd > _lm):
            _lm = _dd
        urls.append((_u, _lm))
        _pub = meta.get("published") or first_published(path)   # 「最近の更新」で更新日が同じページは公開日が新しい順。published: 2026-11-26 で公開日を指定できる（noindex を日時で外すページ用）
        if _lm:
            _icon = meta.get("og_icon") or (f"img/chars/{path.split('/')[1]}.png" if re.fullmatch(r"chars/\d{4}/", path) else None)
            # 新イベキャラは公開日から2週間、新シナリオのトップ（ページ先頭 recent_scenario: yes）は公開日から3週間（2026-11-17 管理人）
            _days = _CHAR_DAYS if path in _CHAR_PAGES else (_SCENARIO_DAYS if meta.get("recent_scenario") == "yes" else None)
            if re.fullmatch(r"success/[^/]+/[^/]+/", path):   # サクセスの子ページは公開・更新（sk_updated）から○日出す（2026-12-14 管理人）
                _sub = max(d for d in (_pub, _SK_UPDATED.get(path)) if d) if (_pub or _SK_UPDATED.get(path)) else None
                if _sub:
                    HOME_UNTIL[path] = (datetime.strptime(_sub, "%Y-%m-%d") + timedelta(days=_SUCCESS_SUB_DAYS)).strftime("%Y-%m-%dT14:00")
                    _RECENT_SORT[path] = _sub
            if meta.get("school") in DECKS and path.startswith("decks/"):   # デッキまとめは、デッキを追加した日（いちばん新しい育成日か sk_updated）から○日出す（2026-12-16 管理人「デッキ追加はトップの更新情報に」）
                _dk = [d for d in (_pub, _SK_UPDATED.get(path), deck_dates.get(meta["school"])) if d]
                if _dk:
                    HOME_UNTIL[path] = (datetime.strptime(max(_dk), "%Y-%m-%d") + timedelta(days=_SUCCESS_SUB_DAYS)).strftime("%Y-%m-%dT14:00")
                    _RECENT_SORT[path] = max(_dk)
            if meta.get("recent_days"):   # 管理人が「最近の更新に出して」と頼んだページ：ページ先頭 recent_days: 14 で公開日から14日（2026-12-14 管理人）
                _days = int(meta["recent_days"])
            if _days and _pub:
                HOME_UNTIL[path] = (datetime.strptime(_pub, "%Y-%m-%d") + timedelta(days=_days)).strftime("%Y-%m-%dT14:00")   # 外すのは14時（日本時間）
            elif path.startswith(_HOME_ALWAYS):
                HOME_UNTIL[path] = "9999-12-31T00:00"
            _wide = bool(meta.get("recent_logo"))   # 「最近の更新」だけで使う横長のロゴ（例 西球記。2026-11-17 管理人）
            if _wide:
                _icon = meta["recent_logo"]
            _rname = meta.get("recent_title") or CRUMB.get(path, path)
            if not meta.get("recent_title") and re.fullmatch(r"success/[^/]+/[^/]+/", path):   # サクセスの子ページはシナリオ名を前に付ける（例 古書館高校の立ち回り解説）
                _sc = CRUMB.get("/".join(path.split("/")[:2]) + "/")
                if _sc:
                    _rname = f"{_sc}の{_rname}"
            _page_info.append((path, _rname, _lm, _pub, next((l for pre, l in OG_LABEL if path.startswith(pre)), ""),
                               _icon if _icon and (out / _icon).exists() else None, _wide))
        if path.startswith(DATED) and _lm:
            _pub = min(_pub, _lm)
            html = html.replace("</h1>", f'</h1><p class="pubdate">公開日 <time datetime="{_pub}">{ymd(_pub)}</time>・更新日 <time datetime="{_lm}">{ymd(_lm)}</time></p>', 1)
            art = {"@context": "https://schema.org", "@type": "Article", "headline": meta["title"].split("｜")[0],
                   "datePublished": _pub, "dateModified": _lm, "image": f"{SITE_URL}/img/og/{path.strip('/').replace('/', '_')}.png",
                   "author": {"@type": "Person", "name": OPERATOR, "url": f"{SITE_URL}/about/"}}
            html = html.replace("</head>", f'<script type="application/ld+json">{json.dumps(art, ensure_ascii=False)}</script>\n</head>', 1)
    dest.write_text(html, encoding="utf-8")

# URLを変えたページ：古いURLに「新しいURLへ自動で移動するページ」を置く（検索結果や過去のリンクから来た人のため）。
# サイトのURLは「-」を使わず「_」で統一（2026-11-12 りょーつー指示）。古いURL → 新しいURL
REDIRECTS = [("guide/how-to-read/", "guide/how_to_read/"), ("guide/cost-tool/", "roman_costchecker/"), ("ranking/next-batter/", "ranking/next_batter/"),
             # コスト計算ツールの使い方ページはツール本体と内容が同じなので消して、ツール本体へ移動（2026-11-19 管理人）
             ("guide/cost_tool/", "roman_costchecker/")]
for _old, _new in REDIRECTS:
    _to = f"{SITE_URL}/{_new}"
    _d = out / _old
    _d.mkdir(parents=True, exist_ok=True)
    (_d / "index.html").write_text(
        '<!doctype html>\n<html lang="ja">\n<head>\n<meta charset="utf-8">\n<meta name="color-scheme" content="light">\n'
        f'<title>ページが移動しました｜パワプロアプリ攻略ベース</title>\n<link rel="canonical" href="{_to}">\n'
        f'<meta http-equiv="refresh" content="0; url={_to}">\n'
        f'<script>location.replace("/{_new}" + location.search + location.hash)</script>\n</head>\n'
        f'<body style="background:#fff;color:#222">\n<p>このページは移動しました。自動で移動しない場合は <a href="{_to}">こちら</a> を開いてください。</p>\n</body>\n</html>\n', encoding="utf-8")

if (out / "tier").exists():
    urls.append((f"{SITE_URL}/tier/", None))
if (out / "pawaque").exists():
    # src/pawaque/ から写した単体ページだけ足す（src/pages/ で作るパワクエの記事は、ほかの記事と同じ所でサイトマップに入る）
    for page in sorted((src / "pawaque").rglob("index.html")):
        _p = page.parent.relative_to(src).as_posix() + "/"
        _d = out / _p / "index.html"
        _h = _d.read_text(encoding="utf-8")
        if "</main>" in _h and 'class="pq-more"' not in _h:   # 下に「パワクエのほかのページ」欄
            _h = _h.replace("</main>", pq_more(_p, "../" * _p.count("/")) + "</main>", 1)
            _d.write_text(_h, encoding="utf-8")
        # lastmod：中身が前回と同じなら前回の日付、変わっていたら今日（無ければ元ファイルを最後にコミットした日）
        _u = f"{SITE_URL}/{_p}"
        _lm = _old_lastmod.get(_u) if _old_html.get(_p + "index.html") == _norm(_h) else date.today().isoformat()
        if not _lm:
            _lm = _sp.run(["git", "log", "-1", "--format=%cs", "--", f"src/{_p}index.html"], cwd=here, capture_output=True, text=True).stdout.strip() or None
        urls.append((_u, _lm))
urls.append((f"{SITE_URL}/roman_costchecker/", None))  # コスト計算ツール（別リポジトリ roman_costchecker。同じドメインの下で公開）
(out / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                 + "".join(f"  <url><loc>{u}</loc>" + (f"<lastmod>{m}</lastmod>" if m else "") + "</url>\n" for u, m in urls) + "</urlset>\n", encoding="utf-8")
(out / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}/sitemap.xml\n", encoding="utf-8")
if ADSENSE_CLIENT:
    (out / "ads.txt").write_text(f"google.com, {pub}, DIRECT, f08c47fec0942fa0\n", encoding="utf-8")
if CUSTOM_DOMAIN:
    (out / "CNAME").write_text(CUSTOM_DOMAIN + "\n", encoding="utf-8")
(out / ".nojekyll").write_text("", encoding="utf-8")
# 広告コードの最終チェック（2026-11-29 管理人「これから作るページのルールも厳格化しろ」）：
# 広告コードを入れてよいのは、①検索に出す（noindex でない）②404・お問い合わせでない ③作りかけの文字が無い、の3つを全部満たすページだけ。
# ①②は上の adsense_head の所で外している。ここで③を見て、作りかけの文字が残るページからは広告コードを自動で外す（警告も出す）。
# 作りかけの文字を消せば、次の build で自動で広告コードが戻る。
_WIP_WORDS = ("原稿待ち", "管理人の原稿", "準備中です", "画像準備中", "（準備中）")
_AD_LINES = (f'<meta name="google-adsense-account" content="{ADSENSE_CLIENT}">\n',
             f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={ADSENSE_CLIENT}" crossorigin="anonymous"></script>')
for _f in sorted(out.rglob("*.html")):
    _h = _f.read_text(encoding="utf-8")
    if "pagead2" not in _h:
        continue
    _m = re.search(r"<main.*?</main>", _h, re.S)
    _t = re.sub(r"<[^>]+>", "", re.sub(r"<script.*?</script>|<style.*?</style>", "", _m.group(0) if _m else _h, flags=re.S))
    _hit = [w for w in _WIP_WORDS if w in _t]
    if _hit:
        for _l in _AD_LINES:
            _h = _h.replace(_l + "\n", "").replace(_l, "")
        _f.write_text(_h, encoding="utf-8")
        print(f"【作りかけチェック】{_f.relative_to(out).as_posix()} に {'・'.join(_hit)} があるので広告コードを外しました")
# 広告枠（手動の広告ユニット）を全ページ同じルールで入れる（2026-12-03 管理人「自動はカス」。自動広告のページ内広告はオフにする前提）
# 入れる場所は「大見出しの直前」と「本文の一番下」だけ。文章・表・選択肢・開閉欄・リストの途中には入れない。
#   1枠目：2つ目の大見出し（h2）の直前。h2 が無いページは h3 の見出しで数える。
#   2枠目：本文の一番下（「関連ページ」の見出しがあればその直前）。
#   3枠目：見出し（関連ページを除く）が6個以上ある長いページだけ、真ん中の見出しの直前。
# 広告コード（pagead2）が入っているページだけが対象なので、noindex・404・お問い合わせ・作りかけのページには自動で入らない。
# AD_SLOT が空なら何も入れない。src/ に {{ad}} を書く必要はない。
_AD_NO_SLOT = {"about/index.html", "privacy/index.html"}   # 運営者情報・プライバシーポリシーには広告枠を出さない
_AD_NO_MID = {"index.html"}   # トップは文章が少なく広告の間隔が狭く見えるので、真ん中の枠は出さない（2026-12-04 管理人）
_AD_BAN = {"details", "summary", "table", "ul", "ol", "li", "dl", "nav", "figure", "form", "a", "button", "aside", "p", "blockquote", "header", "footer"}
_AD_VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr", "use", "path", "circle", "rect", "polygon", "line", "polyline", "ellipse"}


def _ad_points(page):
    # page（#page の中身）で、広告を入れてよい見出しの位置（文字の位置）を返す：{"h2": [...], "h3": [...], "rel": 関連ページ見出しの位置}
    from html.parser import HTMLParser

    class _P(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=False)
            self.st, self.pts, self.rel = [], {"h2": [], "h3": []}, None
            self._lines = [0]
            for ln in page.split("\n"):
                self._lines.append(self._lines[-1] + len(ln) + 1)

        def _off(self):
            l, c = self.getpos()
            return self._lines[l - 1] + c

        def handle_starttag(self, t, a):
            if t in ("h2", "h3") and not (set(x for x, _ in self.st) & _AD_BAN) and not any(" hidden " in f" {k} " for _, k in self.st):
                o = self._off()
                # 見出しが <section> のすぐ先頭なら、その section の前に入れる
                m = re.search(r"<section\b[^>]*>\s*$", page[:o])
                self.pts[t].append(m.start() if m else o)
                if t == "h2" and self.rel is None and page[o:o + 200].split("</h2>")[0].endswith("関連ページ"):
                    self.rel = self.pts[t][-1]
            if t not in _AD_VOID:
                self.st.append((t, " ".join(k for k, _ in a)))

        def handle_endtag(self, t):
            if any(x == t for x, _ in self.st):
                while self.st and self.st.pop()[0] != t:
                    pass

    p = _P()
    p.feed(page)
    return p.pts, p.rel


if AD_SLOT:
    for _f in sorted(out.rglob("*.html")):
        _h = _f.read_text(encoding="utf-8")
        if "pagead2" not in _h or 'class="ad-slot"' in _h or _f.relative_to(out).as_posix() in _AD_NO_SLOT:
            continue
        _m = re.search(r'(<div class="wrap" id="page">)(.*)(</div></main>)', _h, re.S)
        if not _m:
            continue
        _page = _m.group(2)
        _pts, _rel = _ad_points(_page)
        _heads = _pts["h2"] or _pts["h3"]
        _ins = set()
        if len(_heads) >= 2 and (_rel is None or _heads[1] < _rel):
            _ins.add(_heads[1])
        # 3枠目：見出しが6個以上ある長いページだけ、真ん中の見出しの直前（2026-12-03 管理人が選択）
        _body_heads = [x for x in _heads if _rel is None or x < _rel]
        if len(_body_heads) >= 6 and _f.relative_to(out).as_posix() not in _AD_NO_MID:
            _ins.add(_body_heads[len(_body_heads) // 2])
        _ins.add(_rel if _rel is not None else len(_page))
        for _o in sorted(_ins, reverse=True):
            _page = _page[:_o] + ad_block() + "\n" + _page[_o:]
        _f.write_text(_h[:_m.start(2)] + _page + _h[_m.end(2):], encoding="utf-8")
# 公開ページから作業メモ（HTML のコメント <!-- … -->）を消す（2026-11-29 管理人「はよ消せや」）。
# 「下書き」「管理人の原稿」などのメモがページのソースに残ると、作りかけのページに見えるため。src/ のメモはそのまま残る。
# <script>・<style> の中は触らない。
_SKIP = re.compile(r"(<script\b.*?</script>|<style\b.*?</style>)", re.S | re.I)
for _f in sorted(out.rglob("*.html")):
    _h = _f.read_text(encoding="utf-8")
    if "<!--" not in _h:
        continue
    _parts = _SKIP.split(_h)
    _new = "".join(x if i % 2 else re.sub(r"[ \t]*<!--.*?-->[ \t]*\n?", "", x, flags=re.S) for i, x in enumerate(_parts))
    if _new != _h:
        _f.write_text(_new, encoding="utf-8")
print(f"docs/ を作りました（{len(urls)}ページ）")
