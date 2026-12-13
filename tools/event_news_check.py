# 公式お知らせの自動確認（2026-12-12 管理人：14:01・15:01・18:05 に確認し、新しいキャンペーンや変更があった時だけ下書き→検閲→PR）
# お知らせ一覧のバナーを全部読み、src/event/news_state.json（前回までに見たお知らせと、その中身の指紋）と比べて
#   ・新しいお知らせ（一覧に初めて出たもの）
#   ・載せているお知らせの中身の変更（報酬の修正など）
#   ・一覧から消えたお知らせ
# を出す。何も変わっていなければ「変化なし」で終わる。ページ（src/event/*.json）は書き換えない（下書きは人/Claudeが作る）。
#
#   python3 tools/event_news_check.py            … 比べて結果を出すだけ
#   python3 tools/event_news_check.py --save     … 今の状態を news_state.json に保存（下書きをPRにする時に一緒にコミット）
#   python3 tools/event_news_check.py --dump DIR … 変わったお知らせの本文テキストを DIR に書き出す（下書き・検閲の --source に使う）
import argparse, hashlib, html, json, re, subprocess, sys
from pathlib import Path
from urllib.parse import urljoin

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "src" / "event" / "news_state.json"
BASE = "https://asc.s.konaminet.jp/asc/pawasma/webpage/news/"
INDEX = BASE + "index.php?set_user_id=0"
UA = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X)"


def get(url):
    r = subprocess.run(["curl", "-sL", "-m", "30", "-A", UA, url], capture_output=True)
    if r.returncode:
        raise SystemExit(f"取得に失敗：{url}")
    return r.stdout.decode("utf-8", "ignore"), url


def final_url(url):
    r = subprocess.run(["curl", "-sL", "-m", "30", "-A", UA, "-o", "/dev/null", "-w", "%{url_effective}", url], capture_output=True, text=True)
    return r.stdout.strip() or url


def text_of(t):
    t = re.sub(r"<(script|style)[^>]*>.*?</\1>", "", t, flags=re.S)
    t = re.sub(r"<s>.*?</s>", "", t, flags=re.S)
    t = re.sub(r"<img[^>]*alt=\"([^\"]*)\"[^>]*>", r" [img:\1] ", t)
    t = re.sub(r"</t[dh]>", " | ", t)
    t = re.sub(r"</(tr|p|div|li|h\d|dt|dd)>|<br ?/?>", "\n", t)
    s = html.unescape(re.sub(r"<[^>]+>", " ", t))
    return "\n".join(" ".join(l.split()) for l in s.splitlines() if l.strip())


def banners():
    t, _ = get(INDEX)
    out = []
    for href, alt in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>\s*<img[^>]*alt="([^"]*)"', t):
        if "tab_kind=" in href:
            continue
        out.append((html.unescape(alt).strip(), urljoin(BASE, html.unescape(href))))
    return out


def page_text(url):
    """お知らせの本文。ダイスチャレンジ・塔のように「概要・遊び方・報酬」が別ページのものは、同じフォルダの子ページもつなげる"""
    url = final_url(url)
    t, _ = get(url)
    parts = [text_of(t)]
    d = url.rsplit("/", 1)[0] + "/"
    subs = []
    for h in re.findall(r"href=\s*[\"']([^\"'#]+)[\"']", t):
        u = urljoin(url, html.unescape(h))
        if u.startswith(d) and u.split("?")[0] != url.split("?")[0] and ".php" in u and u not in subs:
            subs.append(u)
    for u in subs[:12]:
        st, _ = get(u)
        parts.append(text_of(st))
        for h in re.findall(r"href=\s*[\"']([^\"'#]+)[\"']", st):   # 報酬の「詳しい内容はこちら」など、もう1段下
            u2 = urljoin(u, html.unescape(h))
            if u2.startswith(d) and u2 not in subs and ".php" in u2 and len(subs) < 12:
                subs.append(u2)
                parts.append(text_of(get(u2)[0]))
    return "\n\n".join(parts)


def fp(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()[:16]


def key(url):
    return re.sub(r"[?&]set_user_id=0", "", url)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--save", action="store_true")
    ap.add_argument("--dump")
    a = ap.parse_args()
    st = json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else {"_説明": "", "お知らせ": {}}
    known = st["お知らせ"]
    now = banners()
    new, changed, gone = [], [], []
    texts = {}
    seen = set()
    for title, url in now:
        k = key(url)
        seen.add(k)
        e = known.get(k)
        if e is None:
            new.append((title, url))
            texts[k] = page_text(url)
            known[k] = {"題": title, "扱い": "未確認", "指紋": fp(texts[k])}
            continue
        if e.get("扱い") == "載せている":
            texts[k] = page_text(url)
            f = fp(texts[k])
            if f != e.get("指紋"):
                changed.append((title, url, e.get("載せ先", "")))
                e["指紋"] = f
        if title != e.get("題"):
            e["題"] = title
    for k, e in known.items():
        if k not in seen and e.get("扱い") == "載せている":
            gone.append((e["題"], k))
    print(f"お知らせ一覧のバナー {len(now)}件")
    if not (new or changed or gone):
        print("変化なし")
    for t, u in new:
        print(f"新しいお知らせ：{t}  {u}")
    for t, u, where in changed:
        print(f"中身が変わった（載せている）：{t}  {u}  → {where}")
    for t, u in gone:
        print(f"一覧から消えた（載せている）：{t}  {u}")
    if a.dump:
        d = Path(a.dump)
        d.mkdir(parents=True, exist_ok=True)
        for k, s in texts.items():
            name = re.sub(r"[^\w]+", "_", k.replace(BASE, ""))[:80]
            (d / f"{name}.txt").write_text(f"{known[k]['題']}\n{k}\n\n{s}\n", encoding="utf-8")
        print(f"本文テキスト：{d}")
    if a.save:
        STATE.write_text(json.dumps(st, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"保存：{STATE.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
