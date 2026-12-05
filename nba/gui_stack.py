"""The short page for the stack build (Dec 2): three files and LineStar's (Dec 5), Build, Late swap, and
the exposure table, which is always on the page and is redone by each run.
Served at / while app.STACK_BUILD is on; the page as it was is at /old."""

INDEX_HTML = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>NBA Optimizer</title>
<style>
  :root{--bg:#0e1116;--panel:#171b22;--panel2:#1e232c;--line:#2a313c;--text:#e6e9ee;
    --muted:#9aa4b2;--accent:#4c8dff;--good:#39d98a;--warn:#e0a030;--bad:#ff6b6b}
  *{box-sizing:border-box}
  body{margin:0;background:var(--bg);color:var(--text);
    font:15px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
  #top{position:sticky;top:0;z-index:5;background:var(--panel);border-bottom:1px solid var(--line)}
  #rail{display:flex;flex-wrap:wrap}
  .slot{flex:1 1 200px;min-width:0;padding:10px 16px;border-right:1px solid var(--line);cursor:pointer}
  .slot:hover,.slot.over{background:var(--panel2)}
  .slot b{display:block;font-size:13px}
  .slot span{display:block;font-size:11.5px;color:var(--muted);white-space:nowrap;
    overflow:hidden;text-overflow:ellipsis}
  .slot.ok b{color:var(--good)} .slot.bad b,.slot.bad span{color:var(--bad)}
  .slot input{display:none}
  #contests{display:none;flex-wrap:wrap;gap:6px 22px;padding:9px 16px;border-top:1px solid var(--line);font-size:13px}
  #contests label{cursor:pointer;white-space:nowrap} #contests input{margin-right:6px;vertical-align:-1px}
  #contests .muted{font-size:12px}
  #bar{display:flex;flex-wrap:wrap;align-items:center;gap:10px;padding:10px 16px;
    border-top:1px solid var(--line)}
  button{font:inherit;font-size:14px;border-radius:8px;border:1px solid var(--line);
    background:var(--panel2);color:var(--text);padding:8px 14px;cursor:pointer}
  button.main{background:var(--accent);border-color:var(--accent);color:#fff;font-weight:600}
  button:disabled{opacity:.45;cursor:default}
  #line{font-size:13px;color:var(--muted);margin-left:6px;flex:1 1 260px}
  #line b{color:var(--text);font-weight:600}
  main{padding:14px 16px 40px;max-width:1100px}
  .warn{background:#3a2a12;border:1px solid #6b4a16;color:#f3c77a;border-radius:8px;
    padding:8px 12px;margin:0 0 8px;font-size:13.5px}
  .err{background:#3a1616;border-color:#7a2a2a;color:#ffb3b3}
  h2{font-size:14px;margin:16px 0 8px;color:var(--muted);font-weight:600;letter-spacing:.3px}
  #tabs{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:8px}
  #tabs button{font-size:12.5px;padding:5px 10px}
  #tabs button.on{border-color:var(--accent);color:#fff;background:#22304d}
  table{border-collapse:collapse;width:100%;font-size:13.5px}
  th,td{padding:5px 10px;border-bottom:1px solid var(--line);text-align:left;white-space:nowrap}
  th{color:var(--muted);font-weight:500;font-size:12px;position:sticky;top:0;background:var(--bg)}
  td.n,th.n{text-align:right;font-variant-numeric:tabular-nums}
  .barcell{width:34%} .bar{height:8px;border-radius:4px;background:var(--accent);min-width:1px}
  .up{color:var(--good)} .down{color:var(--bad)} .muted{color:var(--muted)}
  #moves div{font-size:14px;padding:3px 0}
  .spin{display:inline-block;width:12px;height:12px;border:2px solid #fff6;border-top-color:#fff;
    border-radius:50%;animation:s .7s linear infinite;margin-right:6px;vertical-align:-1px}
  @keyframes s{to{transform:rotate(360deg)}}
</style>
</head>
<body>
<div id="top">
  <div id="rail">
    <div class="slot" data-k="proj"><b>1 · Stokastic projections</b><span>drop or click (the newest one for late swap)</span><input type="file" accept=".csv"></div>
    <div class="slot" data-k="field"><b>2 · Stokastic lineup file</b><span>drop or click (the whole file)</span><input type="file" accept=".csv"></div>
    <div class="slot" data-k="dk"><b>3 · DK entries file</b><span>drop or click (the current export for late swap)</span><input type="file" accept=".csv"></div>
    <div class="slot" data-k="linestar"><b>4 · LineStar projections</b><span>drop or click (for the LineStar cuts; not needed for late swap)</span><input type="file" accept=".csv"></div>
  </div>
  <div id="contests"></div>
  <div id="bar">
    <button id="go" class="main" disabled>Build lineups</button>
    <button id="dl" style="display:none">&#8595; Upload file</button>
    <button id="ls" disabled>&#8635; Late swap</button>
    <button id="lsdl" style="display:none">&#8595; Late swap file</button>
    <div id="line"></div>
  </div>
</div>
<main>
  <div id="msgs"></div>
  <div id="moveswrap" style="display:none"><h2>LATE SWAP</h2><div id="moves"></div></div>
  <h2 id="exphead">EXPOSURE</h2>
  <div id="tabs"></div>
  <div id="exp"><div class="muted">Build, or run a late swap, and the exposure shows here.</div></div>
</main>
<script>
const $ = s => document.querySelector(s);
const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const files = {proj:null, field:null, dk:null, linestar:null}, fileNames = {};
let result = null, swapResult = null;
let views = [], before = null, tab = 0, expLabel = '';

let contests = [];
function ticked(){ return contests.filter(c => c.on).map(c => c.id); }
function drawContests(list){
  const was = {}; contests.forEach(c => { was[c.id] = c.on; });
  contests = (list || []).map(c => ({id:c.id, name:c.name, entries:c.entries, on: was[c.id] == null ? !!c.auto : was[c.id]}));
  const el = $('#contests');
  el.style.display = contests.length ? 'flex' : 'none';
  el.innerHTML = contests.map((c, i) => '<label><input type="checkbox" data-i="' + i + '"' + (c.on ? ' checked' : '') + '>'
    + esc(c.name) + ' <span class="muted">· ' + c.entries + '</span></label>').join('');
  el.querySelectorAll('input').forEach(b => b.addEventListener('change', () => { contests[+b.dataset.i].on = b.checked; ready(); }));
}
function ready(){
  $('#go').disabled = !(files.proj && files.field && files.dk && (!contests.length || ticked().length));
  $('#ls').disabled = !(files.proj && files.dk);
}
document.querySelectorAll('.slot').forEach(el => {
  const k = el.dataset.k, input = el.querySelector('input'), state = el.querySelector('span');
  const mark = (cls, text) => { el.className = 'slot ' + cls; state.textContent = text; state.title = text; };
  const read = f => {
    if(!f) return;
    state.textContent = 'reading ' + f.name + '…';
    const r = new FileReader();
    r.onload = async e => {
      const text = e.target.result;
      try {
        const res = await fetch('/api/check', {method:'POST', headers:{'Content-Type':'application/json'},
          body: JSON.stringify({kind:k, text:text})});
        const d = await res.json();
        if(d.ok){ files[k] = text; fileNames[k] = f.name; mark('ok', '✓ ' + f.name + ' — ' + d.msg); if(k === 'dk') drawContests(d.contests); }
        else { files[k] = null; if(k === 'dk') drawContests([]); mark('bad', '✗ ' + f.name + ' — ' + d.msg); }
      } catch(err){ files[k] = text; fileNames[k] = f.name; mark('ok', '✓ ' + f.name); }
      ready();
    };
    r.readAsText(f);
  };
  el.addEventListener('click', e => { if(e.target !== input) input.click(); });
  input.addEventListener('change', () => { read(input.files[0]); input.value = ''; });
  el.addEventListener('dragover', e => { e.preventDefault(); el.classList.add('over'); });
  el.addEventListener('dragleave', () => el.classList.remove('over'));
  el.addEventListener('drop', e => { e.preventDefault(); el.classList.remove('over'); read(e.dataTransfer.files[0]); });
});
window.addEventListener('dragover', e => e.preventDefault());
window.addEventListener('drop', e => e.preventDefault());

function msgs(list, error){
  let h = error ? '<div class="warn err"><b>' + esc(error) + '</b></div>' : '';
  (list || []).forEach(t => { h += '<div class="warn">' + esc(t) + '</div>'; });
  $('#msgs').innerHTML = h;
}
function drawExp(){
  $('#exphead').textContent = 'EXPOSURE' + (expLabel ? ' · ' + expLabel : '');
  $('#tabs').innerHTML = views.map((v, i) =>
    '<button data-i="' + i + '" class="' + (i === tab ? 'on' : '') + '">' + esc(v.label) + '</button>').join('');
  $('#tabs').querySelectorAll('button').forEach(b =>
    b.addEventListener('click', () => { tab = +b.dataset.i; drawExp(); }));
  const v = views[tab];
  if(!v){ return; }
  const was = {};
  if(before && before[tab]) before[tab].exposure.players.forEach(p => { was[p.name] = p.pct; });
  const rows = v.exposure.players.slice();
  if(before && before[tab]) before[tab].exposure.players.forEach(p => {
    if(!rows.some(r => r.name === p.name)) rows.push({name:p.name, team:p.team, n:0, pct:0, own:p.own});
  });
  let h = '<table><thead><tr><th>player</th><th>team</th><th class="n">lineups</th><th class="n">ours</th>'
        + '<th class="barcell"></th><th class="n">field</th>' + (before ? '<th class="n">before swap</th>' : '')
        + '</tr></thead><tbody>';
  rows.forEach(p => {
    const w = was[p.name] == null ? 0 : was[p.name], moved = before && Math.abs(w - p.pct) > 0.04;
    h += '<tr><td>' + esc(p.name) + '</td><td class="muted">' + esc(p.team) + '</td><td class="n">' + p.n
       + '</td><td class="n"><b>' + p.pct.toFixed(1) + '%</b></td><td class="barcell"><div class="bar" style="width:'
       + Math.min(100, p.pct) + '%"></div></td><td class="n muted">' + (p.own == null ? '' : p.own.toFixed(1) + '%') + '</td>'
       + (before ? '<td class="n ' + (moved ? (p.pct > w ? 'up' : 'down') : 'muted') + '">' + (moved ? w.toFixed(1) + '%' : '') + '</td>' : '')
       + '</tr>';
  });
  $('#exp').innerHTML = h + '</tbody></table>';
}
function busy(b, text){ b.disabled = true; b.dataset.t = b.innerHTML; b.innerHTML = '<span class="spin"></span>' + text; }
function idle(b){ b.innerHTML = b.dataset.t; ready(); }

$('#go').addEventListener('click', async () => {
  const b = $('#go'); busy(b, 'Building…'); $('#dl').style.display = 'none'; result = null;
  try {
    const res = await fetch('/api/build', {method:'POST', headers:{'Content-Type':'application/json'},
      body: JSON.stringify({proj: files.proj, field: files.field, dk: files.dk, linestar: files.linestar, options: contests.length ? {fileNames: fileNames, contests: ticked()} : {fileNames: fileNames}})});
    const d = await res.json(); result = d;
    if(d.error){ msgs((d.notes || []).filter(n => n.type === 'warn').map(n => n.text), d.error); $('#line').textContent = ''; }
    else {
      msgs(d.info.problems);
      const c = d.info.checks || [], core = c.find(x => x.indexOf('core ') === 0) || '';
      const games = c.find(x => / games$/.test(x)) || '', pile = c.find(x => /to pick from$/.test(x)) || '';
      const chop = c.find(x => /^(no chop|chop 4): /.test(x)) || '';
      const total = d.exposures && d.exposures[0] ? d.exposures[0].n : d.lineups.length;
      const last = c.find(x => /^last man: /.test(x)) || '';
      $('#line').innerHTML = (d.dkCsv ? '<b>' + total + ' entries built.</b> ' : '<b>No upload file.</b> ')
        + esc([games, core, last, pile, chop].filter(Boolean).join(' · '))
        + (d.notes || []).filter(n => /^Not filled/.test(n.text)).map(n => '<br>' + esc(n.text)).join('');
      views = d.exposures || []; before = null; tab = 0; expLabel = 'as built';
      $('#moveswrap').style.display = 'none';
      drawExp();
      if(d.dkCsv) $('#dl').style.display = '';
    }
  } catch(e){ msgs([], e.message); }
  idle(b);
});

$('#ls').addEventListener('click', async () => {
  const b = $('#ls'); busy(b, 'Checking…'); $('#lsdl').style.display = 'none'; swapResult = null;
  try {
    const res = await fetch('/api/lateswap', {method:'POST', headers:{'Content-Type':'application/json'},
      body: JSON.stringify({proj: files.proj, dk: files.dk, options: {}})});
    const r = await res.json(); swapResult = r;
    if(r.error){ msgs([], r.error); }
    else if(!r.stack){
      msgs([], 'These entries were not built on this page. Open /old for the late swap as it was.');
    } else {
      msgs((r.stuck || []).map(s => 'Entry ' + s.entryId + ' (' + s.contest + '): ' + s.why));
      $('#line').innerHTML = '<b>' + r.changed + ' of ' + r.entries + ' lineups change.</b> Ruled out: '
        + esc((r.ruledOut || []).join(', ') || 'nobody')
        + (r.notes || []).filter(n => /^Left alone/.test(n.text)).map(n => '<br>' + esc(n.text)).join('');
      let h = '';
      (r.moves || []).forEach(m => { h += '<div><span class="down">OUT</span> ' + esc(m.out)
        + ' &rarr; <span class="up">IN</span> ' + esc(m['in']) + ' <span class="muted">· ' + m.n
        + ' lineup' + (m.n === 1 ? '' : 's') + '</span></div>'; });
      $('#moves').innerHTML = h || '<div class="muted">Nobody in your lineups is ruled out. Nothing changes.</div>';
      $('#moveswrap').style.display = '';
      views = r.exposures || []; before = r.changed ? r.exposuresBefore : null;
      if(tab >= views.length) tab = 0;
      expLabel = 'after late swap';
      drawExp();
      if(r.changed) $('#lsdl').style.display = '';
    }
  } catch(e){ msgs([], e.message); }
  idle(b);
});

function save(text, name){
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([text], {type:'text/csv'})); a.download = name; a.click();
}
$('#dl').addEventListener('click', () => { if(result && result.dkCsv) save(result.dkCsv, 'DKEntries_NBA_upload.csv'); });
$('#lsdl').addEventListener('click', () => { if(swapResult && swapResult.dkCsv) save(swapResult.dkCsv, 'DKEntries_NBA_lateswap.csv'); });
</script>
</body>
</html>
"""
