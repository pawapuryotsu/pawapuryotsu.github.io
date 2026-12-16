# YouTube の再生リストの「一番上の動画」を調べて、ページ上部の動画を差し替える（2026-12-02 管理人）
# GitHub Actions（.github/workflows/yt_playlist_top.yml）が1日中30分おき（毎時16分・46分）に自動で動かす（2026-12-16 管理人）。手で動かしてもよい：
#   python3 tools/yt_playlist_top.py            … 差し替える
#   python3 tools/yt_playlist_top.py --check    … 調べて表示するだけ（ファイルは変えない）
#
# 対象のページは、動画リンクの <a> に data-playlist="再生リストID" を付けたもの。
# 差し替えるのは動画ID（href・data-id・サムネイル）とサムネイルの alt・data-title。
# 動画が替わった時は、上の緑字 <p class="sc-yt-note"> も「※(動画の投稿日・日本時間) 最新動画投稿しました」に書き換える（2026-12-02 管理人）。見た目と仕組みはそのまま
# （スマホはタップでYouTubeアプリ、PCはその場で再生）。src/ と docs/ の両方を同じに書き換える（build し直さなくてよい）。
# 再生リストが読めない時は、時間をおいて何回か読み直す（YouTube が時々 503 で断るため、2026-12-16 管理人）。
# それでも読めない・空の時は何も変えない（今の動画のまま）。
import html
import re
import sys
import time
import urllib.request
from datetime import datetime, timedelta, timezone
import xml.etree.ElementTree as ET
from pathlib import Path

here = Path(__file__).resolve().parent.parent

# 再生リストを使うページ（src と docs の組）
PAGES = [
    ("src/pages/success-koshokan.html", "docs/success/koshokan/index.html"),
    ("src/pages/success-roman.html", "docs/success/roman/index.html"),  # 2026-12-10 管理人
]

NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}
A_RE = re.compile(r'<a class="yt [^"]*"[^>]*data-playlist="([^"]+)"[^>]*>.*?</a>', re.S)


RETRY_WAITS = [15, 30, 45, 60]  # 読めなかった時、読み直すまで待つ秒数（最大5回読む）


def playlist_videos(pid):
    for i, wait in enumerate(RETRY_WAITS + [None], 1):
        try:
            return playlist_videos_once(pid)
        except Exception as e:
            if wait is None:
                raise
            print(f"再生リスト {pid}：{i}回目は読めませんでした（{e}）。{wait}秒後に読み直します")
            time.sleep(wait)


def playlist_videos_once(pid):
    url = f"https://www.youtube.com/feeds/videos.xml?playlist_id={pid}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        root = ET.fromstring(r.read())
    out = []
    for e in root.findall("a:entry", NS):
        vid = e.findtext("yt:videoId", namespaces=NS)
        title = e.findtext("a:title", namespaces=NS) or ""
        pub = e.findtext("a:published", namespaces=NS) or ""
        if vid and re.fullmatch(r"[A-Za-z0-9_-]{11}", vid):
            out.append((vid, title, pub))
    return out


def replace_block(m, vid, title):
    s = m.group(0)
    s = re.sub(r'(href="https://www\.youtube\.com/watch\?v=)[A-Za-z0-9_-]{11}', r"\g<1>" + vid, s)
    s = re.sub(r'(data-id=")[A-Za-z0-9_-]{11}', r"\g<1>" + vid, s)
    s = re.sub(r'(https://i\.ytimg\.com/vi/)[A-Za-z0-9_-]{11}', r"\g<1>" + vid, s)
    t = html.escape(title, quote=True)
    s = re.sub(r'data-title="[^"]*"', f'data-title="{t}"', s)
    s = re.sub(r'alt="[^"]*"', f'alt="{t}のサムネイル"', s)
    return s


def main():
    check = "--check" in sys.argv
    cache = {}
    changed = False
    for pair in PAGES:
        for rel in pair:
            p = here / rel
            txt = p.read_text(encoding="utf-8")
            new = txt
            for m in list(A_RE.finditer(txt)):
                pid = m.group(1)
                if pid not in cache:
                    try:
                        cache[pid] = playlist_videos(pid)
                    except Exception as e:  # 読めない時は何もしない
                        print(f"::warning::再生リスト {pid} が読めませんでした：{e}")
                        cache[pid] = []
                    print(f"再生リスト {pid}：{len(cache[pid])}本")
                    for i, (v, t, d) in enumerate(cache[pid][:5], 1):
                        print(f"  {i}. {v} {d} {t}")
                if not cache[pid]:
                    continue
                vid, title, pub = cache[pid][0]
                cur = re.search(r'data-id="([A-Za-z0-9_-]{11})"', m.group(0)).group(1)
                new = new.replace(m.group(0), replace_block(m, vid, title), 1)
                if vid != cur and pub:
                    jst = datetime.fromisoformat(pub.replace("Z", "+00:00")).astimezone(timezone(timedelta(hours=9)))
                    note = f'<p class="sc-yt-note"><span class="tx-g tx-bold">※{jst.month}/{jst.day} 最新動画投稿しました</span></p>'
                    new = re.sub(r'<p class="sc-yt-note">.*?</p>', note, new, count=1, flags=re.S)
            if new != txt:
                print(f"{rel}：動画を差し替え")
                changed = True
                if not check:
                    p.write_text(new, encoding="utf-8")
    if check and any(not v for v in cache.values()):
        sys.exit(1)  # 確認モードでは読めなかったら失敗にする（PRで気づけるように）
    print("変更あり" if changed else "変更なし")


if __name__ == "__main__":
    main()
