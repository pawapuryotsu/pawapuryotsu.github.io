/* デッキまとめページの表示。データは decks.js（デッキ）と data/chars.json（キャラの数値） */
const ROOT=document.body.dataset.root||"";
const IMG=new Proxy({},{get:(_,k)=>`${ROOT}img/decks/${k}.jpg`});
let CHAR_LIST=[], CHAR={};
const SNS={x:"https://x.com/pawapuryotsu",yt:"https://www.youtube.com/@pawapuryotsu"};
const POSITIONS={roman:["先","中","抑"],andromeda:["捕","一","二","三","遊","外"],koshokan:["捕","一","二","三","遊","外"]};
const PITCH=["先","中","抑"];

const SCHOOL_NAME={roman:"ロマン開花學園",andromeda:"アンドロメダ学園",koshokan:"古書館高校"};

const COLS={
  roman:[{label:"得意練習",src:"得意練習"},{label:"練習\u200b効果",src:"bonus",key:"練習効果アップ",unit:"%"},
         {label:"タッグ",src:"bonus",key:"スペシャルタッグボーナス",unit:"%"}],
  andromeda:[{label:"セル",src:"deck",key:"cell"},{label:"コツボナ",src:"bonus",key:"コツイベントボーナス",unit:"%"},
         {label:"試合",src:"bonus",key:"試合経験点ボーナス",unit:"%"}],
  /* 古書館高校：基礎＝筋力・敏捷・技術・変化球・精神ボーナスの合計（2026-12-03 管理人） */
  koshokan:[{label:"基礎",src:"bonusSum",keys:["筋力ボーナス","敏捷ボーナス","技術ボーナス","変化球ボーナス","精神ボーナス"]},
         {label:"コツボナ",src:"bonus",key:"コツイベントボーナス",unit:"%"}]
};
const POS_GOLD={捕:["球界の頭脳"],一:["至高の一塁手"],二:["至高の二塁手"],三:["至高の三塁手"],遊:["至高の遊撃手"],外:["至高の外野手"],
  先:["至高のスターター","至高のリリーバー","至高のクローザー"],中:["至高のスターター","至高のリリーバー","至高のクローザー"],
  抑:["至高のスターター","至高のリリーバー","至高のクローザー"]};
/* デッキカードの枠の色（2026-12-16 管理人）：捕手＝青、外野手＝緑、内野手＝黄。投手デッキはそのまま */
const POS_FRAME={"捕":"c","外":"of","中":"of","左":"of","右":"of","一":"if","二":"if","三":"if","遊":"if"};
const posGold=(c,pos)=>c?(POS_GOLD[pos]||[]).filter(g=>[...(c.金特?.投手||[]),...(c.金特?.野手||[])].includes(g)):[];
const REFORM={koshokan:[["筋力改革","筋力練習改革"],["走塁改革","走塁練習改革"]],andromeda:[["筋力改革","筋力練習改革"],["走塁改革","走塁練習改革"]],roman:[["コン改革","コントロール練習改革"],["スタ改革","スタミナ練習改革"]]};
function hasReform(rows,prefix){
  return rows.some(([n,rar,lv])=>{const c=CHAR[n]; if(!c) return false;
    return Object.keys(c.bonus||{}).some(k=>k.startsWith(prefix)&&(lvValue(c.bonus[k].表示,rar,lv)||0)>0);});
}
function maxCap(rows){ return Math.max(0,...rows.map(([n,rar,lv])=>lvValue(CHAR[n]?.bonus?.["サポ：獲得経験点上限"]?.表示,rar,lv)||0)); }
function itemList(rows){ const m=new Map();
  rows.forEach(([n])=>(CHAR[n]?.アイテム||[]).forEach(x=>{ if(!m.has(x.名前)) m.set(x.名前,[]); const w=shortName(n); if(!m.get(x.名前).includes(w)) m.get(x.名前).push(w); }));
  return m.size?`<ul class="items">${[...m].map(([k,v])=>`<li>${esc(k)}(${esc(v.join("、"))})</li>`).join("")}</ul>`:`<p class="muted">なし</p>`; }
/* 指で操作する端末（スマホ・タブレット） */
const IS_TOUCH=matchMedia("(hover: none) and (pointer: coarse)").matches;
function videoBlock(id){ if(id==="なし") return `<p>なし</p>`;
  if(!/^[\w-]{11}$/.test(id||"")) return `<p class="muted">準備中</p>`;
  /* スマホ：普通のリンク（target なし）にして、タップで YouTube アプリが開くようにする。PC：サムネはその場で再生、リンクは別タブ */
  const url=`https://www.youtube.com/watch?v=${id}`, tgt=IS_TOUCH?"":` target="_blank" rel="noopener"`;
  return `<a class="yt" href="${url}" data-id="${id}" aria-label="動画を再生"${tgt}><img src="https://i.ytimg.com/vi/${id}/hqdefault.jpg" alt="動画のサムネイル" loading="lazy" onerror="this.parentNode.style.display='none'"><span class="play">▶</span></a>
    <a class="video" href="${url}"${tgt}>YouTubeで見る</a>`; }
function reformLine(d){
  const rows=[...d.main,...d.sub];
  return `<p class="reform">${REFORM[state.school].map(([label,prefix])=>{const ok=hasReform(rows,prefix);return `<span class="${ok?"ok":"ng"}">${label} ${ok?"〇":"×"}</span>`}).join("")}</p>`;
}
/* ●＝そのシナリオの高校キャラ。ロマンはメイン・サポート両方、アンドロメダはメインだけ */
const SCHOOL_MARK={roman:{main:true,sub:true},andromeda:{main:true,sub:false},koshokan:{main:true,sub:false}};
const schoolMark=(c,where)=>SCHOOL_MARK[state.school]?.[where]&&c?.所属高校===SCHOOL_NAME[state.school]?`<span class="smark" title="${SCHOOL_NAME[state.school]}のキャラ">●</span>`:"";
/* 表のキャラ名はフルネーム。スマホでの折り返しは姓と名の間・「・」の後だけ（CSS の keep-all とゼロ幅スペース \u200b。PC は CSS で1行） */
/* 横文字の名前（名前欄なし・カタカナ）は最初の「・」「=」の手前だけ表示（りょーつー指定）。例：エイル・オーウェン→エイル */
const shortForeign=x=>{const m=/^([ァ-ヶー]+)[・=＝]/.exec(x);return m?m[1]:x;};
const shortName=n=>{const c=CHAR[n]; return c&&c.苗字?(c.名前?c.苗字+c.名前:shortForeign(c.苗字)):n.replace(/^\[[^\]]*\]/,"");};
const nameHtml=n=>{const c=CHAR[n];
  const body=c&&c.苗字&&!c.名前?esc(shortForeign(c.苗字)).replace(/・/g,"・\u200b"):c&&c.苗字?[c.苗字,c.名前].filter(Boolean).map(x=>esc(x).replace(/・/g,"・\u200b")).join("\u200b"):esc(c?n.replace(/^\[[^\]]*\]/,""):n).replace(/・/g,"・\u200b");
  const h=c&&c.二つ名?`<span class="nick">[${esc(c.二つ名)}]</span>${body}`:body;
  const pg=(window.CHAR_PAGES||{})[n];   // キャラページがあればリンクにする（build.py が CHAR_PAGES を入れる）
  return pg?`<a class="cname" href="${ROOT}${pg}">${h}</a>`:h;};
/* サポート表の基礎上限欄。投手は球速・コン・スタ、野手はミート・パワー・走力・肩力・守備力・捕球だけ表示 */
const BASE_CAPS={roman:[["球速上限アップ","球速"],["コントロール上限アップ","コン"],["スタミナ上限アップ","スタ"]],
  koshokan:[["ミート上限アップ","ミート"],["パワー上限アップ","パワー"],["走力上限アップ","走力"],["肩力上限アップ","肩力"],["守備力上限アップ","守備力"],["捕球上限アップ","捕球"]],
  andromeda:[["ミート上限アップ","ミート"],["パワー上限アップ","パワー"],["走力上限アップ","走力"],["肩力上限アップ","肩力"],["守備力上限アップ","守備力"],["捕球上限アップ","捕球"]]};
const baseCapCol=school=>({label:"基礎\u200b上限",get:(c,rar,lv)=>{
  const t=BASE_CAPS[school].map(([k,l])=>{const v=lvValue(c.bonus?.[k]?.表示,rar,lv);return v>0?`${l}+${v}`:null}).filter(Boolean);
  return t.length?t.map(esc).join("<br>"):"―";}});
const SUPPORT_EXTRA={roman:[baseCapCol("roman")],andromeda:[baseCapCol("andromeda")],koshokan:[baseCapCol("koshokan")]};
const PRACTICE_ABBR=[[/コントロール/g,"コン"],[/スタミナ/g,"スタ"],[/変化球/g,"変化"],[/メンタル(\([^)]*\)|（[^）]*）)?/g,"メン"]];
const abbrPractice=v=>state.school==="roman"&&typeof v==="string"?PRACTICE_ABBR.reduce((t,[re,to])=>t.replace(re,to),v):v;


const fmt=n=>n.toLocaleString("ja-JP");
const esc=s=>String(s).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
/* 文の中の {赤:…} {青:…} {太:…} {青太:…} {赤太:…} {緑:…} {緑太:…} を色・太字にする（育成のポイント用） */
const RICH={"青":"tx-b","赤":"tx-r","太":"tx-bold","青太":"tx-b tx-bold","赤太":"tx-r tx-bold","緑":"tx-g","緑太":"tx-g tx-bold"};
const rich=s=>esc(s).replace(/[{｛](青太|赤太|緑太|青|赤|緑|太)[:：]([^{}｛｝]*)[}｝]/g,(m,k,t)=>`<span class="${RICH[k]}">${t}</span>`);
const state={school:document.body.dataset.school,sort:"rank",pos:{},q:"",f2p:false};
const norm=s=>s.normalize("NFKC").toLowerCase().replace(/[\s　]/g,"").replace(/[ぁ-ゖ]/g,c=>String.fromCharCode(c.charCodeAt(0)+96));
const terms=()=>state.q.split(/[\s　]+/).map(norm).filter(Boolean);
/* キャラ名か読み仮名（ひらがな）のどちらかに含まれていれば一致 */
const matchesTerm=(name,t)=>norm(name).includes(t)||norm(CHAR[name]?.読み||"").includes(t)||norm([].concat(CHAR[name]?.二つ名読み||"").join(" ")).includes(t);

function deckMatches(d){
  if(state.pos[d.pos]===false) return false;
  if(state.f2p&&!d.f2p) return false;
  const all=[...d.main,...d.sub].map(x=>x[0]);
  return terms().every(t=>all.some(n=>matchesTerm(n,t)));
}
function lvValue(shown,rar,lv){
  const t=shown?.[rar]; if(!t) return null; let v=null;
  Object.keys(t).map(Number).sort((a,b)=>a-b).forEach(k=>{if(k<=lv)v=t[k]});
  return v;
}
/* noAwake：覚醒していないキャラ（decks.js の行の4つ目に {noAwake:true}）。表示値から SR覚醒の分（bonus の「覚醒」）を引く */
const bonusVal=(c,key,rar,lv,noAwake)=>{const b=c.bonus?.[key]; const v=lvValue(b?.表示,rar,lv); return v!=null&&noAwake&&b?.覚醒?v-b.覚醒:v;};
function colValue(c,col,rar,lv,noAwake){
  const sc=c.シナリオ別?.[SCHOOL_NAME[state.school]];
  if(col.src==="得意練習") return lvValue(sc?.得意練習?.表示,rar,lv) ?? (c.得意練習?.length?c.得意練習.join("・"):null);
  if(col.src==="bonus") return bonusVal(c,col.key,rar,lv,noAwake);
  if(col.src==="bonusSum"){const v=col.keys.map(k=>bonusVal(c,k,rar,lv,noAwake)).filter(x=>x!=null); return v.length?v.reduce((x,y)=>x+y,0):null;}
  if(col.src==="シナリオ") return lvValue(sc?.[col.key]?.表示,rar,lv);
  return null;
}
/* 備考欄。ルールは NOTE_RULES に足していく。各ルールは (行, その表の全行) を受け取り、表示する文字列の配列を返す */
const reformNotes=([n,rar,lv])=>{const c=CHAR[n]; if(!c) return [];
  return REFORM[state.school].filter(([,prefix])=>Object.keys(c.bonus||{}).some(k=>k.startsWith(prefix)&&(lvValue(c.bonus[k].表示,rar,lv)||0)>0)).map(([label])=>label);};
const capOf=([n,rar,lv])=>lvValue(CHAR[n]?.bonus?.["サポ：獲得経験点上限"]?.表示,rar,lv)||0;
const capNote=(row,rows)=>{const v=capOf(row),top=Math.max(0,...rows.map(capOf)); return v>0&&v===top?[`経験点上限<br>${v}`]:[];};
const itemNote=([n])=>(CHAR[n]?.アイテム||[]).length?["<span style=\"display:inline-block\">※アイテム</span><span style=\"display:inline-block\">追加</span>"]:[];
const NOTE_RULES={main:[reformNotes,itemNote],sub:[capNote,reformNotes]};
const noteCell=(where,row,rows)=>`<td class="memo">${NOTE_RULES[where].flatMap(f=>f(row,rows)).join("<br>")}</td>`;
function slotTable(rows,deckPos){
  const ts=terms(), cols=COLS[state.school];
  const body=rows.map(([name,rar,lv,opt])=>{
    const c=CHAR[name]; const hit=ts.some(t=>matchesTerm(name,t));
    const cells=cols.map(col=>{
      const v=col.src==="deck"?(opt?.[col.key]??null):c?colValue(c,col,rar,lv,opt?.noAwake):null;
      if(v==null) return `<td class="${col.unit?"num":""}">―</td>`;
      if(typeof v==="number") return `<td class="num">${v}${col.unit||""}</td>`;
      return `<td>${esc(col.src==="得意練習"?abbrPractice(v):v)}</td>`;}).join("");
    const g=posGold(c,deckPos); const star=g.length?`<span class="star" title="${esc(g.join("・"))}">☆</span>`:"";
    return `<tr><td class="name ${hit?"found":""}">${nameHtml(name)}${schoolMark(c,"main")}${star}${c?"":"（データなし）"}</td><td class="num rl">${rar}${lv}</td>${cells}${noteCell("main",[name,rar,lv],rows)}</tr>`;
  }).join("");
  return `<div class="tablewrap"><table class="slots"><thead><tr><th>キャラ</th><th class="rl">Lv</th>${cols.map(col=>`<th class="${col.unit?"num":""}">${col.label}</th>`).join("")}<th>備考</th></tr></thead><tbody>${body}</tbody></table></div>`;
}
function judge(c,deckPos){
  if(c.分類==="彼女"||c.分類==="相棒") return ["回復","heal"];
  const same=c.ポジション===deckPos||(c.ポジション==="投"&&PITCH.includes(deckPos));
  return same?["一致","ok"]:["不一致","ng"];
}
function supportTable(rows,deckPos){
  const ts=terms(), extra=SUPPORT_EXTRA[state.school];
  const body=rows.map(([name,rar,lv,opt])=>{
    const c=CHAR[name]||(opt&&{ポジション:opt.pos}); const hit=ts.some(t=>matchesTerm(name,t));
    const [jt,jc]=c?judge(c,deckPos):["―",""];
    return `<tr><td class="name ${hit?"found":""}">${nameHtml(name)}${schoolMark(CHAR[name],"sub")}${c?"":"（データなし）"}</td><td class="num rl">${rar}${lv}</td><td><span class="judge ${jc}">${jt}</span></td>${extra.map(e=>`<td>${c?e.get(c,rar,lv):"―"}</td>`).join("")}${noteCell("sub",[name,rar,lv],rows)}</tr>`;
  }).join("");
  return `<div class="tablewrap"><table class="slots"><thead><tr><th>キャラ</th><th class="rl">Lv</th><th>判定</th>${extra.map(e=>`<th>${e.label}</th>`).join("")}<th>備考</th></tr></thead><tbody>${body}</tbody></table></div>`;
}
function renderList(){
  const s=DECKS[state.school];
  const decks=s.list.filter(deckMatches).sort((a,b)=>state.sort==="date"?String(b.date||"").localeCompare(String(a.date||"")):(b[state.sort]-a[state.sort])||(b.exp-a.exp));
  const open=new Set([...document.querySelectorAll("details.deck[open]")].map(e=>e.dataset.id));
  document.getElementById("count").textContent=`${decks.length}件 / 全${s.list.length}件`;
  const ts=terms();
  document.getElementById("list").innerHTML=decks.length?decks.map((d,i)=>{
    const lz=i<2?"":` loading="lazy"`;   // 上の2件以外の画像は、画面に近づいてから読み込む（表示を速くする）
    const id=d.d; const lbl=`${SCHOOL_NAME[state.school]} ${d.pos}デッキ（選手ランク${d.rank}）`; const hits=[...new Set([...d.main,...d.sub].map(x=>x[0]).filter(n=>ts.some(t=>matchesTerm(n,t))))];
    return `<details class="deck${POS_FRAME[d.pos]?" pf-"+POS_FRAME[d.pos]:""}" data-id="${id}" ${open.has(id)?"open":""}>
      <summary>
        <div class="top"><div class="lft"><img src="${IMG[d.r]}"${lz} alt="ポジション${d.pos}・選手ランク${d.rank}・総経験点${fmt(d.exp)}">${d.f2p?`<span class="f2ptag">無課金</span>`:""}</div><span class="chev" aria-hidden="true">▾</span></div>
        ${hits.length?`<div class="hit">検索に一致：${hits.map(h=>`<mark>${esc(h)}</mark>`).join(" ")}</div>`:""}
        <img class="deckimg" src="${IMG[d.d]}"${lz} alt="${esc(lbl)}のメインデッキ">
      </summary>
      ${d.s?`<img class="subdeck" src="${IMG[d.s]}" alt="${esc(lbl)}のサポートデッキ" loading="lazy">`:`<div class="subimg">サポートデッキのスクショ</div>`}
      ${d.u?`<img class="baseimg${state.school==="roman"?" half":""}" src="${IMG[d.u]}" alt="${esc(lbl)}の基礎上限" loading="lazy">`:`<div class="subimg">基礎上限のスクショ</div>`}
      <div class="reformwrap">${reformLine(d)}<p class="cap">獲得経験点上限<b>${maxCap(d.sub)||"なし"}</b></p></div>
      <div class="detail">
        <div><h3>メインデッキ <small>●＝${SCHOOL_NAME[state.school]}のキャラ　☆＝このポジションの至高・球界の頭脳が取れる</small></h3>${slotTable(d.main,d.pos)}</div>
        <div><h3>追加アイテム</h3>${itemList(d.main)}</div>
        <div><h3>サポートデッキ${SCHOOL_MARK[state.school].sub?` <small>●＝${SCHOOL_NAME[state.school]}のキャラ</small>`:""}</h3>${supportTable(d.sub,d.pos)}</div>
        <div><h3>育成のポイント</h3>${Array.isArray(d.tips)?`<ul class="tips">${d.tips.map(x=>`<li>${rich(x)}</li>`).join("")}</ul>`:`<p>${d.tips}</p>`}</div>
        ${Array.isArray(d.memo)&&d.memo.length?`<div><h3>育成メモ</h3><ul class="tips memo">${d.memo.map(x=>`<li>${esc(x)}</li>`).join("")}</ul></div>`:""}
        ${d.a?`<div><h3>育成した選手の能力</h3><img class="abilityimg" src="${IMG[d.a]}" alt="${esc(lbl)}で育成した選手の基礎能力" loading="lazy"></div>`:""}
        <div><h3>解説動画</h3>${videoBlock(d.video)}${d.videoNote?`<p class="vnote">※${esc(d.videoNote)}</p>`:""}</div>
        ${d.date?`<p class="ddate">育成日（更新日）：<time datetime="${esc(d.date)}">${esc(d.date.replace(/-/g,"/"))}</time></p>`:""}
      </div></details>`}).join(""):s.list.length===0?`<div class="empty">このシナリオのデッキは準備中です。<br>掲載しだい <a href="${SNS.x}" target="_blank" rel="noopener">X</a> でお知らせします。</div>`:`<div class="empty">条件に合うデッキがありません。<br>ポジションのチェックやキャラ名を見直してください。</div>`;
}
document.addEventListener("click",e=>{const b=e.target.closest(".yt[data-id]"); if(!b||IS_TOUCH) return;
  e.preventDefault();
  b.outerHTML=`<div class="ytframe"><iframe src="https://www.youtube-nocookie.com/embed/${b.dataset.id}?autoplay=1" title="解説動画" allow="autoplay; encrypted-media; picture-in-picture" allowfullscreen></iframe></div>`;});

function renderDecks(){
  const s=DECKS[state.school];
  const counts={}; s.list.forEach(d=>counts[d.pos]=(counts[d.pos]||0)+1);
  const f2pCount=s.list.filter(d=>d.f2p).length;
  const names=[...new Set(s.list.flatMap(d=>[...d.main,...d.sub].map(x=>x[0])))].sort();
  document.getElementById("deckapp").innerHTML=`
    <section class="filters">
      <div><div class="flabel"><span>メインポジション</span><button id="allpos" type="button">すべて選択</button></div>
        <div class="posbox">${POSITIONS[state.school].map(p=>`<label class="${counts[p]?"":"zero"}"><input type="checkbox" value="${p}" ${state.pos[p]===false?"":"checked"}>${p}<small>${counts[p]||0}</small></label>`).join("")}</div></div>
      <div><div class="flabel"><span>絞り込み</span></div>
        <div class="posbox f2pbox"><label class="${f2pCount?"":"zero"}"><input type="checkbox" id="f2p" ${state.f2p?"checked":""}>無課金のみ<small>${f2pCount}</small></label></div></div>
      <div><div class="flabel"><span>キャラ名で探す</span></div>
        <div class="search"><input id="q" type="search" list="names" placeholder="例：山本 / やまもと" autocomplete="off" aria-label="キャラ名"><button id="clear" type="button">クリア</button></div>
        <datalist id="names">${names.map(n=>`<option value="${esc(n)}">`).join("")}</datalist>
        <div class="shelp">ひらがな（読み方・二つ名の読み方）でも探せます。メイン・サポートのどちらかに入っているデッキを表示します。スペースで区切ると「両方入っている」デッキに絞れます。</div></div>
    </section>
    <div class="bar"><span id="count"></span>
      <label>並び順 <select id="sort"><option value="rank">選手ランクが高い順</option><option value="exp">総経験点が高い順</option><option value="date">育成日が新しい順</option></select></label></div>
    <div class="list" id="list"></div>`;
  const sel=document.getElementById("sort"); sel.value=state.sort;
  sel.onchange=()=>{state.sort=sel.value;renderList()};
  document.querySelectorAll(".posbox:not(.f2pbox) input").forEach(cb=>cb.onchange=()=>{state.pos[cb.value]=cb.checked;renderList()});
  document.getElementById("allpos").onclick=()=>{state.pos={};document.querySelectorAll(".posbox:not(.f2pbox) input").forEach(cb=>cb.checked=true);renderList()};
  const f2p=document.getElementById("f2p"); f2p.onchange=()=>{state.f2p=f2p.checked;renderList()};
  const q=document.getElementById("q"); q.oninput=()=>{state.q=q.value;renderList()};
  document.getElementById("clear").onclick=()=>{q.value="";state.q="";renderList()};
  renderList();
}
fetch(`${ROOT}data/chars.json`).then(r=>r.json()).catch(()=>[]).then(list=>{
  CHAR_LIST=list; CHAR=Object.fromEntries(list.map(c=>[c.name,c]));
  renderDecks();
});
