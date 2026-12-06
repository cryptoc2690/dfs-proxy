"""The single-page GUI served by nfl/app.py. Plain HTML/CSS/JS, no external
assets, so it works offline and needs no build step."""

INDEX_HTML = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>NFL Optimizer</title>
<style>
  :root{
    --bg:#0e1116; --panel:#171b22; --panel2:#1e232c; --line:#2a313c;
    --text:#e6e9ee; --muted:#9aa4b2; --accent:#4c8dff; --accent2:#ff8a3c;
    --good:#39d98a; --warn:#e0a030; --chip:#232935;
  }
  *{box-sizing:border-box}
  body{margin:0;background:var(--bg);color:var(--text);
    font:15px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
  header{padding:18px 24px;border-bottom:1px solid var(--line);display:flex;
    align-items:center;gap:12px}
  header h1{font-size:18px;margin:0;letter-spacing:.3px}
  header .ball{width:24px;height:14px;border-radius:50%/50%;
    background:linear-gradient(135deg,#8b5a2b,#c8843f);border:1px solid #e6d5b8}
  header .sub{color:var(--muted);font-size:13px;margin-left:auto}
  label{display:block;font-size:12.5px;color:var(--muted);margin:12px 0 5px}
  input[type=number],input[type=text],select,textarea{width:100%;
    background:var(--panel2);border:1px solid var(--line);color:var(--text);
    border-radius:8px;padding:8px 10px;font-size:14px;font-family:inherit}
  input:focus,select:focus,textarea:focus{outline:none;border-color:var(--accent)}
  textarea{resize:vertical;line-height:1.5;box-sizing:border-box}

  #filerail{display:flex;flex-wrap:wrap;border-bottom:1px solid var(--line);
    background:var(--panel)}
  .fslot{flex:1 1 220px;padding:11px 16px;border-right:1px solid var(--line);
    cursor:pointer;min-width:0;transition:.15s}
  .fslot b{display:block;font-size:12.5px;white-space:nowrap;overflow:hidden;
    text-overflow:ellipsis}
  .fslot .fstate{display:block;font-size:11px;color:var(--muted);
    white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
  .fslot:hover,.fslot.over{background:var(--panel2)}
  .fslot.loaded b{color:var(--good)}
  .fslot.req b{color:var(--accent2)}

  details#setwrap{border-bottom:1px solid var(--line);background:var(--panel)}
  details#setwrap>summary{cursor:pointer;padding:9px 22px;font-size:12.5px;
    color:var(--muted);list-style:none}
  details#setwrap>summary::-webkit-details-marker{display:none}
  details#setwrap>summary::before{content:"\2699  ";opacity:.7}
  details#setwrap>summary:hover{color:var(--text)}
  .setgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));
    gap:20px;padding:6px 22px 20px}
  .setgrid label:first-child{margin-top:0}
  .hint{font-size:11.5px;color:var(--muted);margin-top:5px;line-height:1.45}

  main{padding:18px 22px;max-width:1180px}
  button{background:var(--accent);color:#06101f;border:0;border-radius:9px;
    padding:11px 22px;font-size:14.5px;font-weight:650;cursor:pointer}
  button:disabled{opacity:.5;cursor:default}
  button.alt{background:var(--panel2);color:var(--text);border:1px solid var(--line)}
  .row{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-bottom:16px}
  .note{border-radius:9px;padding:9px 12px;margin-bottom:7px;font-size:13.5px;
    border:1px solid var(--line);background:var(--panel)}
  .note.good{border-color:#2c6b4a;background:#14251d;color:#a8e0c4}
  .note.warn{border-color:#7a5a1e;background:#26200f;color:#e8cf9a}
  .note.info{color:#b9c4d2}
  .cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));
    gap:10px;margin:14px 0}
  .card{background:var(--panel);border:1px solid var(--line);border-radius:10px;
    padding:11px 13px}
  .card b{display:block;font-size:19px;font-variant-numeric:tabular-nums}
  .card span{font-size:11.5px;color:var(--muted)}
  table{width:100%;border-collapse:collapse;font-size:13px;margin-top:6px}
  th{position:sticky;top:0;background:var(--panel2);text-align:left;padding:7px 8px;
    font-size:10.5px;letter-spacing:.06em;text-transform:uppercase;color:var(--muted);
    border-bottom:1px solid var(--line)}
  td{padding:5px 8px;border-bottom:1px solid var(--line);white-space:nowrap}
  td.num{text-align:right;font-variant-numeric:tabular-nums}
  tbody tr:hover td{background:var(--panel2)}
  .arm{font-size:10.5px;padding:1px 6px;border-radius:9px;border:1px solid var(--line)}
  .arm.mine{color:#7ec8ff;border-color:#2e5f8f}
  .arm.vendor{color:#c8a0e8;border-color:#5b3f7a}
  .cpt{color:var(--accent2);font-weight:650}
  .tblwrap{max-height:60vh;overflow:auto;border:1px solid var(--line);border-radius:9px}
  .exp{margin:14px 0 4px}
  .exp>summary{cursor:pointer;font-size:12.5px;color:var(--muted);padding:4px 0}
  .expwrap{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,2fr);
    gap:14px;margin-top:6px}
  @media (max-width:820px){.expwrap{grid-template-columns:minmax(0,1fr)}}
  .exptitle{font-size:11px;letter-spacing:.06em;text-transform:uppercase;
    color:var(--muted);margin-bottom:2px}
  .exp .tblwrap{max-height:46vh}
  td.num.up{color:#6ee7a0}
  td.num.down{color:#ff9f9f}
  /* Not on the sharp's sheet. Dotted underline rather than a colour swap so it
     reads as an annotation on the name and not as a score. */
  .offsheet{color:var(--accent2);border-bottom:1px dotted var(--accent2)}
  .offsheet::after{content:'*'}
  .coremark{font-weight:650}
  .spin{display:inline-block;width:13px;height:13px;margin-right:7px;
    border:2px solid rgba(255,255,255,.3);border-top-color:#06101f;border-radius:50%;
    animation:sp .7s linear infinite;vertical-align:-2px}
  @keyframes sp{to{transform:rotate(360deg)}}
  #welcome{color:var(--muted);font-size:14px;line-height:1.7;max-width:760px}
  .fslot.bad b{color:#e08080}
  .fslot.bad .fstate{color:#e08080}

  /* ---- type-ahead picker ---- */
  .pick{position:relative}
  .chips{display:flex;flex-wrap:wrap;gap:5px;margin-top:6px}
  .chip{background:var(--chip);border:1px solid var(--line);border-radius:14px;
    padding:2px 9px;font-size:12.5px;cursor:pointer;user-select:none}
  .chip:hover{border-color:#e08080;color:#e08080}
  .chip::after{content:" \00d7";color:var(--muted);font-size:11px}
  .chip.core{border-color:var(--accent2);color:#ffb27a}
  .menu{position:absolute;z-index:40;left:0;right:0;top:100%;margin-top:3px;
    background:var(--panel2);border:1px solid var(--line);border-radius:9px;
    max-height:230px;overflow:auto;display:none;box-shadow:0 8px 22px rgba(0,0,0,.5)}
  .menu.open{display:block}
  .menu div{padding:7px 10px;cursor:pointer;font-size:13px;display:flex;gap:8px}
  .menu div:hover,.menu div.sel{background:#2a3340}
  .menu .mt{color:var(--muted);font-size:11.5px;margin-left:auto;
    font-variant-numeric:tabular-nums}
  .picknote{font-size:11.5px;color:var(--muted);margin-top:5px}
  .sd-only,.cl-only,.oldset,.oldcl,.newcl{display:none}
  body.sd .sd-only,body.cl .cl-only{display:block}
  /* Main slate runs the new build (Nov 9) unless the fallback box is ticked;
     the old build's settings only show for showdown or the fallback. */
  body.sd .oldset,body.cl.old .oldset,body.cl.old .oldcl{display:block}
  body.cl:not(.old) .newcl{display:block}
  /* Caps and minimum lines: showdown, or a main slate on the Nov 24 build
     (the tick box, or a 3-4 game slate). The pile build does not use them. */
  .capbox,.prevonly{display:none}
  body.sd .capbox,body.cl.prev .capbox,body.cl.prev .prevonly{display:block}
  .note.check ul{margin:4px 0 0 18px;padding:0}
  .hint ol{margin:4px 0 4px 18px;padding:0}
  .note.check{border-color:#2e5f8f;background:#122033;color:#bcd6f5}
  .trio{display:flex;gap:6px}
  .trio input{text-align:right}
</style>
</head>
<body>
<header>
  <span class="ball"></span>
  <h1 id="title">NFL Optimizer</h1>
  <span class="sub" id="slate">drop your files below</span>
</header>

<div id="filerail">
  <div class="fslot req" id="s_proj"><b>1 · Stokastic projections</b>
    <span class="fstate">required — drop or click</span></div>
  <div class="fslot req" id="s_field"><b>2 · Stokastic lineups</b>
    <span class="fstate">required — drop or click</span></div>
  <div class="fslot req" id="s_dk"><b>3 · DK entries export</b>
    <span class="fstate">needed to upload — drop or click</span></div>
  <div class="fslot" id="s_ls"><b>4 · LineStar <span style="opacity:.6">(main: game totals)</span></b>
    <span class="fstate">pre-game export — drop or click</span></div>
</div>

<details id="setwrap">
  <summary>Settings — contests, pool, late scratches</summary>
  <div id="contestwrap" style="display:none;padding:12px 22px 4px">
    <label style="margin-top:0">Contests to fill <span class="muted">— only ticked
      contests are built and written to the upload file</span></label>
    <div id="contestlist"></div>
    <div class="picknote">Untick a contest you built by hand: it stays out of the
      upload file, so DK keeps it as entered. The lineup count is the biggest ticked
      contest. On a main slate every contest gets its own draw; on showdown each 20-max takes the next 20 of the ranking.</div>
  </div>
  <div class="setgrid">
    <div class="cl-only">
      <input id="oldbuild" type="checkbox" hidden>
      <div class="hint newcl" style="margin-top:0"><b>How a main slate (5+ games) is built</b>
        <ol>
          <li>Only your pool is used, plus every defense.</li>
          <li>Up to 15 of your QBs get lineups, from games with a total of 41.5+.</li>
          <li>Lineups are drawn around each QB: one to three of his pass catchers,
            a player from the other team about 60% of the time, never his own RB,
            a defense facing nobody in the lineup, the cap spent to within $400.</li>
          <li>A lineup is kept only if: the QB is from a top-five game · it has a
            $7,500+ player · a QB with one catcher also has someone from the other
            team · two could-be-breakers (your pool &times; Stokastic's 40 most used)
            · at most three players under 5% · at most one of the three most owned
            at $7,500+ · a could-be-breaker WR/TE in the QB's game.</li>
          <li>Drawing repeats until 100,000 lineups are kept.</li>
          <li>A 150-max gets 150 at random, each QB his share. A 20-max gets the
            20 highest projected of 8,000 random ones. Every contest its own draw.</li>
          <li>If a clear lead back the market likes (5%+ owned) is not on your sheet,
            20 of every 150 are lineups that hold him; the other 130 stay inside your
            pool. Nobody like that: all 150 are from your pool. A 20-max is not changed.</li>
        </ol>
        Caps and minimums are not used. A 3- or 4-game slate runs the Nov 24 build
        (every lineup leaves $500–1,500, picked by projection).</div>
      <label style="font-weight:normal;margin-top:6px"><input id="prevbuild" type="checkbox"
        style="width:auto"> Use the previous build (Nov 24: picked by projected points, 55% cap)</label>
    </div>
    <div class="oldset">
      <label>Lineups <span class="muted">— blank = read from the DK file</span></label>
      <input id="n" type="number" placeholder="auto" min="1" max="150">
      <label>How many are OURS (rest come from their pool)</label>
      <input id="split" type="number" placeholder="auto" min="0" max="150">
      <div class="hint">Blank = by contest type: showdown half ours, half Stokastic
        (and the 20-max blocks always ours). Both arms are tagged in the log.</div>
    </div>
    <div class="oldset">
      <label>Ownership lean — <span id="lv">+0.00</span>
        <span style="color:var(--muted)">(&minus; fade · + consensus)</span></label>
      <input id="lean" type="range" min="-100" max="100" value="0" style="width:100%">
      <div class="hint sd-only">Off by default. It used to sit at +0.35, on the
        vendor's simulation saying chalk wins showdown at matched projection.
        Four finished contests do not support it in either direction: ownership
        and the projection residual correlate at -0.08, and +0.35 / 0 / -0.35
        returned the same money inside seed noise. The lever still works — move
        it if your read says so — but nothing is steering it by default.</div>
      <div class="hint cl-only">Neutral by default. Ranking on win probability
        already fades chalk hard on a main slate all by itself — these lineups
        land near the field's 12th ownership percentile with this at zero — so
        there is nothing left for a negative lean to do. Move it if your read
        says otherwise.</div>
    </div>
    <div class="sd-only">
      <label>Max share on one captain — <span id="cv">28</span>%</label>
      <input id="ccap" type="range" min="10" max="60" value="28" style="width:100%">
      <div class="hint">The captain is the highest-dispersion call in the format.
        Their own field puts about a fifth of its captaincies on one player and
        uses only 24 captains across 9,000+ lineups.</div>
    </div>
    <div class="oldcl">
      <label>Stack shape — share of lineups at QB+3 / QB+2 / QB+1</label>
      <div class="trio">
        <input id="st3" type="number" value="30" min="0" max="100">
        <input id="st2" type="number" value="50" min="0" max="100">
        <input id="st1" type="number" value="20" min="0" max="100">
      </div>
      <label>Bring-back (a player from your QB's opponent) — <span id="bv">30</span>%</label>
      <input id="bb" type="range" min="0" max="60" value="30" style="width:100%">
      <div class="hint">Stacking is the main lever on a main slate: each extra
        pass-catcher with your QB is worth about +31% relative win probability at
        matched projection, and the field builds QB+3 under 5% of the time. But
        across 16 real contests QB+1 and QB+2 won 8 each and QB+3 none, so the
        default is 30/50/20 with a 30% bring-back (+$3.7 a slate on 7 rebuilt
        slates, better on 5). The QB's own RB never sits beside three of his
        receivers: that shape is 0.4% of the field and never reached the top
        0.1%.</div>
    </div>
    <div class="oldcl">
      <label>Max share on one QB — <span id="qv">35</span>%</label>
      <input id="qbcap" type="range" min="10" max="100" value="35" style="width:100%">
      <label>Max share on one defense — <span id="dv">30</span>%</label>
      <input id="dstcap" type="range" min="10" max="100" value="30" style="width:100%">
      <div class="hint">QB exposure IS stack exposure — the QB decides the whole
        correlation structure of the lineup — so it binds tighter than the
        player cap.</div>
    </div>
    <div class="oldcl">
      <label>Trial switches — off by default, not proven</label>
      <label style="font-weight:normal"><input id="ceilrank" type="checkbox">
        Rank on ceiling instead of win rate</label>
      <label style="font-weight:normal"><input id="gamefirst" type="checkbox">
        Game-first: favour QBs in the highest-total games</label>
      <div class="hint">The 10-26 rebuild on 7 main slates put these first and
        second of eleven ways to build: ceiling +$16 a slate (CI −4..+39, better
        on 3 of 7), game-first +$8 (CI +0.5..+19, 4 of 7). Neither is proven;
        both are re-tested at week 10. Game-first uses the LineStar file's
        Vegas totals when you load one, else projected game totals.</div>
    </div>
    <div class="oldset">
      <label>Contest size — max entries <span class="muted">— blank = from the contest name</span></label>
      <input id="cap" type="number" placeholder="auto">
      <label>How full it will get — <span id="fv">100</span>%</label>
      <input id="fillpct" type="range" min="10" max="100" value="100"
             style="width:100%">
      <div class="hint">Off the DK contest page. Assumed to fill, which these
        normally do — mark it down only when you are entering days early and
        expect it to stay short. Stokastic models just 50,000 opponents on
        showdown and 10,000 on a main slate, so without this number duplication
        is measured against a field several times too small.</div>
      <label>Min projection for a roster spot</label>
      <input id="minproj" type="number" value="2" step="0.5">
    </div>
    <div>
      <label>Your pool</label>
      <div class="pick">
        <input id="poolin" type="text" autocomplete="off" disabled
               placeholder="drop the projections file first">
        <div class="menu" id="poolmenu"></div>
      </div>
      <div class="chips" id="poolchips"></div>
      <div class="picknote" id="poolnote"></div>
      <div class="picknote">Paste the whole sheet at once — names separated by
        commas, or one per line. Anything that matches nobody is named back to
        you rather than dropped quietly. Main slate: every DST is always
        eligible.</div>
      <div class="oldset">
      <label>Players from outside the pool, per lineup</label>
      <select id="offpool">
        <option value="0" selected>0 — build only from the pool</option>
        <option value="1">1 — allow one</option>
        <option value="2">2 — allow two</option>
        <option value="none">No limit — the pool is only a shortlist</option>
      </select>
      <div class="picknote sd-only">Only applies if you picked a pool. A hard
        filter is defensible here because the whole showdown board is ~40
        players.</div>
      <div class="picknote cl-only">Only applies if you picked a pool. On a main
        slate a sheet that cannot cover all nine roster seats is treated as a
        shortlist instead of a filter, and the build says so.</div>
      </div>
    </div>
    <div>
      <label>Late scratches</label>
      <textarea id="remove" rows="3" spellcheck="false"
                placeholder="one name per line"></textarea>
      <div class="picknote">Taken off the board before anything is built.</div>
      <div class="prevonly">
      <label>Minimum lineups <span class="muted">(optional)</span></label>
      <textarea id="floors" rows="3" spellcheck="false"
                placeholder="Josh Allen 2"></textarea>
      <div class="picknote">Name and a number of lineups: at least that many, inside
        the normal ranges and caps. Not part of the tested build — leave it empty
        unless you mean it.</div>
      </div>
    </div>
    <div class="oldset">
      <label>Sharp's cores</label>
      <div class="pick">
        <input id="corein" type="text" autocomplete="off" disabled
               placeholder="drop the projections file first">
        <div class="menu" id="coremenu"></div>
      </div>
      <div class="chips" id="corechips"></div>
      <div class="picknote">Type a few letters, click or press Enter — or paste a
        comma-separated list. Cores count as in-pool automatically. Click a chip
        to remove it.</div>
    </div>
    <div class="capbox">
      <label>Cap individual players <span id="capwho" class="muted">— none set</span></label>
      <textarea id="capplayers" rows="4" spellcheck="false"
                placeholder="Frank Gore Jr. 10&#10;Josh Allen 40&#10;CPT Bijan Robinson 15"></textarea>
      <div class="picknote">One player and one percentage per line. Your number
        is the final word on that player — it overrides the board-wide exposure
        cap, and on a main slate the quarterback and defence caps too. Leave a
        player out and nothing changes for him. The build says which caps it
        applied and warns about any name it could not find. Showdown: start a
        line with CPT to cap him as captain only (CPT Bijan Robinson 15); he can
        still fill flex seats.</div>
    </div>
  </div>
</details>

<main>
  <div class="row">
    <button id="go" disabled>Build lineups</button>
    <button id="dl" class="alt" style="display:none">&#11015; Download DK file</button>
    <span id="status" style="color:var(--muted);font-size:13px"></span>
  </div>
  <div class="row" id="graderow" style="display:none">
    <button id="grade" class="alt">&#9201; Grade last night against results</button>
    <span style="color:var(--muted);font-size:12.5px">That LineStar file has
      actual scores in it — score your logged entries against them.</span>
  </div>
  <div id="welcome">
    <p><b>Main slate:</b> drop 1 (Stokastic projections), 2 (Stokastic lineups:
      the build needs it), 3 (your DK entries export, downloaded before lock)
      and 4 (LineStar pre-game, for the game totals). Type your pool and any late
      scratches in Settings, tick the contests, press build. It takes up to a minute.</p>
    <p><b>Showdown:</b> drop 1, 2 (Stokastic lineups — pull it in the same minute
      as the projections) and 3. Showdown builds exactly as before.</p>
    <p>Everything else comes from the files: the format, the contests and how many
      lineups. The box at the top of the results says what was applied.</p>
  </div>
  <div id="out"></div>
</main>

<script>
const $ = s => document.querySelector(s);
const files = {proj:null, field:null, dk:null, linestar:null};
const names = {};   // the dropped files' names, logged with the build
const slates = {proj:null, dk:null};   // teams per file, for the slate check
const okMsg = {};
let result = null, roster = [], fmt = 'showdown', fmtFromDk = false;

// Showdown and classic are different games, not two sizes of one, so the page
// has to say which it is reading. The DK entries export is authoritative — its
// roster columns literally spell out the format — and the projections file is
// the fallback, since a showdown board is one game and a main slate a dozen.
function setFmt(f, fromDk){
  if(fmtFromDk && !fromDk) return;        // never downgrade off the DK answer
  fmt = f; if(fromDk) fmtFromDk = true;
  document.body.classList.toggle('sd', f === 'showdown');
  document.body.classList.toggle('cl', f === 'classic');
  $('#title').textContent = f === 'showdown' ? 'NFL Showdown Optimizer'
                                             : 'NFL Main Slate Optimizer';
  // The ownership lean genuinely points opposite ways in the two formats, so
  // the default follows the format until the user touches the slider. Same
  // for the projection floor: a main-slate roster spot needs 3.0, showdown
  // 2.0, and sending the showdown value for both meant the page and the
  // command line built different main-slate lineups from the same files.
  if(!leanTouched){
    $('#lean').value = 0;        // both formats: see engine.OWN_LEAN
    $('#lean').dispatchEvent(new Event('input'));
  }
  if(!minTouched){
    $('#minproj').value = f === 'showdown' ? 2 : 3;
  }
}

// The browser must not navigate away when a file is dropped anywhere else.
['dragover','drop'].forEach(ev =>
  window.addEventListener(ev, e => e.preventDefault()));

function slot(key, el){
  const state = el.querySelector('.fstate');
  const empty = state.textContent;
  // A REAL input, in the DOM. A detached one built on the fly does not reliably
  // open the picker in Safari, which is why this slot appeared to do nothing.
  const input = document.createElement('input');
  input.type = 'file';
  input.accept = '.csv,text/csv,text/plain';
  input.style.display = 'none';
  el.appendChild(input);

  const mark = (cls, msg) => {
    el.classList.remove('loaded','req','bad');
    if(cls) el.classList.add(cls);
    state.textContent = msg;
    $('#go').disabled = !files.proj;
  };

  const read = f => {
    if(!f){ return; }
    state.textContent = 'reading ' + f.name + '…';
    const r = new FileReader();
    r.onerror = () => mark('bad', 'could not read that file');
    r.onload = async e => {
      const text = e.target.result;
      try {
        const res = await fetch('/api/check', {
          method:'POST', headers:{'Content-Type':'application/json'},
          body: JSON.stringify({kind:key, text:text})
        });
        const d = await res.json();
        if(d.ok){
          files[key] = text; names[key] = f.name;
          okMsg[key] = '✓ ' + f.name + ' — ' + d.msg;
          mark('loaded', okMsg[key]);
          if(d.format) setFmt(d.format, key === 'dk');
          if(key in slates){ slates[key] = d.teams || null; updPrev(); }
          if(key === 'dk') showContests(d.contests || []);
          crossCheck();
          if(key === 'linestar')
            $('#graderow').style.display = d.results ? '' : 'none';
          if(key === 'proj') loadRoster(text);
        } else {
          files[key] = null;
          if(key in slates) slates[key] = null;
          if(key === 'dk') showContests([]);
          mark('bad', '✗ ' + f.name + ' — ' + d.msg);
        }
      } catch(err){
        files[key] = text; names[key] = f.name;   // server unreachable: keep it anyway
        mark('loaded', '✓ ' + f.name);
      }
    };
    r.readAsText(f);
  };

  input.addEventListener('change', () => { read(input.files[0]); input.value=''; });
  el.addEventListener('click', e => { if(e.target !== input) input.click(); });
  ['dragenter','dragover'].forEach(ev => el.addEventListener(ev, e => {
    e.preventDefault(); e.stopPropagation(); el.classList.add('over');
  }));
  ['dragleave','dragend'].forEach(ev => el.addEventListener(ev, e => {
    e.preventDefault(); el.classList.remove('over');
  }));
  el.addEventListener('drop', e => {
    e.preventDefault(); e.stopPropagation(); el.classList.remove('over');
    const dt = e.dataTransfer;
    read(dt.files && dt.files[0]);
  });
  mark('req', empty);
  slotUi[key] = {mark};
}
const slotUi = {};
slot('proj', $('#s_proj'));
slot('field', $('#s_field'));
slot('dk', $('#s_dk'));
slot('linestar', $('#s_ls'));

// Projections and DK entries must be the same night. The server checks it too;
// saying it on the slot means you find out before pressing build.
function crossCheck(){
  const a = slates.proj, b = slates.dk;
  const miss = (a && b) ? b.filter(t => !a.includes(t)) : [];
  const bad = !!(a && b && b.length) && miss.length > 0.2 * b.length;
  ['proj','dk'].forEach(k => {
    if(!files[k] || !slotUi[k]) return;
    if(bad) slotUi[k].mark('bad', '✗ DIFFERENT SLATES — the DK file has '
        + miss.slice(0,8).join(', ') + ' with no projections. Replace the wrong one.');
    else slotUi[k].mark('loaded', okMsg[k]);
  });
}

// The DK file's contests as tick boxes. Ticked by default: 20 or more entries
// (the 150 and the 20-maxes); a single entry or a hand-built contest you tick
// yourself if you want it filled.
function showContests(list){
  const box = $('#contestlist');
  box.innerHTML = '';
  list.forEach(c => {
    const lab = document.createElement('label');
    lab.style.cssText = 'display:flex;gap:8px;align-items:center;margin:4px 0;font-weight:400;color:var(--text)';
    lab.innerHTML = '<input type="checkbox" class="ctbox" style="width:auto" value="'
      + esc(c.id) + '"' + (c.entries >= 20 ? ' checked' : '') + '> '
      + esc(c.name || c.id) + ' <span style="color:var(--muted)">— ' + c.entries
      + ' entr' + (c.entries === 1 ? 'y' : 'ies')
      + (c.size ? ' · size ' + c.size.toLocaleString() : '') + '</span>';
    box.appendChild(lab);
  });
  $('#contestwrap').style.display = list.length ? '' : 'none';
  if(list.length > 1) $('#setwrap').open = true;
}
function pickedContests(){
  const boxes = [...document.querySelectorAll('.ctbox')];
  return boxes.length ? boxes.filter(b => b.checked).map(b => b.value) : null;
}
// The Nov 24 build (and so the caps and minimum boxes) is in play when the box
// is ticked or the slate has 3-4 games (6 to 8 teams).
function updPrev(){
  const n = (slates.proj || []).length;
  document.body.classList.toggle('prev', $('#prevbuild').checked
    || (fmt === 'classic' && n >= 6 && n <= 8));
}
$('#prevbuild').addEventListener('change', updPrev);

// ---- type-ahead pickers, enabled once the slate is known ----
const sel = {pool:new Set(), core:new Set()};

async function loadRoster(text){
  try{
    const res = await fetch('/api/players', {
      method:'POST', headers:{'Content-Type':'application/json'},
      body: JSON.stringify({proj:text})
    });
    const d = await res.json();
    if(d.error) return;
    roster = d.players || [];
    if(d.format) setFmt(d.format, false);
    $('#slate').textContent = slateLabel(d.teams||[]);
    ['poolin','corein'].forEach(id => {
      const el = $('#'+id);
      el.disabled = false;
      el.placeholder = 'type a name — ' + roster.length + ' players';
    });
  }catch(e){ /* picker just stays disabled */ }
}

// The same folding the server does in normalize_name: accents, punctuation,
// case and the Jr/Sr/III suffixes. A pasted sheet says "Chris Godwin Jr." where
// the projections say "Chris Godwin", and matching has to survive that.
function norm(s){
  return (s || '').normalize('NFKD').replace(/[̀-ͯ]/g, '')
    .toLowerCase().replace(/[.'\-,]/g, '').replace(/\s+/g, ' ').trim()
    .replace(/\b(jr|sr|ii|iii|iv|v)\b/g, '').trim();
}

function picker(kind, inputId, menuId, chipsId){
  const input = $('#'+inputId), menu = $('#'+menuId), chips = $('#'+chipsId);
  let hits = [], cur = -1;

  const draw = () => {
    chips.innerHTML = [...sel[kind]].map(n =>
      '<span class="chip'+(kind==='core'?' core':'')+'" data-n="'+esc(n)+'">'
      + esc(n)+'</span>').join('');
    chips.querySelectorAll('.chip').forEach(c =>
      c.addEventListener('click', () => { sel[kind].delete(c.dataset.n); draw(); }));
    if(kind === 'pool'){
      // Show the arithmetic, not just the total. Adding a player as a core
      // removes his chip from this box and still counts him in the pool, so a
      // 60-name sheet with 3 cores shows 57 chips above the number 60 — which
      // reads as three names that failed to paste.
      const np = sel.pool.size, nc = sel.core.size, n = np + nc;
      $('#poolnote').textContent = n
        ? (nc ? n + ' player(s) in the pool — ' + np + ' here + ' + nc
                + ' core(s), which count as in-pool and show as chips below'
              : n + ' player(s) in the pool')
        : 'Leave empty to build from the whole slate.';
    }
  };

  const close = () => { menu.classList.remove('open'); cur = -1; };

  const show = () => {
    const q = input.value.trim().toLowerCase();
    if(!q){ close(); return; }
    // Rank a match on the start of a NAME above one buried mid-word, so "dr"
    // offers Drake before Rhamondre. Within a tier, higher projection first —
    // roster already arrives sorted that way.
    const score = p => {
      const n = p.name.toLowerCase();
      if(n.startsWith(q)) return 0;
      if(n.split(/[\s.'-]+/).some(w => w.startsWith(q))) return 1;
      return 2;
    };
    hits = roster
      .filter(p => p.name.toLowerCase().includes(q) && !sel[kind].has(p.name))
      .map((p,i) => [score(p), i, p])
      .sort((a,b) => a[0]-b[0] || a[1]-b[1])
      .slice(0, 8).map(x => x[2]);
    if(!hits.length){ close(); return; }
    menu.innerHTML = hits.map((p,i) =>
      '<div data-i="'+i+'"'+(i===cur?' class="sel"':'')+'>'
      + '<span>'+esc(p.name)+'</span>'
      + '<span class="mt">'+p.team+' '+p.pos+' · $'+p.salary.toLocaleString()
      + ' · '+p.proj.toFixed(1)+'</span></div>').join('');
    menu.classList.add('open');
    menu.querySelectorAll('div[data-i]').forEach(d =>
      d.addEventListener('mousedown', e => {
        e.preventDefault(); add(hits[+d.dataset.i]);
      }));
  };

  const add = p => {
    if(!p) return;
    sel[kind].add(p.name);
    if(kind === 'core') sel.pool.delete(p.name);   // a core is already in-pool
    input.value = ''; close(); draw();
    if(kind === 'core') pickers.pool.draw();
    input.focus();
  };

  // Paste a whole sheet at once. The sharp's list arrives as a screenshot from
  // Discord and gets retyped, so sixty names one chip at a time was the slowest
  // step in the whole build. Anything with a separator in it is treated as a
  // list; a single name still goes through the normal autocomplete.
  const paste = txt => {
    const parts = txt.split(/[,;\t\n\r]+/).map(s => s.trim()).filter(s => s.length > 1);
    if(parts.length < 2) return false;
    const hit = [], miss = [];
    parts.forEach(q => {
      const k = norm(q);
      if(!k) return;
      const p = roster.find(x => norm(x.name) === k)
             || roster.find(x => norm(x.name).startsWith(k));
      if(p) { sel[kind].add(p.name); if(kind === 'core') sel.pool.delete(p.name); hit.push(p.name); }
      else miss.push(q);
    });
    input.value = ''; close(); draw();
    if(kind === 'core') pickers.pool.draw();
    $('#status').textContent = 'Added ' + hit.length + ' to ' + kind
      + (miss.length ? ' — no match for: ' + miss.join(', ') : '');
    return true;
  };
  input.addEventListener('paste', e => {
    const txt = (e.clipboardData || window.clipboardData).getData('text') || '';
    if(paste(txt)) e.preventDefault();
  });

  input.addEventListener('input', () => { cur = -1; show(); });
  input.addEventListener('focus', show);
  input.addEventListener('blur', () => setTimeout(close, 120));
  input.addEventListener('keydown', e => {
    if(e.key === 'ArrowDown' || e.key === 'ArrowUp'){
      e.preventDefault();
      if(!hits.length) return;
      cur = (cur + (e.key === 'ArrowDown' ? 1 : hits.length - 1)) % hits.length;
      show();
    } else if(e.key === 'Enter'){
      e.preventDefault(); add(hits[cur >= 0 ? cur : 0]);
    } else if(e.key === 'Escape'){ close(); }
  });
  draw();
  return {draw};
}
const pickers = {};
pickers.pool = picker('pool', 'poolin', 'poolmenu', 'poolchips');
pickers.core = picker('core', 'corein', 'coremenu', 'corechips');

function slateLabel(teams){
  if(fmt === 'showdown') return teams.join(' @ ') + ' · showdown';
  return teams.length + ' teams · ' + Math.round(teams.length/2) + ' games · main slate';
}

let leanTouched = false, minTouched = false;
$('#minproj').addEventListener('change', () => { minTouched = true; });
$('#lean').addEventListener('input', e => {
  const v = e.target.value/100;
  $('#lv').textContent = (v>=0?'+':'') + v.toFixed(2);
});
$('#lean').addEventListener('change', () => { leanTouched = true; });
$('#ccap').addEventListener('input', e => { $('#cv').textContent = e.target.value; });
$('#qbcap').addEventListener('input', e => { $('#qv').textContent = e.target.value; });
$('#dstcap').addEventListener('input', e => { $('#dv').textContent = e.target.value; });
$('#bb').addEventListener('input', e => { $('#bv').textContent = e.target.value; });
$('#fillpct').addEventListener('input', e => { $('#fv').textContent = e.target.value; });

// Per-player caps: echo back what the server will read, and flag a line that is
// missing its percentage before the build spends two minutes ignoring it.
$('#capplayers').addEventListener('input', e => {
  const lines = e.target.value.split(/[\n;]+/).map(s => s.trim()).filter(Boolean);
  const good = [], bad = [];
  lines.forEach(l => (/^.*?[\s,:=]+\d{1,3}(\.\d+)?\s*%?$/.test(l) ? good : bad).push(l));
  $('#capwho').textContent = !lines.length ? '— none set'
    : '— ' + good.length + ' capped'
      + (bad.length ? ', ' + bad.length + ' line(s) need a percentage' : '');
  $('#capwho').style.color = bad.length ? 'var(--warn, #e0a030)' : '';
});
setFmt('showdown', false);

const num = (sel, d) => { const v = parseFloat($(sel).value); return isNaN(v) ? d : v; };

$('#go').addEventListener('click', async () => {
  const b = $('#go'); b.disabled = true;
  b.innerHTML = '<span class="spin"></span>Building…';
  $('#status').textContent = ''; $('#welcome').style.display='none';
  $('#out').innerHTML = ''; $('#dl').style.display='none';
  try {
    const res = await fetch('/api/build', {
      method:'POST', headers:{'Content-Type':'application/json'},
      body: JSON.stringify({
        proj: files.proj, field: files.field, dk: files.dk,
        linestar: files.linestar,
        options: {
          n: $('#n').value || 'auto', split: $('#split').value || 'auto',
          contests: pickedContests(),
          remove: $('#remove').value, floorPlayers: $('#floors').value,
          oldBuild: $('#oldbuild').checked,
          prevBuild: $('#prevbuild').checked,
          // Deliberately NOT sending the format. The server works it out from
          // the files and says which signal it used; the page's own guess only
          // decides which settings to show.
          ownLean: num('#lean',0)/100,
          captainCap: num('#ccap',28)/100,
          qbCap: num('#qbcap',35)/100,
          dstCap: num('#dstcap',30)/100,
          bringBack: num('#bb',30)/100,
          stackTargets: '3:'+num('#st3',30)+',2:'+num('#st2',50)+',1:'+num('#st1',20),
          minProj: num('#minproj', fmt === 'showdown' ? 2 : 3),
          fieldCap: num('#cap',0), fillPct: num('#fillpct',100),
          maxOffPool: $('#offpool').value,
          pool: [...sel.pool].join('\n'), cores: [...sel.core].join('\n'),
          capPlayers: $('#capplayers').value,
          ceilingRank: $('#ceilrank').checked ? 'on' : 'off',
          gameFirst: $('#gamefirst').checked ? 'on' : 'off',
          fileNames: names
        }
      })
    });
    const d = await res.json();
    result = d;
    render(d);
  } catch(e) {
    $('#out').innerHTML = '<div class="note warn">'+e.message+'</div>';
  }
  b.disabled = false; b.textContent = 'Build lineups';
});

$('#grade').addEventListener('click', async () => {
  const b = $('#grade'); b.disabled = true;
  b.innerHTML = '<span class="spin"></span>Scoring…';
  try {
    const res = await fetch('/api/grade', {
      method:'POST', headers:{'Content-Type':'application/json'},
      body: JSON.stringify({results: files.linestar})
    });
    renderGrade(await res.json());
  } catch(e) {
    $('#out').innerHTML = '<div class="note warn">'+e.message+'</div>';
  }
  b.disabled = false; b.innerHTML = '&#9201; Grade last night against results';
});

function renderGrade(g){
  if(g.error){ $('#out').innerHTML = '<div class="note warn">'+esc(g.error)+'</div>'; return; }
  const o = g.overall;
  let h = '<div class="note info">Scored <b>'+g.entries+'</b> logged entries from '
        + esc(String(g.slate)) + ' against actual results.</div>';
  h += '<div class="cards">'
    + card(o.best, 'your best entry') + card(o.median, 'your median')
    + card(o.mean, 'your mean') + card(g.entries, 'entries graded') + '</div>';
  const tbl = (title, obj, lbl) => {
    let t = '<div style="font-size:12.5px;color:var(--muted);margin:14px 0 4px">'
          + title + '</div><div class="tblwrap"><table><thead><tr><th>' + lbl
          + '</th><th class="num">n</th><th class="num">best</th>'
          + '<th class="num">median</th><th class="num">mean</th></tr></thead><tbody>';
    Object.entries(obj).sort((a,b) => b[1].best - a[1].best).forEach(([k,v]) => {
      t += '<tr><td>'+esc(k)+'</td><td class="num">'+v.n+'</td>'
        + '<td class="num">'+v.best.toFixed(1)+'</td>'
        + '<td class="num">'+v.median.toFixed(1)+'</td>'
        + '<td class="num">'+v.mean.toFixed(1)+'</td></tr>';
    });
    return t + '</tbody></table></div>';
  };
  h += tbl('Which half of the split did better — this is the A/B', g.by_arm, 'arm');
  h += tbl('Which shape did better on this slate', g.by_shape, 'shape');
  if(g.by_side && Object.keys(g.by_side).length > 1){
    h += tbl('Which side did better — your entries by the team they leaned on',
             g.by_side, 'side');
    const fs = g.field_sides;
    if(fs) h += '<div class="note info">Where the field was that night: '
      + esc(Object.entries(fs).map(([k,v]) => k+' '+v.toFixed(0)+'%').join(' · '))
      + '. Your set is held to an even split, so a side that keeps winning here '
      + 'while the field keeps sitting on the other one is the thing worth '
      + 'acting on — after several slates, not this one.</div>';
  }
  h += '<div class="note info" style="margin-top:14px"><b>One slate is not '
     + 'evidence.</b> Every construction rule in this tool came out of the '
     + "vendor's own simulation, which is a model of the field and not the "
     + 'field. Six to ten graded slates is what settles any of it — the '
     + 'numbers accumulate in the log on their own.</div>';
  if(g.unscored && g.unscored.length)
    h += '<div class="note warn">No score found for: '+esc(g.unscored.join(', '))+'</div>';
  $('#out').innerHTML = h;
  $('#welcome').style.display = 'none';
}

// Exposure, shown against the field's projected ownership. A share on its own
// says nothing — 40% is aggressive at 8% field and timid at 60% — so the gap
// is the column worth reading, and it is the one that is coloured.
function exposureHtml(e, n, sd){
  if(!e || !e.players || !e.players.length) return '';
  let h = '<details class="exp" open><summary>Exposure — who you are actually on</summary>';
  h += '<div class="expwrap">';
  h += '<div><div class="exptitle">Teams</div><div class="tblwrap"><table><thead><tr>'
     + '<th>team</th><th class="num">lineups</th><th class="num">share</th>'
     + '<th class="num">slots</th></tr></thead><tbody>';
  e.teams.forEach(t => {
    h += '<tr><td>'+esc(t.team)+'</td><td class="num">'+t.lineups+'</td>'
      + '<td class="num">'+t.pct.toFixed(0)+'%</td>'
      + '<td class="num">'+t.slots+'</td></tr>';
  });
  h += '</tbody></table></div></div>';
  h += '<div><div class="exptitle">Players — yours vs the field</div>'
     + '<div class="tblwrap"><table><thead><tr><th>player</th><th>pos</th>'
     + '<th>team</th><th class="num">yours</th><th class="num">field</th>'
     + '<th class="num">edge</th>'
     + (sd?'<th class="num">CPT yours</th><th class="num">CPT field</th>':'')
     + '</tr></thead><tbody>';
  e.players.forEach(p => {
    const cls = p.edge >= 10 ? 'up' : (p.edge <= -10 ? 'down' : '');
    const nm = p.off ? '<span class="offsheet" title="not on your sheet">'+esc(p.name)+'</span>'
             : p.core ? '<span class="coremark" title="core">'+esc(p.name)+'</span>'
             : esc(p.name);
    h += '<tr><td>'+nm+'</td><td>'+esc(p.pos)+'</td>'
      + '<td>'+esc(p.team)+'</td>'
      + '<td class="num">'+p.pct.toFixed(0)+'%</td>'
      + '<td class="num">'+p.own.toFixed(0)+'%</td>'
      + '<td class="num '+cls+'">'+(p.edge>0?'+':'')+p.edge.toFixed(0)+'</td>'
      + (sd?'<td class="num">'+(p.cpt ? p.cptPct.toFixed(0)+'%' : '0%')+'</td>'
           + '<td class="num">'+(p.cptOwn!=null ? p.cptOwn.toFixed(0)+'%' : '')+'</td>':'')
      + '</tr>';
  });
  h += '</tbody></table></div></div></div></details>';
  return h;
}

function render(d){
  let h = '';
  if(d.check) h += '<div class="note check"><b>Applied</b><ul>'
    + d.check.split(' · ').map(x => '<li>'+esc(x)+'</li>').join('') + '</ul></div>';
  (d.notes||[]).forEach(n => {
    h += '<div class="note '+n.type+'">'+esc(n.text)+'</div>';
  });
  if(d.error){
    h += '<div class="note warn"><b>'+esc(d.error)+'</b></div>';
    $('#out').innerHTML = h; return;
  }
  const s = d.summary;
  if(d.format) setFmt(d.format, true);
  $('#slate').textContent = slateLabel(d.teams||[]);
  const arms = Object.entries(s.arms).map(([k,v]) => k+' '+v).join(' / ');
  const splits = Object.entries(s.splits).map(([k,v]) => k+' '+v).join('  ');
  const sd = d.format !== 'classic';
  const nb = d.build === 'new';
  h += '<div class="cards">'
    + card(s.n, nb ? s.set + ' set' : 'lineups ('+arms+')')
    + card(splits, s.shapeLabel || 'shape')
    + card(s.captains, 'distinct ' + (s.headLabel || 'captains'))
    + card('$'+s.salaryLo.toLocaleString()+'–'+s.salaryHi.toLocaleString(), 'salary used')
    + card(s.projAvg, 'avg projection')
    + card(s.ownAvg, 'avg ownership sum')
    + (nb ? '' : card(s.dupeAvg, 'avg expected duplicates'))
    + '</div>';
  h += '<div style="font-size:12.5px;color:var(--muted);margin-bottom:6px">Top '
     + (s.headLabel || 'captains') + ': '
     + s.topCaptains.map(c => esc(c[0])+' '+c[1]).join(' · ') + '</div>';
  const views = d.exposures || [];
  if(views.length > 1){
    h += '<div style="margin-top:12px;font-size:12.5px;color:var(--muted)">Exposure for '
       + '<select id="expview" style="width:auto;display:inline-block">'
       + views.map((v,i) => '<option value="'+i+'">'+esc(v.label)+'</option>').join('')
       + '</select></div><div id="expbox">' + exposureHtml(views[0].exposure, s.n, sd) + '</div>';
  } else {
    h += exposureHtml(d.exposure, s.n, sd);
  }
  const nOff = (d.exposure && d.exposure.players || []).filter(p => p.off).length;
  if(nOff) h += '<div class="picknote" style="margin:8px 0"><span class="offsheet">'
    + 'name</span> = not on your sheet (' + nOff + ' of them below)'
    + (sd ? '' : '; the DST seat is exempt and never marked')
    + ' · <span class="coremark">name</span> = a core.</div>';
  h += '<div class="tblwrap"><table><thead><tr>'
     + '<th>#</th><th>' + (nb ? 'set' : 'arm') + '</th><th>' + (sd ? 'split' : 'stack') + '</th>'
     + (sd ? '<th>captain</th><th>flex</th>' : '<th>QB</th><th>rest of the roster</th>')
     + '<th class="num">salary</th><th class="num">proj</th>'
     + '<th class="num">own</th>' + (nb ? '' : '<th class="num">win%</th>')
     + (sd ? '<th class="num" title="the vendor column the re-ranked arm sorts on">top10%</th>' : '')
     + (nb ? '' : '<th class="num">dupes</th>')
     + '</tr></thead><tbody>';
  // Off-sheet names are flagged where you read the roster, not only in a note
  // above it. A core is flagged too, in the other direction, so the two kinds
  // of deliberate pick are told apart at a glance.
  const who = p => (p.off ? '<span class="offsheet" title="not on your sheet">'
                            + esc(p.name) + '</span>'
                          : (p.core ? '<span class="coremark" title="core">'
                                      + esc(p.name) + '</span>' : esc(p.name)))
    + ' <span style="color:var(--muted)">('+p.team+(sd?'':' '+p.slot)+')</span>';
  d.lineups.forEach((l,i) => {
    // Showdown leads with the captain; classic leads with the QB, because that
    // is the seat the whole lineup is built around in each format.
    const lead = sd ? l.players[0]
                    : (l.players.find(p => p.slot === 'QB') || l.players[0]);
    const rest = l.players.filter(p => p !== lead);
    h += '<tr><td class="num">'+(i+1)+'</td>'
      + (nb ? '<td>'+esc(l.set||'')+'</td>'
            : '<td><span class="arm '+l.source+'">'+l.source+'</span></td>')
      + '<td>'+esc(l.split)+'</td>'
      + '<td class="cpt">'+who(lead)+'</td>'
      + '<td>'+rest.map(who).join(', ')+'</td>'
      + '<td class="num">'+l.salary.toLocaleString()+'</td>'
      + '<td class="num">'+l.proj.toFixed(1)+'</td>'
      + '<td class="num">'+l.ownSum.toFixed(0)+'</td>'
      + (nb ? '' : '<td class="num">'+(l.win*100).toFixed(2)+'</td>')
      + (sd ? '<td class="num">'+(l.top10 ? (l.top10*100).toFixed(2) : '—')+'</td>' : '')
      + (nb ? '</tr>' : '<td class="num">'+l.dupes.toFixed(1)+'</td></tr>');
  });
  h += '</tbody></table></div>';
  $('#out').innerHTML = h;
  const ev = $('#expview');
  if(ev) ev.addEventListener('change', () => {
    $('#expbox').innerHTML = exposureHtml(views[+ev.value].exposure, s.n, sd);
  });
  if(d.dkCsv){
    $('#dl').style.display = '';
    $('#status').textContent = 'Logged '+d.lineups.length+' entries for later comparison.';
  } else {
    $('#status').textContent = 'No DK entries file — nothing to upload.';
  }
}

function card(v, label){
  return '<div class="card"><b>'+esc(String(v))+'</b><span>'+esc(label)+'</span></div>';
}
function esc(s){
  return String(s).replace(/[&<>"']/g, c =>
    ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
}

$('#dl').addEventListener('click', () => {
  if(!result || !result.dkCsv) return;
  const b = new Blob([result.dkCsv], {type:'text/csv'});
  const a = document.createElement('a');
  a.href = URL.createObjectURL(b);
  a.download = 'DKEntries_' + (fmt === 'classic' ? 'main' : 'showdown')
             + '_upload.csv';
  a.click();
});
</script>
</body>
</html>
"""
