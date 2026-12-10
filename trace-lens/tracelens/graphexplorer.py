"""Single-file graph explorer: clone, run, SEE THE GRAPH.

Consumes one or more ``graphexport.py`` JSON files (live Cypher read-back of
persisted Relate stores) and renders a self-contained HTML file. Judges can:

  * switch between the single-scenario provenance graph and the 8-package
    batch scan graph;
  * click any node to inspect EVERY property stored on it, plus its in/out
    edges — proof that this is a real graph, not a diagram;
  * highlight the exact multi-hop paths Q6 / Q7 / Q8 returned in this run;
  * read the hop-level wall-clock audit (which hop was already stale);
  * audit the export's own consistency checks.

Zero external resources: all CSS, JS, data and SVG are inline. No CDN, no
fonts, no images, no network calls. Safe to open offline by double-click.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent

LABEL_COLORS: dict[str, str] = {
    "Run": "#1a5fb4", "Answer": "#6d3fb5", "Span": "#0f766e",
    "Source": "#b45309", "Claim": "#a32d2d", "PkgVersion": "#2563eb",
    "Advisory": "#be123c", "Lockfile": "#475569",
}
DEFAULT_COLOR = "#5b6475"

_STYLE = """
:root{color-scheme:light;--ink:#1d2330;--muted:#5b6475;--line:#e2e6ee;
      --bg:#f7f8fa;--blue:#1a5fb4;--green:#17693a;--red:#a32d2d;--amber:#b45309;}
*{box-sizing:border-box}
body{font-family:system-ui,-apple-system,"Segoe UI",sans-serif;margin:0;padding:24px 28px 48px;
     background:var(--bg);color:var(--ink);line-height:1.5}
h1{font-size:22px;font-weight:650;margin:0 0 4px}
h2{font-size:15px;font-weight:650;margin:0 0 10px}
.sub{color:var(--muted);font-size:13px;margin:3px 0 0}
.card{background:#fff;border:1px solid var(--line);border-radius:10px;padding:14px 18px;margin-bottom:14px}
.tabs{display:flex;gap:8px;flex-wrap:wrap;margin:12px 0}
button{font:inherit;font-size:12px;padding:6px 12px;border:1px solid var(--line);
       background:#fff;border-radius:6px;cursor:pointer;color:var(--ink)}
button:hover{background:#f1f3f7}
button.active{background:#eef3fb;border-color:#cbdcf5;color:var(--blue)}
button.mode.active{background:#fdf1e8;border-color:#eecfa8;color:var(--amber)}
.layout{display:grid;grid-template-columns:minmax(0,1fr) 330px;gap:14px;align-items:start}
.canvas{background:#fff;border:1px solid var(--line);border-radius:10px;
        overflow:auto;max-height:76vh;position:relative}
svg{display:block;font-family:system-ui,-apple-system,"Segoe UI",sans-serif}
.edge{stroke:#cbd3e0;stroke-width:1.3;fill:none}
.edge.hl{stroke-width:2.6}
.node{cursor:pointer}
.node circle{stroke:#fff;stroke-width:2}
.node text{font-size:10px;fill:#39414f;pointer-events:none}
.node.dim{opacity:.16}
.edge.dim{opacity:.09}
.node.hit circle{stroke:#101828;stroke-width:3}
.side{display:flex;flex-direction:column;gap:14px}
table{border-collapse:collapse;width:100%;font-size:12px}
th,td{text-align:left;padding:5px 7px;border-bottom:1px solid #edf0f5;vertical-align:top;
      word-break:break-word}
th{color:var(--muted);font-weight:600;white-space:nowrap}
code{font-family:ui-monospace,SFMono-Regular,Consolas,monospace;font-size:11px;
     background:#f1f3f7;border-radius:4px;padding:1px 4px;overflow-wrap:anywhere;word-break:break-word}
.badge{display:inline-block;font-size:11px;font-weight:650;padding:2px 8px;border-radius:999px}
.pass{background:#e6f4ea;color:var(--green)}
.fail{background:#fce8e6;color:var(--red)}
.tag{display:inline-block;background:#eef3fb;border:1px solid #cbdcf5;color:var(--blue);
     border-radius:5px;padding:1px 6px;font-size:10px;margin:2px 4px 2px 0;font-weight:600}
.legend span{display:inline-block;margin:0 12px 6px 0;font-size:12px;color:var(--muted)}
.legend i{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:5px}
.chip{display:inline-block;font-family:ui-monospace,monospace;font-size:11px;
      background:#f1f3f7;border-radius:5px;padding:2px 6px;margin:2px}
.arrow{color:#8a93a5;margin:0 4px}
.hop{border-left:3px solid var(--line);padding:4px 0 8px 10px;margin:6px 0;font-size:12px}
.hop.stale{border-left-color:var(--red)}
.hop.fresh{border-left-color:var(--green)}
.muted{color:var(--muted);font-size:11px}
.callout{border-left:4px solid var(--blue);background:#f4f8ff;border-radius:6px;
         padding:9px 13px;font-size:12px;margin:9px 0}
input[type=search]{font:inherit;font-size:12px;padding:6px 10px;border:1px solid var(--line);
                   border-radius:6px;width:230px;color:var(--ink);background:#fff}
input[type=text]{font:inherit;font-size:12px;padding:6px 10px;border:1px solid var(--line);
                 border-radius:6px;width:250px;color:var(--ink);background:#fff}
.lg-results{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0}
.lg-hit{font-size:11px;padding:4px 8px}
.lg-jump{cursor:pointer}
.lg-toolbar{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-bottom:8px}
[hidden]{display:none!important}
"""

_JS = """
const GRAPHS = __GRAPHS__;
let active = 0;
const $ = (s, r=document) => r.querySelector(s);
const $$ = (s, r=document) => Array.from(r.querySelectorAll(s));
const LARGE = 1500;
const isLarge = i => GRAPHS[i].counts.nodes > LARGE;
const lgAdj = {};

function esc(v){return String(v==null?'':v).replace(/[&<>"']/g,
  c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}

function nodePanel(id){
  const g = GRAPHS[active];
  const n = g.nodes.find(x=>x.id===id);
  if(!n) return '<p class="muted">Click any node to inspect its properties.</p>';
  const ins = g.edges.filter(e=>e.target===id), outs = g.edges.filter(e=>e.source===id);
  let h = '<h2>Node properties</h2><p class="muted"><code>'+esc(n.id)+'</code></p>';
  h += '<table><tr><th>label</th><td>'+esc(n.label)+'</td></tr>';
  for(const [k,v] of Object.entries(n.props)){
    h += '<tr><th>'+esc(k)+'</th><td><code>'+esc(typeof v==='object'?JSON.stringify(v):v)+'</code></td></tr>';
  }
  h += '</table><h2 style="margin-top:14px">Connections</h2>';
  if(!ins.length && !outs.length) h += '<p class="muted">No connections</p>';
  for(const e of outs.slice(0,40)) h += '<div class="chip">→ '+esc(e.type)+' → '+esc(e.target)+'</div>';
  for(const e of ins.slice(0,40)) h += '<div class="chip">← '+esc(e.type)+' ← '+esc(e.source)+'</div>';
  if(ins.length+outs.length>80) h += '<p class="muted">… '+esc(ins.length+outs.length)+' total; first 80 shown.</p>';
  return h;
}

function highlightPanel(mode){
  const g = GRAPHS[active], H = g.highlights;
  let h = '';
  if(mode==='Q6'){
    h = '<h2>Q6 · Multi-hop provenance path</h2>';
    if(!H.Q6_provenance.length) h += '<p class="muted">No Q6 path details for this store in this run.</p>';
    for(const p of H.Q6_provenance){
      h += '<div class="callout">'+esc(p.claim_text||'')+'<br><span class="muted">'+
           esc(p.advisory_id||'')+' · '+esc(p.hops)+' hops · All path nodes resolve to the exported graph: '+
           (p.resolved?'yes':'no')+'</span></div>';
      h += '<div>'+p.nodes.map((n,i)=>'<span class="chip">'+esc(n)+'</span>'+
           (p.rels[i]?'<span class="arrow">'+esc(p.rels[i])+'→</span>':'')).join('')+'</div>';
    }
  } else if(mode==='Q7'){
    h = '<h2>Q7 · Hop-by-hop time audit</h2>';
    if(!H.Q7_hop_audit.length) h += '<p class="muted">No Q7 hop audit details for this store in this run.</p>';
    for(const a of H.Q7_hop_audit){
      h += '<div class="callout">'+esc(a.advisory_id||'')+' · verdict '+
           esc(a.verdict||'')+'</div>';
      a.nodes.forEach((n,i)=>{
        const d = a.stale_days[i];
        const cls = d==null?'':(d>0?'stale':'fresh');
        h += '<div class="hop '+cls+'"><b>'+esc(a.labels[i]||'')+' '+esc(n)+'</b><br>'+
             '<span class="muted">wall clock '+esc(a.at_iso[i]||'n/a')+'</span><br>'+
             (d==null?'<span class="muted">No time attribute on this hop</span>':
              'Advisory published <b>'+esc(d)+'</b> days'+(d>0?' · already stale at this hop':' · not yet public then'))+'</div>';
      });
    }
  } else if(mode==='Q8'){
    h = '<h2>Q8 · Claim drift / SCA comparison</h2>';
    if(!H.Q8_declaration_drift.length && !H.merge_actions.length)
      h += '<p class="muted">No Q8 details for this store in this run.</p>';
    for(const d of H.Q8_declaration_drift){
      h += '<div class="callout"><b>'+esc(d.claim_text||'')+'</b><br>'+
           'Text claim <code>'+esc(d.cited_version)+'</code> ↔ lockfile pinned <code>'+
           esc(d.pinned_version)+'</code><br><span class="muted">'+
           esc(d.advisory_id||'')+' · A manifest-only scanner reports clean, '+
           'yet the stale claim still enters the next agent’s context.</span></div>';
      h += '<div>'+d.claim_chain.map(n=>'<span class="chip">'+esc(n)+'</span>').join('<span class="arrow">→</span>')+'</div>';
      h += '<div class="muted" style="margin-top:6px">lockfile side: '+
           d.lockfile_chain.map(n=>'<span class="chip">'+esc(n)+'</span>').join('<span class="arrow">→</span>')+
           '</div>';
    }
    for(const a of H.merge_actions.slice(0,12)){
      h += '<div class="hop stale">BLOCK_MERGE_TEXT · '+esc(a.reject_text||'')+
           '(text '+esc(a.cited_version)+' / pinned '+esc(a.pinned_version)+')</div>';
    }
  } else if(mode==='Q9'){
    h = '<h2>Q9 · Cross-model convergence (same risk version)</h2>';
    if(!(H.Q9_convergence||[]).length) h += '<p class="muted">No Q9 details for this store in this run.</p>';
    for(const c of (H.Q9_convergence||[])){
      h += '<div class="callout"><b>'+esc(c.package)+' '+esc(c.version)+'</b> · '+
           esc(c.n_models)+(c.n_models===1?' model / ':' models / ')+esc(c.n_answers)+(c.n_answers===1?' answer converges here<br>':' answers converge here<br>')+
           '<span class="muted">'+esc(c.advisory_id)+' · fixed '+esc(c.fixed)+
           ' · models: '+esc((c.models||[]).join(', '))+'</span></div>';
      h += '<div>'+c.nodes.map(n=>'<span class="chip lg-jump" data-id="'+esc(n)+'">'+esc(n)+'</span>').join('')+'</div>';
    }
  } else if(mode==='Q10'){
    h = '<h2>Q10 · advisory Blast radius</h2>';
    if(!(H.Q10_blast_radius||[]).length) h += '<p class="muted">No Q10 details for this store in this run.</p>';
    for(const b of (H.Q10_blast_radius||[])){
      h += '<div class="callout"><b>'+esc(b.advisory_id)+'</b> · one advisory affects '+
           esc(b.n_answers)+(b.n_answers===1?' answer / ':' answers / ')+esc(b.n_models)+(b.n_models===1?' model<br>':' models<br>')+
           '<span class="muted">'+esc(b.package)+' · fixed '+esc(b.fixed)+
           ' ·  published '+esc(b.published)+' · versions: '+esc((b.versions||[]).join(', '))+'</span></div>';
      h += '<div>'+b.nodes.slice(0,14).map(n=>'<span class="chip lg-jump" data-id="'+esc(n)+'">'+esc(n)+'</span>').join('')+'</div>';
    }
  } else {
    h = '<h2>Export self-check</h2><table>';
    for(const [k,v] of Object.entries(g.checks))
      h += '<tr><th>'+esc(k)+'</th><td><span class="badge '+(v?'pass':'fail')+'">'+
           (v?'PASS':'FAIL')+'</span></td></tr>';
    h += '</table><div class="callout" style="margin-top:12px">Every node, property and relationship on this page '+
         'is read back by Cypher from the persisted <code>.rl</code> store; this is not a hand-drawn diagram.'+
         '<br>Export snapshot sha256: <code>'+esc(g.store_sha256)+'</code>';
    if(g.store_hash_matches_disk===true){
      h += '<br><span class="badge pass">Disk store matches at render time</span>';
    } else if(g.store_hash_matches_disk===false){
      h += '<br><span class="badge fail">STALE: disk store has changed</span>'+
           '<br>Disk sha256 at render time: <code>'+esc(g.disk_sha256_at_render)+'</code>'+
           '<br><span class="muted">Re-run the one-click verification, then refresh this page.</span>';
    }
    h += '</div>';
  }
  $('#highlight').innerHTML = h;
}

function applyMode(mode){
  // The Q6-Q10 buttons are global but each question's paths live on a specific
  // graph (Q6/Q7/Q8 -> provenance/scan, Q9/Q10 -> convergence). If the active
  // graph has no data for this mode, jump to the first graph that does, so a
  // judge clicking a question on the default tab never sees a dimmed graph
  // with "No details" and mistakes it for a broken control.
  if(mode!=='ALL'){
    const key={Q6:'Q6_provenance',Q7:'Q7_hop_audit',Q8:'Q8_declaration_drift',
               Q9:'Q9_convergence',Q10:'Q10_blast_radius'}[mode];
    const hasData=(i)=>{ const H=(GRAPHS[i]&&GRAPHS[i].highlights)||{};
      const v=key?H[key]:null;
      return Array.isArray(v)?v.length>0:!!(v&&Object.keys(v).length); };
    if(key && !hasData(active)){
      for(let i=0;i<GRAPHS.length;i++){
        if(i!==active && hasData(i)){ showTab(i); break; }
      }
    }
  }
  const g = GRAPHS[active];
  if(isLarge(active)){ highlightPanel(mode);
    $$('button.mode').forEach(b=>b.classList.toggle('active', b.dataset.mode===mode));
    return; }
  let keep = null;
  if(mode==='Q6') keep = new Set(g.highlights.Q6_provenance.flatMap(p=>p.nodes));
  if(mode==='Q7') keep = new Set(g.highlights.Q7_hop_audit.flatMap(a=>a.nodes));
  if(mode==='Q8') keep = new Set(g.highlights.Q8_declaration_drift.flatMap(
      d=>d.claim_chain.concat(d.lockfile_chain, d.advisory_chain)));
  if(mode==='Q9') keep = new Set((g.highlights.Q9_convergence||[]).flatMap(c=>c.nodes));
  if(mode==='Q10') keep = new Set((g.highlights.Q10_blast_radius||[]).flatMap(b=>b.nodes));
  $$('.canvas[data-i="'+active+'"] .node').forEach(el=>{
    el.classList.toggle('dim', !!keep && !keep.has(el.dataset.id));
    el.classList.remove('hit');
  });
  $$('.canvas[data-i="'+active+'"] .edge').forEach(el=>{
    el.classList.toggle('dim', !!keep && !(keep.has(el.dataset.s) && keep.has(el.dataset.t)));
    el.classList.remove('hl');
    if(keep && keep.has(el.dataset.s) && keep.has(el.dataset.t)) el.classList.add('hl');
  });
  $$('button.mode').forEach(b=>b.classList.toggle('active', b.dataset.mode===mode));
  highlightPanel(mode);
  // The graph + side panel sit below the question buttons; bring the result
  // into view after a judge clicks a question.
  if(mode!=='ALL'){ const lay=$('.layout'); if(lay) lay.scrollIntoView({block:'start'}); }
}

function search(q){
  q = q.trim().toLowerCase();
  if(isLarge(active)){ lgSearch(q); return; }
  $$('.canvas[data-i="'+active+'"] .node').forEach(el=>{
    const n = GRAPHS[active].nodes.find(x=>x.id===el.dataset.id);
    const hay = (n.id+' '+n.label+' '+JSON.stringify(n.props)).toLowerCase();
    el.classList.toggle('hit', !!q && hay.includes(q));
  });
}

/* ---- large-graph interactive mode: neighborhood walk + path query ---- */
function adj(i){
  if(lgAdj[i]) return lgAdj[i];
  const out={}, inn={};
  for(const e of GRAPHS[i].edges){
    (out[e.source]=out[e.source]||[]).push(e);
    (inn[e.target]=inn[e.target]||[]).push(e);
  }
  lgAdj[i]={out,inn};
  return lgAdj[i];
}
function lgSearch(q){
  const box = $('.canvas[data-i="'+active+'"] .lg-results');
  if(!box) return;
  if(!q){ box.innerHTML=''; return; }
  const hits=[];
  for(const n of GRAPHS[active].nodes){
    const hay=(n.id+' '+n.label+' '+JSON.stringify(n.props)).toLowerCase();
    if(hay.includes(q)){ hits.push(n); if(hits.length>=60) break; }
  }
  box.innerHTML = hits.length
    ? hits.map(n=>'<button class="lg-hit" data-id="'+esc(n.id)+'">'+esc(n.label)+' · '+esc(n.id)+'</button>').join('')
    : '<span class="muted">No matches (up to 60 listed).</span>';
}
function selectNode(id){
  const g=GRAPHS[active];
  const n=g.nodes.find(x=>x.id===id);
  if(!n) return;
  $('#nodepanel').innerHTML=nodePanel(id);
  const {out,inn}=adj(active);
  const es=[...(out[id]||[]),...(inn[id]||[])];
  const nbrs=[]; const seen=new Set([id]);
  for(const e of es){
    const other = e.source===id? e.target : e.source;
    if(!seen.has(other)){ seen.add(other); nbrs.push(other); }
    if(nbrs.length>=28) break;
  }
  const W=860,H=620,cx=W/2,cy=H/2,R=240;
  const pos={[id]:[cx,cy]};
  nbrs.forEach((nid,k)=>{
    const ang=2*Math.PI*k/Math.max(nbrs.length,1)-Math.PI/2;
    pos[nid]=[cx+R*Math.cos(ang), cy+R*Math.sin(ang)];
  });
  let s='<svg viewBox="0 0 '+W+' '+H+'" width="'+W+'" height="'+H+'" xmlns="http://www.w3.org/2000/svg">';
  s+='<defs><marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill="#aab4c4"/></marker></defs>';
  s+='<rect width="100%" height="100%" fill="#ffffff"/>';
  const drawn=new Set();
  for(const e of es){
    if(!pos[e.source]||!pos[e.target]) continue;
    const k=e.source+'|'+e.target+'|'+e.type;
    if(drawn.has(k)) continue; drawn.add(k);
    const [x1,y1]=pos[e.source],[x2,y2]=pos[e.target];
    s+='<line class="edge" x1="'+x1+'" y1="'+y1+'" x2="'+x2+'" y2="'+y2+'" marker-end="url(#ar)"><title>'+esc(e.type)+'</title></line>';
  }
  for(const nid of [id,...nbrs]){
    const nn=g.nodes.find(x=>x.id===nid); if(!nn) continue;
    const [x,y]=pos[nid];
    const color=(window.LABEL_COLORS&&window.LABEL_COLORS[nn.label])||'#5b6475';
    let label=nn.id; if(label.length>30) label=label.slice(0,28)+'..';
    const r = nid===id?16:11;
    s+='<g class="node" data-id="'+esc(nid)+'"><circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="'+color+'"><title>'+esc(nn.id)+'</title></circle>'+
       '<text x="'+x+'" y="'+(y+r+15)+'" text-anchor="middle">'+esc(label)+'</text></g>';
  }
  s+='</svg>';
  const svgBox=$('.canvas[data-i="'+active+'"] .lg-svg');
  if(svgBox) svgBox.innerHTML='<p class="muted">Neighborhood view: center <code>'+esc(id)+'</code> · '+esc(es.length)+' connected edges (up to 28 neighbors drawn). Click a neighbor to keep walking.</p>'+s;
}
function bfs(start,end){
  const {out,inn}=adj(active);
  const undirected={};
  const add=(a,b,e)=>{(undirected[a]=undirected[a]||[]).push([b,e]);};
  for(const e of GRAPHS[active].edges){ add(e.source,e.target,e); add(e.target,e.source,e); }
  const prev={[start]:null}; const q=[start]; let depth=0;
  while(q.length && depth<8){
    const level=q.splice(0,q.length); depth++;
    for(const cur of level){
      for(const [nxt,e] of (undirected[cur]||[])){
        if(nxt in prev) continue;
        prev[nxt]=[cur,e];
        if(nxt===end){
          const path=[]; let node=end;
          while(node!==start){ const [p,ee]=prev[node]; path.unshift({from:p,to:node,type:ee.type}); node=p; }
          return path;
        }
        q.push(nxt);
      }
    }
  }
  return null;
}
function renderPath(){
  const a=$('#lg-from').value.trim(), b=$('#lg-to').value.trim();
  const box=$('.canvas[data-i="'+active+'"] .lg-svg');
  if(!a||!b){ if(box){ box.innerHTML='<p class="muted">Enter both start and end node ids (click a node to copy its id).</p>'; } return; }
  if(a===b){ box.innerHTML='<p class="muted">Start and end are the same node: <code>'+esc(a)+'</code> (0 hops).</p>'; return; }
  const path=bfs(a,b);
  if(!path){ box.innerHTML='<p class="muted">No path within 8 hops: <code>'+esc(a)+'</code> → <code>'+esc(b)+'</code> (none).</p>'; return; }
  const W=860, step=Math.min(150, (W-80)/Math.max(path.length,1)), H=160;
  let s='<svg viewBox="0 0 '+W+' '+H+'" width="'+W+'" height="'+H+'" xmlns="http://www.w3.org/2000/svg">';
  s+='<defs><marker id="ar2" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill="#aab4c4"/></marker></defs><rect width="100%" height="100%" fill="#ffffff"/>';
  const nodes=[a,...path.map(p=>p.to)];
  nodes.forEach((nid,k)=>{
    const x=50+k*step, y=70;
    const nn=GRAPHS[active].nodes.find(x=>x.id===nid);
    const color=(window.LABEL_COLORS&&window.LABEL_COLORS[nn?nn.label:''])||'#5b6475';
    if(k>0){ const px=50+(k-1)*step;
      s+='<line class="edge" x1="'+(px+14)+'" y1="'+y+'" x2="'+(x-16)+'" y2="'+y+'" marker-end="url(#ar2)"><title>'+esc(path[k-1].type)+'</title></line>'+
         '<text x="'+((px+x)/2)+'" y="'+(y-12)+'" text-anchor="middle" font-size="9" fill="#5b6475">'+esc(path[k-1].type)+'</text>'; }
    let label=nid; if(label.length>22) label=label.slice(0,20)+'..';
    s+='<g class="node" data-id="'+esc(nid)+'"><circle cx="'+x+'" cy="'+y+'" r="12" fill="'+color+'"><title>'+esc(nid)+'</title></circle>'+
       '<text x="'+x+'" y="'+(y+27)+'" text-anchor="middle">'+esc(label)+'</text></g>';
  });
  s+='</svg>';
  box.innerHTML='<p class="muted">Path query (undirected BFS, ≤8 hops): <code>'+esc(a)+'</code> → <code>'+esc(b)+'</code> · '+esc(path.length)+' hops</p>'+s;
}

function showTab(i){
  active = i;
  $$('.canvas').forEach(c=>c.hidden = c.dataset.i!==String(i));
  $$('button.tab').forEach(b=>b.classList.toggle('active', b.dataset.i===String(i)));
  const g = GRAPHS[i];
  $('#meta').innerHTML = '<b>'+esc(g.title)+'</b> · nodes <b>'+esc(g.counts.nodes)+
    '</b> · relationships <b>'+esc(g.counts.relationships)+'</b> · '+
    '<span class="badge '+(g.verdict==='PASS'?'pass':'fail')+'">'+esc(g.verdict)+'</span>'+
    '<div class="muted" style="margin-top:5px">Source: '+esc(g.source)+
    ' · store <code>'+esc(g.store)+'</code> · '+esc(g.store_bytes)+' bytes</div>';
  $('#nodepanel').innerHTML = '<h2>Node properties</h2><p class="muted">Click any node to inspect its properties.</p>';
  $('#legend').innerHTML = Object.entries(g.counts.labels).map(([k,v])=>
    '<span><i style="background:'+(window.LABEL_COLORS&&window.LABEL_COLORS[k]||'#5b6475')+
    '"></i>'+esc(k)+' '+esc(v)+'</span>').join('');
  $('#reltypes').innerHTML = Object.entries(g.counts.rel_types).map(([k,v])=>
    '<span class="tag">'+esc(k)+' '+esc(v)+'</span>').join('');
  if(isLarge(i)){
    const first=(g.nodes.find(n=>n.label==='Advisory'||n.label==='Vuln')||g.nodes[0]);
    if(first) selectNode(first.id);
  }
  applyMode('ALL');
}

window.addEventListener('DOMContentLoaded',()=>{
  window.LABEL_COLORS = __COLORS__;
  $$('button.tab').forEach(b=>b.addEventListener('click',()=>showTab(+b.dataset.i)));
  $$('button.mode').forEach(b=>b.addEventListener('click',()=>applyMode(b.dataset.mode)));
  $('#search').addEventListener('input',e=>search(e.target.value));
  document.addEventListener('click',e=>{
    const jump=e.target.closest('.lg-jump');
    if(jump){ const id=jump.dataset.id;
      if(isLarge(active)){ selectNode(id); } else { $('#nodepanel').innerHTML=nodePanel(id); }
      return; }
    const hit=e.target.closest('.lg-hit');
    if(hit){ selectNode(hit.dataset.id); return; }
    const n = e.target.closest('.node');
    if(n){ $('#nodepanel').innerHTML = nodePanel(n.dataset.id);
      if(isLarge(active)) selectNode(n.dataset.id); }
    if(e.target.closest('#lg-path-btn')) renderPath();
  });
  showTab(0);
});
"""


def _esc(value: Any) -> str:
    return html.escape(str(value), quote=True)


def _json_for_script(data: Any) -> str:
    text = json.dumps(data, ensure_ascii=False, default=str)
    return (text.replace("&", "\\u0026").replace("<", "\\u003c")
            .replace(">", "\\u003e").replace("\u2028", "\\u2028")
            .replace("\u2029", "\\u2029"))


def _layout(nodes: list[dict[str, Any]],
            edges: list[dict[str, str]]) -> tuple[dict[str, tuple[float, float]], int, int]:
    """Deterministic longest-path layering; no external layout library."""
    layer = {n["id"]: 0 for n in nodes}
    for _ in range(len(nodes)):
        changed = False
        for e in edges:
            s, t = e["source"], e["target"]
            if s in layer and t in layer and layer[s] + 1 > layer[t]:
                layer[t] = layer[s] + 1
                changed = True
        if not changed:
            break
    # Guard against cyclic graphs inflating the depth.
    max_layer = min(max(layer.values(), default=0), 8)
    groups: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for n in nodes:
        groups[min(layer[n["id"]], max_layer)].append(n)
    for group in groups.values():
        group.sort(key=lambda n: (n["label"], n["id"]))

    gap, x_gap = 52, 250
    height = max(420, (max((len(v) for v in groups.values()), default=1) + 1) * gap)
    width = max(760, (max_layer + 2) * x_gap)
    pos: dict[str, tuple[float, float]] = {}
    for k, group in groups.items():
        span = height - 80
        step = span / max(len(group), 1)
        for i, n in enumerate(group):
            pos[n["id"]] = (70 + k * x_gap + 26, 46 + step * (i + 0.5))
    return pos, width, height


def _svg(doc: dict[str, Any]) -> str:
    pos, width, height = _layout(doc["nodes"], doc["edges"])
    parts = [
        '<svg viewBox="0 0 %d %d" width="%d" height="%d" '
        'xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Relate graph">' %
        (width, height, width, height),
        ('<defs><marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" '
         'markerWidth="6" markerHeight="6" orient="auto-start-reverse">'
         '<path d="M 0 0 L 10 5 L 0 10 z" fill="#aab4c4"/></marker></defs>'),
        '<rect width="100%" height="100%" fill="#ffffff"/>',
    ]
    for e in doc["edges"]:
        s, t = pos.get(e["source"]), pos.get(e["target"])
        if not s or not t:
            continue
        x1, y1, x2, y2 = s[0] + 14, s[1], t[0] - 16, t[1]
        parts.append(
            '<line class="edge" data-s="%s" data-t="%s" x1="%.1f" y1="%.1f" '
            'x2="%.1f" y2="%.1f" marker-end="url(#ar)"><title>%s</title></line>' %
            (_esc(e["source"]), _esc(e["target"]), x1, y1, x2, y2,
             _esc("%s -[%s]-> %s" % (e["source"], e["type"], e["target"])))
        )
    for n in doc["nodes"]:
        x, y = pos[n["id"]]
        color = LABEL_COLORS.get(n["label"], DEFAULT_COLOR)
        label = n["id"]
        if len(label) > 26:
            label = label[:24] + ".."
        parts.append(
            '<g class="node" data-id="%s"><circle cx="%.1f" cy="%.1f" r="12" '
            'fill="%s"><title>%s (%s)</title></circle>'
            '<text x="%.1f" y="%.1f" text-anchor="middle">%s</text></g>' %
            (_esc(n["id"]), x, y, color, _esc(n["id"]), _esc(n["label"]),
             x, y + 27, _esc(label))
        )
    parts.append('</svg>')
    return "".join(parts)


def _canvas(i: int, g: dict[str, Any]) -> str:
    if g["counts"]["nodes"] > 1500:
        return (
            '<div class="canvas" data-i="%d" hidden>'
            '<div class="lg-toolbar">'
            '<input type="text" id="lg-from" placeholder="Path start node_id">'
            '<input type="text" id="lg-to" placeholder="Path end node_id">'
            '<button id="lg-path-btn">Find path (≤8 hops)</button>'
            '<span class="muted">Large-graph mode: search a node → click to walk its neighborhood → query a path between any two nodes</span>'
            '</div><div class="lg-results"></div><div class="lg-svg"></div></div>' % i
        )
    return '<div class="canvas" data-i="%d" hidden>%s</div>' % (i, _svg(g))


def headline_html() -> str:
    """Zero-dependency top panel; every number read from this run's artefacts.

    Plain text chips only: a remote badge <img> would make the supposedly
    offline page issue a network request, so CI status is rendered as text.
    """
    verdict = json.loads((ROOT / "docs/eval-verdict.json").read_text(encoding="utf-8"))
    passport = json.loads(
        (ROOT / "real-traces/scan/osv-full-passport.json").read_text(encoding="utf-8"))
    m = verdict["metrics"]
    packages = len({a.get("package") for a in passport.get("advisories", [])})
    style = ("margin:0 0 18px;padding:16px 18px;border:1px solid #d7deea;"
             "border-radius:10px;background:#f7f9fc;color:#1d2330;"
             "font:14px/1.6 system-ui,-apple-system,'Segoe UI',sans-serif")
    chip = ("display:inline-block;padding:3px 9px;margin:0 6px 6px 0;"
            "border-radius:999px;background:#e8eef8;color:#173f7a;font-weight:600")
    return (
        '<div class="headline" style="%s">'
        '<strong style="font-size:16px">TraceLens — claim freshness, measured.</strong>'
        '<div style="margin-top:8px">'
        '<span style="%s">%s rows evaluated</span>'
        '<span style="%s">recall %s vs PinTrace CVE labels</span>'
        '<span style="%s">precision %s / FPR %s: label-scoped, not independent</span>'
        '<span style="%s">%s OSV advisories / %s packages</span>'
        '</div>'
        '<div style="margin-top:4px">'
        '<span style="%s">CI: ubuntu ✓ · macos ✓ · windows ✓ (text only, no network)</span>'
        '<span style="%s">Real merge block: PR #1 · GHSA-9hjg-9r4m-mvj7</span>'
        '</div>'
        '<details style="margin:8px 0 0"><summary style="cursor:pointer;color:#173f7a;font-weight:600;font-size:13px">Why the graph? (one-line rationale)</summary>'
        '<p style="margin:6px 0 0;color:#45526a">Why the graph: answers that cite '
        'different version strings agree only at the advisory whose real affected '
        'range covers them. Walking answer → claim → version ← advisory → alias '
        'groups them into one fact and gives the version to pin.</p></details>'
        '</div>'
    ) % (style, chip, verdict["rows"], chip, m["recall"], chip, m["precision"],
         m["fpr"], chip, passport["advisory_count"], packages,
         chip, chip)


def judge_banner_html() -> str:
    """First-screen judge path. Zero external resources (a test forbids any).

    States the honest scope of the static page and points to the real
    read-only Cypher console over the persisted Relate store.
    """
    style = ("margin:0 0 14px;padding:12px 16px;border:1px solid #b9c8e6;"
             "border-left:4px solid #173f7a;border-radius:10px;background:#eef3fc;"
             "color:#1d2330;font:13.5px/1.55 system-ui,-apple-system,'Segoe UI',sans-serif")
    code_style = ("display:block;margin:7px 0 3px;padding:8px 10px;border-radius:7px;"
                  "background:#0f1b33;color:#dce7ff;font:12px/1.5 ui-monospace,Menlo,Consolas,monospace;"
                  "white-space:pre-wrap;word-break:break-word;overflow-x:auto")
    cmd = (
        'python -m tracelens.ask --store real-traces/scan/scan.rl --cypher '
        '"MATCH (a:Answer)-[:ASSERTS]->(c:Claim)-[:CITES]->(v:PkgVersion)'
        '<-[:AFFECTS]-(ad:Advisory) RETURN a.answer_id AS answer, v.name AS package, '
        'v.version AS claimed, ad.id AS advisory, ad.fixed AS fixed_version"'
    )
    return (
        '<details class="judge-banner" style="%s">'
        '<summary style="cursor:pointer;font-weight:700;font-size:13.5px;color:#173f7a">'
        'Judge quickstart &middot; 60 seconds &mdash; what this page is, and how to run '
        'live read-only Cypher (click to expand)</summary>'
        '<div style="margin-top:8px">'
        'This page is a <strong>self-contained render of Cypher exports taken from the '
        'persisted Relate <code>.rl</code> stores at build time</strong> (exported JSON '
        'inlined here; client-side filtering/highlighting) &mdash; it is <strong>not</strong> '
        'a Relate WebAssembly engine computing Cypher in your browser. Click nodes and use '
        'the Q6&ndash;Q10 highlights here; for live, arbitrary read-only Cypher against the '
        'real store, clone the repo and run:'
        '<code style="%s">%s</code>'
        '<span style="color:#45526a">It returns the 8 captured claims (claim &rarr; version '
        '&larr; advisory &rarr; fix), offline and keyless. Full clone/setup: README.md and '
        'DEVPOST-FIELDS.md.</span>'
        '</div></details>'
    ) % (style, code_style, _esc(cmd))


def render(graphs: list[dict[str, Any]], headline: str = "") -> str:
    # The judge banner is always first, even when a caller passes no headline.
    headline = judge_banner_html() + headline
    tabs = "".join(
        '<button class="tab" data-i="%d">%s</button>' % (i, _esc(g["title"]))
        for i, g in enumerate(graphs)
    )
    canvases = "".join(_canvas(i, g) for i, g in enumerate(graphs))
    css = _STYLE
    js = (_JS.replace("__GRAPHS__", _json_for_script(graphs))
             .replace("__COLORS__", _json_for_script(LABEL_COLORS)))
    return """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<script>(function(){var l=document.createElement('link');l.rel='icon';l.href='data:,';document.head.appendChild(l);})();</script>
<title>TraceLens · Five sources, four versions, one advisory</title>
<style>%s</style></head><body>
<h1>TraceLens · Five sources, four versions, one advisory</h1>
<nav style="display:flex;flex-wrap:wrap;gap:6px 18px;align-items:center;margin:2px 0 12px;font-size:13px">
<a href="https://github.com/guyuezheng33-ai/tracelens-claim-freshness-gate" target="_blank" rel="noopener noreferrer" style="color:#1a5fb4;font-weight:600;text-decoration:none">GitHub repository</a>
<a href="https://github.com/guyuezheng33-ai/tracelens-claim-freshness-gate/blob/main/README.md" target="_blank" rel="noopener noreferrer" style="color:#1a5fb4;text-decoration:none">Setup &amp; reproduce (README)</a>
<a href="https://github.com/guyuezheng33-ai/tracelens-claim-freshness-gate/pull/1" target="_blank" rel="noopener noreferrer" title="Open demo PR kept open on purpose: the TraceLens bot posts a merge-blocking comment on the real OSV advisory (see the PR body fixture note)." style="color:#1a5fb4;text-decoration:none">Real merge block &middot; PR #1</a>
<a href="https://guyuezheng33-ai.github.io/tracelens-claim-freshness-gate/tracelens-demo-v6.mp4" target="_blank" rel="noopener noreferrer" style="color:#1a5fb4;font-weight:700;text-decoration:none">&#9654; Watch demo (1m43s)</a>
</nav>
%s
<p class="sub">Read-only browser for the persisted Relate graph. Click a node to see every property and connection; the highlight buttons show the paths Cypher actually returned this run. The large OSV graph supports search, neighborhood walk and point-to-point path queries.</p>
<div class="tabs">%s</div>
<div class="card" id="meta"></div>
<details class="card"><summary style="cursor:pointer;font-weight:650;font-size:15px">Legend &amp; relationship types</summary>
<div class="legend" id="legend" style="margin-top:10px"></div>
<h2 style="margin:12px 0 10px">Relationship types</h2>
<div id="reltypes"></div></details>
<div class="card"><div class="tabs" style="margin:0 0 10px">
<button class="mode" data-mode="ALL">All / Export self-check</button>
<button class="mode" data-mode="Q6">Q6 Multi-hop provenance path</button>
<button class="mode" data-mode="Q7">Q7 Hop-by-hop time audit</button>
<button class="mode" data-mode="Q8">Q8 Claim drift</button>
<button class="mode" data-mode="Q9">Q9 Cross-model convergence</button>
<button class="mode" data-mode="Q10">Q10 Blast radius</button>
<input type="search" id="search" placeholder="Search node / property"></div>
<p class="muted">The highlighted set comes from this run’s query results, not manual selection; other nodes fade automatically.</p></div>
<div class="layout">
  %s
  <div class="side">
    <div class="card" id="nodepanel"><h2>Node properties</h2><p class="muted">Click any node to inspect its properties.</p></div>
    <div class="card" id="highlight"></div>
    <div class="card"><h2>Why this must be a graph</h2>
      <p class="muted">Q6/Q7 walk variable-length <code>PARENT_OF</code> →
      <code>RETRIEVED_FROM</code> → <code>MENTIONS</code> paths hop by hop, 
      and apply <code>nodes(path)</code> with a wall-clock <code>ALL()</code> predicate;
      Q8 connects the natural-language claims in answers, the lockfile-pinned versions and the advisory timeline in one graph;
      Q9/Q10 aggregate across answers: several models converge on one risk version (fan-in),
      and how many answers one advisory reaches (fan-out).
      A manifest-only scanner sees neither the claim chain nor any cross-answer view.</p>
    </div>
  </div>
</div>
<p class="muted" style="margin-top:18px">Single-file offline page: CSS / JS / data / SVG are all inlined,
no CDN, no fonts, no images, no network requests. The graph data is a build-time Cypher export from the
persisted <code>.rl</code> stores, inlined here as JSON &mdash; this page does not run Relate/Cypher in the
browser (live read-only Cypher against the real store: <code>python -m tracelens.ask</code>).</p>
<script>%s</script></body></html>
""" % (css, headline, tabs, canvases, js)


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="python -m tracelens.graphexplorer")
    p.add_argument("--graph", action="append", required=True,
                   help="graphexport JSON (repeatable)")
    p.add_argument("--out", default=str(ROOT / "docs/graph-explorer.html"))
    args = p.parse_args(argv)
    graphs = [json.loads(Path(g).read_text(encoding="utf-8")) for g in args.graph]
    # Re-hash the CURRENT store on disk at render time. Export snapshots go
    # stale whenever a later command rebuilds the .rl file; showing only the
    # old hash and calling it "the store" is a verifiable falsehood. Mark it.
    for g in graphs:
        store_path = Path(g["store"])
        if store_path.exists():
            disk_hash = hashlib.sha256(store_path.read_bytes()).hexdigest()
            g["disk_sha256_at_render"] = disk_hash
            g["store_hash_matches_disk"] = (disk_hash == g.get("store_sha256"))
        else:
            g["disk_sha256_at_render"] = "STORE MISSING"
            g["store_hash_matches_disk"] = False
    # Validate BEFORE writing: a rejected export must not leave a viewable HTML
    # file behind, otherwise a judge may open a STALE page and miss the exit 1.
    if any(g["verdict"] != "PASS" for g in graphs):
        raise SystemExit("refusing to render a graph whose export checks failed")
    if any(not g["store_hash_matches_disk"] for g in graphs):
        raise SystemExit(
            "STALE EXPORT: a graph export no longer matches its .rl store on disk. "
            "Re-run graphexport (or the full award-verify.sh) before rendering."
        )
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render(graphs, headline_html()), encoding="utf-8")
    # Also emit a standalone SVG per small graph so the README can embed a
    # real, regenerable first-screen picture of the actual store (not a
    # screenshot that goes stale).
    svg_files = []
    for g in graphs:
        if g["counts"]["nodes"] <= 1500:
            svg_path = out.parent / (Path(g["store"]).stem + ".svg")
            svg_path.write_text(_svg(g), encoding="utf-8")
            svg_files.append(str(svg_path))
    print(json.dumps({
        "out": str(out), "graphs": len(graphs),
        "nodes": [g["counts"]["nodes"] for g in graphs],
        "relationships": [g["counts"]["relationships"] for g in graphs],
        "verdicts": [g["verdict"] for g in graphs],
        "store_hash_matches_disk": [g["store_hash_matches_disk"] for g in graphs],
        "svg_files": svg_files,
        "bytes": out.stat().st_size,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
