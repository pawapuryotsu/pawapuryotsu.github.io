# YouTube動画用ランキングスライド

イベキャラランキングから、YouTube動画用のスライド画像（1920×1080 PNG）を作る道具。
**普段のサイト作業では使わない。** build.py からは呼ばれないので、動画を作るときだけ使う。

## できるもの
- `00_tier.png` … 全キャラのTier表（1ランク1行、折り返しなし。人数が多い行に合わせてアイコンを自動で小さくする）
- `01_SS.png`〜 … キャラ別。左にTier表（紹介キャラを赤四角）、右に「〇〇の重要ボーナス」（追加枠／キャラ持参アイテムも）。画面下は動画編集で文字を乗せるために空けてある
- `order.txt` … 番号とキャラ名の対応（番号はTier表の左上から右下への順）
- `<キー>_slides.zip` … 上の画像をまとめたもの

ファイル名は文字化けしないよう英数字だけ。

## 使い方
1. 先にサイトを最新にする（`python3 build.py`。ランキングページと docs/img/chars のアイコンを使う）
2. `python3 youtube-slides/make_slides.py <ランキングのキー> [出力先フォルダ]`
   - キーは src/ranking/ranking.json の `ranking` の中の名前（例：`roman`、`andromeda`）
   - 出力先を省くと `youtube-slides/out/`（git には入らない）

必要なもの：Python3、Node.js と Playwright（Chromium）、ネット接続（Google Fonts を読む）、
となりのフォルダに pawa-data（`../pawa-data/event-chars/chars.json`）。

## 決まりごと
- 数値はサイトと同じ計算（charpages.py）で出す。キャラページがあるキャラは、ページの表と一致しないと止まる。
- 重要ボーナスは、その学園で使わない項目を外す（投手ランキング＝コツイベントボーナス・試合経験点ボーナスを外す、野手ランキング＝練習効果アップ・スペシャルタッグボーナスを外す）。make_slides.py の HIDE で変えられる。
- Tier表の並びは ranking.json と一致しないと止まる。
- 画面下の解説文（長所・短所の帯）は Claude が作らない（管理人が動画編集で入れる。2026-11-10）。

---

# デッキ紹介スライド（1デッキにつき2枚）

デッキページ（docs/decks/<学園>/）の情報から作る。どのデッキを作るかは管理人が指定する。

- `deck_<デッキ>_1.png` … 左上に育成結果画像（右は文章を書くための空き）、中央にメインデッキ（青の縁）・サポートデッキ（緑の縁）、下にメイン・サポートの表（デッキページと同じ数値。●☆の印は外す）。サポートの表の下に基礎上限の画像（u）
- `deck_<デッキ>_2.png` … 上は1枚目と同じ、下に育成した選手の能力画像と動画のサムネイル。一番下は1行ぶんの空欄（何も入れない）

## 使い方
`node youtube-slides/deck_slides.js <デッキ> [出力先フォルダ] [--thumb サムネイル画像]`
- `<デッキ>` は decks.js の画像名の後ろ（育成結果が `result_roman_8` なら `roman_8`）
- メイン画像の下の端（アイテム枠の下の線）が切れている roman_1〜5 は、切れた分（6px）を下に足してから青の縁を付ける（deck_slides.js の MAIN_PAD）
- サムネイルは decks.js の video から https://i.ytimg.com を自動で読む（クラウド環境は 2026-11-10 に i.ytimg.com を許可済み）。読めない時や動画が「なし」のデッキは灰色の空枠。画像をもらった時は `--thumb` で渡す

---

# イベキャラ一覧スライド（アイコン／キャラ名／実装日／入手手段）

ランキングスライドと同じデザインで、指定した日以降に登場したイベキャラを実装日順に並べる（1枚に最大7人、多い時は自動で2枚目以降）。
データは pawa-data の chars.json（実装日・入手方法）とアイコン。実装日が空欄のキャラは載らないので、実行時に名前を表示する。

`python3 youtube-slides/list_slides.py --since 2026/09/05 --title "タイトル" [--exclude "[キャプテン]御幸一也" ...] [--until 日付] [--name 出力名] [出力先フォルダ]`
- キャラ名は [二つ名]名前 を1行で出す。入りきらない時だけ二つ名を上の行に小さく出す（2026-11-10 管理人）。
- 例（2026-11-10 管理人依頼の投手向け）：`--exclude "[キャプテン]御幸一也" "[わんこだよ！]パーちゃん" 天道あかね シャンプー --name pitcher_since0905 /mnt/project-files/youtube-slides/lists`

---

# 評価基準・加点要素スライド

ランキングの解説欄（src/ranking/ranking.json の「解説欄」）のうち、箇条書きの見出し（評価基準・加点要素）を1見出し1枚にする。文章はそのまま使い、{赤太:…} の色もサイトと同じ。
`python3 youtube-slides/guide_slides.py <ランキングのキー> [出力先フォルダ] [--all]` → `<キー>_guide/guide_1.png …` と order.txt。`--all` で評価理由詳細などの文章の見出しも作る。

---

# 画像でもらったTier表を作り直すスライド

ranking.json に無いTier表（過去の月のランキングの画像など）を、ランキングスライドと同じデザイン（make_slides.py のCSSをそのまま使う）の1枚にする。

1. 画像から読み取ったランク・並び・キャラ名を `youtube-slides/tiers/<英数字の名前>.json` に書く（chars.json の名前と完全一致しないと止まる。推測で並べ替えたり足したりしない）
2. `python3 youtube-slides/tier_slide.py youtube-slides/tiers/<名前>.json /mnt/project-files/youtube-slides/tiers` → `<名前>_tier.png`

- ランクの色は上から 赤・橙・黄・緑・青（高校キャラ＝赤、C＝青を追加）。行が多いときはアイコンを自動で小さくする
- アイコンは pawa-data の event-chars/icons（PSR、無ければSR）
- json に `"subtitle"` を書くと、タイトルの下に小さく出す（無ければ出さない）
- 例：`tiers/sep2026.json`（9月のランキング※一部省略、2026-11-10 管理人依頼）、`tiers/next_batter.json`（次期野手環境で使えそうなキャラ、サブタイトル「独断と偏見」、2026-11-11 管理人依頼）

---

# ランク別の表スライド（基礎合計・コツボナ・推奨Lv）

`tiers/<名前>.json` のTier表と同じ並びで、ランクごとに表を1枚ずつ作る（1枚に最大7人。多いランクは半分ずつ①②に分ける）。2026-11-11 管理人依頼。

列：キャラ（アイコン＋[二つ名]名前）／前後（イベント前後）／基礎合計（PSR50・Lv35）／コツボナ（PSR50・Lv35）／推奨Lv
- 基礎合計＝筋力・敏捷・技術・変化球・精神ボーナスの合計（Tier表メーカーと同じ）。コツボナ＝コツイベントボーナス
- PSR50：覚醒をすべて含める（SR覚醒・PSR覚醒・固有）。Lv35：PSR覚醒は含めず、SR覚醒・固有は含める（chars.json の「表示」SRのLv35）
- 推奨Lv：基礎合計とコツボナが両方PSR50の値に届く一番低いLv。SRで届けば数字、SRでは届かずPSRで届けば「PSR40」のように書く

`python3 youtube-slides/table_slides.py youtube-slides/tiers/next_batter.json /mnt/project-files/youtube-slides/next_batter_table` → `01_SS.png …` と order.txt

---

# 西球記「虹特の査定まとめ」解説スライド

ページ（src/pages/pawaque-saikyuki-niji.html）の文章・表・色をそのまま使って、1見出し（または表）ごとに1枚にする（22枚）。
`python3 youtube-slides/niji_slides.py /mnt/project-files/youtube-slides` → `niji/niji_01.png …` と order.txt。
ページを直したら流し直せばスライドも同じになる。どのブロックを何枚目にするかは SLIDES の表で決める。

## 古書館高校 練習経験点のしくみ（ギミック詳細検証ページの要点）
`python3 youtube-slides/koshokan_exp_slides.py /mnt/project-files/youtube-slides` → koshokan_exp/kexp_01.png〜kexp_20.png と order.txt（13は年中無キュン、16〜20はメインデッキの章）。
画像は src/img/success/koshokan_exp/ を使う。数値はページ（success-koshokan-gimmick-detail.html）と同じにしてあるので、ページを直したらこのスクリプトの数値も合わせる。

---

# 古書館ランキング動画（2026-11-30 管理人と調整）

- `make_slides.py <キー> <出力先> --full` … 下を空けない版（<キー>_full/）。Tier表は SS・S 1列、A・B 2列に折り返し、アイコンははみ出さない最大。Tier表はアイコン分の幅に詰め、余りは右の枠に回して文字を大きくする（不自然な空白を作らない）。
- ranking.json に「ギミック貢献度」があるランキングは、重要ボーナスの下に線で区切って「ギミック貢献度」（PSR50・SR45・SR35）を出す。式は tools/success_exp_ranking.py と同じ。
- 基礎上限・練習改革は、そのシナリオの育成に関係するものだけ出す（HIDE）。野手ランキング＝球速・コントロール・スタミナ上限とスタミナ/コントロール練習改革を外す、投手ランキング＝ミート・パワー・走力・肩力・守備力・捕球上限と筋力/走塁練習改革を外す（練習効果・タッグ／コツ・試合経験点の外し方は前と同じ）。重要ボーナスはキャラページと同じ「重要ボーナスの予約」適用後の並び。
- `gx_formula_slide.py <出力先>` … ギミック貢献度の計算式1枚（サイトの式・注意書きのまま）。
- `koshokan_rank_cover.py <出力先>` … 表紙（koshokan_exp_slides.py の表紙と同じ背景・ロゴ）。
- 未公開（noindex）のランキングは、一時的に「公開」true で build → スライド → docs・src を戻す。
