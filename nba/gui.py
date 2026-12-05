"""The single-page GUI served by nba/app.py — nfl/gui.py adapted. Plain HTML/CSS/JS, no external
assets, so it works offline and needs no build step."""

INDEX_HTML = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>NBA Optimizer</title>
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
  header .ball{width:18px;height:18px;border-radius:50%;
    background:radial-gradient(circle at 35% 35%,#f59a4a,#c4561b);border:1px solid #7a3510}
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
  #advwrap{grid-column:1/-1;border-top:1px solid var(--line);padding-top:10px}
  #advwrap>summary{cursor:pointer;color:var(--muted);font-size:12.5px}
  #advwrap>.setgrid{padding:12px 0 0}
  .hint{font-size:11.5px;color:var(--muted);margin-top:5px;line-height:1.45}

  details#sheetwrap{border-bottom:1px solid var(--line);background:var(--panel)}
  details#sheetwrap>summary{cursor:pointer;padding:9px 22px;font-size:12.5px;
    color:var(--muted);list-style:none}
  details#sheetwrap>summary::-webkit-details-marker{display:none}
  details#sheetwrap>summary:hover{color:var(--text)}
  #sheetbody{padding:4px 22px 18px;max-width:1180px;font-size:13px;line-height:1.5}
  #sheetbody .stop{margin:2px 0}
  #sheetbody .stotal{margin:8px 0;padding:7px 10px;border:1px solid var(--line);
    border-radius:8px;background:var(--panel2)}
  .sline{border:1px solid var(--line);border-radius:9px;padding:8px 11px;margin:7px 0;
    background:var(--panel2)}
  .sline.warned{border-color:#7a5a1e}
  .sline.heavy{border-color:#b9892e;background:#26200f}
  .sline .sname{font-weight:650;font-size:14px}
  .sline .snum{font-variant-numeric:tabular-nums}
  .sline .under{color:#ff9f9f;font-weight:650} .sline .over{color:#6ee7a0;font-weight:650}
  .smark{margin-top:3px;color:#e8cf9a} .smark.ok{color:#a8e0c4}
  .svote,.sbox,.snote{color:var(--muted);font-size:12.5px;margin-top:2px}
  .smark{position:relative}
  .srec{border-bottom:1px dotted var(--muted);cursor:help}
  .srec .slist{display:none;position:absolute;left:0;top:100%;z-index:40;width:max-content;max-width:min(860px,100%);cursor:default;
    max-height:340px;overflow:auto;background:var(--panel);border:1px solid #7a5a1e;border-radius:9px;
    padding:8px 10px;box-shadow:0 10px 30px rgba(0,0,0,.55);color:var(--text);font-size:12px;line-height:1.35}
  .srec:hover .slist,.srec.open .slist{display:block}
  .slist table{border-collapse:collapse} .slist td,.slist th{padding:1px 8px 1px 0;text-align:left;white-space:nowrap}
  .slist th{color:var(--muted);font-weight:600} .slist .num{text-align:right}
  .slist .hit{color:#6ee7a0} .slist .miss{color:#ff9f9f} .slist .dnp{color:var(--muted)}
  .sbadge{float:right;font-size:11px;font-weight:700;letter-spacing:.05em;text-transform:uppercase;
          padding:2px 8px;border-radius:999px;border:1px solid #7a5a1e;color:#e8cf9a}
  .sbadge.cap{background:#b9892e;border-color:#b9892e;color:#1a1408}
  .sbadge.none{border-color:var(--line);color:var(--muted)}
  .sticks{margin-top:6px;display:flex;flex-wrap:wrap;gap:4px 16px}
  .sticks label,.soff label{display:inline;margin:0;font-size:12.5px;color:var(--text)}
  .sticks .sug{color:#e8cf9a;font-weight:650}
  .soff{border-bottom:1px solid var(--line);padding:6px 0}
  .shead{font-size:11px;letter-spacing:.06em;text-transform:uppercase;color:var(--muted);
    margin:14px 0 2px}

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
  .note.bad{border-color:#8a3a3a;background:#2a1414;color:#f0b8b8}
  .note .muted{color:var(--muted)}
  .note .mk{font-weight:700;margin-right:6px}
  .note.good .mk,.note .mk.ok{color:var(--good)}
  .note.bad .mk{color:#f07070}
  .note .mk.zero{color:var(--accent2)}
  .note .mk.over{color:var(--warn)}
  .note .lbl{display:inline-block;min-width:118px;font-size:11px;letter-spacing:.05em;
    text-transform:uppercase;color:var(--muted);margin-right:6px}
  .note ul.probs{margin:6px 0 0;padding-left:20px}
  .alldetails{margin-top:16px}
  .alldetails summary{cursor:pointer;color:var(--muted);font-size:13px;margin-bottom:8px}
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
  span.up{color:#6ee7a0;font-weight:650} span.down{color:#ff9f9f;font-weight:650}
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
  .swaptoggle{background:none;border:1px solid var(--line);color:var(--muted);
    border-radius:6px;font:inherit;font-size:11px;padding:2px 8px;cursor:pointer}
  .swaptoggle:hover{color:var(--text);border-color:var(--muted)}
  .cmp{display:grid;grid-template-columns:1fr 1fr;gap:14px;padding:8px 4px;max-width:1000px}
  .cmp h5{margin:0 0 5px;font-size:11px;letter-spacing:.06em;text-transform:uppercase;color:var(--muted)}
  .cmp table{width:100%;border-collapse:collapse;font-size:12px}
  .cmp td{padding:3px 4px;border-bottom:1px solid var(--line);white-space:nowrap}
  .cmp td.slot{color:var(--muted);width:40px;font-size:10px}
  .cmp td.num{text-align:right;color:var(--muted);font-variant-numeric:tabular-nums}
  .cmp tr.diff td{background:rgba(255,138,60,.12)}
  .cmp tr.diff td.slot{color:var(--accent2)}
  .cmp .lockmark,.cmp .tag{color:var(--muted);font-size:10px}
  tr.cmprow > td{background:var(--panel2)}
  .pastewarn{color:#e08080;font-weight:600}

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
  .sd-only,.cl-only{display:none}
  body.sd .sd-only,body.cl .cl-only{display:block}
  .trio{display:flex;gap:6px}
  .trio input{text-align:right}
</style>
</head>
<body>
<header>
  <span class="ball"></span>
  <h1 id="title">NBA Optimizer</h1>
  <span class="sub" id="slate">drop your files below</span>
</header>

<div id="filerail">
  <div class="fslot req" id="s_proj"><b>1 · Stokastic projections</b>
    <span class="fstate">required — Pre-Contest or Data Hub export, drop or click</span></div>
  <div class="fslot req" id="s_field"><b>2 · Stokastic lineups</b>
    <span class="fstate">required: Stokastic's whole lineup file. The lineups are made from it</span></div>
  <div class="fslot req" id="s_dk"><b>3 · DK entries export</b>
    <span class="fstate">needed to upload — drop or click</span></div>
  <div class="fslot" id="s_ls"><b>4 · LineStar <span style="opacity:.6">(optional)</span></b>
    <span class="fstate">needed for the LineStar cuts</span></div>
  <div class="fslot" id="s_st"><b>5 · DK contest standings <span style="opacity:.6">(live or final)</span></b>
    <span class="fstate">late swap: drop every contest's file at once · morning: grade — drop or click</span></div>
</div>

<details id="setwrap">
  <summary>Settings — contests, pool, late scratches, caps</summary>
  <div id="contestwrap" style="display:none;padding:12px 0 4px">
    <label style="margin-top:0">Contests to fill <span class="muted">— only ticked contests are built and written to the upload file</span></label>
    <div id="contestlist"></div>
    <div class="picknote">Untick a contest you built by hand: it is left out of the upload
      file, so DK keeps your lineups exactly as entered. A contest of 20 or fewer entries
      gets the 20-max build; each 20-max you tick gets its own 20.</div>
  </div>
  <div class="setgrid">
    <div>
      <label>Sharp's pool</label>
      <div class="pick">
        <input id="poolin" type="text" autocomplete="off" disabled
               placeholder="drop the projections file first">
        <div class="menu" id="poolmenu"></div>
      </div>
      <div class="chips" id="poolchips"></div>
      <div class="picknote" id="poolnote"></div>
      <div class="picknote">Paste the whole sheet at once — names separated by
        commas, or one per line. Anything that matches nobody is named back to
        you rather than dropped quietly.</div>
      <div class="picknote">Your pool is where our own lineups come from: all
        150 on 2–4 games, and the 20-max on 2–4 games. On 5+ games the 150 is
        Stokastic's lineups that use only your pool's players (the pool draw only
        fills what the file cannot give), and the 20-max is every 7th lineup of
        the 150. If the pool cannot make legal lineups the
        whole slate is used, and the build says so.</div>
    </div>
    <div>
      <label>Late scratch — remove players</label>
      <textarea id="remove" rows="2" spellcheck="false"
                placeholder="Stephon Castle"></textarea>
      <div class="picknote">Ruled out after you pulled the projections. He is
        taken out of every lineup, Stokastic's included; nothing is shifted to his
        teammates. A fresh Stokastic pull is better when there is time for one.</div>
      <label style="margin-top:14px">Bad chalk — your sharp's calls</label>
      <textarea id="badchalk" rows="2" spellcheck="false"
                placeholder="Morez Johnson — minutes&#10;Kevin Huerter — closing"></textarea>
      <div class="picknote">One player per line, then a word of why (minutes,
        closing, the coach's other options). Saved with the build so the reviews
        can grade the calls. It changes nothing in the build.</div>
      <label style="margin-top:14px">Leverage — your sharp's calls</label>
      <textarea id="leverbox" rows="2" spellcheck="false"
                placeholder="Alperen Sengun — running the offense&#10;Franz Wagner — Banchero out"></textarea>
      <div class="picknote">One player per line, then a word of why. Saved with the
        build so the reviews can grade the calls. It changes nothing in the build.</div>
      <label style="margin-top:14px">DK's calls — starters and if/then</label>
      <textarea id="dkcalls" rows="3" spellcheck="false"
                placeholder="4:16pm Shannon not starting — Cody Williams or Lyles&#10;Looney starts over Sandro&#10;If Avdija out: Dame, Jrue usage; Jrue starts; Scoot minutes"></textarea>
      <div class="picknote">One call per line, as he posted it, with the time if you
        have it. Saved with the build and graded against Stokastic's starters. It
        changes nothing in the build.</div>
    </div>
    <div>
      <label>Cap individual players <span id="capwho" class="muted">— none set</span></label>
      <textarea id="capplayers" rows="4" spellcheck="false"
                placeholder="Jalen Johnson 60&#10;Daniss Jenkins 25%"></textarea>
      <div class="picknote">One player per line and a NUMBER OF LINEUPS, the same
        as the minimum box ("Reed Sheppard 50" = at most 50 lineups). Add % for a
        percentage ("Reed Sheppard 33%"). A cap at 0 keeps him out entirely. Without
        a cap nobody goes past 85% of a 150 (60% on 5–7 games) or 90% of a 20. The build says which caps
        it applied and warns about any name it could not find.</div>
      <label style="margin-top:14px">Minimum lineups for a player</label>
      <textarea id="floorplayers" rows="2" spellcheck="false"
                placeholder="Andre Drummond 2"></textarea>
      <div class="picknote">One player and a NUMBER of lineups per line, at any
        price. The number is lineups of the 150; each 20-max gets the same share
        ("49" is 49 of 150 and 7 of each 20, never fewer than 2). Add % for a share
        of every set ("Victor Wembanyama 33%"). He is added to the pool if he is not
        on it. A cap on the same player wins. The build says if a minimum could not
        be met.</div>
    </div>
    <details id="advwrap">
      <summary>Advanced — leave alone unless overriding</summary>
      <div class="setgrid">
    <div>
      <label>Lineups (only with no DK file)</label>
      <input id="n" type="number" min="1" max="150" placeholder="auto — from the DK file">
      <div class="hint">Leave blank: each contest in the DK file gets its own
        entry count. A contest of 20 or fewer entries gets the 20-max build.</div>
    </div>
      </div>
    </details>
  </div>
</details>

<details id="sheetwrap" open>
  <summary>Chalk sheet <span id="sheetwho">— drop the projections first</span></summary>
  <div id="sheetbody"></div>
</details>

<main>
  <div class="row">
    <button id="go" disabled>Build lineups</button>
    <button id="dl" class="alt" style="display:none">&#11015; Download DK file</button>
    <button id="ls" class="alt" disabled title="needs a fresh Stokastic pull (1), your current DK entries export (3), and ideally every contest's live standings (5, all at once)">&#8635; Late swap</button>
    <button id="lsdl" class="alt" style="display:none">&#11015; Download late-swap file</button>
    <span style="margin:0 4px;font-size:12.5px;color:var(--muted)"
          title="Late swap replaces a player who is out (ruled out, removed, or over a typed cap) plus at most one more. Then a player the fresh file shows starting who was on the bench at the build, and the best remaining starter of a team whose starter is out, goes into every lineup where he is the better play near his price. He never takes out a $7,500+ player or one at 15%+ own.">Late swap: outs and late news</span>
    <span id="status" style="color:var(--muted);font-size:13px"></span>
  </div>
  <div class="row" id="graderow" style="display:none">
    <button id="grade" class="alt">&#9201; Grade last night against results</button>
    <span style="color:var(--muted);font-size:12.5px">Score your logged entries
      against the real field — rank, cashes, duplication, and projected vs actual.</span>
  </div>
  <div id="welcome">
    <p><b>Drop three files above, type your pool, press Build.</b></p>
    <p>1 and 2 come from Stokastic — the projections export and the lineups
      export (drop every lineups file you pulled; they are read as one set).</p>
    <p>3 is your DK entries export, with your entries reserved. Each contest in it
      is built by its size: a 150 or a 20-max.</p>
    <p><b>The 150:</b> 2–4 games, all from your pool · 5–7 games, all from Stokastic's
      lineups that use only your pool's players, cut to the top-10 shape, no player in
      more than 60% · 8+ games, all from Stokastic's lineups that use only your pool's
      players plus the low-owned players let in for the night (off your pool, 5% owned or less,
      projected within 2 points of what they need; no count for any of them), and every lineup
      holds at least one marked player (in your pool, under 10% own, projected 15+, ceiling near
      a big game for his price) and the lineups that hold one of tonight's top five projections
      are taken first. On every slate no two lineups share
      more than 5 players.
      <b>The 20-max:</b> on 5+ games, every 7th lineup of that 150; on 2–4 games,
      from your pool.</p>
    <p>4, LineStar: the two LineStar cuts read it. Without it no LineStar cut is
      made and the build is the build without them. Every Stokastic file you drop is saved with its time.</p>
    <p><b>Late swap</b> (mid-slate): put a FRESH Stokastic pull in 1 and your CURRENT DK
      entries export in 3, then press Late swap. It replaces players who are
      out (ruled out, removed, or over a cap you typed). Then a new starter the
      fresh file shows goes into lineups where he is the better play near his
      price, up to 2 times his ownership in the fresh file. Nothing else moves. <b>One run does every contest:</b> drop the whole
      DK export in 3 and every contest's live standings in 5 together. Each standings
      file goes to its own contest, and a contest the tool did not build is left alone.</p>
    <p>5 is for the morning after: drop DK's contest standings and grade the
      build you logged against the real field.</p>
  </div>
  <div id="out"></div>
</main>

<script>
const $ = s => document.querySelector(s);
const files = {proj:null, field:null, fieldMore:[], dk:null, linestar:null, standings:null,
               standingsMore:[], standingsNames:[]};
const fileNames = {}, fileTimes = {};
let result = null, roster = [], fmt = 'showdown', fmtFromDk = false;
// Which teams each file covers, and the slots themselves, so the projections
// and the DK entries can be checked against each other: on Oct 21 the morning's
// Data Hub file (Oct 20's games) sat in slot 1 under a green tick.
const slates = {}, slotUi = {};
let slateBad = false;
function buttons(){
  $('#go').disabled = !files.proj || slateBad;
  $('#ls').disabled = !(files.proj && files.dk) || slateBad;
}

// Showdown and classic are different games, not two sizes of one, so the page
// has to say which it is reading. The DK entries export is authoritative — its
// roster columns literally spell out the format — and the projections file is
// the fallback, since a showdown board is one game and a main slate a dozen.
function setFmt(f, fromDk){
  if(fmtFromDk && !fromDk) return;        // never downgrade off the DK answer
  fmt = f; if(fromDk) fmtFromDk = true;
  document.body.classList.toggle('sd', f === 'showdown');
  document.body.classList.toggle('cl', f === 'classic');
  $('#title').textContent = f === 'showdown' ? 'NBA Showdown Optimizer'
                                             : 'NBA Classic Optimizer';
  // The ownership lean genuinely points opposite ways in the two formats, so
  // the default follows the format until the user touches the slider. Same
  // for the projection floor: a main-slate roster spot needs 3.0, showdown
  // 2.0, and sending the showdown value for both meant the page and the
  // command line built different main-slate lineups from the same files.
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
    buttons();
  };
  slotUi[key] = {mark, ok: ''};

  // Slots that take several files at once: Stokastic's lineups, and the contest
  // standings (late swap sends each standings file to its own contest).
  const multi = key === 'field' || key === 'standings';
  let more = 0;
  const readMore = list => {
    const got = []; more = list.length - 1;
    if(key === 'field') files.fieldMore = got; else files.standingsMore = got;
    if(key === 'standings') files.standingsNames = [...list].map(f => f.name);
    [...list].slice(1).forEach((f, i) => {
      const r = new FileReader();
      r.onload = e => { got[i] = e.target.result; };
      r.readAsText(f);
    });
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
          files[key] = text; fileNames[key] = f.name;
          fileTimes[key] = f.lastModified ? new Date(f.lastModified).toISOString() : null;
          slates[key] = d.teams || null;
          slotUi[key].ok = '✓ ' + f.name + ' — ' + d.msg
            + (multi && more ? ' · +' + more + ' more file' + (more > 1 ? 's' : '') : '');
          mark('loaded', slotUi[key].ok);
          if(d.format) setFmt(d.format, key === 'dk');
          if(key === 'standings') $('#graderow').style.display = '';
          if(key === 'dk') showContests(d.contests || []);
          if(key === 'proj') { loadRoster(text); loadWeak(text); sheetTicks = {}; leftOff = new Set(); letIn = new Set(); }
          if(key === 'proj' || key === 'linestar') loadSheet();
          crossCheck();
        } else {
          files[key] = null; slates[key] = null;
          // A refused projections file must not leave the LAST file's players
          // in the pickers — that is how a pasted pool matched nobody.
          if(key === 'proj') { clearRoster(); clearSheet(); }
          mark('bad', '✗ ' + f.name + ' — ' + d.msg);
          crossCheck();
        }
      } catch(err){
        files[key] = text;               // server unreachable: keep it anyway
        mark('loaded', '✓ ' + f.name);
      }
    };
    r.readAsText(f);
  };

  if(multi) input.multiple = true;
  input.addEventListener('change', () => {
    if(multi) readMore(input.files);
    read(input.files[0]); input.value='';
  });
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
    if(multi && dt.files) readMore(dt.files);
    read(dt.files && dt.files[0]);
  });
  mark('req', empty);
}
slot('proj', $('#s_proj'));
slot('field', $('#s_field'));
slot('dk', $('#s_dk'));
slot('linestar', $('#s_ls'));
slot('standings', $('#s_st'));

// Projections and DK entries must be the same night. Either can be the stale
// one, so both slots say it and the build waits until one is replaced.
function crossCheck(){
  const a = slates.proj, b = slates.dk;
  const miss = (a && b) ? b.filter(t => !a.includes(t)) : [];
  slateBad = !!(a && b) && miss.length > 0.2 * b.length;
  ['proj','dk'].forEach(k => {
    if(!files[k]) return;
    if(slateBad) slotUi[k].mark('bad', '✗ DIFFERENT SLATES — the projections are for '
        + a.join(', ') + '; the DK entries are for ' + b.join(', ')
        + '. One of them is the wrong night: replace it.');
    else slotUi[k].mark('loaded', slotUi[k].ok);
  });
  buttons();
}

// The DK file's contests, as checkboxes (Nov 7: hand-built contests must not be
// overwritten). Ticked by default: 20 or more entries — the 150 and the 20-maxes.
function showContests(list){
  const box = $('#contestlist');
  box.innerHTML = '';
  list.forEach(c => {
    const id = 'ct_' + c.id;
    const lab = document.createElement('label');
    lab.style.cssText = 'display:flex;gap:8px;align-items:center;margin:4px 0;font-weight:400';
    lab.innerHTML = '<input type="checkbox" class="ctbox" style="width:auto" id="'+id+'" value="'
      + esc(c.id) + '"' + (c.entries >= 20 ? ' checked' : '') + '> '
      + esc(c.name || c.id) + ' <span class="muted">— ' + c.entries + ' entr'
      + (c.entries === 1 ? 'y' : 'ies') + '</span>';
    box.appendChild(lab);
  });
  $('#contestwrap').style.display = list.length ? '' : 'none';
  if(list.length > 1) $('#setwrap').open = true;
}
function pickedContests(){
  const boxes = [...document.querySelectorAll('.ctbox')];
  return boxes.length ? boxes.filter(b => b.checked).map(b => b.value) : null;
}

// ---- weak chalk (Weak Chalk Rebuild report, Nov 13) ----
let weak = null;
async function loadWeak(text){
  // Nov 20: the weak chalk, easy matchup and leverage stud lists are off the
  // page. None of them moves the build; they come back as votes on the chalk
  // sheet.
  weak = null;
}
function drawWeak(){
  const d = weak; if(!d) return;
  const n = d.calls.length;
  $('#weakwho').textContent = !n ? '— none tonight'
    : '— ' + n + ' call' + (n > 1 ? 's' : '') + (d.rulesOff ? ', shown only (the rule is off)'
      : d.applied ? ', left out of the build'
      : d.complete ? ', shadow only (' + d.group + ')'
      : ', NOT applied: box scores missing');
  let h = d.calls.map(c => '<label style="display:block;font-weight:400;margin:3px 0">'
    + '<input type="checkbox" data-n="' + esc(c.name) + '" checked'
    + (d.applied ? '' : ' disabled') + '> ' + esc(c.name)
    + ' <span class="muted">$' + c.salary.toLocaleString() + ', ' + Math.round(c.own)
    + '% own — ' + esc(c.why) + '</span></label>').join('');
  const g = d.g21 || [];
  if(g.length) h += '<div class="picknote" style="margin-top:8px">Owned bench, role unchanged '
    + (d.rulesOff ? '(shown only; nobody is left out):</div>' : '(left out on every slate; untick to keep):</div>')
    + g.map(c => '<label style="display:block;font-weight:400;margin:3px 0">'
      + '<input type="checkbox" data-n="' + esc(c.name) + '" checked'
      + (d.complete && !d.rulesOff ? '' : ' disabled') + '> ' + esc(c.name)
      + ' <span class="muted">$' + c.salary.toLocaleString() + ', ' + Math.round(c.own)
      + '% own — bench, Stokastic ' + Math.round(c.mins) + ' min, last 3 avg '
      + Math.round(c.last3) + '</span></label>').join('');
  if(d.bones.length) h += '<div class="picknote">Bones type (small role, has smashed in it; shown, not used): '
    + d.bones.map(b => esc(b.name) + ' ($' + b.salary.toLocaleString() + ', '
      + Math.round(b.own) + '%)').join(', ') + '</div>';
  if(!d.complete) h += '<div class="picknote">Box scores missing for '
    + esc((d.missing || []).slice(0, 4).join(', ') || 'every night')
    + (d.fetchError ? ' (' + esc(d.fetchError) + ')' : '') + '.</div>';
  $('#weaklist').innerHTML = h;
  drawLev();
}
function drawLev(){
  const d = weak; if(!d) return;
  const m = d.matchup || {}, L = d.leverage || {};
  const ml = m.list || [];
  $('#muwho').textContent = !m.ready ? '— not tonight: ' + (m.why || 'no figure')
    : !ml.length ? '— none tonight'
    : '— line ' + (m.line * 100 >= 0 ? '+' : '') + (m.line * 100).toFixed(1) + '%'
      + (d.rulesOff ? '; shown only (the floor is off)' : '; up to ' + m.max + ' from your pool');
  $('#mulist').innerHTML = ml.map(c => '<label style="display:block;font-weight:400;margin:3px 0">'
    + '<input type="checkbox" class="mubox" data-n="' + esc(c.name) + '" checked'
    + (d.rulesOff ? ' disabled' : '') + '> ' + esc(c.name)
    + ' <span class="muted">v ' + esc(c.opp) + ' ' + (c.figure * 100 >= 0 ? '+' : '')
    + (c.figure * 100).toFixed(1) + '%, $' + c.salary.toLocaleString() + ', ' + Math.round(c.own)
    + '% own</span></label>').join('');
  const nm = L.named || [];
  $('#levwho').textContent = !nm.length ? '— no named stud tonight'
    : d.rulesOff ? '— ' + nm.length + ' named; shown only (the block is off)'
    : L.applied || (L.games >= 5) ? '— ' + nm.length + ' named; the pick is ticked'
    : '— ' + nm.length + ' named; ' + (L.why || 'not used tonight');
  const off = !(L.games >= 5) || !!d.rulesOff;
  let h = nm.map(r => '<label style="display:block;font-weight:400;margin:3px 0">'
    + '<input type="radio" name="levpick" value="' + esc(r.name) + '"'
    + (r.name === L.pick ? ' checked' : '') + (off ? ' disabled' : '') + '> ' + esc(r.name)
    + ' <span class="muted">$' + r.salary.toLocaleString() + ', ' + Math.round(r.own) + '% own — '
    + esc((r.reasons || []).map(x => ({out:'regulars out', carry:'top ball-handler or scorer',
        avg:'season average over the projection', hot:'last five 3+ over', beat:'beats his projection',
        ceil:'reaches his ceiling', under:'owned under the usual'})[x] || x).join(', '))
    + (r.inPool ? '' : ' (off your pool)') + '</span></label>').join('');
  if(nm.length) h += '<label style="display:block;font-weight:400;margin:3px 0">'
    + '<input type="radio" name="levpick" value="none"' + (off ? ' disabled' : '') + '> None tonight</label>';
  $('#levlist').innerHTML = h;
}
function matchupSkip(){
  return [...document.querySelectorAll('#mulist input.mubox')]
    .filter(x => !x.checked).map(x => x.dataset.n).join('\n');
}
function leverPick(){
  const x = document.querySelector('#levlist input[name=levpick]:checked');
  if(!x || x.disabled) return '';
  const L = (weak && weak.leverage) || {};
  return x.value === L.pick ? '' : x.value;
}
function weakKeep(){
  return [...document.querySelectorAll('#weaklist input[type=checkbox]')]
    .filter(x => !x.checked && !x.disabled).map(x => x.dataset.n).join('\n');
}

// ---- the chalk sheet (Chalk Sheet handover, Nov 20) ----
// One line per chalk player: what he needs at his price and ownership, the
// marks and ticks. Nothing starts ticked and nothing moves the build without a
// tick. A tick is sent with the build and becomes a cap.
let sheet = null, sheetFlag = null, markLists = {}, sheetTicks = {}, leftOff = new Set(), letIn = new Set(), sheetTimer = null, sheetSeq = 0;
function clearSheet(){
  sheet = null; sheetTicks = {}; leftOff = new Set(); letIn = new Set();
  $('#sheetbody').innerHTML = '';
  $('#sheetwho').textContent = '— drop the projections first';
}
function sheetSoon(){
  if(!files.proj) return;
  clearTimeout(sheetTimer);
  sheetTimer = setTimeout(loadSheet, 700);
}
// The players behind a mark's record: hover over the record (or click it) to see
// every earlier player who carried the mark, newest first, and what he did.
function recHover(m, who){
  const rows = (markLists[m.mark] || []).slice().reverse();
  if(!rows.length) return esc(m.record);
  const md = r => r.night;
  const body = rows.map(r => '<tr' + (r.played === false ? ' class="dnp"' : '') + '><td>' + esc(md(r)) + '</td><td>'
    + r.games + 'g</td><td>' + esc(r.player) + '</td><td>' + esc(r.team || '') + '</td><td class="num">$'
    + Number(r.price).toLocaleString() + '</td><td class="num">' + Math.round(r.projected_own) + '%</td><td class="num">'
    + Number(r.projection).toFixed(1) + '</td><td class="num">' + Number(r.needs).toFixed(1) + '</td><td class="num">'
    + (r.gap >= 0 ? '+' : '') + Number(r.gap).toFixed(1) + '</td><td class="num">'
    + (r.played === false ? 'did not play' : Number(r.scored).toFixed(1)) + '</td><td class="'
    + (r.played === false ? 'dnp' : r.big_game ? 'hit' : r.reached_it ? 'hit' : 'miss') + '">'
    + (r.played === false ? '' : r.big_game ? 'big game' : r.reached_it ? 'reached it' : 'missed') + '</td><td>'
    + esc((r.who_was_out || []).join(', ')) + '</td></tr>').join('');
  return '<span class="srec">' + esc(m.record) + '<span class="slist"><b>' + rows.length
    + ' earlier players with this mark</b> <span class="muted">(every saved night, any price; each judged by the table '
    + 'fitted without his night)</span><table><thead><tr><th>night</th><th></th><th>player</th><th></th>'
    + '<th class="num">price</th><th class="num">own</th><th class="num">proj</th><th class="num">needed</th>'
    + '<th class="num">gap</th><th class="num">scored</th><th></th><th>out on his team</th></tr></thead><tbody>'
    + body + '</tbody></table></span></span>';
}
document.addEventListener('click', e => {       // a click pins the list open (or closes it)
  const r = e.target.closest ? e.target.closest('.srec') : null;
  document.querySelectorAll('.srec.open').forEach(x => { if(x !== r) x.classList.remove('open'); });
  if(r && !e.target.closest('.slist')) r.classList.toggle('open');
});
async function loadSheet(){
  if(!files.proj || fmt === 'showdown'){ return; }
  const seq = ++sheetSeq;
  $('#sheetwho').textContent = '— reading the box scores…';
  try{
    const res = await fetch('/api/sheet', {
      method:'POST', headers:{'Content-Type':'application/json'},
      body: JSON.stringify({proj: files.proj, linestar: files.linestar, options: {
        pool: [...sel.pool].join('\n'), cores: [...sel.core].join('\n'),
        remove: $('#remove').value}})
    });
    const d = await res.json();
    if(seq !== sheetSeq) return;            // a newer request is on its way
    if(d.error){ $('#sheetwho').textContent = '— ' + d.error; return; }
    sheet = d.sheet; sheetFlag = d.flag || null; markLists = d.markLists || {};
    // keep only the ticks that are still on the sheet
    const names = new Set(sheet.lines.map(x => x.name).concat(sheet.off_pool.rows.map(r => r.name)));
    Object.keys(sheetTicks).forEach(n => { if(!names.has(n)) delete sheetTicks[n]; });
    leftOff = new Set([...leftOff].filter(n => names.has(n)));
    letIn = new Set([...letIn].filter(n => names.has(n)));
    drawSheet();
  }catch(e){ if(seq === sheetSeq) $('#sheetwho').textContent = '— could not make the sheet'; }
}
function sheetTotal(){
  if(!sheet) return '';
  let freed = 0, n = 0;
  sheet.lines.forEach(x => {
    const t = (x.ticks || []).find(t => t.tick === sheetTicks[x.name]);
    if(t){ freed += Math.max(0, x.own - t.cap_percent) / 100 * 150; n++; }
  });
  return !n ? 'No ticks: the build is untouched.'
    : n + ' tick' + (n > 1 ? 's' : '') + '. They free about ' + Math.round(freed)
      + " of the 150's 1,200 lineup spots. From projected own; the build shows the real before and after.";
}
function drawSheet(){
  const S = sheet; if(!S) return;
  const T = S.top, pct = v => Math.round(100 * v) + '%';
  $('#sheetwho').textContent = '— ' + T.slate.text;
  let h = '<div class="stop">' + esc(T.night.text) + '</div>'
    + '<div class="stop muted">Break-even table: fitted ' + esc(T.needs_table.fitted_on || '?')
    + ' on ' + esc(T.needs_table.nights || '?') + ' nights (through '
    + esc(T.needs_table.last_night || '?') + ').</div>'
    + (T.alerts || []).map(a => '<div class="note warn" style="margin:6px 0">' + esc(a) + '</div>').join('')
    + '<div class="stotal" id="sheettotal">' + esc(sheetTotal()) + '</div>';
  // The players to act on come first: a suggested cap, then a warning mark,
  // then anyone projected under what he needs with no mark (said plainly, so a
  // small negative is not read as a flag). A player who was on the sheet only
  // for an old rule's vote is not shown; the old rules' lines are off the page.
  const F = sheetFlag || {heavyOwn: 25, heavyGap: -1.5};
  const warnOf = x => x.marks.filter(m => m.mark !== 'cheap and clears' && m.mark !== 'clears by the most');
  const rankOf = x => (x.ticks || []).some(t => t.suggested) ? 0 : warnOf(x).length ? 1 : x.gap < 0 ? 2 : 3;
  const heads = ['Cap suggested', 'Warning mark, no cap suggested', 'Under what he needs, no mark',
                 'The rest of the chalk'];
  const shown = S.lines.filter(x => x.why_on_sheet !== 'an old rule votes on him')
    .map((x, i) => [rankOf(x), i, x]).sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  let lastRank = -1;
  h += shown.map(([rk, _i, x], i) => {
    const warn = warnOf(x);
    const heavy = rk === 0;
    const cur = sheetTicks[x.name] || '';
    let r = '';
    if(rk !== lastRank){ r += '<div class="shead">' + heads[rk] + '</div>'; lastRank = rk; }
    r += '<div class="sline' + (heavy ? ' heavy' : warn.length ? ' warned' : '') + '">'
      + (rk === 0 ? '<span class="sbadge cap">Cap at half suggested</span>'
         : rk === 1 ? '<span class="sbadge">Warning, no cap suggested</span>'
         : rk === 2 ? '<span class="sbadge none">Under, no mark</span>' : '')
      + '<div><span class="sname">' + esc(x.name) + '</span> <span class="muted">' + esc(x.team)
      + ' · $' + x.price.toLocaleString() + ' · ' + esc(x.starting) + ', ' + Math.round(x.minutes)
      + ' min' + (x.in_pool === false ? ' · <span class="offsheet">not in your pool</span>' : '')
      + (x.why_on_sheet !== '15%+ projected own' ? ' · on the sheet: ' + esc(x.why_on_sheet) : '')
      + '</span></div>'
      + '<div class="snum">own <b>' + Math.round(x.own) + '%</b>'
      + ' <span class="muted">(LineStar ' + (x.linestar_own === null ? 'none' : Math.round(x.linestar_own) + '%') + ')</span>'
      + ' · projected <b>' + x.projection.toFixed(1) + '</b>'
      + ' · needs <b>' + x.break_even.toFixed(1) + '</b> <span class="' + (x.gap < 0 ? 'under' : 'over') + '">('
      + (x.gap >= 0 ? '+' : '') + x.gap.toFixed(1) + ')</span>'
      + ' · big game ' + x.big_game.toFixed(1)
      + ' · chance ' + pct(x.chance_break_even) + ' / ' + pct(x.chance_big_game)
      + ' <span class="muted">· his games: ' + esc(x.reached_break_even)
      + (x.reached_big_game ? ' reached ' + x.break_even.toFixed(1) + ', ' + esc(x.reached_big_game)
         + ' reached ' + x.big_game.toFixed(1) : '') + '</span></div>';
    r += x.marks.map(m => '<div class="smark' + (warn.includes(m) ? '' : ' ok') + '">'
      + (warn.includes(m) ? '⚠ ' : '✓ ') + '<b>' + esc(m.mark.charAt(0).toUpperCase() + m.mark.slice(1)) + '</b>'
      + ' <span class="muted">— ' + esc(m.rule) + '. Record: ' + recHover(m, x.name) + '.</span>'
      + (m.suggested_tick ? ' <b>Suggested tick: ' + esc(m.suggested_tick) + '.</b>' : '') + '</div>').join('');
    if(rk === 2) r += '<div class="smark" style="color:var(--muted)">Projected ' + Math.abs(x.gap).toFixed(1)
      + ' under what he needs, but no warning mark fits him, so the record gives no reason to cap him. '
      + 'A cap is suggested only at ' + F.heavyOwn + '%+ own and ' + Math.abs(F.heavyGap) + ' or more under (he is '
      + Math.round(x.own) + '% and ' + Math.abs(x.gap).toFixed(1) + ' under).</div>';
    r += '<div class="sbox">' + esc(x.role) + (x.steady ? ', ' + esc(x.steady) : '')
      + (x.job_opened ? ', job opened tonight' : '') + '. ' + esc(x.box) + '</div>';
    r += (x.notes || []).map(n => '<div class="snote">Note: ' + esc(n) + '</div>').join('');
    if(x.ticks && x.ticks.length){
      r += '<div class="sticks"><label><input type="radio" name="st' + i + '" data-n="' + esc(x.name)
        + '" value=""' + (cur ? '' : ' checked') + '> no tick</label>'
        + x.ticks.map(t => '<label' + (t.suggested ? ' class="sug"' : '') + '><input type="radio" name="st' + i
          + '" data-n="' + esc(x.name) + '" value="' + esc(t.tick) + '"' + (cur === t.tick ? ' checked' : '') + '> '
          + esc(t.tick) + (t.tick === 'out' ? '' : ' = ' + t.cap_percent + '% (' + t.lineups_of_150 + ' of 150)')
          + (t.suggested ? ' — suggested' : '') + '</label>').join('') + '</div>';
    }
    return r + '</div>';
  }).join('');
  const tn = S.team_notes || {};
  h += Object.keys(tn).map(t => tn[t].map(n => '<div class="snote">' + esc(t) + ' note: ' + esc(n) + '</div>').join('')).join('');
  // Off-pool list. On 5+ games the pool is respected: these players are out of
  // the 150 unless let in (no count is set; the build decides). On 2-4 games no
  // way of letting one in held up, so the list is not shown.
  const g = F.games || 0;
  if(g >= 5 && S.off_pool.rows.length){
    h += '<div class="shead">Off-pool list</div><div>' + S.off_pool.rows.length
      + ' players who are not in your pool, so they are not in your lineups. Tick "let him in" and '
      + "Stokastic's lineups that hold him count like the rest; the build decides how many he gets. "
      + 'A player under 5% own usually gets none.</div>';
    h += S.off_pool.rows.map(r => '<div class="soff"><b>[' + esc(r.list) + '] ' + esc(r.name) + '</b> <span class="muted">'
      + esc(r.team) + ' · $' + r.price.toLocaleString() + ' · ' + esc(r.starting) + ' · own ' + Math.round(r.own)
      + '% (LineStar ' + (r.linestar_own === null ? 'none' : Math.round(r.linestar_own) + '%') + ') · projected '
      + r.projection.toFixed(1) + ' · ' + esc(r.why) + '</span><br>'
      + '<label><input type="checkbox" class="offlet" data-n="' + esc(r.name) + '"'
      + (letIn.has(r.name) ? ' checked' : '') + '> let him in</label> &nbsp; '
      + '<label><input type="checkbox" class="offleft" data-n="' + esc(r.name) + '"'
      + (leftOff.has(r.name) ? ' checked' : '') + '> left off on purpose'
      + (r.left_off_on_purpose_before ? ' (marked ' + r.left_off_on_purpose_before + ' time'
         + (r.left_off_on_purpose_before > 1 ? 's' : '') + ' before)' : '') + '</label>'
      + '<div class="sbox">' + esc(r.box) + '</div></div>').join('');
  }
  const body = $('#sheetbody');
  body.innerHTML = h;
  const total = () => { $('#sheettotal').textContent = sheetTotal(); };
  body.querySelectorAll('.sticks input[type=radio]').forEach(el => el.addEventListener('change', () => {
    if(el.value) sheetTicks[el.dataset.n] = el.value; else delete sheetTicks[el.dataset.n];
    total();
  }));
  body.querySelectorAll('input.offlet').forEach(el => el.addEventListener('change', () => {
    if(el.checked){
      letIn.add(el.dataset.n); leftOff.delete(el.dataset.n);
      const o = body.querySelector('input.offleft[data-n="' + CSS.escape(el.dataset.n) + '"]'); if(o) o.checked = false;
    } else letIn.delete(el.dataset.n);
  }));
  body.querySelectorAll('input.offleft').forEach(el => el.addEventListener('change', () => {
    if(el.checked){
      leftOff.add(el.dataset.n); letIn.delete(el.dataset.n);
      const o = body.querySelector('input.offlet[data-n="' + CSS.escape(el.dataset.n) + '"]'); if(o) o.checked = false;
    } else leftOff.delete(el.dataset.n);
    total();
  }));
}

$('#remove').addEventListener('change', sheetSoon);

function clearRoster(){
  roster = [];
  weak = null;
  $('#slate').textContent = '';
  ['poolin'].forEach(id => {
    const el = $('#'+id);
    el.disabled = true;
    el.placeholder = 'drop tonight\'s Stokastic projections first';
  });
}

// ---- type-ahead pickers, enabled once the slate is known ----
// Cores are gone from the page (Oct 28: in the build they are plain pool
// players, and the sheet's pool already lists them). sel.core stays empty.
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
    // Names picked off an earlier file that is not on this one go: a chip for
    // a player who is not on the slate would only be skipped at build time.
    ['pool','core'].forEach(k => [...sel[k]].forEach(n => {
      if(!roster.some(p => p.name === n)) sel[k].delete(n);
    }));
    if(pickers.pool) pickers.pool.draw();
    if(d.format) setFmt(d.format, false);
    $('#slate').textContent = slateLabel(d.teams||[]);
    ['poolin'].forEach(id => {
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
    sheetSoon();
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
    const said = 'Added ' + hit.length + ' to ' + kind
      + (miss.length ? ' — no match for: ' + miss.join(', ') : '');
    $('#status').textContent = said;
    // Said right under the box, not only at the bottom of the page, where a
    // whole sheet missing on Oct 21 looked like "nothing happened".
    chips.parentNode.querySelectorAll('.pastewarn').forEach(x => x.remove());
    if(miss.length){
      const warn = document.createElement('div');
      warn.className = 'picknote pastewarn';
      warn.textContent = (hit.length < miss.length
        ? 'Most of these names are not on this projections file — is slot 1 tonight\'s file? '
        : '') + said;
      chips.after(warn);
    }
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

function slateLabel(teams){
  if(fmt === 'showdown') return teams.join(' @ ') + ' · showdown';
  return teams.length + ' teams · ' + Math.round(teams.length/2) + ' games · classic';
}



// Per-player caps: echo back what the server will read, and flag a line that is
// missing its number before the build spends two minutes ignoring it.
$('#capplayers').addEventListener('input', e => {
  const lines = e.target.value.split(/[\n;]+/).map(s => s.trim()).filter(Boolean);
  const good = [], bad = [];
  lines.forEach(l => (/^.*?[\s,:=]+\d{1,4}(\.\d+)?\s*%?$/.test(l) ? good : bad).push(l));
  $('#capwho').textContent = !lines.length ? '— none set'
    : '— ' + good.length + ' capped'
      + (bad.length ? ', ' + bad.length + ' line(s) need a number of lineups' : '');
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
        proj: files.proj, field: files.field, dk: files.dk, linestar: files.linestar,
        options: {
          n: num('#n','auto'),
          // Deliberately NOT sending the format. The server works it out from
          // the files and says which signal it used.
          remove: $('#remove').value,
          floorPlayers: $('#floorplayers').value,
          fieldMore: files.fieldMore || [],
          contests: pickedContests(),
          fileNames: fileNames,
          pool: [...sel.pool].join('\n'), cores: [...sel.core].join('\n'),
          capPlayers: $('#capplayers').value,
          weakKeep: weakKeep(),
          badChalk: $('#badchalk').value,
          matchupSkip: matchupSkip(),
          leverPick: leverPick(),
          leverage: $('#leverbox').value,
          dkCalls: $('#dkcalls').value,
          sheetTicks: sheetTicks,
          leftOff: [...leftOff],
          letIn: [...letIn]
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
      body: JSON.stringify({standings: files.standings})
    });
    renderGrade(await res.json());
  } catch(e) {
    $('#out').innerHTML = '<div class="note warn">'+e.message+'</div>';
  }
  b.disabled = false; b.innerHTML = '&#9201; Grade last night against results';
});

function renderGrade(g){
  if(g.error){ $('#out').innerHTML = '<div class="note warn">'+esc(g.error)+'</div>'; return; }
  const o = g.overall, pc = g.parse_check, c = g.contest;
  const trusted = pc.checked > 0 && pc.agree === pc.checked;
  let h = '<div class="note '+(trusted?'good':'warn')+'">Parse check: '+pc.agree+' of '
        + pc.checked+' entries rebuild their own Points from the players\' FPTS'
        + (pc.unreadable_rosters ? '; '+pc.unreadable_rosters+' rosters unreadable' : '')
        + (trusted ? '.' : ' — the file was not read cleanly, so do not trust what follows.')
        + '</div>';
  h += '<div class="note info">Scored <b>'+g.entries+'</b> logged entries from '
     + esc(String(g.slate)) + ' against a field of '+c.field.toLocaleString()
     + ' (winner '+c.winning_score.toFixed(1)+', median '+c.median_score.toFixed(1)+'). '
     + c.matched_by_entry_id+' found by Entry ID, '+c.roster_match+' exactly as built'
     + (c.roster_match === c.matched_by_entry_id ? '.' : ' — the rest changed after the '
        + 'build, so they grade a lineup that was not played.') + '</div>';
  h += '<div class="cards">'
    + card('#'+o.best_rank.toLocaleString(), 'your best finish')
    + card(o.median_pct+'%', 'your median percentile')
    + card(o.best.toFixed(1), 'your best score')
    + card(o.copies_median+' / '+o.copies_max, 'real copies, median / max')
    + (o.cashed !== undefined ? card(o.cashed, 'cashed') + card('$'+o.paid.toFixed(2), 'returned') : '')
    + '</div>';
  const tbl = (title, obj, lbl) => {
    let t = '<div style="font-size:12.5px;color:var(--muted);margin:14px 0 4px">'
          + title + '</div><div class="tblwrap"><table><thead><tr><th>' + lbl
          + '</th><th class="num">n</th><th class="num">best rank</th>'
          + '<th class="num">median pct</th><th class="num">best pts</th>'
          + '<th class="num">copies</th></tr></thead><tbody>';
    Object.entries(obj).sort((a,b) => a[1].best_rank - b[1].best_rank).forEach(([k,v]) => {
      t += '<tr><td>'+esc(k)+'</td><td class="num">'+v.n+'</td>'
        + '<td class="num">'+v.best_rank.toLocaleString()+'</td>'
        + '<td class="num">'+v.median_pct+'%</td>'
        + '<td class="num">'+v.best.toFixed(1)+'</td>'
        + '<td class="num">'+v.copies_median+' / '+v.copies_max+'</td></tr>';
    });
    return t + '</tbody></table></div>';
  };
  h += tbl('Which half of the split did better — this is the A/B', g.by_arm, 'arm');
  h += tbl('Which shape did better on this slate', g.by_shape, 'shape');
  h += '<div style="font-size:12.5px;color:var(--muted);margin:14px 0 4px">Every player '
     + 'you used — projected vs actual points, projected vs real ownership</div>'
     + '<div class="tblwrap"><table><thead><tr><th>player</th><th class="num">yours</th>'
     + '<th class="num">proj</th><th class="num">actual</th><th class="num">gap</th>'
     + '<th class="num">proj own</th><th class="num">real own</th></tr></thead><tbody>';
  (g.players||[]).forEach(p => {
    const cls = p.gap === null ? '' : (p.gap >= 8 ? 'up' : (p.gap <= -8 ? 'down' : ''));
    const f = v => v === null || v === undefined ? '—' : (+v).toFixed(1);
    h += '<tr><td>'+esc(p.name)+'</td><td class="num">'+p.exposure.toFixed(0)+'%</td>'
      + '<td class="num">'+f(p.proj)+'</td><td class="num">'+f(p.actual)+'</td>'
      + '<td class="num '+cls+'">'+f(p.gap)+'</td>'
      + '<td class="num">'+f(p.own_proj)+'</td><td class="num">'+f(p.own_real)+'</td></tr>';
  });
  h += '</tbody></table></div>';
  h += '<div class="note info" style="margin-top:14px"><b>One slate is not evidence.</b> '
     + 'Every NBA default in this tool is borrowed from NFL or WNBA until graded NBA '
     + 'slates re-fit it. Six to ten is what settles anything — the numbers accumulate '
     + 'in the log on their own.</div>';
  if(g.unscored && g.unscored.length)
    h += '<div class="note warn">No score found for: '+esc(g.unscored.join(', '))+'</div>';
  $('#out').innerHTML = h;
  $('#welcome').style.display = 'none';
}

// Exposure, shown against the field's projected ownership. A share on its own
// says nothing — 40% is aggressive at 8% field and timid at 60% — so the gap
// is the column worth reading, and it is the one that is coloured.
function exposureHtml(e, n, sd, label){
  if(!e || !e.players || !e.players.length) return '';
  let h = '<details class="exp" open><summary>Exposure — '
        + esc(label || 'who you are actually on') + '</summary>';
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
     + '<th class="num">edge</th>'+(sd?'<th class="num">as CPT</th>':'')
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
      + (sd?'<td class="num">'+(p.cpt||'')+'</td>':'')
      + '</tr>';
  });
  h += '</tbody></table></div></div></div></details>';
  return h;
}

// The info section (Oct 23): one line for "is everything right", then only
// what you act on — who you have none of, where the set is far over the field
// and what that bet costs on his floor night, the adds, the cores, the most
// used. Every original message is still under "All build details".
function infoHtml(d){
  const f = d.info; let h = '';
  const pl = (x, k) => '<b>'+esc(x.name)+'</b>' + (k ? ' <span class="muted">('+k+')</span>' : '');
  if(f.problems.length){
    h += '<div class="note bad"><span class="mk">✗</span><b>'+f.problems.length
      + ' problem'+(f.problems.length === 1 ? '' : 's')+'.</b><ul class="probs">'
      + f.problems.map(x => '<li>'+esc(x)+'</li>').join('') + '</ul></div>';
  } else {
    h += '<div class="note good"><span class="mk">✓</span><b>Everything checks out.</b> '
      + '<span class="muted">'+f.checks.map(esc).join(' · ')+'</span></div>';
  }
  if(f.zeroes.length){
    const src = {pool:'', core:'core', cheap:'added', mid:'added', stud:'added stud', minimum:'minimum'};
    h += '<div class="note info"><span class="mk zero">●</span><b>In 0 lineups</b> '
      + '<span class="muted">(chalk, 15%+ projected owned)</span>: '
      + f.zeroes.map(z => '<b>'+esc(z.name)+'</b> <span class="muted">($'
          + z.salary.toLocaleString()+', '+z.proj+' proj, '+Math.round(z.own)+'% owned'
          + (src[z.from] ? ', '+src[z.from] : '')+')</span>').join(' · ')
      + '. <span class="muted">Want any of them? Type a minimum and rebuild.</span></div>';
  }
  f.overweights.forEach(o => {
    h += '<div class="note info"><span class="mk over">▲</span><b>'+esc(o.name)+'</b> '
      + o.ours+'% vs field '+o.field+'% (<b>+'+o.over+'</b>). '
      + (o.floorKeeps != null ? 'If he hits his floor, the set keeps <b>'+o.floorKeeps
          + '%</b> of its chance at the top 1%; his ceiling adds '+o.ceilingAdds+'%. ' : '')
      + (o.peers.length ? '<span class="muted">Same-range peers: '
          + o.peers.map(q => esc(q.name)+' '+q.ours+'% (field '+q.field+'%)').join(' · ')
          + '</span>' : '<span class="muted">No same-range peer within $600.</span>')
      + '</div>';
  });
  const a = f.adds, addTxt = [];
  if(a.cheap.length) addTxt.push('<b>Cheap:</b> '+a.cheap.map(x => esc(x.name)+' (in '+x.n+')').join(' · '));
  if(a.mid.length) addTxt.push('<b>Mid:</b> '+a.mid.map(x => esc(x.name)+' (in '+x.n+')').join(' · '));
  if(a.stud.length) addTxt.push('<b>Studs:</b> '+a.stud.map(x => esc(x.name)+' (in '+x.n
                                 + (x.min ? ', min '+x.min : '')+')').join(' · '));
  if(addTxt.length) h += '<div class="note info"><span class="lbl">Added to your pool</span>'
    + addTxt.join(' &nbsp; ') + '</div>';
  if(f.cores.length){
    h += '<div class="note info"><span class="lbl">Cores</span>'
      + f.cores.map(c => esc(c.name)+' in '+c.n+' '
          + (c.why ? '<span class="mk over">⚠</span> <span class="muted">'+esc(c.why)+'</span>'
                   : '<span class="mk ok">✓</span>')).join(' · ')
      + (f.coreGame ? '<br><span class="muted">'+esc(f.coreGame)+'</span>' : '') + '</div>';
  }
  if(f.mostUsed.length){
    h += '<div class="note info"><span class="lbl">Most used</span>'
      + f.mostUsed.map(m => esc(m.name)+' '+m.pct+'% <span class="muted">(field '+m.field+'%)</span>').join(' · ')
      + '</div>';
  }
  f.shown.forEach(n => { h += '<div class="note '+n.type+'">'+esc(n.text)+'</div>'; });
  return h;
}

function detailsHtml(d){
  const all = (d.notes||[]).concat(d.coach||[]);
  if(!all.length) return '';
  return '<details class="alldetails"><summary>All build details ('+all.length+')</summary>'
    + all.map(n => '<div class="note '+n.type+'">'+esc(n.text)+'</div>').join('')
    + '</details>';
}

function render(d){
  let h = '';
  if(d.error || !d.info){
    (d.notes||[]).forEach(n => {
      h += '<div class="note '+n.type+'">'+esc(n.text)+'</div>';
    });
    if(d.error){
      h += '<div class="note warn"><b>'+esc(d.error)+'</b></div>';
      $('#out').innerHTML = h; return;
    }
  } else {
    h += infoHtml(d);
  }
  const s = d.summary;
  if(d.format) setFmt(d.format, true);
  $('#slate').textContent = slateLabel(d.teams||[]);
  const armName = k => k === 'vendor' ? 'Stokastic' : (k === 'mine' ? 'your pool' : k);
  const arms = Object.entries(s.arms).map(([k,v]) => armName(k)+' '+v).join(' / ');
  const sd = d.format !== 'classic';
  h += '<div class="cards">'
    + card(s.n, 'lineups ('+arms+')')
    + (sd ? card(s.captains, 'distinct captains') : '')
    + card('$'+s.salaryLo.toLocaleString()+'–'+s.salaryHi.toLocaleString(), 'salary used')
    + card(s.projAvg, 'avg projection')
    + card(s.ownAvg, 'avg ownership sum')
    + (s.distinct !== undefined ? card(s.distinct, 'distinct players')
                                : card(s.dupeAvg, 'avg expected duplicates'))
    + '</div>';
  if(s.small) h += '<div class="note info"><span class="lbl">20-max ('+s.small.n+')</span>'
    + s.small.exposure.players.slice(0, 8).map(p => esc(p.name)+' '+p.pct.toFixed(0)
        + '% <span class="muted">(field '+p.own.toFixed(0)+'%)</span>').join(' · ') + '</div>';
  h += '<div style="font-size:12.5px;color:var(--muted);margin-bottom:6px">'
     + esc(s.shapeLabel) + ': '
     + Object.entries(s.splits).map(([k,v]) => esc(k)+' × '+v).join(' · ')
     + (sd && s.topCaptains.length ? '<br>Top captains: '
        + s.topCaptains.map(c => esc(c[0])+' '+c[1]).join(' · ') : '')
     + '</div>';
  const views = d.exposures || [];
  if(views.length > 1){
    h += '<div style="margin:10px 0 4px;font-size:13px">Exposure for '
      + '<select id="expsel" style="width:auto;display:inline-block">'
      + views.map((v, i) => '<option value="'+i+'">'+esc(v.label)+'</option>').join('')
      + '</select> <span class="muted">— "field" is Stokastic\'s projected ownership</span></div>';
  }
  h += '<div id="expbox">' + (views.length
        ? exposureHtml(views[0].exposure, views[0].n, sd, views[0].label)
        : exposureHtml(d.exposure, s.n, sd)) + '</div>';
  const nOff = (d.exposure && d.exposure.players || []).filter(p => p.off).length;
  if(nOff) h += '<div class="picknote" style="margin:8px 0"><span class="offsheet">'
    + 'name</span> = not on your sheet (' + nOff + ' of them below)'
    + '</div>';
  h += '<div class="tblwrap"><table><thead><tr>'
     + '<th>#</th><th>arm</th><th>shape</th><th>roster, in DK slot order</th>'
     + '<th class="num">salary</th><th class="num">proj</th>'
     + '<th class="num">own</th>'
     + '</tr></thead><tbody>';
  const who = p => '<span style="color:var(--muted)">'+p.slot+'</span> '
    + (p.off ? '<span class="offsheet" title="not on your sheet">' + esc(p.name) + '</span>'
             : (p.core ? '<span class="coremark" title="core">' + esc(p.name) + '</span>'
                       : esc(p.name)))
    + (p.slot === 'CPT' ? '' : ' <span style="color:var(--muted)">('+p.team+')</span>');
  d.lineups.forEach((l,i) => {
    h += '<tr><td class="num">'+(i+1)+'</td>'
      + '<td><span class="arm '+l.source+'">'+armName(l.source)+'</span></td>'
      + '<td>'+esc(l.shape)+'</td>'
      + '<td>'+l.players.map((p,j) => j===0 && sd ? '<span class="cpt">'+who(p)+'</span>'
                                                  : who(p)).join(', ')+'</td>'
      + '<td class="num">'+l.salary.toLocaleString()+'</td>'
      + '<td class="num">'+l.proj.toFixed(1)+'</td>'
      + '<td class="num">'+l.ownSum.toFixed(0)+'</td></tr>';
  });
  h += '</tbody></table></div>';
  if(d.info) h += detailsHtml(d);
  $('#out').innerHTML = h;
  const es = $('#expsel');
  if(es) es.addEventListener('change', () => {
    const v = views[+es.value];
    $('#expbox').innerHTML = exposureHtml(v.exposure, v.n, sd, v.label);
  });
  if(d.dkCsv){
    $('#dl').style.display = '';
    $('#status').textContent = 'Logged '+d.lineups.length+' entries for later grading.';
  } else {
    $('#status').textContent = 'No DK upload file — see the notes above.';
  }
}

function card(v, label){
  return '<div class="card"><b>'+esc(String(v))+'</b><span>'+esc(label)+'</span></div>';
}
function esc(s){
  return String(s).replace(/[&<>"']/g, c =>
    ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
}

// ---- late swap ----
let swapResult = null;
$('#ls').addEventListener('click', async () => {
  const b = $('#ls'); b.disabled = true;
  b.innerHTML = '<span class="spin"></span>Checking every lineup…';
  $('#welcome').style.display = 'none'; $('#lsdl').style.display = 'none';
  try {
    const res = await fetch('/api/lateswap', {
      method:'POST', headers:{'Content-Type':'application/json'},
      body: JSON.stringify({proj: files.proj, dk: files.dk, standings: files.standings,
        standingsMore: (files.standingsMore || []).filter(Boolean),
        options: {standingsNames: files.standingsNames,
                  fileInfo: {names: {proj: fileNames.proj, dk: fileNames.dk, standings: files.standingsNames},
                             saved: {proj: fileTimes.proj, dk: fileTimes.dk, standings: fileTimes.standings}},
                  pool: [...sel.pool].join('\n'), cores: [...sel.core].join('\n'),
                  remove: $('#remove').value,
                  capPlayers: $('#capplayers').value}})
    });
    swapResult = await res.json();
    renderSwap(swapResult);
  } catch(e) {
    $('#out').innerHTML = '<div class="note warn">'+e.message+'</div>';
  }
  b.disabled = false; b.innerHTML = '&#8635; Late swap';
});

function renderSwap(r){
  if(r.error){ $('#out').innerHTML = '<div class="note warn"><b>'+esc(r.error)+'</b></div>'; return; }
  let h = '';
  (r.notes||[]).forEach(n => { h += '<div class="note '+n.type+'">'+esc(n.text)+'</div>'; });
  h += '<div class="cards">' + card(r.changed+' of '+r.entries, 'lineups to change')
     + (r.policy ? card(r.policy, r.policyText || 'policy')
        : r.outsOnly ? card('outs and late news', 'policy: players who are out get replaced; a new starter goes in where he is the better play')
        : card(r.mode === 'news' ? 'news only' : (r.noNewsSwaps ? 'free + bars' : 'bad news only'), 'policy')
          + card('+'+r.bars.news+' / '+(r.bars.noNews ? '+'+r.bars.noNews : 'off'), 'bar: news / no news'))
     + (r.winLine ? card(r.winLine, 'projected FINAL top-1% line') : '') + '</div>';
  h += '<div class="picknote" style="margin:6px 0">Untick any swap you do not want; '
     + 'the download keeps that entry exactly as entered. "Now" is the live score, '
     + '"left" is player-minutes still on the clock, "final" is the projected finish.</div>';
  h += '<div class="tblwrap"><table><thead><tr><th>use</th><th></th><th>entry</th><th>contest</th>'
     + '<th class="num">now</th><th class="num">left</th><th class="num">final</th>'
     + '<th class="num">pct</th><th>change</th><th class="num">gain</th><th>why</th>'
     + '</tr></thead><tbody>';
  r.swaps.forEach((s,i) => {
    const sw = !s.keep && !s.error;
    const why = s.error ? s.error : (sw ? (s.forced ? 'news: ' : 'no news, cleared the bar')
              + (s.news||[]).join('; ') : (s.hold || ''));
    h += '<tr><td>' + (sw ? '<input type="checkbox" class="usesw" data-i="'+i+'" checked>' : '')
      + '</td><td>'+(s.before ? '<button class="swaptoggle" data-i="'+i+'">lineup</button>' : '')
      + '</td><td>'+esc(s.entryId)+'</td><td>'+esc((s.contest||'').slice(0,26))+'</td>'
      + '<td class="num">'+(s.banked==null?'—':s.banked)+'</td>'
      + '<td class="num">'+(s.timeLeft==null?'—':s.timeLeft)+'</td>'
      + '<td class="num">'+(s.projFinal==null?'—':s.projFinal)+'</td>'
      + '<td class="num">'+(s.pct==null?'—':s.pct.toFixed(1)+'%')+'</td>'
      + '<td style="white-space:normal;min-width:220px;max-width:360px">'+(sw ? '<span class="down">OUT</span> '+esc(s.out.join(', '))
                    +' &rarr; <span class="up">IN</span> '+esc(s['in'].join(', ')) : 'hold')+'</td>'
      + '<td class="num">'+(s.gain==null?'':'+'+s.gain)+'</td>'
      + '<td style="white-space:normal;max-width:320px">'+esc(why)+'</td></tr>'
      + '<tr class="cmprow" id="cw'+i+'" style="display:none"><td colspan="11"></td></tr>';
  });
  h += '</tbody></table></div>';
  $('#out').innerHTML = h;
  document.querySelectorAll('#out .swaptoggle').forEach(b =>
    b.addEventListener('click', () => toggleCmp(+b.dataset.i, b)));
  $('#lsdl').style.display = r.dkCsv ? '' : 'none';
}

// WNBA's drawdown: what you entered beside what the swap would enter, the
// changed slots lit. 🔒 locked, ★ core, ◇ off your pool.
function cmpTable(title, roster, other){
  const names = new Set((other||[]).map(p => p.name));
  const rows = roster.map(p => '<tr'+(names.has(p.name) ? '' : ' class="diff"')+'>'
    + '<td class="slot">'+esc(p.slot)+'</td>'
    + '<td>'+esc(p.name)+(p.locked ? ' <span class="lockmark">🔒</span>' : '')
    + (p.core ? ' <span class="tag">★</span>' : '')
    + (p.offPool ? ' <span class="tag">◇</span>' : '')+'</td>'
    + '<td class="num">'+esc(p.team)+'</td>'
    + '<td class="num">$'+p.salary.toLocaleString()+'</td>'
    + '<td class="num">'+p.proj+' pr</td>'
    + '<td class="num">'+p.own+'%</td></tr>').join('');
  const sal = roster.reduce((a,p) => a+p.salary, 0);
  const pr = roster.reduce((a,p) => a+p.proj, 0);
  return '<div><h5>'+title+'</h5><table><tbody>'+rows+'</tbody><tfoot><tr>'
    + '<td class="slot"></td><td>total</td><td class="num"></td>'
    + '<td class="num">$'+sal.toLocaleString()+'</td>'
    + '<td class="num">'+pr.toFixed(1)+'</td><td class="num"></td></tr></tfoot></table></div>';
}
function toggleCmp(i, btn){
  const row = $('#cw'+i), s = swapResult.swaps[i];
  if(row.style.display !== 'none'){ row.style.display = 'none'; btn.textContent = 'lineup'; return; }
  const cell = row.firstElementChild;
  if(!cell.innerHTML)
    cell.innerHTML = '<div class="cmp">' + cmpTable('You entered', s.before, s.after)
      + cmpTable(s.keep ? 'Unchanged' : 'Proposed', s.after, s.before) + '</div>';
  row.style.display = ''; btn.textContent = 'hide';
}

$('#lsdl').addEventListener('click', () => {
  if(!swapResult) return;
  const use = new Set([...document.querySelectorAll('.usesw')].filter(c => c.checked)
                      .map(c => +c.dataset.i));
  const lines = [swapResult.csvHeader];
  swapResult.swaps.forEach((s,i) => {
    if(s.rowBefore) lines.push(use.has(i) ? s.rowAfter : s.rowBefore);
  });
  const b = new Blob([lines.join('\n') + '\n'], {type:'text/csv'});
  const a = document.createElement('a');
  a.href = URL.createObjectURL(b); a.download = 'DKEntries_NBA_lateswap.csv'; a.click();
});

$('#dl').addEventListener('click', () => {
  if(!result || !result.dkCsv) return;
  const b = new Blob([result.dkCsv], {type:'text/csv'});
  const a = document.createElement('a');
  a.href = URL.createObjectURL(b);
  a.download = 'DKEntries_NBA_' + (fmt === 'classic' ? 'classic' : 'showdown')
             + '_upload.csv';
  a.click();
});
</script>
</body>
</html>
"""
