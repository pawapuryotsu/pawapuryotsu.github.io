// ガチャ記事の「周回ごとの確率」の表と「引いてみる」シミュレータ。データはページ内の #gdata（JSON）。
// 博士像ありの表は assets/gacha_t/<id>.bin、手持ち→達成確率の表は assets/gacha_v/*.bin（gacha_calc/build_tables.py が作る）。
// 旧バージョンの手持ちを入れたとき（json の "old_ver"）は、assets/gacha_old.js（Web Worker）がその場で計算する。
// 別バージョン（通常版など）も同じガチャから出るとき（json の "mix"）は、表は計算済み（gacha_calc/mix.py）。
// シミュレータで別バージョンが出たら、旧バージョンの手持ちと同じ方法でその場で計算する。
(function () {
  const G = JSON.parse(document.getElementById("gdata").textContent);
  const root = document.body.dataset.root || "./";
  const $ = (id) => document.getElementById(id);
  // ボタンがどれだけ使われているかを GA4 に送る（イベント名 gacha_○○、2026-12-17 管理人「需要が無さそうなら削除を検討」）。
  // GA4 の「レポート → エンゲージメント → イベント」でイベント名ごとの回数が見られる。gacha_id はどのガチャ記事か
  const track = (name, p) => { try { if (typeof gtag === "function") gtag("event", name, Object.assign({ gacha_id: G.id }, p || {})); } catch (e) { } };
  const RS = ["PSR", "SR", "PR", "R"];
  const NCH = G.charas.length;   // 出現率アップキャラの人数（only・share の枠は人数で等分。pick＝選択券は必ず目当てキャラ）
  let CH = G.charas[0];          // 表示中のキャラ（複数キャラのガチャはボタンで切り替え）
  let T = G.tables.SR45.length;
  // KAI＝購入回数で中身が変わるガチャ（json の "kai"。例 2026_1210_kiril）。周の代わりに「購入○回」で数え、表は購入10回ごと（＋ステップアップの終わり）
  const KAI = !!G.kai, FIX = G.steps.filter((s) => s.from === undefined);
  const L = KAI ? 10 : G.steps.length, KS1 = G.tables.KS + 1, KL1 = G.tables.KL + 1, K3 = KS1 * KL1 * KL1;   // 博士像の枚数の上限（PSR・SR像と PR・R像）
  const SB = 24, CB = 34, DB = 60;   // 手持ち→達成確率の表の大きさ（build_tables.py の S, C, D と同じ値。超えた枚数は上限と同じ扱い）
  const DJ = { PSR: 0, SR: 0, PR: 0, R: 0 };   // 使う博士像の枚数
  const bin = (path, type, done) => fetch(root + "assets/" + path).then((r) => { if (!r.ok) throw 0; return r.arrayBuffer(); }).then((b) => done(new type(b)));
  const stepOf = (i) => {   // i 番目（0始まり）に引くステップ（gacha_calc/stepsel.py の step_at と同じ決まり）
    if (!KAI) return G.steps[G.loop ? i % L : Math.min(i, L - 1)];
    const n = i + 1;
    if (n <= FIX.length) return FIX[n - 1];
    const rep = G.steps.filter((s) => s.from !== undefined && n >= s.from);
    return rep.find((s) => s.every && n % s.every === 0) || rep.find((s) => !s.every);
  };
  const stepName = (i) => KAI ? `購入${i + 1}回目` : stepOf(i).name;
  const shareOf = (slot, r) => slot.even ? 100 / slot.even : G.share[r];   // 枠に even があれば出現率アップなし（n人で均一）
  function used(st) { let p = 0, s = 0; for (let i = 0; i < st; i++) { p += stepOf(i).pulls; s += stepOf(i).cost; } return [p, s]; }
  function label(st) {
    if (KAI) return '<span class="cp-nw">購入' + st + "回</span>";
    if (!G.loop) return st + "ステップ";
    const l = Math.floor(st / L), r = st % L;
    return (l ? '<span class="cp-nw">' + l + "周</span>" : "") + (r ? (l ? "＋" : "") + '<span class="cp-nw">' + r + "ステップ</span>" : "");
  }

  // ---- 旧バージョン・以前に引いた同じバージョンの手持ち（入力欄があるガチャだけ） ----
  // OLD.pool＝計算に使う旧カード、OLD.own＝以前に引いた同じバージョンのカード。どちらも [{r（0=R 1=PR 2=SR 3=PSR）, l（+いくつ）, n（枚数）}]
  // 複数キャラのガチャはキャラごとに覚えておく（OLD.saved[キャラのkey]）。OLD.res＝計算結果（まだなら null）
  const OLD = { pool: [], own: [], saved: {}, res: null, job: 0, worker: null };
  const oldOn = () => (OLD.pool.length > 0 || OLD.own.length > 0) && !CH.both;
  const NAMES = ["R", "PR", "SR", "PSR"];
  const poolText = (pool) => pool.map((c) => NAMES[c.r] + "+" + c.l + "×" + c.n).join("・");
  function oldStatus(t, err) { const el = $("g-olds"); if (el) { el.textContent = t; el.classList.toggle("g-err", !!err); } }
  function runOld(job) {
    if (job) { startWorker(job); return; }
    OLD.res = null;
    const id = ++OLD.job;
    startWorker(null, id);
  }
  function startWorker(job, id) {
    if (!job && !oldOn()) { oldStatus(OLD.pool.length || OLD.own.length ? "「2人とも」では手持ちは使いません。" : ""); renderTable(); draw(); return; }
    if (!job) { oldStatus("計算中…（数秒〜数十秒かかります）"); renderTable(); draw(); }
    try {
      if (!OLD.worker) {
        OLD.worker = new Worker(root + "assets/gacha_old.js?v=" + G.old_v);
        OLD.worker.onmessage = (ev) => {
          const m = ev.data;
          if (m.progress) return;
          if (typeof m.id === "string") { simDone(m); return; }   // シミュレータ用の計算（下の MIX）
          if (m.id !== OLD.job) return;
          if (m.error) { oldStatus(m.error === "too_many" ? "手持ちのカードの種類・枚数が多すぎて計算できません。影響の小さいカード（Rなど）から減らしてください。" : "計算できませんでした。通信状況を確認して、もう一度「計算する」を押してください。", true); return; }
          OLD.res = m;
          oldStatus([OLD.own.length ? "同じバージョン（" + poolText(OLD.own) + "）" : "", OLD.pool.length ? "旧バージョン（" + poolText(OLD.pool) + "）" : ""].filter((x) => x).join("と") + "を使う前提の確率を表示中です（1%きざみ）。"
            + (m.tier[0] > 1 || m.tier[1] > 3 ? "カードが多いため、合成の順番を調べる範囲をせばめて計算しました（実際より低めに出やすくなります）。" : ""));
          renderTable(); draw();
        };
        OLD.worker.onerror = () => { OLD.worker = null; if (SIMX.key) { SIMX.res = false; draw(); } if (oldOn()) oldStatus("計算できませんでした。もう一度「計算する」を押してください。", true); };
      }
      if (job) { OLD.worker.postMessage(job); return; }
      OLD.worker.postMessage({ id, base: new URL(root + "assets/", location.href).href, steps: G.steps, loop: !!G.loop, kai: KAI, share: G.share, nch: NCH,
        extra: CH.extra || [], old: OLD.pool, own: OLD.own, dj: Object.assign({}, DJ), KL: G.tables.KL });
    } catch (e) { if (job) { SIMX.res = false; } else oldStatus("このブラウザでは旧バージョンの計算ができません。", true); }
  }
  // ---- シミュレータで出た別バージョン（json の "mix" があるガチャだけ） ----
  // HO＝シミュレータで出た別バージョンの枚数。SIMX.res＝その手持ち（＋入力した旧バージョン）での「手持ち→完成確率」の表（計算中は null、計算できなければ false）
  const MIX = G.mix || null;
  let HO = { PSR: 0, SR: 0, PR: 0, R: 0 };
  const SIMX = { key: "", res: null, n: 0 };
  const mixN = () => HO.PSR + HO.SR + HO.PR + HO.R;
  function simDone(m) {
    if (m.id !== "s" + SIMX.n) return;
    SIMX.res = m.error ? false : m;
    draw();
  }
  // 今の手持ちで使う表：undefined＝いつもの表（別バージョンなし）、null＝計算中、それ以外＝{Ws, Wp}
  function curRes() {
    if (!mixN() || CH.both) return oldOn() ? OLD.res : undefined;
    const pool = (oldOn() ? OLD.pool : []).concat([["R", 0], ["PR", 1], ["SR", 2], ["PSR", 3]].filter(([k]) => HO[k]).map(([k, r]) => ({ r, l: 0, n: HO[k] })));
    const own = oldOn() ? OLD.own : [];
    const key = JSON.stringify([pool, own, DJ]);
    if (SIMX.key !== key) {
      SIMX.key = key; SIMX.res = null;
      runOld({ id: "s" + (++SIMX.n), sim: true, base: new URL(root + "assets/", location.href).href, steps: G.steps, loop: !!G.loop, kai: KAI, share: G.share, nch: NCH,
        extra: [], old: pool, own, dj: Object.assign({}, DJ), KL: G.tables.KL });
    }
    if (SIMX.res === false) return oldOn() ? OLD.res : undefined;   // 計算できないとき（カードが多すぎる等）は、シミュレータで出た別バージョンを使わない確率
    return SIMX.res;
  }
  function readBox(attr) {
    const pool = [];
    document.querySelectorAll("[data-" + attr + "]").forEach((el) => {
      const n = Math.max(0, Math.min(9, Math.floor(+el.value || 0)));
      el.value = n || "";
      const [r, l] = el.dataset[attr].split("_").map(Number);
      if (n) pool.push({ r, l, n });
    });
    return pool;
  }
  function readOld() {
    OLD.pool = readBox("old");
    OLD.own = readBox("own");
    OLD.saved[CH.key || ""] = { pool: OLD.pool, own: OLD.own };
    runOld();
  }
  function loadOld() {   // キャラを切り替えたとき：そのキャラの分を入力欄に戻す
    const sv = OLD.saved[CH.key || ""] || { pool: [], own: [] };
    OLD.pool = sv.pool; OLD.own = sv.own;
    for (const [attr, pool] of [["old", sv.pool], ["own", sv.own]])
      document.querySelectorAll("[data-" + attr + "]").forEach((el) => { const [r, l] = el.dataset[attr].split("_").map(Number); const c = pool.find((x) => x.r === r && x.l === l); el.value = c ? c.n : ""; });
  }
  if ($("g-oldgo")) {
    $("g-oldgo").onclick = () => { readOld(); track("gacha_old_calc", { own: OLD.own.length ? 1 : 0, old: OLD.pool.length ? 1 : 0 }); };
    $("g-oldclr").onclick = () => { document.querySelectorAll("[data-old],[data-own]").forEach((el) => { el.value = ""; }); readOld(); };
  }

  // ---- 周回ごとの確率 ----
  let TB = null, tbReq = false, goal = "SR45";
  function table(g) {   // ステップごとの確率（%）。まだ計算・読み込みが終わっていなければ null
    const t = table0(g);
    if (!oldOn()) return t;
    if (!OLD.res || !t) return null;
    // 旧バージョン込み：正確な「旧カードなし」の値に、旧カードで上がる分（同じ丸めの表で計算した差）を足す
    const o = OLD.res.tables[g], b = OLD.res.base[g];
    return o.slice(0, t.length).map((v, i) => t[i] >= 100 || v >= 100 ? 100 : Math.min(99.99, Math.max(t[i], t[i] + v - b[i])));
  }
  function table0(g) {
    const i3 = (DJ.SR * KL1 + DJ.PR) * KL1 + DJ.R;
    if (CH.both) return G.tables[g];   // 「2人とも」は博士像なしの表だけ
    if (i3 === 0 && (g !== "PSR50" || DJ.PSR === 0)) return G.tables[g];
    if (!TB) {
      if (!tbReq) {
        tbReq = true;
        const want = CH;
        bin("gacha_t/" + G.id + (want.key ? "_" + want.key : "") + ".bin", Uint16Array, (a) => { if (CH !== want) return; TB = a; renderTable(); }).catch(() => { if (CH === want) tbReq = false; });
      }
      return null;
    }
    const off = (g === "SR45" ? i3 : g === "LV40" ? K3 + i3 : 2 * K3 + DJ.PSR * K3 + i3) * T;
    return Array.from(TB.subarray(off, off + T), (v) => v / 655.35);
  }
  // 旧バージョン込みのときは1%きざみ（合成の順番を全部は調べていない計算なので、細かい数字は出さない）
  const pct = (v) => v >= 100 ? "100%" : oldOn() ? (v >= 99.5 ? "ほぼ100%" : v < 0.5 ? "1%未満" : "約" + Math.round(v) + "%")
    : v >= 99.95 ? "ほぼ100%" : (Math.round(v * 10) / 10).toFixed(1) + "%";
  const pct0 = (v) => v >= 100 ? "100%" : v >= 99.95 ? "ほぼ100%" : (Math.round(v * 10) / 10).toFixed(1) + "%";   // 「引ける確率」は旧バージョンに関係ない
  const cell = (t, i) => t ? `<td class="${t[i] >= 50 ? "g-hit" : ""}">${pct(t[i])}</td>` : "<td>…</td>";
  function renderTable() {
    const ts = ["LV40", "SR45", "PSR50"].map(table);
    let h = "";
    const TT = Math.min(T, ...ts.map((t) => t ? t.length : T));
    // 行の区切り（ステップ数）。KAI は購入回数で、ステップアップの終わり（FIX.length 回目）と10回ごと
    const ends = [];
    if (KAI && FIX.length % L) ends.push(FIX.length);
    for (let n = 1; n * L <= TT; n++) ends.push(n * L);
    for (let j = 0; j < ends.length; j++) {
      const e = ends[j];
      if (j > 3 && ts.every((t) => t && t[ends[j - 1] - 1] >= 99.9)) break;
      const [p, s] = used(e);
      h += `<tr><td>${KAI ? `購入${e}回` : `${e / L}周`}<br><small><span class="cp-nw">${p}連</span>・<span class="cp-nw">石${s}個</span></small></td>${ts.map((t) => cell(t, e - 1)).join("")}</tr>`;
      if (ts[2] && ts[2][e - 1] >= 80) break;   // PSR Lv50が80%を超えた周まで（管理人 2026-12-04）
    }
    $("g-tbl").innerHTML = h;
    const gs = [G.tables.gotSR, G.tables.gotPSR];
    h = "";
    // ステップごと。PSRが1枚以上＝100%（確定）になった行まで。100%にならなければ90%以上になった行まで（管理人 2026-11-12）
    const gp = G.tables.gotPSR;
    let last = gp.findIndex((v) => v >= 100);
    if (last < 0) last = gp.findIndex((v) => v >= 90);
    if (last < 0) last = T - 1;
    for (let i = 0; i <= last; i++) {
      const name = G.loop ? `<span class="cp-nw">${Math.floor(i / L) + 1}周目</span> <span class="cp-nw">${stepOf(i).name}</span>` : stepName(i);
      h += `<tr${G.loop && i > 0 && i % L === 0 ? ' class="g-lp"' : ""}><td class="g-l">${name}</td><td>${used(i + 1)[1]}個</td>${gs.map((t) => `<td>${pct0(t[i])}</td>`).join("")}</tr>`;
    }
    $("g-tbl2").innerHTML = h;
    const t = table(goal);
    for (const x of [50, 80, 90]) {
      const st = t ? t.findIndex((v) => v >= x) + 1 : 0;
      if (st === 0) { $("g-p" + x).innerHTML = t ? "—" : "…"; $("g-p" + x + "s").textContent = ""; continue; }
      const [p, s] = used(st);
      $("g-p" + x).innerHTML = label(st);
      $("g-p" + x + "s").innerHTML = `<span class="cp-nw">${p}連</span> <span class="cp-nw">石${s}個</span>`;
    }
    document.querySelectorAll("[data-goal]").forEach((b) => b.setAttribute("aria-pressed", b.dataset.goal === goal));
  }
  document.querySelectorAll("[data-goal]").forEach((b) => (b.onclick = () => { goal = b.dataset.goal; track("gacha_goal", { goal }); renderTable(); }));

  // ---- 引いてみる ----
  function pullSlot(slot) {
    let u = Math.random() * 100, c = 0;
    for (const r of RS) {
      if (!(r in slot.rarity)) continue;
      c += slot.rarity[r];
      if (u < c) {
        if (slot.target === "pick") return r;
        if (slot.target === "only" || Math.random() * 100 < shareOf(slot, r)) return Math.random() * NCH < 1 ? r : null;
        return MIX && Math.random() * MIX.n < 1 ? "o" + r : null;   // 出現率アップではない MIX.n 人の中の1人が別バージョン
      }
    }
    return null;
  }
  function pullStep(i) { const out = []; for (const s of stepOf(i).slots) for (let k = 0; k < s.n; k++) { const r = pullSlot(s); if (r) out.push(r); } return out; }

  // 手持ち→達成確率（一番成功率が高い順番で合成したとき。事前に全パターンを計算した表を読む。0〜255）
  let VS = null, vsReq = false;
  const VP = {};
  const u255 = (v) => v >= 1 ? 255 : v <= 0 ? 0 : Math.min(254, Math.max(1, Math.round(v * 255)));
  function pSold(R, h, N, psr) {   // 旧バージョン・別バージョン込み（R.Ws＝[PR][R][PSR 0..4][ベース以外のSR 0..4][あと何段階-1]）
    const n = N - DJ.SR, x = h.SR - 1;
    if (n <= 0 || psr + x >= n) return 255;
    if (!R) return null;
    return u255(R.Ws[(((Math.min(h.PR, CB) * (DB + 1) + Math.min(h.R, DB)) * 5 + psr) * 5 + x) * 5 + n - 1]);
  }
  function pS(h, N, free) {   // SRをあとN段階。free＝確定で+1できる枚数（2枚目以降のSRなど）
    if (h.SR === 0) return 0;
    const R = curRes();
    if (R !== undefined) return pSold(R, h, N, free - (h.SR - 1));
    const n = N - free - DJ.SR;
    if (n <= 0) return 255;
    if (!VS) {
      if (!vsReq) { vsReq = true; bin("gacha_v/sr.bin", Uint8Array, (a) => { VS = a; draw(); }).catch(() => { vsReq = false; }); }
      return null;
    }
    return VS[(((DJ.PR * KL1 + DJ.R) * 5 + n - 1) * (CB + 1) + Math.min(h.PR, CB)) * (DB + 1) + Math.min(h.R, DB)];
  }
  // 以前に引いた同じバージョンの手持ち（計算結果の own。gacha_old.js の ownSplit）を、目標ごとにガチャで出た分へ足す
  const ownOf = () => { const R = curRes(); return R && R.own; };
  const withS = (h) => { const o = ownOf(); return o ? Object.assign({}, h, { SR: h.SR + o.S.SR, PSR: h.PSR + o.S.PSR }) : h; };
  const pSR45 = (h) => { h = withS(h); return pS(h, 5, h.SR - 1 + h.PSR); };
  const pLV40 = (h) => { const o = ownOf(); if (o && o.psr) return 255; h = withS(h); return h.PSR > 0 ? 255 : pS(h, 3, h.SR - 1); };
  function pPSR50(h) {
    const o = ownOf();
    if (o) h = Object.assign({}, h, { PSR: h.PSR + o.P.PSR });
    if (h.PSR === 0) return 0;
    const n = 5 - (h.PSR - 1) - DJ.PSR;
    if (n <= 0) return 255;
    const R = curRes();
    if (R !== undefined) return R ? u255(R.Wp[((Math.min(h.PR, CB) * (DB + 1) + Math.min(h.R, DB)) * (SB + 1) + Math.min(h.SR, SB)) * 5 + n - 1]) : null;
    const k = DJ.SR + "_" + DJ.PR + "_" + DJ.R;
    if (!(k in VP)) { VP[k] = null; bin("gacha_v/p" + k + ".bin", Uint8Array, (a) => { VP[k] = a; draw(); }).catch(() => { delete VP[k]; }); }
    if (!VP[k]) return null;
    return VP[k][(((n - 1) * (SB + 1) + Math.min(h.SR, SB)) * (CB + 1) + Math.min(h.PR, CB)) * (DB + 1) + Math.min(h.R, DB)];
  }

  let H, st, log;
  function reset() {
    const EX = CH.extra || [];   // ガチャ以外で手に入る分（イベント報酬など）。最初から手持ちに入れる
    H = { PSR: 0, SR: 0, PR: 0, R: 0 }; st = 0; log = [];
    HO = { PSR: 0, SR: 0, PR: 0, R: 0 };
    for (const x of EX) { H[x.rarity] += x.n; log.push(`${x.label}：` + Array(x.n).fill(`<span class="g-${x.rarity}">${x.rarity}</span>`).join(" ")); }
    draw();
  }
  function bar(id, v) {
    $(id).textContent = v === null ? "計算中…" : v === 0 ? "0%" : v === 255 ? "100%" : v < 3 ? "1%未満" : v > 252 ? "99%以上" : Math.round(v / 2.55) + "%";
    $(id + "b").style.width = (v || 0) / 2.55 + "%";
  }
  function draw() {
    if (!H) return;
    const [p, s] = used(st);
    $("g-pulls").textContent = p + "連";
    $("g-stones").textContent = s + "個";
    $("g-next").textContent = G.loop ? `${Math.floor(st / L) + 1}周目 ${stepOf(st).name}` : stepName(st);
    for (const r of RS) $("g-c" + r).textContent = H[r];
    bar("g-vlv", pLV40(H));
    bar("g-vsr", pSR45(H));
    bar("g-vpsr", pPSR50(H));
    if (MIX) {
      $("g-mixc").innerHTML = mixN() ? RS.filter((r) => HO[r]).map((r) => `<span class="g-${r}">${r}</span>×${HO[r]}`).join("・") : "なし";
      $("g-mixn").hidden = !(mixN() && SIMX.res === false);
    }
    $("g-log").innerHTML = log.slice(-60).reverse().join("<br>");
  }
  document.querySelectorAll("[data-pull]").forEach((b) => (b.onclick = () => {
    track("gacha_sim_pull", { pull: b.dataset.pull });
    for (let i = 0; i < +b.dataset.pull; i++) {
      const r = pullStep(st);
      r.forEach((k) => (k[0] === "o" ? HO[k.slice(1)]++ : H[k]++));
      log.push(`${G.loop ? Math.floor(st / L) + 1 + "周目 " : ""}${stepName(st)}：` + (r.length ? r.map((k) => k[0] === "o" ? `<span class="g-${k.slice(1)}">${MIX.short}${k.slice(1)}</span>` : `<span class="g-${k}">${k}</span>`).join(" ") : `${CH.chara}なし`));
      st++;
    }
    draw();
  }));
  $("g-reset").onclick = () => { track("gacha_sim_reset"); reset(); };
  // キャラの切り替え（複数キャラのガチャ）。表・文・シミュレータをそのキャラの分にする
  function setChara(k) {
    CH = G.charas.find((c) => c.key === k) || G.charas[0];
    G.tables = CH.tables; T = G.tables.SR45.length; TB = null; tbReq = false;
    document.querySelectorAll("[data-ch]").forEach((el) => { el.hidden = el.dataset.ch !== CH.key; });
    document.querySelectorAll("[data-nb]").forEach((el) => { el.hidden = !!CH.both; });   // シミュレータは1人ずつ
    document.querySelectorAll("[data-chb]").forEach((b) => b.setAttribute("aria-pressed", b.dataset.chb === CH.key));
    renderTable();
    reset();
    loadOld();
    runOld();
  }
  document.querySelectorAll("[data-chb]").forEach((b) => (b.onclick = () => { track("gacha_chara", { chara: b.dataset.chb }); setChara(b.dataset.chb); }));
  document.querySelectorAll("[data-chb]").forEach((b) => b.setAttribute("aria-pressed", b.dataset.chb === CH.key));
  // 博士像の枚数は、画面の選択欄の値をそのまま使う（ブラウザの「戻る」で選択欄だけ復元されてもずれないように）
  function syncDJ() { document.querySelectorAll("[data-dj]").forEach((el) => { DJ[el.dataset.dj] = +el.value || 0; }); renderTable(); draw(); runOld(); }
  document.querySelectorAll("[data-dj]").forEach((el) => (el.onchange = () => { track("gacha_dj", { kind: el.dataset.dj, n: +el.value || 0 }); syncDJ(); }));
  // 博士像・旧バージョンの開閉欄を開いた回数
  document.querySelectorAll("details.g-dj").forEach((d) => d.addEventListener("toggle", () => { if (d.open) track(d.classList.contains("g-old") ? "gacha_old_open" : "gacha_dj_open"); }));
  window.addEventListener("pageshow", syncDJ);
  reset();
  syncDJ();
})();
