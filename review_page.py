"""人の確認ページ review.html を作る。

スマホで片手で使える記入画面。保存は GitHub のトークン（その人の端末のブラウザにだけ保存）で
human_review.csv を直接書き換える。書き換わると GitHub Actions が一覧と各ページを作り直す。
トークンが無い人には、読むだけの一覧として働く。
"""
import csv, json, os, html

OWNER, REPO, BRANCH = 'ryomakom', 'ai-news-incidents', 'main'
EDITABLE = ['title_ja', 'outlet', 'what_happened', 'ai_role', 'human_check', 'discovered_by', 'response', 'harm']


def render(base, csv_path):
    from theme import head, mast
    inc = {r['id']: r for r in json.load(open(os.path.join(base, 'incidents.json'), encoding='utf-8'))}
    rows = list(csv.DictReader(open(csv_path, encoding='utf-8-sig')))
    cases = []
    for h in rows:
        r = inc[h['ID']]
        cases.append({'id': r['id'], 'rank': int(h['優先順位']), 'pri': h['優先度'], 'why': h['優先の理由'],
                      'title': r['title_ja'], 'date': r['date'], 'country': r['country'],
                      'f': {k: r.get(k, '') or '' for k in EDITABLE}, 'orig': r.get('edited_from', {}),
                      'conf': r['confidence'], 'sources': [u for u in r['sources'] if u.startswith('https://')],
                      'h': {k: h[k] for k in ['確認した', '確認した人', '確認日', '結果', '直した点・メモ']}})
    done = sum(1 for h in rows if h['確認した'] == '済')
    data = json.dumps(cases, ensure_ascii=False).replace('<', '\\u003c')
    cfg = json.dumps({'owner': OWNER, 'repo': REPO, 'branch': BRANCH, 'path': 'human_review.csv', 'edits': 'human_edits.json'})
    doc = (head('AI報道事故の確認台帳') + CSS + '</style></head><body>'
           + mast('review.html', '人の目による確認', '掲載している事例を、人が出典を開いて確かめる。優先順に並べてあり、ここで結果を記入できる。', human=(done, len(rows)))
           + BODY.replace('{DATA}', data).replace('{CFG}', cfg))
    open(os.path.join(base, 'review.html'), 'w', encoding='utf-8').write(doc)


CSS = r"""
.rvtop{position:sticky;top:env(safe-area-inset-top,0px);z-index:5;background:var(--paper);border-bottom:1px solid var(--rule)}
.rvtop .wrap{padding-block:12px 10px}
.row1{display:flex;align-items:baseline;gap:10px;flex-wrap:wrap}
.row1 h2{margin:0;font-size:17px}
.prog{margin-left:auto;font-size:13px;color:var(--ink2);white-space:nowrap}
.prog b{font:500 17px/1 var(--f-mono);color:var(--accent)}
.pbar{height:4px;background:var(--rule);border-radius:2px;margin:8px 0 10px;overflow:hidden}
.pbar i{display:block;height:100%;background:var(--accent);width:0;transition:width .3s}
.segs{display:flex;gap:6px;flex-wrap:wrap}
.seg{border:1px solid var(--rule);background:var(--sheet);color:var(--ink2);border-radius:999px;padding:4px 12px;font:13px/1.5 var(--f-body);cursor:pointer;min-height:32px}
.seg[aria-pressed="true"]{background:var(--accent);border-color:var(--accent);color:var(--sheet)}
.keybtn{margin-left:auto}
.rvnote{font-size:13px;color:var(--ink2);background:var(--tint);border-radius:6px;padding:8px 12px;margin:10px 0 0}
.rvnote[hidden]{display:none}
.keybox{background:var(--sheet);border:1px solid var(--rule);border-radius:8px;padding:14px;margin-top:10px;font-size:14px}
.keybox[hidden]{display:none}
.keybox ol{padding-left:1.2em;margin:6px 0 10px;color:var(--ink2)}.keybox li{margin:3px 0}
.keyrow{display:flex;gap:8px;flex-wrap:wrap}
.keyrow input{flex:1 1 220px}
main.rv{padding-block:12px 60px}
.list{list-style:none;margin:0;padding:0;display:grid;gap:8px}
.card{display:grid;grid-template-columns:2.4em minmax(0,1fr);gap:4px 10px;width:100%;text-align:left;background:var(--sheet);border:1px solid var(--rule);border-radius:8px;padding:12px;cursor:pointer;font:inherit;color:inherit}
.card:active{background:var(--tint)}
.rk{font:500 13px/1.6 var(--f-mono);color:var(--ink3);text-align:right}
.ttl{font-weight:700;line-height:1.5}
.cmeta{grid-column:2;display:flex;flex-wrap:wrap;gap:4px 10px;align-items:center;font-size:12px;color:var(--ink3)}
.pri{font:700 11px/1.6 var(--f-mono);border:1px solid currentColor;border-radius:3px;padding:0 5px}
.pA{color:var(--alert)}.pB{color:var(--warn)}.pC{color:var(--ink3)}
.st{font-size:12px;font-weight:500;border-radius:999px;padding:1px 9px;white-space:nowrap}
.st.none{color:var(--ink3);border:1px dashed var(--rule)}
.st.r0{background:var(--accent);color:var(--sheet)}.st.r1{background:var(--warn);color:var(--sheet)}.st.r2{background:var(--alert);color:var(--sheet)}.st.r3{background:var(--note);color:var(--sheet)}
.empty{color:var(--ink2);text-align:center;padding:32px 0}
.back{display:inline-flex;align-items:center;gap:6px;background:none;border:0;color:var(--accent);padding:8px 0;cursor:pointer;font:14px var(--f-body)}
.dt h3{font:700 19px/1.45 var(--f-disp);margin:6px 0 6px;text-wrap:balance}
.dt .cmeta{margin-bottom:12px}
.why{font-size:13px;color:var(--ink2);margin:0 0 14px}
.claims{background:var(--sheet);border:1px solid var(--rule);border-radius:8px;padding:4px 14px;margin:0 0 14px}
.claims div{padding:10px 0;border-top:1px solid var(--rule)}.claims div:first-child{border-top:0}
.claims dt{font-size:12px;color:var(--ink3)}.claims dd{margin:2px 0 0;line-height:1.75}
.dt .label{margin:18px 0 8px}
.srcs{list-style:none;margin:0;padding:0;display:grid;gap:6px}
.srcs a{display:block;background:var(--sheet);border:1px solid var(--rule);border-radius:8px;padding:10px 12px;color:var(--accent);text-decoration:none;word-break:break-all;font-size:13px;min-height:44px}
.srcs a b{display:block;color:var(--ink);font-weight:500;font-size:14px}
.res{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.rb{border:1.5px solid var(--rule);background:var(--sheet);color:var(--ink);border-radius:8px;padding:12px 8px;font:700 15px var(--f-body);cursor:pointer;min-height:48px}
.rb[aria-pressed="true"].r0{background:var(--accent);border-color:var(--accent);color:var(--sheet)}
.rb[aria-pressed="true"].r1{background:var(--warn);border-color:var(--warn);color:var(--sheet)}
.rb[aria-pressed="true"].r2{background:var(--alert);border-color:var(--alert);color:var(--sheet)}
.rb[aria-pressed="true"].r3{background:var(--note);border-color:var(--note);color:var(--sheet)}
.dt textarea,.rv input[type=text],.rv input[type=password]{width:100%;border:1px solid var(--rule);border-radius:8px;background:var(--sheet);color:var(--ink);font:16px var(--f-body);padding:10px 12px}
.dt textarea{resize:vertical;line-height:1.7;overflow-y:hidden}
#memo{min-height:5em;transition:min-height .15s}
#memo:focus{min-height:max(200px,35vh);outline:2px solid var(--accent);outline-offset:1px}
.memohint{font-size:12px;color:var(--ink2);margin:-4px 0 8px}
.claimhead{display:flex;align-items:baseline;gap:8px;margin:18px 0 8px}
.claimhead .label{margin:0}
.editbtn{margin-left:auto;background:var(--sheet);border:1px solid var(--accent);color:var(--accent);border-radius:999px;padding:5px 14px;font:13px var(--f-body);cursor:pointer;min-height:34px}
.editbtn[aria-pressed="true"]{background:var(--accent);color:var(--sheet)}
.edtag{font-size:11px;color:var(--warn);border:1px solid currentColor;border-radius:3px;padding:0 5px;margin-left:6px;white-space:nowrap}
.eds{display:grid;gap:14px;background:var(--sheet);border:1px solid var(--accent);border-radius:8px;padding:14px;margin:0 0 14px}
.eds label{display:block;font-size:12px;color:var(--ink3);margin-bottom:4px}
.eds textarea{min-height:6em;font-size:16px;padding:10px 12px;transition:min-height .15s}
.eds textarea:focus{min-height:max(240px,45vh);outline:2px solid var(--accent);outline-offset:1px}
.eds textarea.chg{border-color:var(--warn);box-shadow:0 0 0 1px var(--warn)}
.orig{font-size:13px;color:var(--ink2);margin-top:6px}
.orig summary{cursor:pointer;color:var(--ink3)}
.orig p{margin:4px 0;line-height:1.7;background:var(--tint);border-radius:6px;padding:6px 10px}
.revert{background:none;border:0;color:var(--accent);font:13px var(--f-body);padding:4px 0;cursor:pointer}
.edhint{font-size:12px;color:var(--ink2);margin:0}
.actions{display:flex;gap:8px;margin-top:16px;flex-wrap:wrap}
.save{flex:1 1 60%;background:var(--accent);color:var(--sheet);border:0;border-radius:8px;padding:14px;font:700 15px var(--f-body);cursor:pointer;min-height:50px}
.save:disabled{opacity:.45;cursor:default}
.undo,.plain-btn{flex:1 1 30%;background:none;border:1px solid var(--rule);border-radius:8px;padding:12px;color:var(--ink2);cursor:pointer;font:14px var(--f-body)}
.saved{font-size:13px;color:var(--ink2);margin-top:10px}
.toast{position:fixed;left:50%;bottom:calc(env(safe-area-inset-bottom,0px) + 20px);transform:translateX(-50%);background:var(--ink);color:var(--sheet);padding:10px 16px;border-radius:999px;font-size:14px;z-index:30;opacity:0;transition:opacity .2s;pointer-events:none;max-width:calc(100vw - 32px);text-align:center}
.toast.on{opacity:1}
"""

BODY = r"""
<div class="rvtop"><div class="wrap">
  <div class="row1"><h2>確認の進み具合</h2><span class="prog"><b id="nDone">0</b>／<span id="nAll">0</span>件</span></div>
  <div class="pbar"><i id="barFill"></i></div>
  <div class="segs" role="group" aria-label="絞り込み">
    <button type="button" class="seg" data-f="todo" aria-pressed="true">まだ</button>
    <button type="button" class="seg" data-f="done" aria-pressed="false">確認済み</button>
    <button type="button" class="seg" data-f="all" aria-pressed="false">すべて</button>
    <button type="button" class="seg" data-p="A" aria-pressed="false">優先度Aだけ</button>
    <button type="button" class="seg keybtn" id="keyBtn" aria-expanded="false">保存の鍵</button>
  </div>
  <p class="rvnote" id="note" hidden></p>
  <div class="keybox" id="keyBox" hidden>
    <b>記入結果を保存するには、GitHubのトークン（鍵）が要ります</b>
    <ol>
      <li><a href="https://github.com/settings/personal-access-tokens/new" target="_blank" rel="noopener">GitHubの「Fine-grained token」作成画面</a>を開く。</li>
      <li>Repository access で「Only select repositories」を選び、このリポジトリ（ai-news-incidents）だけを選ぶ。</li>
      <li>Permissions の「Contents」を「Read and write」にする。期限は短めに。</li>
      <li>できたトークンを下に貼る。この端末のブラウザにだけ保存され、ほかには送られない（GitHubへの保存のときだけ使う）。</li>
    </ol>
    <div class="keyrow"><input type="password" id="keyIn" autocomplete="off" placeholder="github_pat_…" aria-label="GitHubのトークン"><button type="button" class="save" id="keySave" style="flex:0 0 auto;padding:10px 18px;min-height:0">保存</button></div>
    <div class="keyrow" style="margin-top:8px"><button type="button" class="plain-btn" id="keyDel">この端末から鍵を消す</button></div>
  </div>
</div></div>

<main class="wrap rv">
  <section id="listView"><ul class="list" id="list"></ul></section>
  <section id="detailView" class="dt" hidden></section>
</main>
<div class="toast" id="toast" role="status" aria-live="polite"></div>
<footer class="foot wrap">記録は human_review.csv。保存すると数分でサイトの一覧にも反映される。</footer>

<script type="application/json" id="cases">{DATA}</script>
<script>
(function(){
const CFG = {CFG};
const RESULTS = ['問題なし', '要修正', '掲載取りやめ', '判断保留'];
const HCOLS = ['確認した', '確認した人', '確認日', '結果', '直した点・メモ'];
const S = { cases: JSON.parse(document.getElementById('cases').textContent), h: {}, filter: 'todo', onlyA: false, current: null, busy: false };
S.cases.sort((a, b) => a.rank - b.rank);
S.cases.forEach(c => S.h[c.id] = c.h);
const $ = s => document.querySelector(s);
const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const today = () => { const d = new Date(); return d.getFullYear() + '-' + String(d.getMonth()+1).padStart(2,'0') + '-' + String(d.getDate()).padStart(2,'0'); };
const store = { get(k){ try { return localStorage.getItem(k) || ''; } catch(e){ return ''; } }, set(k,v){ try { v ? localStorage.setItem(k,v) : localStorage.removeItem(k); } catch(e){} } };
function toast(t){ const el = $('#toast'); el.textContent = t; el.classList.add('on'); clearTimeout(toast.t); toast.t = setTimeout(() => el.classList.remove('on'), 2600); }
function note(t){ const el = $('#note'); el.textContent = t || ''; el.hidden = !t; }
const token = () => store.get('gh_token');
function isDone(id){ return (S.h[id] || {})['確認した'] === '済'; }
function chip(id){
  const h = S.h[id] || {};
  if (h['確認した'] !== '済') return '<span class="st none">まだ</span>';
  const i = RESULTS.indexOf(h['結果']);
  return '<span class="st r' + (i < 0 ? 3 : i) + '">' + esc(h['結果'] || '済') + '</span>';
}
function host(u){ try { return new URL(u).hostname.replace(/^www\./,''); } catch(e){ return u; } }

/* CSV：Pythonのcsvモジュール（必要なときだけ二重引用符）と同じ形で読み書きする */
function parseCSV(t){
  const rows = []; let row = [], f = '', q = false;
  for (let i = 0; i < t.length; i++) {
    const c = t[i];
    if (q) { if (c === '"') { if (t[i+1] === '"') { f += '"'; i++; } else q = false; } else f += c; }
    else if (c === '"') q = true;
    else if (c === ',') { row.push(f); f = ''; }
    else if (c === '\n' || c === '\r') { if (c === '\r' && t[i+1] === '\n') i++; row.push(f); rows.push(row); row = []; f = ''; }
    else f += c;
  }
  if (f !== '' || row.length) { row.push(f); rows.push(row); }
  return rows;
}
const cell = v => /[",\r\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v;
const toCSV = rows => rows.map(r => r.map(cell).join(',')).join('\n') + '\n';
function b64decode(s){ const bin = atob(s.replace(/\n/g, '')); const u = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i); return new TextDecoder().decode(u); }
function b64encode(t){ const u = new TextEncoder().encode(t); let bin = ''; for (let i = 0; i < u.length; i += 0x8000) bin += String.fromCharCode.apply(null, u.subarray(i, i + 0x8000)); return btoa(bin); }
const api = p => 'https://api.github.com/repos/' + CFG.owner + '/' + CFG.repo + '/contents/' + p;
function headers(){ const h = { 'Accept': 'application/vnd.github+json' }; if (token()) h.Authorization = 'Bearer ' + token(); return h; }
async function getFile(p, missingOk){
  const r = await fetch(api(p) + '?ref=' + CFG.branch + '&t=' + Date.now(), { headers: headers(), cache: 'no-store' });
  if (missingOk && r.status === 404) return { sha: null, text: '' };
  if (!r.ok) throw { status: r.status };
  const j = await r.json();
  return { sha: j.sha, text: b64decode(j.content).replace(/^﻿/, '') };
}
function putFile(p, text, sha, message){
  const body = { message: message, content: b64encode(text), branch: CFG.branch }; if (sha) body.sha = sha;
  return fetch(api(p), { method: 'PUT', headers: Object.assign({ 'Content-Type': 'application/json' }, headers()), body: JSON.stringify(body) });
}
async function fetchCSV(){ const { sha, text } = await getFile(CFG.path); return { sha, rows: parseCSV(text) }; }
const FIELDS = [['title_ja', '題'], ['outlet', '媒体'], ['what_happened', '何が起きたか'], ['ai_role', 'AIの使われ方'], ['human_check', '媒体側の確認'], ['discovered_by', '見つけた人'], ['response', '媒体の対応'], ['harm', '被害・影響']];
const LABEL = Object.fromEntries(FIELDS);
const grow = t => { t.style.height = 'auto'; t.style.height = t.scrollHeight + 2 + 'px'; };
function applyRows(rows){
  const head = rows[0], ix = n => head.indexOf(n);
  rows.slice(1).forEach(r => { const id = r[ix('ID')]; if (!id) return; const h = {}; HCOLS.forEach(k => h[k] = r[ix(k)] || ''); S.h[id] = h; });
}
async function refresh(){
  try { const { rows } = await fetchCSV(); applyRows(rows); if (!S.current) renderList(); }
  catch (e) { if (e && e.status === 403) note('GitHubへの問い合わせが多すぎるため、最新の記録を読めませんでした。鍵を入れると読めます。'); }
}

function renderList(){
  const all = S.cases, done = all.filter(c => isDone(c.id)).length;
  $('#nDone').textContent = done; $('#nAll').textContent = all.length;
  $('#barFill').style.width = (all.length ? done / all.length * 100 : 0) + '%';
  let rows = all.filter(c => S.filter === 'all' || (S.filter === 'done') === isDone(c.id));
  if (S.onlyA) rows = rows.filter(c => c.pri === 'A');
  $('#list').innerHTML = rows.length ? rows.map(c =>
    '<li><button type="button" class="card" data-id="' + esc(c.id) + '"><span class="rk">' + c.rank + '</span><span class="ttl">' + esc(c.title) + '</span>' +
    '<span class="cmeta"><span class="pri p' + esc(c.pri) + '">' + esc(c.pri) + '</span>' + chip(c.id) + '<span>' + esc(c.date.slice(0,7)) + '</span><span>' + esc(c.country) + '</span></span></button></li>').join('')
    : '<li class="empty">' + (S.filter === 'todo' ? 'まだの事例はありません' : '該当する事例はありません') + '</li>';
}
function showDetail(id, push){
  const c = S.cases.find(x => x.id === id); if (!c) return showList(false);
  S.current = id;
  const h = S.h[id] || {};
  const pick = { result: h['確認した'] === '済' ? h['結果'] : '' };
  const tag = k => (k in c.orig) ? '<span class="edtag">人が書き換え</span>' : '';
  const claimsView = FIELDS.slice(1).map(([k, l]) => c.f[k] ? '<div><dt>' + l + tag(k) + '</dt><dd>' + esc(c.f[k]) + '</dd></div>' : '').join('');
  const claimsEdit = FIELDS.map(([k, l]) =>
    '<div><label for="ed_' + k + '">' + l + tag(k) + '</label><textarea id="ed_' + k + '" data-k="' + k + '">' + esc(c.f[k]) + '</textarea>' +
    ((k in c.orig) ? '<details class="orig"><summary>元の記述を見る</summary><p>' + (esc(c.orig[k]) || '（空欄）') + '</p><button type="button" class="revert" data-k="' + k + '">元の記述に戻す</button></details>' : '') + '</div>').join('');
  $('#detailView').innerHTML =
    '<button type="button" class="back" id="back">← 一覧へ</button>' +
    '<div class="cmeta"><span class="pri p' + esc(c.pri) + '">優先度' + esc(c.pri) + '</span><span class="mono">' + c.rank + '番</span><span>' + esc(c.date) + '</span><span>' + esc(c.country) + '</span><span class="mono">' + esc(c.id) + '</span>' + (c.conf === '争いあり' ? '<span>争いあり</span>' : '') + '</div>' +
    '<h3>' + esc(c.title) + '</h3><p class="why">優先の理由：' + esc(c.why) + '</p>' +
    '<p class="label">出典を開いて、下の記述と照らす</p><ul class="srcs">' + c.sources.map(u => '<li><a href="' + esc(u) + '" target="_blank" rel="noopener"><b>' + esc(host(u)) + '</b>' + esc(u) + '</a></li>').join('') + '</ul>' +
    '<div class="claimhead"><p class="label">確かめる記述</p><button type="button" class="editbtn" id="editBtn" aria-pressed="false">直接書き換える</button></div>' +
    '<dl class="claims" id="claimsView">' + claimsView + '</dl>' +
    '<div class="eds" id="claimsEdit" hidden><p class="edhint">直したい欄を書き換えて、下の「保存」を押すと、サイトの記述が置き換わります。元の記述は消えずに残ります。</p>' + claimsEdit + '</div>' +
    '<p class="label">結果</p><div class="res" role="group" aria-label="結果">' + RESULTS.map((t, i) => '<button type="button" class="rb r' + i + '" data-r="' + t + '" aria-pressed="' + (pick.result === t) + '">' + t + '</button>').join('') + '</div>' +
    '<p class="label"><label for="memo">直した理由・覚え書き</label></p><p class="memohint">記述そのものを直すときは、上の「直接書き換える」で。ここには、直した理由や根拠、気づいたことを残す。</p><textarea id="memo" placeholder="例：J-CASTの記事では発覚は外部からの指摘。出典のURLが切れていた">' + esc(h['直した点・メモ'] || '') + '</textarea>' +
    '<p class="label"><label for="who">確認した人（公開されます。頭文字など）</label></p><input type="text" id="who" autocomplete="off" value="' + esc(h['確認した人'] || store.get('checker') || 'ryomakom') + '">' +
    '<div class="actions"><button type="button" class="save" id="save"' + (pick.result ? '' : ' disabled') + '>' + (token() ? '保存して次へ' : '保存には鍵が要ります') + '</button>' +
    (h['確認した'] === '済' ? '<button type="button" class="undo" id="undo">まだに戻す</button>' : '') + '</div>' +
    '<p class="saved">' + (h['確認した'] === '済' ? '前回の保存：' + esc(h['確認日']) : '') + '</p>';
  $('#listView').hidden = true; $('#detailView').hidden = false; scrollTo(0, 0);
  if (push !== false) location.hash = id;
  $('#back').onclick = () => showList();
  const memo = $('#memo'); memo.addEventListener('input', () => grow(memo)); grow(memo);
  const eds = $('#claimsEdit');
  const changed = () => { const o = {}; eds.querySelectorAll('textarea').forEach(t => { const v = t.value.trim(); if (v !== c.f[t.dataset.k]) o[t.dataset.k] = v; }); return o; };
  const mark = () => { eds.querySelectorAll('textarea').forEach(t => t.classList.toggle('chg', t.value.trim() !== c.f[t.dataset.k])); };
  eds.querySelectorAll('textarea').forEach(t => t.addEventListener('input', () => { grow(t); mark(); }));
  eds.querySelectorAll('.revert').forEach(b => b.onclick = () => { const t = $('#ed_' + b.dataset.k); t.value = c.orig[b.dataset.k]; grow(t); mark(); });
  $('#editBtn').onclick = () => {
    const on = eds.hidden; eds.hidden = !on; $('#claimsView').hidden = on;
    $('#editBtn').setAttribute('aria-pressed', on); $('#editBtn').textContent = on ? '書き換えをやめる' : '直接書き換える';
    if (on) eds.querySelectorAll('textarea').forEach(grow);
    else eds.querySelectorAll('textarea').forEach(t => { t.value = c.f[t.dataset.k]; }), mark();
  };
  $('#detailView').querySelectorAll('.rb').forEach(b => b.onclick = () => {
    pick.result = b.dataset.r;
    $('#detailView').querySelectorAll('.rb').forEach(x => x.setAttribute('aria-pressed', x === b));
    $('#save').disabled = false;
  });
  $('#save').onclick = () => token() ? save(c, { '確認した': '済', '確認した人': $('#who').value.trim(), '確認日': today(), '結果': pick.result, '直した点・メモ': $('#memo').value.trim() }, false, changed()) : openKey();
  if ($('#undo')) $('#undo').onclick = () => save(c, { '確認した': '未', '確認した人': '', '確認日': '', '結果': '', '直した点・メモ': '' }, true);
}
function showList(push){
  S.current = null; $('#detailView').hidden = true; $('#listView').hidden = false;
  if (push !== false && location.hash) history.replaceState(null, '', location.pathname + location.search);
  renderList();
}
/* 書き換えた記述を human_edits.json に入れる。元の記述と同じに戻した欄は消す */
async function saveEdits(c, ch){
  const keys = Object.keys(ch); if (!keys.length) return;
  for (let attempt = 0; attempt < 3; attempt++) {
    const { sha, text } = await getFile(CFG.edits, true);
    const all = text.trim() ? JSON.parse(text) : {};
    const e = all[c.id] || {};
    keys.forEach(k => { const base = (k in c.orig) ? c.orig[k] : c.f[k]; if (ch[k] === base) delete e[k]; else e[k] = ch[k]; });
    if (Object.keys(e).length) all[c.id] = e; else delete all[c.id];
    const sorted = Object.fromEntries(Object.keys(all).sort().map(id => [id, all[id]]));
    const r = await putFile(CFG.edits, JSON.stringify(sorted, null, 1) + '\n', sha, '記述の書き換え: ' + c.id + '（' + keys.map(k => LABEL[k]).join('、') + '）');
    if (r.status === 409 || r.status === 422) continue;
    if (!r.ok) throw { status: r.status };
    keys.forEach(k => { if (!(k in c.orig)) c.orig[k] = c.f[k]; c.f[k] = ch[k]; if (c.orig[k] === c.f[k]) delete c.orig[k]; });
    if ('title_ja' in ch) c.title = ch.title_ja;
    return;
  }
  throw { status: 'conflict' };
}
async function save(c, vals, isUndo, ch){
  if (S.busy) return; S.busy = true;
  if (!isUndo) store.set('checker', vals['確認した人']);
  const btn = $(isUndo ? '#undo' : '#save'); btn.disabled = true; const label = btn.textContent; btn.textContent = '保存しています…';
  try { if (ch) await saveEdits(c, ch); }
  catch (e) {
    S.busy = false; btn.disabled = false; btn.textContent = label;
    if (e && (e.status === 401 || e.status === 403 || e.status === 404)) { toast('鍵が使えませんでした。期限や権限（Contents: Read and write）を確かめてください'); openKey(); }
    else toast(e && e.status === 'conflict' ? 'ほかの保存と重なりました。もう一度押してください' : '書き換えを保存できませんでした。もう一度押してください');
    return;
  }
  for (let attempt = 0; attempt < 2; attempt++) {
    try {
      const { sha, rows } = await fetchCSV();
      const head = rows[0], ix = n => head.indexOf(n);
      const row = rows.find((r, i) => i > 0 && r[ix('ID')] === c.id);
      if (!row) throw { status: 'norow' };
      HCOLS.forEach(k => row[ix(k)] = vals[k]);
      const r = await putFile(CFG.path, '﻿' + toCSV(rows), sha, (isUndo ? '確認を取り消し: ' : '確認結果: ') + c.id + (isUndo ? '' : ' ' + vals['結果']));
      if (r.status === 409 || r.status === 422) { continue; }
      if (!r.ok) throw { status: r.status };
      S.h[c.id] = vals; S.busy = false;
      toast(isUndo ? 'まだに戻しました' : '保存しました。数分でサイトの一覧にも反映されます');
      if (isUndo) return showDetail(c.id, false);
      const next = S.cases.find(x => !isDone(x.id) && x.rank > c.rank) || S.cases.find(x => !isDone(x.id));
      return next ? showDetail(next.id) : showList();
    } catch (e) {
      S.busy = false; btn.disabled = false; btn.textContent = label;
      if (e && (e.status === 401 || e.status === 403 || e.status === 404)) { toast('鍵が使えませんでした。期限や権限（Contents: Read and write）を確かめてください'); openKey(); }
      else toast('保存できませんでした。通信を確かめて、もう一度押してください');
      return;
    }
  }
  S.busy = false; btn.disabled = false; btn.textContent = label; toast('ほかの保存と重なりました。もう一度押してください');
}
function openKey(){ const b = $('#keyBox'); b.hidden = false; $('#keyBtn').setAttribute('aria-expanded', 'true'); $('#keyIn').focus(); scrollTo(0, 0); }
$('#keyBtn').onclick = () => { const b = $('#keyBox'); b.hidden = !b.hidden; $('#keyBtn').setAttribute('aria-expanded', String(!b.hidden)); };
$('#keySave').onclick = () => { const v = $('#keyIn').value.trim(); if (!v) return; store.set('gh_token', v); $('#keyIn').value = ''; $('#keyBox').hidden = true; keyState(); toast('鍵を保存しました'); refresh(); if (S.current) showDetail(S.current, false); };
$('#keyDel').onclick = () => { store.set('gh_token', ''); keyState(); toast('この端末から鍵を消しました'); if (S.current) showDetail(S.current, false); };
function keyState(){ $('#keyBtn').textContent = token() ? '保存の鍵：設定済み' : '保存の鍵'; note(token() ? '' : '今は読むだけです。記入結果を保存するには「保存の鍵」を設定してください。'); }
document.querySelectorAll('.seg[data-f], .seg[data-p]').forEach(b => b.addEventListener('click', () => {
  if (b.dataset.p) { S.onlyA = !S.onlyA; b.setAttribute('aria-pressed', S.onlyA); }
  else { S.filter = b.dataset.f; document.querySelectorAll('.seg[data-f]').forEach(x => x.setAttribute('aria-pressed', x === b)); }
  if (S.current) showList(); else renderList();
}));
$('#list').addEventListener('click', e => { const b = e.target.closest('.card'); if (b) showDetail(b.dataset.id); });
addEventListener('hashchange', () => { const id = decodeURIComponent(location.hash.slice(1)); if (id && id !== S.current) showDetail(id, false); else if (!id && S.current) showList(false); });
keyState(); renderList();
const start = decodeURIComponent(location.hash.slice(1)); if (start) showDetail(start, false);
refresh();
})();
</script>
</body></html>"""
