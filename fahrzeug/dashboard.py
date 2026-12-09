"""Build a self contained HTML dashboard from the listing CSV.

The generated file inlines plotly.js, so it opens by double click, works
offline and can be sent to someone else.
"""

from __future__ import annotations

import json
from datetime import date, datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DEFAULT_PLOTLY = ROOT / "assets" / "plotly.min.js"
CDN = "https://cdn.plot.ly/plotly-2.35.2.min.js"

TEMPLATE = r"""<!doctype html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Gebrauchtwagen – Kilometer vs. Preis</title>
<style>
  :root{
    --bg:#f6f7f9; --card:#fff; --ink:#14181f; --muted:#667085; --line:#e3e6eb;
    --accent:#0b6e4f; --accent-soft:#e7f4ee; --warn:#8a5a00; --warn-bg:#fff6de;
    --shadow:0 1px 2px rgba(16,24,40,.06),0 1px 3px rgba(16,24,40,.1);
  }
  *{box-sizing:border-box}
  body{margin:0;background:var(--bg);color:var(--ink);
    font:15px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
  header{padding:28px 28px 8px;max-width:1560px;margin:0 auto}
  h1{font-size:26px;margin:0 0 4px;letter-spacing:-.02em}
  .sub{color:var(--muted);font-size:14px}
  main{max-width:1560px;margin:0 auto;padding:0 28px 64px}
  .banner{background:var(--warn-bg);color:var(--warn);border:1px solid #f0dfae;border-radius:10px;
    padding:10px 14px;font-size:13.5px;margin:16px 0 0}
  .panel{background:var(--card);border:1px solid var(--line);border-radius:14px;box-shadow:var(--shadow)}
  .filters{margin-top:18px;padding:16px 18px;display:grid;gap:14px;
    grid-template-columns:repeat(auto-fit,minmax(230px,1fr))}
  .field label{display:block;font-size:12px;text-transform:uppercase;letter-spacing:.05em;
    color:var(--muted);font-weight:600;margin-bottom:6px}
  .chips{display:flex;flex-wrap:wrap;gap:6px}
  .chip{display:inline-flex;align-items:center;gap:7px;border:1px solid var(--line);border-radius:999px;
    padding:5px 11px;font-size:13px;cursor:pointer;user-select:none;background:#fff;transition:.12s}
  .chip input{accent-color:var(--accent);margin:0}
  .chip:has(input:checked){border-color:var(--accent);background:var(--accent-soft);color:#08432f;font-weight:600}
  input[type=number]{width:100%;padding:7px 9px;border:1px solid var(--line);border-radius:8px;font:inherit;
    background:#fff;color:inherit}
  select{padding:7px 9px;border:1px solid var(--line);border-radius:8px;font:inherit;background:#fff;
    color:inherit;width:100%}
  .row2{display:grid;grid-template-columns:1fr 1fr;gap:8px}
  .toggles{display:flex;flex-wrap:wrap;gap:14px;align-items:center;font-size:13.5px;color:#344054}
  .toggles label{display:inline-flex;gap:7px;align-items:center;cursor:pointer}
  .toggles input{accent-color:var(--accent)}
  .source-switch{position:relative;display:flex;width:100%;max-width:260px;padding:3px;border:1px solid var(--line);
    border-radius:999px;background:#f2f4f7;user-select:none}
  .source-switch .thumb{position:absolute;top:3px;bottom:3px;left:3px;width:calc(50% - 3px);border-radius:999px;
    background:#fff;box-shadow:0 1px 2px rgba(16,24,40,.12);transition:transform .18s ease}
  .source-switch.online .thumb{transform:translateX(100%)}
  .source-switch .seg{position:relative;z-index:1;flex:1 1 0;border:0;background:transparent;padding:6px 10px;
    border-radius:999px;font:inherit;font-size:13px;font-weight:600;color:var(--muted);cursor:pointer;transition:color .12s}
  .source-switch .seg.active{color:var(--accent)}
  .source-switch .seg:focus-visible{outline:2px solid var(--accent);outline-offset:1px}
  .source-hint{font-size:12px;color:var(--muted);margin-top:6px}
  .btn{border:1px solid var(--line);background:#fff;border-radius:8px;padding:7px 12px;font:inherit;
    font-size:13px;cursor:pointer;color:#344054}
  .btn:hover{background:#f2f4f7}
  .kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px;margin:16px 0}
  .kpi{padding:14px 16px}
  .kpi .v{font-size:22px;font-weight:650;letter-spacing:-.02em;margin-top:2px}
  .kpi .l{font-size:11.5px;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);font-weight:600}
  .kpi .h{font-size:12px;color:var(--muted);margin-top:2px}
  h2{font-size:17px;margin:26px 0 10px;letter-spacing:-.01em}
  h2 .hint{font-weight:400;color:var(--muted);font-size:13px;margin-left:8px}
  .chart{padding:6px 6px 0}
  .facets{display:grid;grid-template-columns:repeat(auto-fit,minmax(430px,1fr));gap:12px}
  .histgrid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}
  @media (max-width:1100px){.histgrid{grid-template-columns:repeat(2,minmax(0,1fr))}}
  @media (max-width:720px){.histgrid{grid-template-columns:1fr}}
  .histcol{padding:12px 12px 8px}
  .histcol h3{font-size:14px;margin:0 0 6px;font-weight:650;color:var(--ink);
    display:flex;align-items:baseline;gap:8px;flex-wrap:wrap}
  .histcol h3 .sub{font-weight:400;font-size:11.5px;color:var(--muted)}
  .histname{display:flex;align-items:center;gap:7px;font-size:12px;font-weight:600;
    color:#475467;margin:10px 2px 0}
  .histname .dot{width:9px;height:9px;border-radius:50%;flex:0 0 auto}
  .histcell{height:190px}
  .facet{padding:10px 8px 0}
  .facet h3{font-size:13.5px;margin:2px 8px 0;font-weight:650}
  .facet .meta{font-size:12px;color:var(--muted);margin:0 8px 2px}
  table{width:100%;border-collapse:collapse;font-size:13.5px}
  th,td{text-align:left;padding:9px 12px;border-bottom:1px solid var(--line)}
  th{font-size:11.5px;text-transform:uppercase;letter-spacing:.05em;color:var(--muted);
    font-weight:600;cursor:pointer;white-space:nowrap;background:#fbfcfd;position:sticky;top:0}
  th.num,td.num{text-align:right;font-variant-numeric:tabular-nums}
  tbody tr:hover{background:#fafbfc}
  .tablewrap{max-height:520px;overflow:auto;border-radius:0 0 14px 14px}
  a{color:var(--accent);text-decoration:none}
  .spec-table{font-size:13px}
  .spec-table th{position:static;cursor:default;white-space:normal}
  .spec-table td{vertical-align:top}
  .spec-table td.model{font-weight:650;background:#fbfcfd;white-space:nowrap}
  .spec-table td.model .gen{display:block;font-weight:400;font-size:11.5px;color:var(--muted);margin-top:2px}
  .spec-table td.dim{white-space:nowrap;font-variant-numeric:tabular-nums}
  .spec-table td.cons{white-space:nowrap;font-variant-numeric:tabular-nums;text-align:right}
  .spec-table tr.group-start td{border-top:2px solid var(--line)}
  .spec-note{font-size:12px;color:var(--muted);margin:10px 2px 0;line-height:1.55}
  a:hover{text-decoration:underline}
  .tag{display:inline-block;font-size:11px;padding:1px 7px;border-radius:999px;background:#eef2f6;color:#475467;
    font-weight:600;white-space:nowrap}
  .tag.great{background:#e7f6ee;color:#067647}
  .tag.fair{background:#eef4ff;color:#1849a9}
  .tag.high{background:#fef0ef;color:#b42318}
  .empty{padding:40px;text-align:center;color:var(--muted)}
  footer{max-width:1560px;margin:0 auto;padding:0 28px 40px;color:var(--muted);font-size:12.5px}
  @media (max-width:640px){header,main,footer{padding-left:14px;padding-right:14px}}
</style>
</head>
<body>
<header>
  <h1>Gebrauchtwagen: Kilometerstand vs. Preis</h1>
  <div class="sub" id="subtitle">Lade Daten …</div>
  <div id="banner"></div>
</header>
<main>
  <section class="panel filters" id="filters"></section>
  <section class="kpis" id="kpis"></section>

  <h2>Alle Modelle<span class="hint">Punkt anklicken öffnet das Inserat</span></h2>
  <section class="panel chart"><div id="chartAll" style="height:430px"></div></section>

  <h2>Pro Modell<span class="hint">Farbe = Erstzulassung</span></h2>
  <section class="facets" id="facets"></section>

  <h2>Verteilungen je Modell<span class="hint">gleiche Achsen je Kennzahl</span></h2>
  <section class="histgrid" id="histograms"></section>

  <h2>Kennzahlen pro Modell</h2>
  <section class="panel" style="overflow:hidden">
    <table id="stats"><thead></thead><tbody></tbody></table>
  </section>

  <h2>Inserate<span class="hint" id="countHint"></span></h2>
  <section class="panel">
    <div class="tablewrap"><table id="listings"><thead></thead><tbody></tbody></table></div>
  </section>

  <h2>Technische Daten im Vergleich<span class="hint">Herstellerangaben, gerundet</span></h2>
  <!--__SPECS__-->
</main>
<footer id="footer"></footer>
<script>/*__PLOTLY__*/</script>
<script>
const ROWS = /*__ROWS__*/[];
const DEFAULTS = /*__DEFAULTS__*/{};
const TODAY = new Date('/*__TODAY__*/T00:00:00');
const DB_UPDATED = /*__UPDATED__*/null;
const BUILT_AT = /*__BUILT__*/null;
const PALETTE = ['#0b6e4f','#1d4ed8','#b45309','#9d174d','#0e7490','#5b21b6','#4d7c0f','#9a3412','#334155','#be123c'];
const CPAL = {'Guter Preis':'great','Fairer Preis':'fair','Erhöhter Preis':'high'};

const fmtWhen = iso => {
  if(!iso) return '–';
  const d = new Date(iso);
  return isNaN(d) ? '–' : d.toLocaleString('de-DE',{dateStyle:'medium',timeStyle:'short'});
};
const eur = n => (n==null||isNaN(n)) ? '–' : new Intl.NumberFormat('de-DE',{style:'currency',currency:'EUR',maximumFractionDigits:0}).format(n);
const num = n => (n==null||isNaN(n)) ? '–' : new Intl.NumberFormat('de-DE').format(n);
const dateShort = d => d==null ? '–' : (d.month ? String(d.month).padStart(2,'0')+'/'+d.year : String(d.year));
const median = a => { if(!a.length) return null; const s=[...a].sort((x,y)=>x-y); const i=Math.floor(s.length/2);
  return s.length%2 ? s[i] : (s[i-1]+s[i])/2; };
const pct = n => (n==null||isNaN(n)) ? '–' : n.toFixed(2).replace('.',',');
const signedEur = n => (n==null||isNaN(n)) ? '–' : (n<0?'−':'+')+eur(Math.abs(n));
const esc = s => String(s==null?'':s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));

const state = {
  models:new Set(), portals:new Set(), fuel:new Set(), seller:new Set(),
  seats:new Set(['7']), source:'online',
  yMin:null, yMax:null, priceMax:null, kmMax:null,
  logY:false, trend:true, noOutliers:false, hideDup:true, hideDamaged:true, sort:{key:'price_eur',dir:1}
};

function years(){ return [...new Set(ROWS.map(r=>r.ez_year).filter(v=>v!=null))].sort(); }
function ageYears(r){
  if(r.ez_year==null) return null;
  const m = r.ez_month ? r.ez_month-1 : 5;
  const d = new Date(r.ez_year, m, 15);
  return Math.max(0.2, (TODAY - d) / 31557600000);
}
function ols(points){
  const n = points.length; if(n < 4) return null;
  let sx=0, sy=0, sxx=0, sxy=0, syy=0;
  for(const [x,y] of points){ sx+=x; sy+=y; sxx+=x*x; sxy+=x*y; syy+=y*y; }
  const den = n*sxx - sx*sx; if(Math.abs(den) < 1e-9) return null;
  const slope = (n*sxy - sx*sy)/den;
  const intercept = (sy - slope*sx)/n;
  const ssTot = syy - sy*sy/n;
  const ssRes = points.reduce((acc,[x,y])=>acc+(y-(slope*x+intercept))**2, 0);
  const r2 = ssTot > 0 ? 1 - ssRes/ssTot : 0;
  return {slope, intercept, r2, n};
}
// Slope of a price-vs-km regression with one intercept per model. Working with
// within-model deviations keeps the different price levels from distorting the
// mileage effect and weights each model by the data it actually contributes.
function pooledSlope(rows){
  let sxx=0, sxy=0;
  for(const list of Object.values(groupBy(rows))){
    const pts = list.filter(r=>r.km!=null && r.price_eur!=null).map(r=>[r.km, r.price_eur]);
    if(pts.length < 2) continue;
    const mx = pts.reduce((s,p)=>s+p[0],0)/pts.length;
    const my = pts.reduce((s,p)=>s+p[1],0)/pts.length;
    for(const [x,y] of pts){ const dx=x-mx; sxx += dx*dx; sxy += dx*(y-my); }
  }
  return sxx ? sxy/sxx : null;
}
function outliersRemoved(rows){
  const by = {};
  for(const r of rows){ (by[r.model_group] ||= []).push(r); }
  const out = [];
  for(const [model, list] of Object.entries(by)){
    const prices = list.map(r=>r.price_eur).filter(v=>v!=null).sort((a,b)=>a-b);
    if(prices.length < 8){ out.push(...list); continue; }
    const q = p => { const i=(prices.length-1)*p, lo=Math.floor(i), hi=Math.ceil(i);
      return prices[lo] + (prices[hi]-prices[lo])*(i-lo); };
    const iqr = q(.75)-q(.25);
    const lo = q(.25)-1.5*iqr, hi = q(.75)+1.5*iqr;
    for(const r of list){ if(r.price_eur==null || (r.price_eur>=lo && r.price_eur<=hi)) out.push(r); }
  }
  return out;
}
function matchesSource(r){
  const origins = r.origins || r.origin || '';
  return state.source==='lokal' ? origins.includes('manuell') : origins.includes('auto');
}
function sourceLabel(){
  return state.source==='lokal' ? 'lokal' : 'online';
}
function filtered(){
  let rows = ROWS.filter(r =>
    matchesSource(r) &&
    state.models.has(r.model_group) &&
    state.portals.has(r.portal) &&
    (!r.fuel || state.fuel.has(r.fuel)) &&
    ((Number(r.seats)===7 && state.seats.has('7')) ||
     (Number(r.seats)!==7 && state.seats.has('5'))) &&
    (r.seller_type==null || state.seller.has(r.seller_type)) &&
    (r.price_eur!=null && r.price_eur>0 && r.price_eur<=state.priceMax) &&
    (r.km!=null && r.km<=state.kmMax) &&
    (state.yMin==null || (r.ez_year!=null && r.ez_year>=state.yMin)) &&
    (state.yMax==null || (r.ez_year!=null && r.ez_year<=state.yMax))
  );
  if(state.noOutliers) rows = outliersRemoved(rows);
  if(state.hideDup) rows = rows.filter(r => !r.dup_of);
  if(state.hideDamaged) rows = rows.filter(r => r.condition !== 'Beschädigt');
  return rows;
}

function initFilters(){
  const models = [...new Set(ROWS.map(r=>r.model_group))].sort();
  const portals = [...new Set(ROWS.map(r=>r.portal))].sort();
  const fuels = [...new Set(ROWS.map(r=>r.fuel).filter(Boolean))].sort();
  const sellers = [...new Set(ROWS.map(r=>r.seller_type).filter(Boolean))];
  const ys = years();
  models.forEach(m=>state.models.add(m)); portals.forEach(p=>state.portals.add(p));
  fuels.forEach(f=>state.fuel.add(f));
  if(fuels.includes('Benzin')){ state.fuel.clear(); state.fuel.add('Benzin'); } sellers.forEach(s=>state.seller.add(s));
  state.yMin = DEFAULTS.year_min ?? ys[0];
  state.yMax = ys[ys.length-1];
  state.priceMax = DEFAULTS.price_max ?? (Math.ceil(Math.max(...ROWS.map(r=>r.price_eur||0))/1000)*1000 || 100000);
  state.kmMax = DEFAULTS.km_max ?? (Math.ceil(Math.max(...ROWS.map(r=>r.km||0))/5000)*5000 || 200000);

  const box = document.getElementById('filters');
  box.innerHTML = '';
  box.appendChild(field('Modell', chips(models, state.models, 'model')));
  box.appendChild(field('Portal', chips(portals, state.portals, 'portal')));
  box.appendChild(field('Kraftstoff', chips(fuels, state.fuel, 'fuel')));
  box.appendChild(field('Sitze', el('div',{},[
    seatChips(),
    el('div',{class:'source-hint'},['7-Sitzer = ausgeschrieben · 5-Sitzer = ohne 7-Sitzer-Angabe'])
  ])));
  box.appendChild(field('Verkäufer', chips(sellers, state.seller, 'seller')));
  box.appendChild(field('Erstzulassung', el('div',{class:'row2'},[
    select(ys, state.yMin, v=>{state.yMin=v; render();}, 'von'),
    select(ys, state.yMax, v=>{state.yMax=v; render();}, 'bis')
  ])));
  box.appendChild(field('Max. Preis (€)', numberInput(state.priceMax, 500, v=>{state.priceMax=v; render();})));
  box.appendChild(field('Max. km', numberInput(state.kmMax, 5000, v=>{state.kmMax=v; render();})));
  const tg = el('div',{class:'toggles'},[
    check('Dubletten ausblenden', state.hideDup, v=>{state.hideDup=v; render();}),
    check('Unfallwagen ausblenden', state.hideDamaged, v=>{state.hideDamaged=v; render();}),
    check('Trendlinie', state.trend, v=>{state.trend=v; render();}),
    check('Ausreißer ausblenden', state.noOutliers, v=>{state.noOutliers=v; render();}),
    check('Preisachse logarithmisch', state.logY, v=>{state.logY=v; render();}),
    el('button',{class:'btn', onclick:()=>{location.reload();}},['Zurücksetzen'])
  ]);
  box.appendChild(field('Darstellung', tg));
}
function field(label, node){ return el('div',{class:'field'},[el('label',{},[label]), node]); }
function chips(values, set, kind){
  const wrap = el('div',{class:'chips'});
  for(const v of values){
    const id = 'chk-'+kind+'-'+v.replace(/\W+/g,'_');
    const input = el('input',{type:'checkbox', checked:set.has(v), id});
    input.addEventListener('change', ()=>{ input.checked ? set.add(v) : set.delete(v); render(); });
    wrap.appendChild(el('label',{class:'chip', for:id},[input, document.createTextNode(v)]));
  }
  return wrap;
}
function seatChips(){
  const wrap = el('div',{class:'chips'});
  for(const [value,label] of [['7','7-Sitzer'],['5','5-Sitzer']]){
    const id = 'chk-seats-'+value;
    const input = el('input',{type:'checkbox', checked:state.seats.has(value), id});
    input.addEventListener('change', ()=>{ input.checked ? state.seats.add(value) : state.seats.delete(value); render(); });
    wrap.appendChild(el('label',{class:'chip', for:id},[input, document.createTextNode(label)]));
  }
  return wrap;
}
function sourceSwitch(){
  const wrap = el('div',{class:'source-switch'+(state.source==='online'?' online':''), role:'radiogroup', 'aria-label':'Datenquelle'},[
    el('div',{class:'thumb'})
  ]);
  for(const [value, label] of [['lokal','Lokal'],['online','Online']]){
    const btn = el('button',{type:'button', class:'seg'+(state.source===value?' active':''), role:'radio',
      'aria-checked': state.source===value ? 'true' : 'false'},[label]);
    btn.addEventListener('click', ()=>{
      if(state.source===value) return;
      state.source = value;
      wrap.classList.toggle('online', value==='online');
      wrap.querySelectorAll('.seg').forEach(b=>{
        const on = b.dataset.value===value;
        b.classList.toggle('active', on);
        b.setAttribute('aria-checked', on ? 'true' : 'false');
      });
      updateSourceHint();
      render();
    });
    btn.dataset.value = value;
    wrap.appendChild(btn);
  }
  return wrap;
}
function sourceHint(){
  const hint = el('div',{class:'source-hint', id:'sourceHint'});
  hint.textContent = state.source==='lokal' ? 'gespeicherte Seiten (MHTML)' : 'eigene Abrufe (HTML)';
  return hint;
}
function updateSourceHint(){
  const hint = document.getElementById('sourceHint');
  if(hint) hint.textContent = state.source==='lokal' ? 'gespeicherte Seiten (MHTML)' : 'eigene Abrufe (HTML)';
}
function select(values, current, onChange, placeholder){
  const s = el('select');
  for(const v of values){ const o = el('option',{value:v},[String(v)]); if(v===current) o.selected=true; s.appendChild(o); }
  s.addEventListener('change', ()=>onChange(parseInt(s.value,10)));
  return s;
}
function numberInput(value, step, onChange){
  const i = el('input',{type:'number', value, step, min:0});
  i.addEventListener('change', ()=>onChange(Number(i.value)||0));
  return i;
}
function check(label, checked, onChange){
  const i = el('input',{type:'checkbox', checked});
  i.addEventListener('change', ()=>onChange(i.checked));
  return el('label',{},[i, document.createTextNode(label)]);
}
function el(tag, props={}, children=[]){
  const node = document.createElement(tag);
  for(const [k,v] of Object.entries(props)){
    if(k.startsWith('on')) node.addEventListener(k.slice(2), v);
    else if(k==='class') node.className = v;
    else if(v===true) node.setAttribute(k,'');
    else if(v!==false && v!=null) node.setAttribute(k,v);
  }
  for(const c of children){ node.appendChild(typeof c==='string' ? document.createTextNode(c) : c); }
  return node;
}

function plotConfig(){
  return {displayModeBar:false, responsive:true, locale:'de'};
}
function baseLayout(yearsLabel){
  return {
    margin:{l:64,r:16,t:12,b:46},
    paper_bgcolor:'rgba(0,0,0,0)', plot_bgcolor:'rgba(0,0,0,0)',
    font:{family:'-apple-system, Segoe UI, Roboto, sans-serif', size:12, color:'#344054'},
    xaxis:{title:{text:'Kilometerstand',font:{size:12}}, gridcolor:'#eef1f4', zeroline:false,
      tickformat:',d', ticksuffix:' km', hoverformat:',d'},
    yaxis:{title:{text:'Preis',font:{size:12}}, gridcolor:'#eef1f4', zeroline:false,
      tickprefix:'', tickformat:',d', ticksuffix:' €', type: state.logY ? 'log' : 'linear'},
    hoverlabel:{bgcolor:'#14181f', font:{color:'#fff', size:12}, bordercolor:'#14181f'},
    showlegend:true, legend:{orientation:'h', y:-0.18, x:0, font:{size:11.5}},
    shapes:[], annotations:[]
  };
}
function hoverText(r){
  const bits = [];
  bits.push('<b>'+esc(r.model_group)+'</b> · '+esc(r.title||''));
  const line2 = [];
  if(r.ez_year) line2.push('EZ '+dateShort({year:r.ez_year,month:r.ez_month}));
  if(r.km!=null) line2.push(num(r.km)+' km');
  line2.push(eur(r.price_eur));
  bits.push(line2.join(' · '));
  const line3 = [];
  if(r.power_ps) line3.push(r.power_ps+' PS');
  if(r.fuel) line3.push(esc(r.fuel));
  if(r.seller_type) line3.push(esc(r.seller_type));
  if(line3.length) bits.push(line3.join(' · '));
  if(r.city) bits.push((r.zip? esc(r.zip)+' ':'')+esc(r.city));
  if(r.condition==='Beschädigt') bits.push('<b style="color:#ffb4ab">⚠ Beschädigt / Unfallfahrzeug</b>');
  return bits.join('<br>');
}
function markerTrace(rows, name, color){
  return {
    type:'scattergl', mode:'markers', name,
    x:rows.map(r=>r.km), y:rows.map(r=>r.price_eur),
    customdata:rows.map(r=>r.url||''),
    text:rows.map(hoverText),
    hovertemplate:'%{text}<extra></extra>',
    marker:{size:8, opacity:.72, color:color||'#0b6e4f', line:{width:0}},
    showlegend:name!=null
  };
}
function yearTrace(rows){
  return {
    type:'scattergl', mode:'markers', showlegend:false,
    x:rows.map(r=>r.km), y:rows.map(r=>r.price_eur),
    customdata:rows.map(r=>r.url||''),
    text:rows.map(hoverText),
    hovertemplate:'%{text}<extra></extra>',
    marker:{size:8, opacity:.8, color:rows.map(r=>r.ez_year),
      colorscale:[[0,'#fde68a'],[0.35,'#f59e0b'],[0.7,'#0e7490'],[1,'#0f172a']],
      cmin:Math.min(...rows.map(r=>r.ez_year).filter(v=>v!=null)),
      cmax:Math.max(...rows.map(r=>r.ez_year).filter(v=>v!=null)),
      colorbar:{thickness:8, len:.75, outlinewidth:0, tickfont:{size:10}, title:{text:'Baujahr',font:{size:10}}},
      line:{width:0}}
  };
}
function trendTraces(rows){
  const out = [];
  const groups = Object.entries(groupBy(rows)).sort((a,b)=>b[1].length-a[1].length);
  groups.forEach(([model, list], i)=>{
    const pts = list.filter(r=>r.km!=null && r.price_eur!=null).map(r=>[r.km, r.price_eur]);
    const fit = ols(pts); if(!fit) return;
    const xs = [0, Math.max(...pts.map(p=>p[0]))*1.05];
    out.push({
      type:'scatter', mode:'lines', showlegend:false, hoverinfo:'skip',
      x:xs, y:xs.map(x=>Math.max(0, fit.slope*x+fit.intercept)),
      line:{color:PALETTE[i%PALETTE.length], width:2, dash:'dash'}, opacity:.9
    });
  });
  return out;
}
function groupBy(rows){
  const g = {};
  for(const r of rows){ (g[r.model_group] ||= []).push(r); }
  return g;
}

function renderCombined(rows){
  const groups = Object.entries(groupBy(rows)).sort((a,b)=>b[1].length-a[1].length);
  const traces = groups.map(([model,list],i)=>markerTrace(list, model+' ('+list.length+')', PALETTE[i%PALETTE.length]));
  if(state.trend) traces.push(...trendTraces(rows));
  const layout = baseLayout();
  layout.legend.y = -0.22;
  Plotly.react('chartAll', traces, layout, plotConfig());
  const div = document.getElementById('chartAll');
  div.removeAllListeners && div.removeAllListeners('plotly_click');
  div.on('plotly_click', ev => {
    const url = ev.points && ev.points[0] && ev.points[0].customdata;
    if(url) window.open(url,'_blank','noopener');
  });
}

let facetKey = '';
function renderFacets(rows){
  const host = document.getElementById('facets');
  const groups = Object.entries(groupBy(rows)).sort((a,b)=>b[1].length-a[1].length);
  const modelColor = new Map(groups.map(([m],i)=>[m, PALETTE[i%PALETTE.length]]));
  const key = groups.map(g=>g[0]).join('|');
  if(key !== facetKey){
    facetKey = key;
    host.innerHTML = '';
    for(const [model, list] of groups){
      const id = 'facet-'+btoa(unescape(encodeURIComponent(model))).replace(/[^a-zA-Z0-9]/g,'');
      const box = el('div',{class:'panel facet'},[
        el('h3',{},[model]),
        el('div',{class:'meta', id:id+'-meta'}),
        el('div',{id, style:'height:330px'})
      ]);
      host.appendChild(box);
    }
  }
  for(const [model, list] of groups){
    const id = 'facet-'+btoa(unescape(encodeURIComponent(model))).replace(/[^a-zA-Z0-9]/g,'');
    const div = document.getElementById(id);
    if(!div) continue;
    const pts = list.filter(r=>r.km!=null && r.price_eur!=null && r.ez_year!=null);
    const fit = state.trend ? ols(pts.map(r=>[r.km,r.price_eur])) : null;
    const traces = [yearTrace(list)];
    if(fit){
      const xs = [0, Math.max(...pts.map(r=>r.km))*1.05];
      traces.push({type:'scatter',mode:'lines',showlegend:false,hoverinfo:'skip',
        x:xs,y:xs.map(x=>Math.max(0,fit.slope*x+fit.intercept)),
        line:{color:modelColor.get(model),width:1.8,dash:'dot'},opacity:.9});
    }
    const layout = baseLayout();
    layout.margin = {l:58,r:10,t:8,b:40};
    layout.showlegend = false;
    if(fit){
      layout.annotations.push({x:1,y:1,xref:'paper',yref:'paper',xanchor:'right',yanchor:'top',
        text:'≈ '+signedEur(fit.slope*10000)+' / 10.000 km', showarrow:false,
        font:{size:10.5,color:'#475467'}, bgcolor:'rgba(255,255,255,.85)', borderpad:3});
    }
    Plotly.react(id, traces, layout, plotConfig());
    const elMeta = document.getElementById(id+'-meta');
    if(elMeta) elMeta.textContent = list.length+' Inserate · Median '+eur(median(list.map(r=>r.price_eur))) +
      ' · Median '+num(Math.round(median(list.map(r=>r.km))))+' km';
    div.onplotly_click = null;
    div.removeAllListeners && div.removeAllListeners('plotly_click');
    div.on('plotly_click', ev => {
      const url = ev.points && ev.points[0] && ev.points[0].customdata;
      if(url) window.open(url,'_blank','noopener');
    });
  }
}

function histRange(groups, key, bin){
  let lo=null, hi=null;
  for(const [,list] of groups){
    for(const r of list){
      const v=r[key];
      if(v==null) continue;
      if(lo===null || v<lo) lo=v;
      if(hi===null || v>hi) hi=v;
    }
  }
  if(lo===null) return null;
  const start=Math.floor(lo/bin)*bin;
  const end=Math.floor(hi/bin)*bin+bin;
  let ymax=0;
  for(const [,list] of groups){
    const xs=list.map(r=>r[key]).filter(v=>v!=null);
    if(!xs.length) continue;
    const counts={};
    for(const v of xs){
      const i=Math.max(0, Math.floor((v-start)/bin));
      counts[i]=(counts[i]||0)+1;
    }
    for(const n of Object.values(counts)) ymax=Math.max(ymax, n/xs.length*100);
  }
  ymax=Math.max(10, Math.ceil(ymax/5)*5);
  return {start, end, ymax};
}
function histTrace(list, color, key, bin, range){
  return {
    type:'histogram',
    x:list.map(r=>r[key]).filter(v=>v!=null),
    marker:{color, line:{width:0}},
    opacity:.9,
    histnorm:'percent',
    xbins:{start:range.start, end:range.end, size:bin},
    hovertemplate:'%{y:.1f} %<extra></extra>',
    showlegend:false
  };
}
const HIST_CONFS = [
  {key:'price_eur', bin:1000, title:'Preis', fmt:{tickformat:',d', ticksuffix:' €'}, hover:',d'},
  {key:'km', bin:10000, title:'Kilometerstand', fmt:{tickformat:',d', ticksuffix:' km'}, hover:',d'},
  {key:'ez_year', bin:1, title:'Erstzulassung', fmt:{tickformat:'d', dtick:1}, hover:'d'}
];
const HIST_MODELS = [...new Set(ROWS.map(r=>r.model_group))].sort((a,b)=>a.localeCompare(b,'de'));
const HIST_INDEX = new Map(HIST_MODELS.map((m,i)=>[m,i]));
const HIST_COLOR = {};
HIST_MODELS.forEach((m,i)=>{ HIST_COLOR[m] = PALETTE[i%PALETTE.length]; });
let histBuilt = false;

function histCellId(model, key){
  const i = HIST_INDEX.has(model) ? HIST_INDEX.get(model) : -1;
  return 'histcell-'+key+'-'+i;
}
function histLayout(conf, range){
  const layout = baseLayout();
  layout.height = 190;
  layout.margin = {l:44,r:8,t:4,b:30};
  layout.bargap = .04;
  layout.showlegend = false;
  layout.xaxis = Object.assign({
    title:{text:''}, gridcolor:'#eef1f4', zeroline:false,
    hoverformat:conf.hover, range:[range.start, range.end]
  }, conf.fmt);
  layout.yaxis = {title:{text:''}, ticksuffix:' %', range:[0, range.ymax],
    gridcolor:'#eef1f4', zeroline:false,
    dtick: range.ymax<=20 ? 5 : (range.ymax<=50 ? 10 : 20)};
  return layout;
}
function buildHists(){
  const host = document.getElementById('histograms');
  host.innerHTML = '';
  for(const conf of HIST_CONFS){
    const col = el('div',{class:'panel histcol'});
    col.appendChild(el('h3',{},[conf.title, el('span',{class:'sub'},['Anteil je Modell in %'])]));
    for(const model of HIST_MODELS){
      col.appendChild(el('div',{class:'histitem', 'data-model':model},[
        el('div',{class:'histname'},[
          el('span',{class:'dot', style:'background:'+HIST_COLOR[model]}),
          document.createTextNode(model)
        ]),
        el('div',{class:'histcell', id:histCellId(model, conf.key)})
      ]));
    }
    host.appendChild(col);
  }
  host.appendChild(el('div',{class:'panel', id:'histEmpty',
    style:'padding:20px;grid-column:1/-1;display:none'},['Keine Daten in der Auswahl.']));
  histBuilt = true;
}
function renderHists(rows){
  if(!histBuilt) buildHists();
  const groups = Object.entries(groupBy(rows));
  const active = new Set(groups.map(g=>g[0]));
  document.querySelectorAll('#histograms .histcol').forEach(c=>{
    c.style.display = groups.length ? '' : 'none';
  });
  document.getElementById('histEmpty').style.display = groups.length ? 'none' : '';
  document.querySelectorAll('#histograms .histitem').forEach(item=>{
    item.style.display = active.has(item.dataset.model) ? '' : 'none';
  });
  if(!groups.length) return;
  for(const conf of HIST_CONFS){
    const range = histRange(groups, conf.key, conf.bin) || {start:0, end:conf.bin, ymax:10};
    for(const [model, list] of groups){
      const cell = document.getElementById(histCellId(model, conf.key));
      if(!cell) continue;
      const data = list.some(r=>r[conf.key]!=null)
        ? [histTrace(list, HIST_COLOR[model], conf.key, conf.bin, range)] : [];
      Plotly.react(cell, data, histLayout(conf, range), plotConfig());
    }
  }
}

function renderKpis(rows){
  const host = document.getElementById('kpis');
  const src = ROWS.filter(matchesSource);
  const prices = rows.map(r=>r.price_eur).filter(v=>v!=null);
  const kms = rows.map(r=>r.km).filter(v=>v!=null);
  const ys = rows.map(r=>r.ez_year).filter(v=>v!=null);
  const perYear = rows.map(r=>{ const a = ageYears(r); return a && r.km!=null ? r.km/a : null; }).filter(v=>v!=null);
  const fits = Object.values(groupBy(rows)).map(list=>ols(list.filter(r=>r.km!=null&&r.price_eur!=null).map(r=>[r.km,r.price_eur]))).filter(Boolean);
  const slope = pooledSlope(rows);
  const modelSlopes = fits.map(f=>f.slope*10000);
  const slopeHint = slope==null ? 'keine Trendlinie' :
    'je Modell bereinigt'+(modelSlopes.length>1
      ? ' · Spanne '+signedEur(Math.min(...modelSlopes))+' … '+signedEur(Math.max(...modelSlopes))
      : '');
  const dups = src.filter(r=>r.dup_of && !(state.hideDamaged && r.condition==='Beschädigt')).length;
  const damaged = src.filter(r=>r.condition==='Beschädigt' && !(state.hideDup && r.dup_of)).length;
  const hidden = [];
  if(state.hideDup && dups) hidden.push(dups+' Dubletten');
  if(state.hideDamaged && damaged) hidden.push(damaged+' Unfallwagen');
  const items = [
    ['Inserate', num(rows.length), hidden.length ? hidden.join(' · ')+' ausgeblendet' : 'in der aktuellen Auswahl'],
    ['Median Preis', eur(median(prices)), 'Preisspanne '+eur(Math.min(...prices))+' – '+eur(Math.max(...prices))],
    ['Median km', num(Math.round(median(kms))), 'Spanne '+num(Math.min(...kms))+' – '+num(Math.max(...kms))],
    ['Median Baujahr', median(ys)!=null ? String(Math.round(median(ys))) : '–', 'älter → günstiger'],
    ['km pro Jahr', num(Math.round(median(perYear))), 'Median der Fahrleistung'],
    ['Preisabschlag je 10.000 km', slope!=null ? signedEur(slope*10000) : '–', slopeHint]
  ];
  host.innerHTML = '';
  for(const [label, value, hint] of items){
    host.appendChild(el('div',{class:'panel kpi'},[
      el('div',{class:'l'},[label]), el('div',{class:'v'},[value]), el('div',{class:'h'},[hint])
    ]));
  }
}

function renderStats(rows){
  const table = document.getElementById('stats');
  const cols = [['Modell','model'],['n','n'],['Median Preis','price'],['Median km','km'],['Median Baujahr','year'],
    ['km/Jahr','kmy'],['Preisabschlag / 10.000 km','slope'],['R²','r2']];
  table.querySelector('thead').innerHTML = '<tr>'+cols.map(c=>
    '<th class="'+(c[0]==='Modell'?'':'num')+'">'+c[0]+'</th>').join('')+'</tr>';
  const body = table.querySelector('tbody');
  body.innerHTML = '';
  for(const [model, list] of Object.entries(groupBy(rows)).sort((a,b)=>b[1].length-a[1].length)){
    const fit = ols(list.filter(r=>r.km!=null&&r.price_eur!=null).map(r=>[r.km,r.price_eur]));
    const kmy = list.map(r=>{ const a=ageYears(r); return a&&r.km!=null ? r.km/a : null; }).filter(v=>v!=null);
    body.appendChild(el('tr',{},[
      el('td',{},[model]),
      el('td',{class:'num'},[num(list.length)]),
      el('td',{class:'num'},[eur(median(list.map(r=>r.price_eur)))]),
      el('td',{class:'num'},[num(Math.round(median(list.map(r=>r.km))))]),
      el('td',{class:'num'},[median(list.map(r=>r.ez_year))!=null?String(Math.round(median(list.map(r=>r.ez_year)))):'–']),
      el('td',{class:'num'},[num(Math.round(median(kmy)))]),
      el('td',{class:'num'},[fit?signedEur(fit.slope*10000):'–']),
      el('td',{class:'num'},[fit?pct(fit.r2):'–'])
    ]));
  }
  if(!body.children.length){
    body.innerHTML = '<tr><td colspan="8" class="empty">Keine Daten in der Auswahl.</td></tr>';
  }
}

function priceTag(label){
  if(!label) return el('span',{class:'tag'},['–']);
  return el('span',{class:'tag '+(CPAL[label]||'')},[label]);
}
function conditionTag(condition){
  if(!condition) return document.createTextNode('–');
  return el('span',{class:'tag '+(condition==='Beschädigt'?'high':'')},[condition]);
}
function originLabel(r){
  const o = r.origins || r.origin || '';
  if(o.includes('manuell') && o.includes('auto')) return 'lokal + online';
  if(o.includes('manuell')) return 'lokal';
  return 'online';
}
function renderListings(rows){
  const table = document.getElementById('listings');
  const cols = [['Modell','model_group'],['Fahrzeug','title'],['EZ','ez'],['km','km'],['Preis','price_eur'],
    ['PS','power_ps'],['Sitze','seats'],['Kraftstoff','fuel'],['Zustand','condition'],['Bewertung','price_label'],
    ['Anbieter','seller'],['Quelle','portal'],['Ort','city'],['','url']];
  const {key, dir} = state.sort;
  const sorted = [...rows].sort((a,b)=>{
    const av = a[key==='ez'?'ez_year':key], bv = b[key==='ez'?'ez_year':key];
    return (av==null?1:bv==null?-1:(av>bv?1:av<bv?-1:0))*dir;
  });
  table.querySelector('thead').innerHTML = '<tr>'+cols.map(c=>{
    const numeric = ['km','price_eur','power_ps','seats','ez'].includes(c[1]);
    return '<th class="'+(numeric?'num':'')+'" data-key="'+c[1]+'">'+c[0]+
      (state.sort.key===c[1] ? (dir>0?' ↑':' ↓') : '')+'</th>';
  }).join('')+'</tr>';
  table.querySelectorAll('th').forEach(th=>{
    th.addEventListener('click', ()=>{
      const k = th.dataset.key; if(!k) return;
      state.sort = {key:k, dir: state.sort.key===k ? -state.sort.dir : 1};
      renderListings(rows);
    });
  });
  const body = table.querySelector('tbody');
  body.innerHTML = '';
  for(const r of sorted){
    const source = el('span',{},[r.portal||'?']);
    source.appendChild(el('div',{style:'color:#667085;font-size:11.5px;margin-top:2px'},[originLabel(r)]));
    if(r.dup_portals){
      const others = r.dup_portals.split(',').filter(p=>p!==r.portal);
      source.appendChild(el('div',{class:'tag', style:'margin-top:3px'},
        [others.length ? 'auch: '+others.join(', ') : 'Doppel-Inserat']));
    }
    body.appendChild(el('tr',{},[
      el('td',{},[esc(r.model_group)]),
      el('td',{},[el('a',{href:r.url,target:'_blank',rel:'noopener'},[esc(r.title||'Inserat')]),
        r.subtitle ? el('div',{style:'color:#667085;font-size:12.5px'},[esc(r.subtitle)]) : document.createTextNode('')]),
      el('td',{class:'num'},[r.ez_year?dateShort({year:r.ez_year,month:r.ez_month}):'–']),
      el('td',{class:'num'},[num(r.km)]),
      el('td',{class:'num'},[eur(r.price_eur)]),
      el('td',{class:'num'},[r.power_ps?num(r.power_ps):'–']),
      el('td',{class:'num'},[r.seats?num(r.seats):'–']),
      el('td',{},[esc(r.fuel||'–')]),
      el('td',{},[conditionTag(r.condition)]),
      el('td',{},[priceTag(r.price_label)]),
      el('td',{},[esc(r.seller||'–')]),
      el('td',{},[source]),
      el('td',{},[(r.zip?r.zip+' ':'')+esc(r.city||'')]),
      el('td',{},[el('a',{href:r.url,target:'_blank',rel:'noopener'},['öffnen'])])
    ]));
  }
  if(!sorted.length) body.innerHTML = '<tr><td colspan="14" class="empty">Keine Inserate in der Auswahl.</td></tr>';
  const hint = document.getElementById('countHint');
  hint.textContent = sorted.length+' von '+ROWS.filter(matchesSource).length+' Inseraten';
}

function render(){
  const rows = filtered();
  document.getElementById('banner').innerHTML = '';
  renderKpis(rows); renderCombined(rows); renderFacets(rows); renderHists(rows); renderStats(rows); renderListings(rows);
  const srcTotal = ROWS.filter(matchesSource).length;
  document.getElementById('subtitle').textContent =
    rows.length+' Inserate in der Auswahl · '+srcTotal+' in dieser Quelle ('+ROWS.length+' gesamt) · '+
    'Datenbank: '+fmtWhen(DB_UPDATED)+' · '+sourceLabel()+' · Modelle: '+
    [...new Set(ROWS.map(r=>r.model_group))].join(', ');
  const foot = document.getElementById('footer');
  foot.textContent = 'Datenbank zuletzt aktualisiert: '+fmtWhen(DB_UPDATED)+
    ' · Ansicht erzeugt: '+fmtWhen(BUILT_AT)+
    ' · Offline-Datei: beim Öffnen werden keine neuen Daten geladen.';
}

initFilters();
render();
window.addEventListener('resize', ()=>{ Plotly.Plots.resize('chartAll');
  document.querySelectorAll('#histograms .histcell').forEach(d=>{
    if(d._fullLayout) try{Plotly.Plots.resize(d);}catch(e){}
  });
  document.querySelectorAll('#facets div[id^=facet-]').forEach(d=>{ try{Plotly.Plots.resize(d.id);}catch(e){} }); });
</script>
</body>
</html>
"""


# Reference data for the model comparison at the end of the dashboard.
# Dimensions are the facelift versions; consumption is the combined
# manufacturer figure (NEFZ/WLTP, rounded), dependent on tyres and equipment.
VEHICLE_SPECS = [
    {
        "model": "VW Touran",
        "generation": "5T (2015–2023), 5–7 Sitze",
        "size": "4.527 × 1.829 × 1.674",
        "wheelbase": "2.791",
        "row2": "ca. 1.500",
        "trunk": "137 / 743 / 1.857",
        "combos": [
            ("1.2 TSI", "6-Gang", "110 PS", "6,0–6,3"),
            ("1.0 TSI", "6-Gang", "116 PS", "5,9–6,4"),
            ("1.4 TSI", "6-Gang", "150 PS", "6,2–6,6"),
            ("1.4 TSI", "6-Gang DSG", "150 PS", "6,3–6,7"),
            ("1.5 TSI", "6-Gang", "150 PS", "6,3–6,6"),
            ("1.5 TSI", "7-Gang DSG", "150 PS", "6,4–6,8"),
            ("2.0 TDI", "6-Gang", "122 PS", "4,9–5,3"),
            ("2.0 TDI", "6-Gang", "150 PS", "5,0–5,4"),
            ("2.0 TDI", "7-Gang DSG", "150 PS", "5,2–5,9"),
            ("2.0 TDI", "7-Gang DSG", "190 PS", "5,7–6,1"),
        ],
    },
    {
        "model": "VW Sharan",
        "generation": "7N (2010–2022), 5–7 Sitze",
        "size": "4.854 × 1.904 × 1.720",
        "wheelbase": "2.920",
        "row2": "ca. 1.570",
        "trunk": "300 / 955 / 2.430",
        "combos": [
            ("1.4 TSI", "6-Gang", "150 PS", "7,0–7,4"),
            ("1.4 TSI", "6-Gang DSG", "150 PS", "7,2–7,6"),
            ("1.8 TSI", "6-Gang", "160 PS", "7,6–8,0"),
            ("1.8 TSI", "6-Gang DSG", "160 PS", "7,8–8,2"),
            ("2.0 TSI", "6-Gang DSG", "200 PS", "8,3–8,7"),
            ("2.0 TSI", "6-Gang DSG", "220 PS", "8,2–8,6"),
            ("2.0 TDI", "6-Gang", "115 PS", "5,2–5,6"),
            ("2.0 TDI", "6-Gang", "140 PS", "5,6–6,0"),
            ("2.0 TDI", "6-Gang", "150 PS", "5,4–5,8"),
            ("2.0 TDI", "6-Gang DSG", "150 PS", "5,7–6,1"),
            ("2.0 TDI", "6-Gang DSG", "177 PS", "6,0–6,4"),
            ("2.0 TDI", "6-Gang DSG", "184 PS", "6,1–6,5"),
        ],
    },
    {
        "model": "Seat Alhambra",
        "generation": "7N (2010–2020), 5–7 Sitze",
        "size": "4.854 × 1.904 × 1.720",
        "wheelbase": "2.920",
        "row2": "ca. 1.570",
        "trunk": "267 / 955 / 2.430",
        "combos": [
            ("1.4 TSI", "6-Gang", "150 PS", "7,0–7,4"),
            ("1.4 TSI", "6-Gang DSG", "150 PS", "7,2–7,6"),
            ("1.8 TSI", "6-Gang", "160 PS", "7,6–8,0"),
            ("1.8 TSI", "6-Gang DSG", "160 PS", "7,8–8,2"),
            ("2.0 TSI", "6-Gang DSG", "200 PS", "8,3–8,7"),
            ("2.0 TSI", "6-Gang DSG", "220 PS", "8,2–8,6"),
            ("2.0 TDI", "6-Gang", "115 PS", "5,2–5,6"),
            ("2.0 TDI", "6-Gang", "140 PS", "5,6–6,0"),
            ("2.0 TDI", "6-Gang", "150 PS", "5,4–5,8"),
            ("2.0 TDI", "6-Gang DSG", "150 PS", "5,7–6,1"),
            ("2.0 TDI", "6-Gang DSG", "177 PS", "6,0–6,4"),
            ("2.0 TDI", "6-Gang DSG", "184 PS", "6,1–6,5"),
        ],
    },
]


def _specs_html() -> str:
    """Render the static spec comparison table (no JS needed)."""
    from html import escape

    head = (
        "<tr><th>Modell</th><th>L × B × H (mm)</th><th>Radstand (mm)</th>"
        "<th>Breite 2. Reihe (ca., mm)</th><th>Kofferraum 7 / 5 / max (l)</th>"
        "<th>Motor</th><th>Getriebe</th><th>Leistung</th>"
        '<th style="text-align:right">Verbrauch komb. (l/100 km)</th></tr>'
    )
    body: list[str] = []
    for spec in VEHICLE_SPECS:
        combos = spec["combos"]
        span = len(combos)
        for i, (engine, gearbox, power, consumption) in enumerate(combos):
            cls = ' class="group-start"' if i == 0 else ""
            row = [f"<tr{cls}>"]
            if i == 0:
                model = (
                    f'<td class="model" rowspan="{span}">{escape(spec["model"])}'
                    f'<span class="gen">{escape(spec["generation"])}</span></td>'
                    f'<td class="dim" rowspan="{span}">{escape(spec["size"])}</td>'
                    f'<td class="dim" rowspan="{span}">{escape(spec["wheelbase"])}</td>'
                    f'<td class="dim" rowspan="{span}">{escape(spec["row2"])}</td>'
                    f'<td class="dim" rowspan="{span}">{escape(spec["trunk"])}</td>'
                )
                row.append(model)
            row.append(f"<td>{escape(engine)}</td><td>{escape(gearbox)}</td>"
                       f"<td>{escape(power)}</td>"
                       f'<td class="cons">{escape(consumption)}</td></tr>')
            body.append("".join(row))
    return (
        '<section class="panel" style="overflow:auto">'
        '<table class="spec-table"><thead>' + head + "</thead><tbody>"
        + "".join(body) + "</tbody></table></section>"
        '<p class="spec-note">Abmessungen und Kofferraumvolumen der jeweils letzten '
        "Baureihe; Kofferraum bei 7 Sitzen / umgelegter 3. Reihe (5 Sitze) / maximal. "
        "Verbrauch als kombinierter Herstellerwert (NEFZ bzw. WLTP, gerundet). "
        "Reale Verbräuche hängen von Beladung, Fahrprofil, Bereifung und Ausstattung ab. "
        "Die Innenbreite der 2. Reihe ist ein gerundeter Richtwert aus Vergleichstests."
        "</p>"
    )


def build(rows: list[dict], out: Path, plotly_js: Path | None = None,
          defaults: dict | None = None, locale_js: Path | None = None,
          db_updated: datetime | None = None) -> Path:
    plotly = ""
    if plotly_js and plotly_js.exists():
        plotly = plotly_js.read_text(encoding="utf-8", errors="replace")
    else:
        plotly = f'/* plotly missing, falling back to CDN */\nvar s=document.createElement("script");s.src="{CDN}";document.head.appendChild(s);'
    if locale_js and locale_js.exists():
        plotly += "\n" + locale_js.read_text(encoding="utf-8", errors="replace")

    payload = json.dumps(rows, ensure_ascii=False, default=str)
    updated = (db_updated or datetime.now()).replace(microsecond=0).isoformat()
    built = datetime.now().replace(microsecond=0).isoformat()
    html = (
        TEMPLATE.replace("/*__PLOTLY__*/", plotly)
        .replace("/*__ROWS__*/[]", payload)
        .replace("/*__DEFAULTS__*/{}", json.dumps(defaults or {}, ensure_ascii=False))
        .replace("/*__TODAY__*/", date.today().isoformat())
        .replace("/*__UPDATED__*/null", json.dumps(updated))
        .replace("/*__BUILT__*/null", json.dumps(built))
        .replace("<!--__SPECS__-->", _specs_html())
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    return out
