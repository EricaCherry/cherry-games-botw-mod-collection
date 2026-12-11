# -*- coding: utf-8 -*-
"""
Polycule House — Local Web Dialogue & Quest Editor
Run: python dialogue_editor.py
Opens at http://127.0.0.1:8765

Features:
  - Edit Purah + all 15 romance partners + Amali's Kass walk-in divorce scene
  - Live BotW choice pill preview with strict <= 22 character counter (green/red)
  - Live 3-line BotW dialogue box wrap & page-count preview
  - Edit Side Quest title, Adventure Log Desc / Step1 / Finish, menu buttons, and every dialogue branch
  - Save directly to partners_data.json (Ctrl+S)
  - One-click "Build Mod + SWMM+ Merge + Sync to Steam Deck" right from the browser!
"""
import json
import os
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DIR = os.path.dirname(os.path.abspath(__file__))
JSON_PATH = os.path.join(DIR, 'partners_data.json')
PY_EXE = r'C:\Users\etert\.gemini\antigravity\scratch\savage-wind\tools-mod\venv\Scripts\python.exe'
BUILD_SCRIPT = os.path.join(DIR, 'build_polycule_mod.py')
SWMM_EXE = r'C:\Users\etert\.gemini\antigravity\scratch\savage-wind\swmm-windows\swmm.exe'
ZIP_PATH = os.path.join(DIR, 'Polycule_House_Switch.zip')
PORT = int(os.environ.get('POLY_EDITOR_PORT', '8765'))

BUILD_STATE = {'running': False, 'status': 'idle', 'log': ''}
BUILD_LOCK = threading.Lock()


def run_build_pipeline(deploy_deck: bool):
    with BUILD_LOCK:
        BUILD_STATE['running'] = True
        BUILD_STATE['status'] = 'running'
        BUILD_STATE['log'] = '=== Starting Polycule House build ===\n'

    def append_log(s: str):
        with BUILD_LOCK:
            BUILD_STATE['log'] += s

    try:
        steps = [
            ('Building Polycule_House_Switch.zip', [PY_EXE, BUILD_SCRIPT]),
        ]
        if deploy_deck:
            ps_cmd = (
                f'& "{SWMM_EXE}" uninstall 11 2>&1 | ForEach-Object {{ "$_" }}; '
                f'& "{SWMM_EXE}" -D install "{ZIP_PATH}" 2>&1 | ForEach-Object {{ "$_" }}'
            )
            steps.append(('Merging in SWMM+', ['powershell', '-NoProfile', '-Command', ps_cmd]))
            steps.append((
                'Syncing merged overlay to Steam Deck',
                ['wsl', '-u', 'root', 'bash', '-c',
                 "sed -i 's/\\r$//' /mnt/c/Users/etert/.gemini/antigravity/scratch/savage-wind/scripts/sync_overlay_to_deck.sh && "
                 "bash /mnt/c/Users/etert/.gemini/antigravity/scratch/savage-wind/scripts/sync_overlay_to_deck.sh"]
            ))

        for title, cmd in steps:
            append_log(f'\n--- {title} ---\n')
            proc = subprocess.Popen(
                cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding='utf-8', errors='replace', cwd=DIR
            )
            for line in proc.stdout:
                append_log(line)
            rc = proc.wait()
            if rc != 0:
                append_log(f'\n[ERROR] Step "{title}" exited with code {rc}\n')
                with BUILD_LOCK:
                    BUILD_STATE['status'] = 'error'
                    BUILD_STATE['running'] = False
                return

        append_log('\n=== ALL DONE! Ready to playtest! ===\n')
        with BUILD_LOCK:
            BUILD_STATE['status'] = 'done'
            BUILD_STATE['running'] = False
    except Exception as e:
        append_log(f'\n[EXCEPTION] {e}\n')
        with BUILD_LOCK:
            BUILD_STATE['status'] = 'error'
            BUILD_STATE['running'] = False


HTML_PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Cherry Games — Polycule House Dialogue Editor</title>
<style>
  :root {
    --bg: #11161b;
    --panel: #192129;
    --card: #202a34;
    --border: #314150;
    --gold: #e6c678;
    --cyan: #58d5f5;
    --green: #69d98c;
    --red: #f27474;
    --text: #eef3f7;
    --muted: #93a7b8;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0; font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
    background: var(--bg); color: var(--text); height: 100vh; display: flex; flex-direction: column; overflow: hidden;
  }
  header {
    display: flex; align-items: center; justify-content: space-between;
    padding: 10px 18px; background: #0d1216; border-bottom: 1px solid var(--border); gap: 12px;
  }
  header h1 { margin: 0; font-size: 16px; color: var(--gold); letter-spacing: 0.4px; }
  .toolbar { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
  button {
    background: #263442; color: var(--text); border: 1px solid var(--border);
    padding: 7px 13px; border-radius: 7px; cursor: pointer; font-size: 13px; font-weight: 600;
    transition: background .15s, border-color .15s;
  }
  button:hover { background: #314354; border-color: var(--cyan); }
  button.primary { background: #265947; border-color: var(--green); color: #eafff2; }
  button.primary:hover { background: #2f7059; }
  button.gold { background: #5a4923; border-color: var(--gold); color: #fff7df; }
  button.gold:hover { background: #735c2c; }
  button:disabled { opacity: 0.5; cursor: not-allowed; }
  .status-pill { font-size: 12px; color: var(--muted); padding: 4px 10px; border-radius: 99px; background: #182028; }
  .status-pill.dirty { color: var(--gold); border: 1px solid #6b592c; }
  .status-pill.saved { color: var(--green); }
  .status-pill.err { color: var(--red); border: 1px solid #7a3333; }

  .layout { display: flex; flex: 1; min-height: 0; }
  aside {
    width: 245px; background: var(--panel); border-right: 1px solid var(--border);
    display: flex; flex-direction: column; overflow-y: auto; padding: 10px;
  }
  .search {
    width: 100%; padding: 7px 10px; margin-bottom: 8px; border-radius: 6px;
    border: 1px solid var(--border); background: #10161c; color: var(--text); font-size: 13px;
  }
  .nav-item {
    display: flex; align-items: center; justify-content: space-between;
    padding: 8px 10px; margin-bottom: 4px; border-radius: 7px; cursor: pointer;
    border: 1px solid transparent; font-size: 13px;
  }
  .nav-item:hover { background: #23303d; }
  .nav-item.active { background: #263847; border-color: var(--cyan); color: #fff; }
  .badge {
    font-size: 10px; padding: 2px 6px; border-radius: 99px; font-weight: 700; text-transform: uppercase;
    background: #2b3947; color: var(--muted);
  }
  .badge.Gerudo { background: #4a2d24; color: #ffb399; }
  .badge.Sheikah { background: #2c284a; color: #c4b5ff; }
  .badge.Hylian { background: #244032; color: #9ff0be; }
  .badge.Zora { background: #1d3c4d; color: #8be2ff; }
  .badge.Rito { background: #3f3822; color: #ffe08a; }
  .badge.Coach { background: #4c2642; color: #fface5; }
  .warn-dot { color: var(--red); font-weight: 800; margin-left: 4px; }

  main { flex: 1; overflow-y: auto; padding: 20px 26px 80px; }
  .section {
    background: var(--panel); border: 1px solid var(--border); border-radius: 10px;
    padding: 16px 18px; margin-bottom: 18px;
  }
  .section h2 {
    margin: 0 0 12px; font-size: 15px; color: var(--gold);
    border-bottom: 1px solid var(--border); padding-bottom: 7px;
    display: flex; align-items: center; justify-content: space-between;
  }
  .meta-bar {
    display: flex; flex-wrap: wrap; gap: 10px; margin-bottom: 12px; font-size: 12px; color: var(--muted);
  }
  .meta-chip { background: #141c23; border: 1px solid var(--border); padding: 4px 10px; border-radius: 6px; }
  .meta-chip b { color: var(--cyan); }

  .field { margin-bottom: 12px; }
  .field label {
    display: flex; justify-content: space-between; align-items: center;
    font-size: 12px; color: var(--muted); margin-bottom: 5px; font-weight: 600;
  }
  input[type="text"], textarea {
    width: 100%; background: #10161c; color: var(--text); border: 1px solid var(--border);
    border-radius: 7px; padding: 8px 10px; font-size: 13.5px; font-family: inherit; line-height: 1.45;
  }
  input[type="text"]:focus, textarea:focus { outline: none; border-color: var(--cyan); }
  textarea { resize: vertical; min-height: 68px; }

  .grid2 { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
  .step-card {
    background: var(--card); border: 1px solid var(--border); border-radius: 8px; padding: 13px; margin-bottom: 12px;
  }
  .step-title { font-size: 13px; font-weight: 700; color: var(--cyan); margin-bottom: 8px; }

  .pill-wrap { display: flex; align-items: center; gap: 8px; }
  .botw-pill {
    flex: 1; background: rgba(15, 22, 28, 0.92); color: #f6f4e8;
    border: 1.5px solid #8a8368; border-radius: 999px; padding: 6px 14px; font-size: 13px;
    font-weight: 600;
  }
  .botw-pill.good { border-color: #4f9e6f; }
  .botw-pill.bad { border-color: #9e5f5f; }
  .botw-pill.over { border-color: var(--red); background: #36191c; }
  .char-count { font-size: 11px; font-weight: 700; min-width: 52px; text-align: right; color: var(--green); }
  .char-count.over { color: var(--red); }

  .botw-box {
    margin-top: 6px; padding: 9px 13px; border-radius: 8px;
    background: rgba(10, 14, 18, 0.85); border: 1px solid #3c4b59;
    font-family: Georgia, serif; font-size: 13px; color: #f4f1e3; white-space: pre-wrap; line-height: 1.45;
  }
  .page-tag { font-size: 10px; color: var(--gold); font-family: 'Segoe UI', sans-serif; float: right; }

  #logDrawer {
    position: fixed; bottom: 0; left: 245px; right: 0; background: #0a0e12;
    border-top: 2px solid var(--cyan); max-height: 260px; display: none; flex-direction: column;
  }
  #logDrawer.open { display: flex; }
  .log-head {
    display: flex; justify-content: space-between; align-items: center;
    padding: 6px 14px; background: #131b22; font-size: 12px; font-weight: 700; color: var(--cyan);
  }
  #logBody {
    margin: 0; padding: 10px 14px; overflow-y: auto; font-size: 12px;
    font-family: Consolas, monospace; color: #cbe0f0; white-space: pre-wrap; flex: 1;
  }
</style>
</head>
<body>
<header>
  <h1>Cherry Games — Polycule House Dialogue &amp; Quest Editor</h1>
  <div class="toolbar">
    <span id="statusPill" class="status-pill">Loaded</span>
    <button id="btnSave" class="primary" onclick="saveData()">Save (Ctrl+S)</button>
    <button id="btnBuild" onclick="triggerBuild(false)">Build Mod .zip</button>
    <button id="btnDeploy" class="gold" onclick="triggerBuild(true)">Save, Merge &amp; Sync to Steam Deck</button>
  </div>
</header>

<div class="layout">
  <aside>
    <input class="search" id="searchBox" placeholder="Filter characters..." oninput="renderSidebar()">
    <div id="sidebarList"></div>
  </aside>
  <main id="editorMain"></main>
</div>

<div id="logDrawer">
  <div class="log-head">
    <span id="logTitle">Build Log</span>
    <button style="padding:2px 8px;font-size:11px" onclick="document.getElementById('logDrawer').classList.remove('open')">Hide</button>
  </div>
  <pre id="logBody"></pre>
</div>

<script>
const MAX_PILL = 22;
let DATA = null;
let ACTIVE = 'PURAH';
let DIRTY = false;

function wrapBotw(text, width=44) {
  const out = [];
  for (const para of (text || '').split('\n')) {
    const words = para.split(/\s+/).filter(Boolean);
    if (!words.length) { out.push(''); continue; }
    let line = words[0];
    for (let i = 1; i < words.length; i++) {
      if (line.length + 1 + words[i].length <= width) line += ' ' + words[i];
      else { out.push(line); line = words[i]; }
    }
    out.push(line);
  }
  return out;
}

function previewHTML(text) {
  const lines = wrapBotw(text, 44);
  const pages = Math.max(1, Math.ceil(lines.length / 3));
  const shown = lines.slice(0, 3).join('\n');
  const extra = pages > 1 ? `\n… (+${pages - 1} more box${pages > 2 ? 'es' : ''})` : '';
  return `<div class="botw-box"><span class="page-tag">${pages} box${pages>1?'es':''}</span>${esc(shown + extra)}</div>`;
}

function esc(s) {
  return String(s ?? '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}

function countOverflows(p) {
  const pills = [p.menu_btn, p.gift_btn, p.intro.c1_good, p.intro.c1_bad, p.intro.c2_good, p.intro.c2_bad, p.intro.c3_good, p.intro.c3_bad];
  return pills.filter(s => (s || '').length > MAX_PILL).length;
}

function countPurahOverflows(pr) {
  const ks = ['Poly_Purah_Btn','Poly_Purah_Sp_Gerudo','Poly_Purah_Sp_Sheikah','Poly_Purah_Sp_Hylian','Poly_Purah_Sp_More','Poly_Purah_Sp_Zora','Poly_Purah_Sp_Rito','Poly_Purah_Sp_Back','Poly_Purah_Sp_Done'];
  return ks.filter(k => (pr[k] || '').length > MAX_PILL).length;
}

function setStatus(txt, cls='') {
  const el = document.getElementById('statusPill');
  el.textContent = txt;
  el.className = 'status-pill ' + cls;
}

function markDirty() {
  DIRTY = true;
  setStatus('Unsaved changes', 'dirty');
  renderSidebar();
}

function renderSidebar() {
  const q = (document.getElementById('searchBox').value || '').toLowerCase();
  const list = document.getElementById('sidebarList');
  let html = '';
  const pOver = countPurahOverflows(DATA.purah);
  if (!q || 'purah dating coach'.includes(q)) {
    html += `<div class="nav-item ${ACTIVE==='PURAH'?'active':''}" onclick="selectItem('PURAH')">
      <span>Purah ${pOver?`<span class="warn-dot" title="${pOver} button(s) > 22 chars">!</span>`:''}</span>
      <span class="badge Coach">Coach</span>
    </div>`;
  }
  DATA.partners.forEach((p, idx) => {
    const hay = `${p.name} ${p.species} ${p.spot_name} ${p.dish_name} ${p.gem_name}`.toLowerCase();
    if (q && !hay.includes(q)) return;
    const ov = countOverflows(p);
    html += `<div class="nav-item ${ACTIVE===idx?'active':''}" onclick="selectItem(${idx})">
      <span>${idx+1}. ${esc(p.name)}${p.kass_divorce?' + Kass':''} ${ov?`<span class="warn-dot" title="${ov} button(s) > 22 chars">!</span>`:''}</span>
      <span class="badge ${esc(p.species)}">${esc(p.species)}</span>
    </div>`;
  });
  list.innerHTML = html;
}

function pillField(label, value, onExpr, cls='') {
  const len = (value || '').length;
  const over = len > MAX_PILL;
  return `<div class="field">
    <label>${esc(label)} <span class="char-count ${over?'over':''}">${len} / ${MAX_PILL}</span></label>
    <div class="pill-wrap">
      <input type="text" class="botw-pill ${cls} ${over?'over':''}" value="${esc(value)}"
        oninput="${onExpr}; updatePillCounter(this)">
    </div>
  </div>`;
}

function textAreaField(label, value, onExpr, preview=true) {
  return `<div class="field">
    <label>${esc(label)}</label>
    <textarea oninput="${onExpr}; ${preview?'updatePreview(this)':''}">${esc(value)}</textarea>
    ${preview ? previewHTML(value) : ''}
  </div>`;
}

function updatePillCounter(inp) {
  const len = inp.value.length;
  const over = len > MAX_PILL;
  inp.classList.toggle('over', over);
  const cnt = inp.closest('.field').querySelector('.char-count');
  cnt.textContent = `${len} / ${MAX_PILL}`;
  cnt.classList.toggle('over', over);
}

function updatePreview(ta) {
  const box = ta.nextElementSibling;
  if (box && box.classList.contains('botw-box')) {
    const tmp = document.createElement('div');
    tmp.innerHTML = previewHTML(ta.value);
    box.replaceWith(tmp.firstElementChild);
  }
}

function selectItem(id) {
  ACTIVE = id;
  renderSidebar();
  renderEditor();
  document.getElementById('editorMain').scrollTop = 0;
}

function renderEditor() {
  const main = document.getElementById('editorMain');
  if (ACTIVE === 'PURAH') {
    const pr = DATA.purah;
    main.innerHTML = `
      <div class="section">
        <h2>Purah — 124-Year-Old Species Dating Coach <span>(Hateno Ancient Tech Lab)</span></h2>
        <div class="meta-bar">
          <span class="meta-chip">Actor: <b>Npc_AncientDoctor</b></span>
          <span class="meta-chip">Menu integration: <b>In-place natural choice expansion</b></span>
        </div>
        ${pillField('Choice button added to Purah\'s dialogue menu', pr.Poly_Purah_Btn, `DATA.purah.Poly_Purah_Btn=this.value; markDirty()`, 'good')}
        ${textAreaField('Menu 1 Prompt (Gerudo / Sheikah / Hylian)', pr.Poly_Purah_Menu1, `DATA.purah.Poly_Purah_Menu1=this.value; markDirty()`)}
        <div class="grid2">
          ${pillField('Menu 1 — Button 1', pr.Poly_Purah_Sp_Gerudo, `DATA.purah.Poly_Purah_Sp_Gerudo=this.value; markDirty()`)}
          ${pillField('Menu 1 — Button 2', pr.Poly_Purah_Sp_Sheikah, `DATA.purah.Poly_Purah_Sp_Sheikah=this.value; markDirty()`)}
          ${pillField('Menu 1 — Button 3', pr.Poly_Purah_Sp_Hylian, `DATA.purah.Poly_Purah_Sp_Hylian=this.value; markDirty()`)}
          ${pillField('Menu 1 — Button 4 (More)', pr.Poly_Purah_Sp_More, `DATA.purah.Poly_Purah_Sp_More=this.value; markDirty()`)}
        </div>
        ${textAreaField('Menu 2 Prompt (Zora / Rito)', pr.Poly_Purah_Menu2, `DATA.purah.Poly_Purah_Menu2=this.value; markDirty()`)}
        <div class="grid2">
          ${pillField('Menu 2 — Button 1', pr.Poly_Purah_Sp_Zora, `DATA.purah.Poly_Purah_Sp_Zora=this.value; markDirty()`)}
          ${pillField('Menu 2 — Button 2', pr.Poly_Purah_Sp_Rito, `DATA.purah.Poly_Purah_Sp_Rito=this.value; markDirty()`)}
          ${pillField('Menu 2 — Button 3 (Back)', pr.Poly_Purah_Sp_Back, `DATA.purah.Poly_Purah_Sp_Back=this.value; markDirty()`)}
          ${pillField('Menu 2 — Button 4 (Done)', pr.Poly_Purah_Sp_Done, `DATA.purah.Poly_Purah_Sp_Done=this.value; markDirty()`)}
        </div>
      </div>
      <div class="section">
        <h2>Species Dating Advice (Edit how subtle or hinty you want!)</h2>
        ${textAreaField('Gerudo Advice', pr.Poly_Purah_Tip_Gerudo, `DATA.purah.Poly_Purah_Tip_Gerudo=this.value; markDirty()`)}
        ${textAreaField('Sheikah Advice', pr.Poly_Purah_Tip_Sheikah, `DATA.purah.Poly_Purah_Tip_Sheikah=this.value; markDirty()`)}
        ${textAreaField('Hylian Advice', pr.Poly_Purah_Tip_Hylian, `DATA.purah.Poly_Purah_Tip_Hylian=this.value; markDirty()`)}
        ${textAreaField('Zora Advice', pr.Poly_Purah_Tip_Zora, `DATA.purah.Poly_Purah_Tip_Zora=this.value; markDirty()`)}
        ${textAreaField('Rito Advice', pr.Poly_Purah_Tip_Rito, `DATA.purah.Poly_Purah_Tip_Rito=this.value; markDirty()`)}
        ${textAreaField('Purah Closing Advice', pr.Poly_Purah_Outro, `DATA.purah.Poly_Purah_Outro=this.value; markDirty()`)}
      </div>`;
    return;
  }

  const idx = ACTIVE;
  const p = DATA.partners[idx];
  const ref = `DATA.partners[${idx}]`;

  let kassHtml = '';
  if (p.kass_divorce) {
    kassHtml = `<div class="section">
      <h2>Special Scene — Kass Walk-In &amp; Dramatic Divorce (Flight Range)</h2>
      ${textAreaField('1. Kass walks in', p.kass_divorce.kass_1, `${ref}.kass_divorce.kass_1=this.value; markDirty()`)}
      ${textAreaField('2. Amali reacts', p.kass_divorce.amali_1, `${ref}.kass_divorce.amali_1=this.value; markDirty()`)}
      ${textAreaField('3. Kass explains why he is here', p.kass_divorce.kass_2, `${ref}.kass_divorce.kass_2=this.value; markDirty()`)}
      ${textAreaField('4. Amali fires back', p.kass_divorce.amali_2, `${ref}.kass_divorce.amali_2=this.value; markDirty()`)}
      ${textAreaField('5. Kass theatrical realization', p.kass_divorce.kass_3, `${ref}.kass_divorce.kass_3=this.value; markDirty()`)}
      ${textAreaField('6. Kass divorces her & exits', p.kass_divorce.kass_4, `${ref}.kass_divorce.kass_4=this.value; markDirty()`)}
      ${textAreaField('7. Amali celebrates & moves to Hateno', p.kass_divorce.amali_3, `${ref}.kass_divorce.amali_3=this.value; markDirty()`)}
    </div>`;
  }

  main.innerHTML = `
    <div class="section">
      <h2>${esc(p.name)} <span class="badge ${esc(p.species)}">${esc(p.species)}</span></h2>
      <div class="meta-bar">
        <span class="meta-chip">Vanilla NPC: <b>${esc(p.orig_npc)}</b></span>
        <span class="meta-chip">Date Spot: <b>${esc(p.spot_name)}</b> (${esc(p.date_unit)})</span>
        <span class="meta-chip">Favorite Dish: <b>${esc(p.dish_name)}</b> (${esc(p.dish_actor)})</span>
        <span class="meta-chip">Gemstone: <b>${esc(p.gem_name)}${p.gem_alt_name?' / '+esc(p.gem_alt_name):''}</b></span>
      </div>
      <div class="grid2">
        <div class="field">
          <label>Side Quest Title (Banner &amp; Adventure Log)</label>
          <input type="text" value="${esc(p.quest_title)}" oninput="${ref}.quest_title=this.value; markDirty()">
        </div>
        ${pillField('Menu Button Added to Her Vanilla Choice Box', p.menu_btn, `${ref}.menu_btn=this.value; markDirty()`, 'good')}
      </div>
      ${textAreaField('Adventure Log — Started (Desc)', p.quest_desc, `${ref}.quest_desc=this.value; markDirty()`, false)}
      ${textAreaField('Adventure Log — After Dish Shown (Step1)', p.quest_step1, `${ref}.quest_step1=this.value; markDirty()`, false)}
      ${textAreaField('Adventure Log — Completed (Finish)', p.quest_finish, `${ref}.quest_finish=this.value; markDirty()`, false)}
    </div>

    <div class="section">
      <h2>Stage A — 3-Step Charismatic Dating Dialogue Tree</h2>
      <div class="step-card">
        <div class="step-title">Step 1: Opening Flirt</div>
        ${textAreaField(p.name + "'s opening line", p.intro.hook, `${ref}.intro.hook=this.value; markDirty()`)}
        <div class="grid2">
          ${pillField('Good Choice (advances to Step 2)', p.intro.c1_good, `${ref}.intro.c1_good=this.value; markDirty()`, 'good')}
          ${pillField('Awkward/Fail Choice', p.intro.c1_bad, `${ref}.intro.c1_bad=this.value; markDirty()`, 'bad')}
        </div>
        ${textAreaField(p.name + "'s Fail 1 response", p.intro.fail1, `${ref}.intro.fail1=this.value; markDirty()`)}
      </div>

      <div class="step-card">
        <div class="step-title">Step 2: Deepening Connection</div>
        ${textAreaField(p.name + "'s Step 2 question", p.intro.q2, `${ref}.intro.q2=this.value; markDirty()`)}
        <div class="grid2">
          ${pillField('Good Choice (advances to Step 3)', p.intro.c2_good, `${ref}.intro.c2_good=this.value; markDirty()`, 'good')}
          ${pillField('Awkward/Fail Choice', p.intro.c2_bad, `${ref}.intro.c2_bad=this.value; markDirty()`, 'bad')}
        </div>
        ${textAreaField(p.name + "'s Fail 2 response", p.intro.fail2, `${ref}.intro.fail2=this.value; markDirty()`)}
      </div>

      <div class="step-card">
        <div class="step-title">Step 3: Date Invitation (Triggers Side Quest Started!)</div>
        ${textAreaField(p.name + "'s Step 3 invitation", p.intro.q3, `${ref}.intro.q3=this.value; markDirty()`)}
        <div class="grid2">
          ${pillField('Accept Date Choice', p.intro.c3_good, `${ref}.intro.c3_good=this.value; markDirty()`, 'good')}
          ${pillField('Decline / Chickened Out Choice', p.intro.c3_bad, `${ref}.intro.c3_bad=this.value; markDirty()`, 'bad')}
        </div>
        ${textAreaField(p.name + "'s Fail 3 response", p.intro.fail3, `${ref}.intro.fail3=this.value; markDirty()`)}
        ${textAreaField(p.name + "'s Accept line (give hints without spoiling if you prefer!)", p.intro.accept, `${ref}.intro.accept=this.value; markDirty()`)}
        ${textAreaField(p.name + "'s Reminder line (if you ask her again before the date)", p.intro.remind, `${ref}.intro.remind=this.value; markDirty()`)}
      </div>
    </div>

    <div class="section">
      <h2>Stages B–D — Interactive Date Menu at ${esc(p.spot_name)}</h2>
      ${textAreaField('Date Menu Greeting (when Linkle is clothed -> A: A snack! / B: A gift! / C: Enjoy the view.)', p.date_lines.menu_greet || '', `${ref}.date_lines.menu_greet=this.value; markDirty()`)}
      ${textAreaField('Option A (Snack) — Craving Hint when Linkle does NOT have ' + p.dish_name + ' yet', p.date_lines.greet, `${ref}.date_lines.greet=this.value; markDirty()`)}
      ${textAreaField('Option A (Snack) — Hold-It Prompt (dish in pouch -> ask Linkle to hold it out)', p.date_lines.hold_it, `${ref}.date_lines.hold_it=this.value; markDirty()`)}
      ${textAreaField('Option A (Snack) — Dish Swoon (right before fade-to-black sharing scene!)', p.date_lines.swoon, `${ref}.date_lines.swoon=this.value; markDirty()`)}
      <div class="grid2">
        ${textAreaField('Option A (Snack) — Fade-to-Black Shared-Meal Line (dish deleted in the dark!)', p.date_lines.snack_fade || '', `${ref}.date_lines.snack_fade=this.value; markDirty()`)}
        ${textAreaField('Option A (Snack) — Post-Meal Glow Line (after fade-in & repeat snack talks)', p.date_lines.snack_after || '', `${ref}.date_lines.snack_after=this.value; markDirty()`)}
      </div>
      ${textAreaField('Option B (Gift) — If Linkle picks Gift before sharing a snack', p.date_lines.snack_need_first || '', `${ref}.date_lines.snack_need_first=this.value; markDirty()`)}
      ${textAreaField('Option B (Gift) — Need Gemstone Hint (when Linkle does not have ' + p.gem_name + ' yet)', p.date_lines.need_gem, `${ref}.date_lines.need_gem=this.value; markDirty()`)}
      <div class="grid2">
        ${textAreaField('Option B (Gift) — Offer Gemstone Prompt', p.date_lines.offer_gem, `${ref}.date_lines.offer_gem=this.value; markDirty()`)}
        ${pillField('Gift Gemstone Button', p.gift_btn, `${ref}.gift_btn=this.value; markDirty()`, 'good')}
      </div>
      ${textAreaField('Option B (Gift) — Confession &amp; Move-In Line', p.date_lines.confess, `${ref}.date_lines.confess=this.value; markDirty()`)}
      ${textAreaField('Option "Enjoy the view." Line', p.date_lines.view_line || '', `${ref}.date_lines.view_line=this.value; markDirty()`)}
    </div>

    <div class="section">
      <h2>Special — Stripped Outfit Blush &amp; Fade-to-Black Voice Scene</h2>
      ${textAreaField('Reaction when Linkle strips to base outfit (unlocks "Come closer...")', p.date_lines.naked_react || '', `${ref}.date_lines.naked_react=this.value; markDirty()`)}
      <div class="grid2">
        ${textAreaField('Fade-to-Black Voice Line 1 (plays character gasp clip in the dark)', p.date_lines.naked_fade_1 || '', `${ref}.date_lines.naked_fade_1=this.value; markDirty()`)}
        ${textAreaField('Fade-to-Black Voice Line 2 (plays character giggle/sigh clip in the dark)', p.date_lines.naked_fade_2 || '', `${ref}.date_lines.naked_fade_2=this.value; markDirty()`)}
      </div>
      ${textAreaField('Blushing Aftermath Line (when screen fades back in)', p.date_lines.naked_after || '', `${ref}.date_lines.naked_after=this.value; markDirty()`)}
    </div>

    ${kassHtml}

    <div class="section">
      <h2>Stage E1 — Living Together Solo (When Only ${esc(p.name)} Lives at Linkle's House)</h2>
      ${textAreaField('Solo Morning Line', (p.solo_home_lines||['','',''])[0], `${ref}.solo_home_lines=${ref}.solo_home_lines||['','','']; ${ref}.solo_home_lines[0]=this.value; markDirty()`)}
      ${textAreaField('Solo Afternoon Line', (p.solo_home_lines||['','',''])[1], `${ref}.solo_home_lines=${ref}.solo_home_lines||['','','']; ${ref}.solo_home_lines[1]=this.value; markDirty()`)}
      ${textAreaField('Solo Evening / Night Line', (p.solo_home_lines||['','',''])[2], `${ref}.solo_home_lines=${ref}.solo_home_lines||['','','']; ${ref}.solo_home_lines[2]=this.value; markDirty()`)}
    </div>

    <div class="section">
      <h2>Stage E2 — Living in Linkle's Polycule House (When 2+ Girls Live There)</h2>
      ${textAreaField('Polycule Morning Line', p.home_lines[0], `${ref}.home_lines[0]=this.value; markDirty()`)}
      ${textAreaField('Polycule Afternoon Line', p.home_lines[1], `${ref}.home_lines[1]=this.value; markDirty()`)}
      ${textAreaField('Polycule Evening / Night Line', p.home_lines[2], `${ref}.home_lines[2]=this.value; markDirty()`)}
    </div>
  `;
}

function totalOverflows() {
  return countPurahOverflows(DATA.purah) + DATA.partners.reduce((a, p) => a + countOverflows(p), 0);
}

async function saveData() {
  const ov = totalOverflows();
  if (ov > 0) {
    setStatus(`Fix ${ov} button(s) > 22 chars first!`, 'err');
    alert(`There are ${ov} choice button(s) longer than 22 characters (marked with ! in the sidebar). Shorten them so they don't overflow BotW's choice box!`);
    return false;
  }
  const r = await fetch('/api/data', {
    method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(DATA)
  });
  if (!r.ok) { setStatus('Save failed!', 'err'); return false; }
  DIRTY = false;
  setStatus('Saved to partners_data.json!', 'saved');
  return true;
}

let pollTimer = null;
async function triggerBuild(deployDeck) {
  if (!(await saveData())) return;
  document.getElementById('logDrawer').classList.add('open');
  document.getElementById('logTitle').textContent = deployDeck
    ? 'Building, Merging in SWMM+ & Syncing to Steam Deck...'
    : 'Building Polycule_House_Switch.zip...';
  document.getElementById('btnBuild').disabled = true;
  document.getElementById('btnDeploy').disabled = true;
  await fetch('/api/build', {
    method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({deploy: deployDeck})
  });
  if (pollTimer) clearInterval(pollTimer);
  pollTimer = setInterval(async () => {
    const st = await (await fetch('/api/build_status')).json();
    const lb = document.getElementById('logBody');
    lb.textContent = st.log;
    lb.scrollTop = lb.scrollHeight;
    if (!st.running) {
      clearInterval(pollTimer);
      document.getElementById('btnBuild').disabled = false;
      document.getElementById('btnDeploy').disabled = false;
      setStatus(st.status === 'done' ? (deployDeck ? 'Deployed to Deck!' : 'Mod .zip built!') : 'Build error (see log)', st.status === 'done' ? 'saved' : 'err');
    }
  }, 800);
}

document.addEventListener('keydown', e => {
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 's') {
    e.preventDefault();
    saveData();
  }
});

(async () => {
  DATA = await (await fetch('/api/data')).json();
  renderSidebar();
  renderEditor();
})();
</script>
</body>
</html>
"""


class EditorHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def _send(self, code: int, ctype: str, body: bytes):
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == '/' or self.path.startswith('/?'):
            self._send(200, 'text/html; charset=utf-8', HTML_PAGE.encode('utf-8'))
        elif self.path == '/api/data':
            raw = open(JSON_PATH, 'rb').read()
            self._send(200, 'application/json; charset=utf-8', raw)
        elif self.path == '/api/build_status':
            with BUILD_LOCK:
                payload = json.dumps(BUILD_STATE).encode('utf-8')
            self._send(200, 'application/json; charset=utf-8', payload)
        else:
            self._send(404, 'text/plain', b'Not found')

    def do_POST(self):
        length = int(self.headers.get('Content-Length', '0'))
        body = self.rfile.read(length)
        if self.path == '/api/data':
            data = json.loads(body.decode('utf-8'))
            # Atomic write to partners_data.json
            tmp = JSON_PATH + '.tmp'
            with open(tmp, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            os.replace(tmp, JSON_PATH)
            self._send(200, 'application/json', b'{"ok":true}')
        elif self.path == '/api/build':
            req = json.loads(body.decode('utf-8') or '{}')
            deploy = bool(req.get('deploy', False))
            with BUILD_LOCK:
                if BUILD_STATE['running']:
                    self._send(409, 'application/json', b'{"error":"already running"}')
                    return
            threading.Thread(target=run_build_pipeline, args=(deploy,), daemon=True).start()
            self._send(200, 'application/json', b'{"started":true}')
        else:
            self._send(404, 'text/plain', b'Not found')


def main():
    srv = ThreadingHTTPServer(('127.0.0.1', PORT), EditorHandler)
    print(f'Polycule House Dialogue Editor running at http://127.0.0.1:{PORT}/', flush=True)
    srv.serve_forever()


if __name__ == '__main__':
    main()
