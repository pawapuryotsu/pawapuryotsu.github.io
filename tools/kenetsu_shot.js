// 検閲③ 目視チェック用（tools/kenetsu.py から呼ばれる）。320・375・1100px で全体のスクショを撮り、
// 画面の横幅からはみ出す要素・枠の中で横スクロールになっている表を探して NG として出す。
// スクショはそのままだと縦に長いので、375px は 1500px ごとに切って3列に並べた「確認用シート」も作る（人が上から読む用）。
const { chromium } = require('playwright');
const fs = require('fs');
const [url, dir, ...paths] = process.argv.slice(2);
(async () => {
  const b = await chromium.launch();
  for (const p of paths) {
    const name = (p || 'top').replace(/\/$/, '').replace(/\//g, '_') || 'top';
    fs.mkdirSync(dir, { recursive: true });
    for (const w of [320, 375, 1100]) {
      const pg = await b.newPage({ viewport: { width: w, height: 900 }, deviceScaleFactor: 1 });
      await pg.route(/googlesyndication|googletagmanager|google-analytics/, r => r.abort());
      await pg.goto(url + p, { waitUntil: 'load' });
      await pg.evaluate(() => document.fonts.ready);
      await pg.waitForTimeout(300);
      const r = await pg.evaluate(() => {
        const vw = document.documentElement.clientWidth, out = [];
        if (document.documentElement.scrollWidth > vw + 1) out.push(`ページ全体が横に ${document.documentElement.scrollWidth - vw}px はみ出し`);
        document.querySelectorAll('.tablewrap,.bt-wrap').forEach(x => {
          if (x.scrollWidth > x.clientWidth + 1) {
            const th = x.querySelector('th'); out.push(`表が枠の中で横スクロール（${x.scrollWidth - x.clientWidth}px）：${th ? th.textContent.trim().slice(0, 20) : ''}`);
          }
        });
        // 親が overflow で切っている要素（横スクロールの欄・飾り）は見えないので除く
        const clipped = x => { for (let p = x.parentElement; p && p !== document.body; p = p.parentElement) { if (getComputedStyle(p).overflowX !== 'visible') return true; } return false; };
        document.querySelectorAll('main *').forEach(x => {
          if (x.closest('svg') && x.tagName.toLowerCase() !== 'svg') return;
          const b = x.getBoundingClientRect();
          if (b.width && b.right > vw + 1 && !clipped(x)) out.push(`はみ出し：<${x.tagName.toLowerCase()} class="${x.getAttribute('class') || ''}"> ${(x.textContent || '').trim().slice(0, 20)}`);
        });
        return [...new Set(out)].slice(0, 20);
      });
      for (const x of r) console.log(`NG ${name} ${w}px ${x}`);
      if (!r.length) console.log(`OK ${name} ${w}px はみ出しなし`);
      await pg.screenshot({ path: `${dir}/${name}_${w}px.png`, fullPage: true });
      if (w === 375) {
        const H = await pg.evaluate(() => document.documentElement.scrollHeight);
        const sheets = Math.ceil(H / 4500);
        for (let i = 0; i < sheets; i++) {
          await pg.setViewportSize({ width: 1125, height: 1500 });
          await pg.setContent(`<body style="margin:0;display:flex;background:#fff">` +
            [0, 1, 2].map(j => `<div style="width:375px;height:1500px;overflow:hidden;position:relative"><img src="data:image/png;base64,${fs.readFileSync(`${dir}/${name}_375px.png`).toString('base64')}" style="position:absolute;top:-${(i * 3 + j) * 1500}px;left:0"></div>`).join('') + `</body>`);
          await pg.screenshot({ path: `${dir}/${name}_375px_シート${i + 1}.png` });
        }
        console.log(`シート ${name}：${dir}/${name}_375px_シート1〜${sheets}.png（上から読んで崩れ・1文字だけの折り返しを確認）`);
      }
      await pg.close();
    }
  }
  await b.close();
})().catch(e => { console.error(e); process.exit(2); });
