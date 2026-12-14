# 検閲（公開前のチェック）。2026-12-12 管理人「検閲の仕組みを作りたい」
#   ① 機械チェック：内容の間違いが無いか（元の資料との照合・日付と曜日・サイトの表記ルール）
#   ② 言い回しチェック：長すぎる文・同じ文のくり返し・です/ます以外の文末を洗い出す（直すかどうかは人が判断）
#   ③ 目視チェック：320・375・1100px でスクショを撮り、横にはみ出す所を自動で探す（スクショは人が見る）
#
# 使い方（先に python3 build.py で docs/ を作っておく）
#   python3 tools/kenetsu.py event/dice_12th/ event/campaign/
#   python3 tools/kenetsu.py event/dice_12th/ --source /mnt/project-files/event-pages/source/   ← 元の資料（公式お知らせ等のテキスト）と照合
#   python3 tools/kenetsu.py event/dice_12th/ --no-shot   ← ③を飛ばす
# 1回目→直す→2回目、のように問題が0件になるまで回す。結果の「NG」は必ず直すか、直さない理由を管理人に伝える。
import argparse, glob, html, re, subprocess, sys, threading, http.server, functools, os, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
SHOT_DIR = Path("/mnt/project-files/previews/kenetsu")
WEEK = "月火水木金土日"
LONG = 70   # これより長い文は「簡潔にできないか」の候補に出す（句点まで、タグを除いた文字数）

# サイトの表記ルール（メモリ・README の【必須】から。増えたらここに足す）
RULES = [
    (r"超特殊能力", "「超特殊能力」ではなく「金特」と書く（2026-11-26）"),
    (r"二つ名", "記事では「二つ名」ではなく「バージョン」と書く（2026-11-12）"),
    (r"リョータ", "この名前は公開物に出さない"),
    (r"原稿待ち|管理人の原稿|準備中です|画像準備中|（準備中）", "作りかけの文字が残っている"),
    (r"href=\"[^\"]*pawapuryotsu\.com/[^\"]*-[^\"]*\"|href=\"\{?\{?root\}?\}?[^\"]*-[^\"]*/\"", "URLにハイフン（アンダースコアで統一）"),
    (r"asc\.s\.konaminet\.jp", "公式ページへのリンクは載せない"),
]


def main_html(path):
    f = DOCS / path / "index.html" if not path.endswith(".html") else DOCS / path
    t = f.read_text(encoding="utf-8")
    m = re.search(r"<main>(.*)</main>", t, re.S)
    t = m.group(1) if m else t
    t = re.sub(r"<(script|style)[^>]*>.*?</\1>", "", t, flags=re.S)
    t = re.sub(r'<div class="ad-slot">.*?</div>', "", t, flags=re.S)
    return t


def text_of(h):
    h = re.sub(r"<br ?/?>", "\n", h)
    return html.unescape(re.sub(r"<[^>]+>", "", h))


def norm(s):
    """照合用：空白を除き、書き方のゆれ（3時00分→3:00、半角かっこ→全角かっこ、全角数字→半角数字）をそろえる"""
    s = s.translate(str.maketrans("０１２３４５６７８９", "0123456789"))   # 公式の「第１話」とサイトの「第1話」（英数字は半角のルール）を同じ扱いに
    s = re.sub(r"(\d+)時(\d+)分", r"\1:\2", s).replace("(", "（").replace(")", "）")
    s = re.sub(r"(?<![\d,])0(\d)(?=[月日])", r"\1", s)   # 07月21日 → 7月21日
    return re.sub(r"\s", "", s)


def cells(h):
    out = []
    for attr, tb in re.findall(r"<table([^>]*)>(.*?)</table>", h, re.S):
        if "ev-calc" in attr:   # 公式の値を足し算して作った表（報酬の累計など）は元資料に無い数なので照合しない。足し算は作る時に確認する
            continue
        for c in re.findall(r"<td[^>]*>(.*?)</td>", tb, re.S):   # 見出し（th）は自分で付けた言葉なので照合しない
            out.append(text_of(c).strip())
    return out


def sentences(h):
    """本文の文（p・li の中身）。表の中は含めない"""
    h = re.sub(r"<table.*?</table>", "", h, flags=re.S)
    out = []
    for blk in re.findall(r"<(?:p|li)[^>]*>(.*?)</(?:p|li)>", h, re.S):
        t = " ".join(text_of(blk).split())
        for s in re.findall(r"[^。！？]+[。！？]?", t):
            s = s.strip()
            if s:
                out.append(s)
    return out


def check_content(path, h, src):
    ng = []
    txt = text_of(h)
    # 日付と曜日（年のある日付だけ）
    for y, mo, d, w in re.findall(r"(\d{4})年(\d{1,2})月(\d{1,2})日[（(](.)[）)]", txt):
        try:
            real = WEEK[datetime.date(int(y), int(mo), int(d)).weekday()]
        except ValueError:
            ng.append(f"ありえない日付 {y}年{mo}月{d}日")
            continue
        if real != w:
            ng.append(f"曜日ちがい {y}年{mo}月{d}日（{w}）→ 正しくは（{real}）")
    # 表記ルール（HTMLごと見る：リンク先も対象）
    for pat, why in RULES:
        for m in set(re.findall(pat, h)):
            ng.append(f"表記ルール：{why}（{m if isinstance(m, str) else m[0]}）")
    # 内容の重複：同じ期間（年月を含むマス）が、開催期間の枠（ev-pd）と別の表の両方に出ていないか
    #（2026-12-12 管理人の指摘：チャンピオンシップス大会で「開催期間」と「日程」の表が被り、開催期間が中途半端だった）
    pd_cells, other_cells = set(), set()
    for attrs, tb in re.findall(r"<table([^>]*)>(.*?)</table>", h, re.S):
        dst = pd_cells if "ev-pd" in attrs else other_cells
        for c in re.findall(r"<td[^>]*>(.*?)</td>", tb, re.S):
            t = norm(text_of(c))
            if re.search(r"\d+月", t) and len(t) >= 8:
                dst.add(t)
    for t in sorted(pd_cells & other_cells):
        ng.append(f"内容の重複：同じ期間が開催期間と別の表の両方にあります（{t}）。どちらか1か所にまとめる")
    # 元の資料との照合：表のマスと、本文の「×数」「日付」が資料にあるか
    if src:
        sn = norm(src)
        # 年（2027年など）は書き足すことがあるので、年を除いても見つかればよい
        miss = [c for c in cells(h) if c and norm(c) not in sn and norm(re.sub(r"\d{4}年", "", c)) not in sn]
        for c in dict.fromkeys(miss):
            ng.append(f"資料に無いマス：{c!r}（見出し・年の書き足しなら問題なし。値なら要確認）")
        body = " ".join(sentences(h))   # 表の外の文だけ（表はマスごとに上で照合済み）
        for tok in dict.fromkeys(re.findall(r"[^\s「」（）、。・/]*×[\d,]+", body)):
            if norm(tok) not in sn:
                ng.append(f"資料に無い数：{tok!r}")
    return ng


def check_wording(path, h):
    out = []
    ss = sentences(h)
    seen = {}
    for s in ss:
        if len(s) > LONG:
            out.append(f"長い文（{len(s)}字）：{s}")
        if len(s) >= 15:
            seen[s] = seen.get(s, 0) + 1
        if re.search(r"(である|だ|しよう|しろ|できる|可能|ぞ|よ|ね)[。！]?$", s) and not s.startswith("※"):
            out.append(f"です・ます以外の文末：{s}")
    for s, n in seen.items():
        if n > 1:
            out.append(f"同じ文が{n}回：{s}")
    return out


def serve():
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    h = functools.partial(Quiet, directory=str(DOCS))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+", help="docs/ からのパス（例 event/dice_12th/。トップは /）")
    ap.add_argument("--source", help="元の資料のフォルダ（中の .txt .html .md .json を全部つなげて照合に使う）")
    ap.add_argument("--no-shot", action="store_true")
    a = ap.parse_args()
    paths = ["" if p in ("/", ".") else p.strip("/") + "/" for p in a.paths]
    src = ""
    if a.source:
        for f in glob.glob(os.path.join(a.source, "**", "*"), recursive=True):
            if f.endswith((".txt", ".md", ".json", ".html")):
                s = Path(f).read_text(encoding="utf-8", errors="ignore")
                if f.endswith(".html"):
                    s = html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<s>.*?</s>", "", s, flags=re.S)))
                src += s
    total = 0
    for p in paths:
        h = main_html(p)
        print(f"\n===== {p or 'トップ'} =====")
        c = check_content(p, h, src)
        w = check_wording(p, h)
        print(f"① 機械チェック：{len(c)}件" + ("" if a.source else "（--source なし：資料との照合はしていません）"))
        for x in c:
            print("  NG", x)
        print(f"② 言い回しチェック：{len(w)}件（直すかは読んで判断。値は変えずに短くする）")
        for x in w:
            print("  候補", x)
        total += len(c)
    if not a.no_shot:
        srv = serve()
        url = f"http://127.0.0.1:{srv.server_address[1]}/"
        r = subprocess.run(["node", str(ROOT / "tools" / "kenetsu_shot.js"), url, str(SHOT_DIR)] + paths,
                           capture_output=True, text=True)
        print("\n③ 目視チェック（スクショ：" + str(SHOT_DIR) + "）")
        out = [l for l in r.stdout.splitlines() if l.strip()]
        print("\n".join("  " + l for l in out) or "  （結果なし）")
        if r.returncode:
            print(r.stderr[-2000:])
        total += sum(1 for l in out if l.startswith("NG"))
        srv.shutdown()
    print(f"\n検閲の結果：要対応 {total}件（②の候補は別）")
    sys.exit(1 if total else 0)


if __name__ == "__main__":
    main()
