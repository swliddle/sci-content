import json
data=json.load(open('diffdata.json'))
DATA=json.dumps(data, ensure_ascii=False).replace('</','<\\/')

html = r'''<meta charset="utf-8">
<title>New Translation Diff</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
:root{
  --paper:#F6F5F1; --ink:#1D1B17; --ink-2:#5D5A53; --rule:#DAD7CE; --panel:#FFFFFF;
  --del:#B0325A; --del-t:#F9DCE6;
  --ins:#2E7D4A; --ins-t:#D9F0DF;
  --fwd:#8F6100; --fwd-t:#F4E7C6;
  --bwd:#65479A; --bwd-t:#E6DFF3;
  --edit:#5A6B4A;
  --tie:rgba(29,27,23,.14); --chg:rgba(29,27,23,.42);
  --chip:#ECEAE3; --focus:#B85C1E;
}
@media (prefers-color-scheme: dark){
  :root:not([data-theme="light"]){
    --paper:#17171A; --ink:#E6E2D8; --ink-2:#A6A199; --rule:#2E2E33; --panel:#1E1E22;
    --del:#F0A0BC; --del-t:#4A2433; --ins:#8FD1A6; --ins-t:#1F3A2A;
    --fwd:#E0B75A; --fwd-t:#3A3018; --bwd:#B79CE6; --bwd-t:#2C2440;
    --edit:#9DB38A; --tie:rgba(230,226,216,.16); --chg:rgba(230,226,216,.45);
    --chip:#2A2A2F; --focus:#E8A264;
  }
}
:root[data-theme="dark"]{
  --paper:#17171A; --ink:#E6E2D8; --ink-2:#A6A199; --rule:#2E2E33; --panel:#1E1E22;
  --del:#F0A0BC; --del-t:#4A2433; --ins:#8FD1A6; --ins-t:#1F3A2A;
  --fwd:#E0B75A; --fwd-t:#3A3018; --bwd:#B79CE6; --bwd-t:#2C2440;
  --edit:#9DB38A; --tie:rgba(230,226,216,.16); --chg:rgba(230,226,216,.45);
  --chip:#2A2A2F; --focus:#E8A264;
}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--ink);
  font-family:"Iowan Old Style","Palatino Linotype",Palatino,"Book Antiqua",Georgia,serif;
  font-size:17px;line-height:1.55;-webkit-font-smoothing:antialiased}
.ui{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
header{position:sticky;top:0;z-index:5;background:var(--paper);border-bottom:1px solid var(--rule);
  padding:14px 22px 10px;display:flex;flex-wrap:wrap;gap:12px 22px;align-items:center}
header h1{margin:0;font-size:19px;font-weight:600;letter-spacing:.01em}
header h1 small{display:block;font-size:11.5px;color:var(--ink-2);letter-spacing:.14em;text-transform:uppercase;font-weight:500;margin-top:2px}
.seg{display:inline-flex;border:1px solid var(--rule);border-radius:7px;overflow:hidden;font-size:12.5px}
.seg button{background:transparent;border:0;color:var(--ink-2);padding:6px 12px;cursor:pointer;letter-spacing:.06em;text-transform:uppercase;font-weight:600}
.seg button[aria-pressed="true"]{background:var(--ink);color:var(--paper)}
.seg button:focus-visible{outline:2px solid var(--focus);outline-offset:-2px}
select{font:inherit;font-size:13.5px;padding:5px 8px;border:1px solid var(--rule);border-radius:7px;background:var(--panel);color:var(--ink)}
label.tog{font-size:12.5px;color:var(--ink-2);display:inline-flex;gap:6px;align-items:center;cursor:pointer;letter-spacing:.02em}
.legend{font-size:12px;color:var(--ink-2);margin-left:auto}
.legend .lg{display:flex;flex-wrap:wrap;gap:8px 18px}
.legend summary{display:none;cursor:pointer;font-weight:600;letter-spacing:.06em;text-transform:uppercase;font-size:11px}
.legend span{display:inline-flex;align-items:center;gap:6px}
.sw{width:22px;height:13px;border-radius:3px}
.sw.del{background:var(--del-t)} .sw.ins{background:var(--ins-t)}
.sw.fwd{background:var(--fwd-t)} .sw.bwd{background:var(--bwd-t)}
.sw.edit{border-bottom:2px dotted var(--edit);background:transparent}
.sw.ctx{background:var(--chip);opacity:.8}

main{max-width:1240px;margin:0 auto;padding:22px 22px 80px}
.case-title{font-size:13px;color:var(--ink-2);letter-spacing:.14em;text-transform:uppercase;margin:0 0 4px}
.case-sub{margin:0 0 18px;font-size:15px;color:var(--ink-2);font-style:italic}
.diff{position:relative;display:grid;grid-template-columns:minmax(0,1fr) 78px minmax(0,1fr);gap:0;align-items:start}
.col{background:var(--panel);border:1px solid var(--rule);border-radius:10px;padding:18px 22px 20px;min-width:0}
.col h2{margin:0 0 12px;font-size:11.5px;letter-spacing:.16em;text-transform:uppercase;color:var(--ink-2);font-weight:600;display:flex;justify-content:space-between;align-items:baseline}
.col h2 b{font-size:15px;letter-spacing:0;text-transform:none;color:var(--ink);font-family:inherit;font-weight:600}
.gutter{position:relative;min-height:100%}
svg.ties{position:absolute;inset:0;width:100%;height:100%;overflow:visible;pointer-events:none}
svg.ties path{fill:none;stroke-width:1.2px;transition:opacity .18s,stroke-width .18s}
svg.ties path.chg{stroke:var(--chg);stroke-width:1.5px}
svg.ties path.same{stroke:var(--tie)}
svg.ties path.fwd{stroke:var(--fwd);stroke-width:1.7px}
svg.ties path.bwd{stroke:var(--bwd);stroke-width:1.7px}
svg.ties path.dim{opacity:.18}
svg.ties path.hot{stroke-width:2.6px;opacity:1}
svg.ties text{font-family:-apple-system,"Segoe UI",Roboto,Helvetica,sans-serif;font-size:10px;fill:var(--ink-2)}
.v{margin:0 0 .35em;transition:opacity .18s}
.v.dim{opacity:.32}
.v.hot{position:relative}
.v.hot::before{content:"";position:absolute;left:-12px;top:.2em;bottom:.2em;width:3px;border-radius:2px;background:var(--focus)}
.vn{font-family:-apple-system,"Segoe UI",Roboto,Helvetica,sans-serif;font-size:10.5px;font-weight:700;letter-spacing:.04em;
  color:var(--ink-2);background:var(--chip);border-radius:4px;padding:1px 5px;vertical-align:.34em;margin-right:5px;white-space:nowrap;
  font-variant-numeric:tabular-nums}
.blk{cursor:pointer;border-radius:3px}
.blk:hover,.kv:hover{outline:1px dashed var(--rule);outline-offset:2px}
mark{color:inherit;background:transparent;border-radius:3px;padding:.05em 2px;box-decoration-break:clone;-webkit-box-decoration-break:clone}
mark.d-ins{background:var(--ins-t)}
mark.d-del{background:var(--del-t)}
mark.d-pins,mark.d-pdel{background:transparent}
body.punct mark.d-pins{background:var(--ins-t)}
body.punct mark.d-pdel{background:var(--del-t)}
mark.d-fwd{background:var(--fwd-t)}
mark.d-bwd{background:var(--bwd-t)}
mark.d-ctx{color:var(--ink-2);opacity:.55}
/* thin markers where the parallel column has material this column omits */
.omit,.insmark{display:inline-block;width:4px;height:1.35em;vertical-align:-.3em;border-radius:2px;margin:0 1px;position:relative;cursor:help}
.omit{background:color-mix(in srgb,var(--del) 10%,var(--del-t))}
.insmark{background:color-mix(in srgb,var(--ins) 10%,var(--ins-t))}
.omit::after,.insmark::after{content:attr(data-text);position:absolute;left:50%;bottom:calc(100% + 6px);transform:translateX(-50%);
  white-space:normal;width:max-content;max-width:34ch;font-family:"EB Garamond","Palatino Linotype",Palatino,Georgia,serif;font-size:14px;line-height:1.35;
  padding:5px 8px;border-radius:5px;border:1px solid var(--rule);background:var(--paper);color:var(--ink);box-shadow:0 4px 14px rgba(0,0,0,.12);
  opacity:0;pointer-events:none;transition:opacity .12s;z-index:5}
.omit::after{text-decoration:line-through;text-decoration-color:var(--del);color:var(--del)}
.insmark::after{color:var(--ins)}
.omit:hover::after,.insmark:hover::after,.omit.hot::after,.insmark.hot::after{opacity:1}
/* verse-level wash: a verse with any change gets a faint tint (VS Code line-level analogue) */
.v.chg{background:color-mix(in srgb,var(--ink) 3.5%,transparent);border-radius:4px;margin-left:-6px;padding-left:6px;margin-right:-6px;padding-right:6px}
/* substitution pairing: hovering one side of a replacement lights the other */
mark.pairhot,del.pairhot{outline:1.5px solid currentColor;outline-offset:1px}
del.d-del{background:var(--del-t);color:var(--del);text-decoration:line-through;text-decoration-thickness:1.5px;text-decoration-color:var(--del);border-radius:3px;padding:.05em 2px;box-decoration-break:clone;-webkit-box-decoration-break:clone}
del.d-pdel{display:none}
body.punct del.d-pdel{display:inline;background:var(--del-t);color:var(--del);text-decoration:line-through;text-decoration-color:var(--del);border-radius:3px;padding:.05em 2px}
del.d-mvfrom{text-decoration:line-through;text-decoration-thickness:1.5px;border-radius:3px;padding:.05em 2px;box-decoration-break:clone;-webkit-box-decoration-break:clone}
del.d-mvfrom.d-fwd{background:var(--fwd-t);color:var(--fwd);text-decoration-color:var(--fwd)}
del.d-mvfrom.d-bwd{background:var(--bwd-t);color:var(--bwd);text-decoration-color:var(--bwd)}
del.d-mvfrom::before{content:"⤳ ";font-size:.8em;text-decoration:none;display:inline-block}
.kref{font-family:-apple-system,"Segoe UI",Roboto,Helvetica,sans-serif;font-size:9.5px;font-weight:600;letter-spacing:.06em;color:var(--ink-2);
  border:1px solid var(--rule);border-radius:3px;padding:0 4px;vertical-align:.4em;margin:0 3px 0 1px;white-space:nowrap;text-transform:uppercase}
.one .diff{grid-template-columns:minmax(0,1fr)}
.one .gutter,.one #right{display:none}
.one .col{max-width:760px;margin:0 auto}
del.d-mvfrom .small-caps,del.d-del .small-caps{font-variant-caps:small-caps}
.small-caps{font-variant-caps:small-caps;letter-spacing:.02em}
.uppercase{text-transform:uppercase;font-size:.92em;letter-spacing:.03em}
i.cw{font-style:italic}
span.ins{border-bottom:1.5px dotted var(--edit)}
span.del{text-decoration:line-through;text-decoration-color:var(--edit);text-decoration-thickness:1px;color:var(--ink-2)}
body.ms span.ins{display:none}
body.ms span.del{text-decoration:none;color:inherit}
.gap{font-family:-apple-system,"Segoe UI",Roboto,Helvetica,sans-serif;font-size:11px;letter-spacing:.1em;text-transform:uppercase;color:var(--ink-2);
  margin:0 0 12px;padding-top:10px;display:flex;align-items:center;gap:10px}
.gap::before,.gap::after{content:"";flex:1;border-top:1px dashed var(--rule)}
.chbreak{font-family:-apple-system,"Segoe UI",Roboto,Helvetica,sans-serif;font-size:11.5px;letter-spacing:.14em;text-transform:uppercase;color:var(--ink);font-weight:700;margin:0 0 10px;padding-top:14px}
.hint{margin-top:18px;font-size:12.5px;color:var(--ink-2)}
kbd{font:11px/1 -apple-system,"Segoe UI",Roboto,monospace;border:1px solid var(--rule);border-radius:4px;padding:1px 5px;background:var(--panel)}
@media (max-width:720px){
  .diff{grid-template-columns:1fr}
  .gutter{display:none}
  .col{margin-bottom:12px}
  header{padding:12px 14px 8px}
  main{padding:14px 14px 60px}
  .legend{margin-left:0}
  .legend summary{display:block;list-style:none}
  .legend .lg{margin-top:6px}
}
@media (prefers-reduced-motion:reduce){*{transition:none!important}}
</style>

<header class="ui">
  <h1>New Translation Diff<small>Joseph Smith’s New Translation · King James Version</small></h1>
  <div class="seg" role="tablist" aria-label="Mode">
    <button id="mVerse" aria-pressed="true">Verse</button><button id="mChap" aria-pressed="false">Chapter</button>
  </div>
  <div class="seg" role="tablist" aria-label="Layout">
    <button id="lTwo" aria-pressed="true">Side by side</button><button id="lOne" aria-pressed="false">Merged</button>
  </div>
  <select id="pick" aria-label="Passage"></select>
  <label class="tog"><input type="checkbox" id="ms"> Manuscript reading</label>
  <label class="tog"><input type="checkbox" id="punct"> Punctuation changes</label>
  <details class="legend" open><summary>Legend</summary><div class="lg">
    <span><i class="sw ins"></i>added in JST</span><span><i class="sw del"></i>dropped from KJV</span>
    <span><i class="sw fwd"></i>moved later</span><span><i class="sw bwd"></i>moved earlier</span>
    <span><i class="sw edit"></i>editorial mark</span><span><i class="sw ctx"></i>belongs to another JST verse</span>
  </div></details>
</header>

<main>
  <p class="case-title" id="ctitle"></p>
  <p class="case-sub" id="csub"></p>
  <div class="diff" id="diff">
    <section class="col" id="left" aria-label="Joseph Smith Translation"></section>
    <div class="gutter"><svg class="ties" id="ties"></svg></div>
    <section class="col" id="right" aria-label="King James Version"></section>
  </div>
  <p class="hint ui">Hover or tap a passage to light its partner; click to pin. <kbd>[</kbd> <kbd>]</kbd> step through changes. Ties: faint = unchanged, dark = edited, gold/violet = moved. Green = added in the JST, pink = KJV text not carried over.</p>
</main>

<script>
const DATA = __DATA__;
const $=s=>document.querySelector(s);
let mode='verse', layout='two', idx=0, pinned=null, curCh=null;
const lab=ref=>{const [c,v]=String(ref).split(':'); return (v!==undefined && String(c)===String(curCh))? v : ref;};
const esc=s=>String(s).replace(/&/g,'&amp;').replace(/"/g,'&quot;').replace(/</g,'&lt;');
function renderSegs(segs, moveKind){
  return segs.map(s=>{
    const t=s.t;
    if(s.k==='omit') return `<span class="omit" data-text="${esc(s.text)}" data-ref="${s.src||''}" title="KJV text not carried over"></span>`;
    if(s.k==='insmark') return `<span class="insmark" data-text="${esc(s.text)}" title="JST text added here"></span>`;
    if(s.k==='same' && !moveKind) return t;
    return wrap(t, s.k==='same'?moveKind:s.k, 'mark', s.pair?` data-pair="${s.pair}"`:'');
  }).join('');
}
// keep leading/trailing whitespace outside the highlight
function wrap(t, cls, tag, extra){
  const m=t.match(/^(\s*)([\s\S]*?)(\s*)$/);
  if(!m[2]) return t;
  return `${m[1]}<${tag} class="d-${cls}"${extra||''}>${m[2]}</${tag}>${m[3]}`;
}
function renderMerged(segs){
  return segs.map(s=>{
    if(s.k==='kref') return `<span class="kref">KJV ${lab(s.src)}</span>`;
    const t=s.t;
    if(s.k==='same') return t;
    if(s.k==='del'||s.k==='pdel') return wrap(t, s.k, 'del');
    if(s.k.startsWith('mvfrom-')) return wrap(t, 'mvfrom d-'+s.k.slice(7), 'del', ` title="moved ${s.k.slice(7)==='fwd'?'later':'earlier'} in the JST"`);
    return wrap(t, s.k, 'mark');
  }).join('');
}
function mergedVerse(c){
  const nosrc=!c.kjv.length;
  return `<div class="ju"><p class="v" data-v="${c.jst.ref}"><span class="vn">${lab(c.jst.ref)}</span>${renderMerged(c.merged)}</p></div>`;
}
function verseView(c){
  curCh=c.jst.ref.split(':')[0];
  $('#ctitle').textContent = c.label;
  $('#csub').textContent = `JST ${c.book} ${c.jst.ref}` + (c.kjv.length? ` ← KJV ${c.book} ${c.kjv.map(k=>k.ref).join(', ')}` : ' — no KJV source');
  if(layout==='one'){ $('#left').innerHTML=`<h2>New Translation · KJV changes inline <b>${c.book} ${c.jst.ref}</b></h2>`+mergedVerse(c); $('#right').innerHTML=''; return; }
  $('#left').innerHTML=`<h2>Joseph Smith Translation <b>${c.book} ${c.jst.ref}</b></h2>`+jstVerse(c, {});
  $('#right').innerHTML=`<h2>King James Version <b>${c.book}</b></h2>`+kjvList(c.kjv, c.book, {});
}
function jstVerse(c, moves){
  const nosrc = !c.kjv.length;
  // group consecutive segments by source verse -> one .blk per run (tie anchor)
  const runs=[]; 
  for(const s of c.jst.segs){
    const src=s.src||'';
    if(runs.length && runs.at(-1).src===src) runs.at(-1).segs.push(s); else runs.push({src, segs:[s]});
  }
  const inner=runs.map((r,i)=>{
    const id=`j-${c.jst.ref}-${i}`;
    const mv = moves[r.src] || (r.segs.find(s=>s.k==='fwd'||s.k==='bwd')||{}).k || null;
    const has=r.segs.some(s=>s.k!=='same'&&s.k!=='pins'&&s.k!=='pdel');
    const kind = mv || (r.src ? (has?'chg':'same') : 'none');
    return `<span class="blk" data-id="${id}" data-ref="${r.src}" data-kind="${kind}">${renderSegs(r.segs, moves[r.src]||null)}</span>`;
  }).join('');
  const nchg=countChanges(c.jst.segs);
  return `<div class="ju"><p class="v ${nchg?'chg':''}" data-v="${c.jst.ref}"><span class="vn">${lab(c.jst.ref)}</span>${inner}</p></div>`;
}
function countChanges(segs){
  let n=0, prev=null;
  for(const s of segs){
    const k=(s.k==='pins'||s.k==='pdel'||s.k==='ctx'||s.k==='kref')?'same':s.k;
    if(k==='omit'||k==='insmark'){n++; prev=null; continue;}
    if(k!=='same' && k!==prev) n++;
    prev=k;
  }
  return n;
}
function kjvList(kjv, book, moves){
  let out='', prev=null;
  for(const k of kjv){
    const [ch,v]=k.ref.split(':').map(Number);
    let marks='';
    if(prev){
      if(ch!==prev[0]) marks=`<div class="chbreak">KJV ${book} ${ch}</div>`;
      else if(v-prev[1]>1) marks=`<div class="gap">${ch}:${prev[1]+1}${v-prev[1]>2?'–'+ch+':'+(v-1):''} not used</div>`;
    }
    prev=[ch,v];
    const nchg=countChanges(k.segs);
    out+=`<div class="ku">${marks}<p class="v kv ${nchg?'chg':''}" data-ref="${k.ref}"><span class="vn">${lab(k.ref)}</span>${renderSegs(k.segs, moves[k.ref]||null)}</p></div>`;
  }
  return out;
}
function chapterView(ch){
  curCh=String(ch.chapter);
  $('#ctitle').textContent = `Chapter · JST ${ch.book} ${ch.chapter}`;
  const first=ch.kjv[0]?.ref, last=ch.kjv.at(-1)?.ref;
  $('#csub').textContent = `${ch.verses.length} JST verses draw on ${ch.kjv.length} KJV verses (${first} – ${last}), shown in canonical order`;
  const allMoves={}; ch.verses.forEach(v=>Object.assign(allMoves, v.moves||{}));
  if(layout==='one'){ $('#left').innerHTML=`<h2>New Translation · KJV changes inline <b>${ch.book} ${ch.chapter}</b></h2>`+ch.verses.map(mergedVerse).join(''); $('#right').innerHTML=''; return; }
  $('#left').innerHTML=`<h2>Joseph Smith Translation <b>${ch.book} ${ch.chapter}</b></h2>`+ch.verses.map(v=>jstVerse(v, v.moves||{})).join('');
  const kch=ch.kjv[0]?ch.kjv[0].ref.split(':')[0]:'';
  $('#right').innerHTML=`<h2>King James Version <b>${ch.book} ${kch}${ch.kjv.some(k=>k.ref.split(':')[0]!==kch)?' →':''}</b></h2>`+kjvList(ch.kjv, ch.book, allMoves);
}
function alignRows(){
  document.querySelectorAll('.ku').forEach(e=>e.style.paddingTop='');
  if(window.innerWidth<=720||layout==='one') return;
  const jv=[...document.querySelectorAll('#left .v[data-v]')];
  const kus=[...document.querySelectorAll('#right .ku')];
  const kidx=new Map(kus.map((u,i)=>[u.querySelector('.kv').dataset.ref,i]));
  const cand=[];
  for(const v of jv){ const b=v.querySelector('.blk[data-ref]:not([data-ref=""])'); if(b&&kidx.has(b.dataset.ref)) cand.push([v,kidx.get(b.dataset.ref)]); }
  const n=cand.length, best=Array(n).fill(1), prev=Array(n).fill(-1);
  for(let i=0;i<n;i++) for(let j=0;j<i;j++) if(cand[j][1]<cand[i][1]&&best[j]+1>best[i]){best[i]=best[j]+1;prev[i]=j;}
  let k=-1; for(let i=0;i<n;i++) if(k<0||best[i]>best[k]) k=i;
  const keep=[]; while(k>=0){keep.unshift(cand[k]);k=prev[k];}
  for(const [v,ki] of keep){
    const u=kus[ki];
    // JST never gets extra space: only push the KJV side down to meet a JST verse.
    // If the KJV side is already lower (KJV outran the JST), leave it - best effort.
    const d=v.getBoundingClientRect().top-u.querySelector('.kv').getBoundingClientRect().top;
    if(d>1) u.style.paddingTop=(parseFloat(u.style.paddingTop||0)+d)+'px';
  }
}
function draw(){
  const svg=$('#ties'); svg.innerHTML='';
  if(window.innerWidth<=720||layout==='one') return;
  const g=svg.getBoundingClientRect();
  const blocks=[...document.querySelectorAll('.blk[data-ref]')].filter(b=>b.dataset.ref);
  for(const b of blocks){
    const ref=b.dataset.ref;
    const k=document.querySelector(`.kv[data-ref="${ref}"]`); if(!k) continue;
    const v=b.closest('.v');
    const single = v.querySelectorAll('.blk[data-ref]:not([data-ref=""])').length===1;
    let y1,y2;
    if(single){                       // whole verse <-> whole verse: centre to centre (horizontal when aligned)
      const vr=v.getBoundingClientRect(), kr=k.getBoundingClientRect();
      y1=vr.top+vr.height/2-g.top; y2=kr.top+kr.height/2-g.top;
    }else{                            // fan-in: where this KJV verse starts in the JST <-> first line of the KJV verse
      const br=b.getClientRects()[0], kc=k.querySelector('.vn').getBoundingClientRect(); if(!br) continue;
      y1=br.top+br.height/2-g.top; y2=kc.top+kc.height/2-g.top;
    }
    const x1=0, x2=g.width;
    const p=document.createElementNS('http://www.w3.org/2000/svg','path');
    p.setAttribute('d',`M${x1},${y1} C${x2*0.45},${y1} ${x2*0.55},${y2} ${x2},${y2}`);
    p.setAttribute('class', b.dataset.kind); p.dataset.id=b.dataset.id; p.dataset.ref=ref;
    svg.appendChild(p);
  }
}
document.addEventListener('mouseover',e=>{
  const m=e.target.closest('[data-pair]'); document.querySelectorAll('.pairhot').forEach(x=>x.classList.remove('pairhot'));
  if(m) document.querySelectorAll(`[data-pair="${m.dataset.pair}"]`).forEach(x=>x.classList.add('pairhot'));
});
function light(id, ref, on){
  document.querySelectorAll('.blk,.kv,.v,svg.ties path').forEach(e=>{e.classList.remove('dim','hot');});
  if(!on) return;
  document.querySelectorAll('.v').forEach(e=>e.classList.add('dim'));
  document.querySelectorAll('svg.ties path').forEach(p=>p.classList.add('dim'));
  const bl=id?document.querySelector(`.blk[data-id="${id}"]`):null;
  const refs = id ? [bl.dataset.ref] : [ref];
  if(bl){ bl.closest('.v').classList.remove('dim'); bl.closest('.v').classList.add('hot'); }
  refs.forEach(r=>{
    document.querySelectorAll(`.kv[data-ref="${r}"]`).forEach(k=>{k.classList.remove('dim');k.classList.add('hot');});
    document.querySelectorAll(`.blk[data-ref="${r}"]`).forEach(b=>{const v=b.closest('.v');v.classList.remove('dim');v.classList.add('hot');});
    document.querySelectorAll(`svg.ties path[data-ref="${r}"]`).forEach(p=>{p.classList.remove('dim');p.classList.add('hot');});
  });
}
function wire(){
  document.querySelectorAll('.blk').forEach(b=>{
    b.addEventListener('pointerenter',()=>{ if(!pinned && b.dataset.ref) light(b.dataset.id,null,true); });
    b.addEventListener('pointerleave',()=>{ if(!pinned) light(null,null,false); });
    b.addEventListener('click',()=>{ if(!b.dataset.ref) return; pinned = pinned===b.dataset.id?null:b.dataset.id; light(pinned?b.dataset.id:null,null,!!pinned);
      if(pinned && window.innerWidth<=720){ document.querySelector(`.kv[data-ref="${b.dataset.ref}"]`)?.scrollIntoView({behavior:'smooth',block:'center'}); } });
  });
  document.querySelectorAll('.kv').forEach(k=>{
    k.addEventListener('pointerenter',()=>{ if(!pinned) light(null,k.dataset.ref,true); });
    k.addEventListener('pointerleave',()=>{ if(!pinned) light(null,null,false); });
    k.addEventListener('click',()=>{ pinned = pinned==='k:'+k.dataset.ref?null:'k:'+k.dataset.ref; light(null,k.dataset.ref,!!pinned);
      if(pinned && window.innerWidth<=720){ document.querySelector(`.blk[data-ref="${k.dataset.ref}"]`)?.scrollIntoView({behavior:'smooth',block:'center'}); } });
  });
}
function fillPick(){
  const p=$('#pick'); p.innerHTML='';
  const list = mode==='verse'? DATA.verse.map((c,i)=>[i,`${c.book} ${c.jst.ref} — ${c.label}`]) : DATA.chapters.map((c,i)=>[i,`JST ${c.book} ${c.chapter}`]);
  list.forEach(([i,l])=>{const o=document.createElement('option');o.value=i;o.textContent=l;p.appendChild(o);});
  p.value=idx;
}
function render(){
  pinned=null;
  if(mode==='verse') verseView(DATA.verse[idx]); else chapterView(DATA.chapters[idx]);
  wire(); requestAnimationFrame(()=>{alignRows(); draw(); setTimeout(()=>{alignRows();draw();},150);});
}
$('#mVerse').onclick=()=>{mode='verse';idx=0;$('#mVerse').setAttribute('aria-pressed','true');$('#mChap').setAttribute('aria-pressed','false');fillPick();render();};
$('#mChap').onclick=()=>{mode='chapter';idx=0;$('#mChap').setAttribute('aria-pressed','true');$('#mVerse').setAttribute('aria-pressed','false');fillPick();render();};
$('#pick').onchange=e=>{idx=+e.target.value;render();};
$('#lTwo').onclick=()=>{layout='two';document.body.classList.remove('one');$('#lTwo').setAttribute('aria-pressed','true');$('#lOne').setAttribute('aria-pressed','false');render();};
$('#lOne').onclick=()=>{layout='one';document.body.classList.add('one');$('#lOne').setAttribute('aria-pressed','true');$('#lTwo').setAttribute('aria-pressed','false');render();};
$('#ms').onchange=e=>{document.body.classList.toggle('ms',e.target.checked);requestAnimationFrame(()=>{alignRows();draw();});};
$('#punct').onchange=e=>{document.body.classList.toggle('punct',e.target.checked);};
window.addEventListener('resize',()=>requestAnimationFrame(()=>{alignRows();draw();}));
document.addEventListener('keydown',e=>{
  if(e.key!=='['&&e.key!==']') return;
  const ch=[...document.querySelectorAll('.blk[data-kind]')].filter(b=>b.dataset.kind!=='same'&&b.dataset.kind!=='none');
  if(!ch.length) return;
  let i=ch.findIndex(b=>b.dataset.id===pinned); i = e.key===']' ? (i+1)%ch.length : (i-1+ch.length)%ch.length;
  pinned=ch[i].dataset.id; light(pinned,null,true); ch[i].scrollIntoView({behavior:'smooth',block:'center'});
});
if(window.innerWidth<=720) document.querySelector('.legend').removeAttribute('open');
fillPick(); render();
</script>
'''
open('diffview.html','w').write(html.replace('__DATA__', DATA))
print("wrote diffview.html", len(html))
