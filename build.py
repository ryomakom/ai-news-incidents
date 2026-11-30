"""raw/*.json を1冊の台帳 incidents.json にまとめ、一覧 index.html を作る。
url_status.tsv（id<TAB>HTTPコード<TAB>URL）があれば出典ごとの開閉結果を添える。
"""
import json, html, sys, os, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from collections import Counter

BASE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(BASE, 'raw')
status_path = sys.argv[1] if len(sys.argv) > 1 else None

files = [('overseas_outlets.json', '媒体が自分でAIを使った', '海外'),
         ('japan.json', None, '日本'),
         ('platforms_and_fakes.json', None, '海外')]

rows = []
for fn, grp, region in files:
    for r in json.load(open(os.path.join(RAW, fn), encoding='utf-8')):
        r = dict(r)
        r['region'] = region
        if grp:
            r['group'] = grp
        elif r['id'].startswith('PF'):
            r['group'] = 'ニュースを配る側のAI'
        elif r['id'].startswith('FK'):
            r['group'] = '偽物の取り違え'
        else:  # 日本
            r['group'] = '偽物の取り違え' if '取り違え' in r['ai_role'] else '媒体が自分でAIを使った'
        rows.append(r)

by = {r['id']: r for r in rows}

# 重複：ZDF（OS-29 と FK-11）は FK-11 に寄せる
if 'OS-29' in by and 'FK-11' in by:
    for u in by['OS-29']['sources']:
        if u not in by['FK-11']['sources']:
            by['FK-11']['sources'].append(u)
    by['FK-11']['notes'] = (by['FK-11'].get('notes') or '') + ' 海外媒体の担当分（旧OS-29）と重複していたため統合。'
    rows = [r for r in rows if r['id'] != 'OS-29']

# 外部の書き手（フリーランス・寄稿者・実在しない筆者）がAIを使い、媒体が見抜けずに載せた例。
# 媒体が自社の判断でAIや委託先を使った例（Gannett、SI、Hoodline、LAタイムズ等）はここに入れない。
EXTERNAL = {'OS-04', 'OS-16', 'OS-22', 'OS-24', 'OS-31', 'OS-32', 'OS-34', 'OS-38'}
for r in rows:
    if r['id'] in EXTERNAL:
        r['group'] = '外部の書き手がAIを使った'

# 人の確認で書き換えた記述。確認ページ review.html から human_edits.json に保存される。
# raw/ の元の記述は残し、ここで上書きする。元の記述は edited_from に持たせる。
EDITABLE = {'title_ja': '題', 'outlet': '媒体', 'what_happened': '何が起きたか', 'ai_role': 'AIの使われ方',
            'human_check': '媒体側の確認', 'discovered_by': '見つけた人', 'response': '媒体の対応', 'harm': '被害・影響'}
EDIT_PATH = os.path.join(BASE, 'human_edits.json')
edits = json.load(open(EDIT_PATH, encoding='utf-8-sig')) if os.path.exists(EDIT_PATH) else {}
for r in rows:
    r['edited_from'] = {}
    for k, v in edits.get(r['id'], {}).items():
        if k in EDITABLE and v != r.get(k, ''):
            r['edited_from'][k] = r.get(k, '')
            r[k] = v

excluded = [r for r in rows if r.get('excluded')]
rows = [r for r in rows if not r.get('excluded')]

# 対象に入れるか判断が要る境界例
BORDER = {
    'JP-01': '誤報ではなく、AI製の人物を写真集として売った使い方の問題',
    'JP-04': '報道機関ではなく企業が運営する地域PRメディア',
    'JP-08': '報道機関ではなくNPOのファクトチェック団体',
    'JP-09': '誤報ではなく著作権侵害',
    'JP-03': '本物をAI製と取り違えた逆向きの例',
}
for r in rows:
    r['border'] = BORDER.get(r['id'], '')

# AIの使われ方（あとのパターン分けの下ごしらえ。仮の振り分け）
def use_tag(r):
    a = r['ai_role'] + r['title_ja']
    if r['group'] == '偽物の取り違え':
        return '偽物の取り違え'
    if re.search(r'真偽判定|真偽・場所', a):
        return '真偽の判定'
    if re.search(r'架空の(筆者|記者)|記者名|筆者', a):
        return '架空の書き手'
    if re.search(r'翻訳|字幕|音声', a):
        return '翻訳・字幕・音声'
    if re.search(r'画像|写真|動画', a):
        return '画像・映像の加工'
    if re.search(r'真偽判定', a):
        return '真偽の判定'
    if re.search(r'見出し', a):
        return '見出しの生成'
    if re.search(r'要約|抽出|抜き出し|取材補助|回答', a):
        return '要約・取材の補助'
    if re.search(r'編集|手直し', a):
        return '原稿の手直し'
    return '記事の生成'
for r in rows:
    r['use_tag'] = use_tag(r)

# 出典の開閉
st = {}
if status_path and os.path.exists(status_path):
    for line in open(status_path, encoding='utf-8-sig'):
        p = line.rstrip('\n').split('\t')
        if len(p) == 3:
            st[(p[0], p[2])] = p[1]
for r in rows:
    r['source_status'] = []
    for u in r['sources']:
        code = st.get((r['id'], u)) or st.get(('OS-29', u)) or ''
        r['source_status'].append(code)
    r['all_sources_closed'] = bool(r['source_status']) and all(c and c not in ('200','308') for c in r['source_status'])

rows.sort(key=lambda r: r['date'])

# 掲載するのは、出典で確かめられた事例（確認済・争いあり）のうち、人の確認で「掲載見送り」になっていないもの
import csv
HR_PATH = os.path.join(BASE, 'human_review.csv')
def load_hr():
    if not os.path.exists(HR_PATH):
        return {}
    return {r['ID']: r for r in csv.DictReader(open(HR_PATH, encoding='utf-8-sig'))}
hr = load_hr()
for r in rows:
    r['published'] = r['confidence'] in ('確認済', '争いあり') and hr.get(r['id'], {}).get('結果', '') not in ('掲載見送り', '掲載取りやめ')
for r in excluded:
    r['published'] = False
json.dump(sorted(rows + excluded, key=lambda r: r['date']), open(os.path.join(BASE, 'incidents.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
withheld = [r for r in rows if not r['published']]
rows = [r for r in rows if r['published']]
import review
review.main()
hr = load_hr()
for r in rows:
    h = hr.get(r['id'], {})
    r['human_done'] = h.get('確認した', '') == '済'
    if r['human_done']:
        t = f"{h.get('結果', '')}（{h.get('確認日', '')}）"
        if h.get('直した点・メモ'):
            t += f"。{h['直した点・メモ']}"
    else:
        t = f"まだ（確認の優先順位 {h.get('優先順位', '')}番、優先度{h.get('優先度', '')}）"
    if r['edited_from']:
        t += '。人が書き換えた項目：' + '、'.join(EDITABLE[k] for k in EDITABLE if k in r['edited_from'])
    r['human_text'] = t

# ---------- HTML ----------
studies = [
    ('BBC「AIアシスタントのニュース回答」', '2025年2月', 'ChatGPT・Copilot・Gemini・Perplexityに100問。51%に重大な問題、BBC記事を出典にした回答の19%に事実の誤り、引用の13%は書き換えか実在しない', 'https://www.theregister.com/2025/02/12/bbc_ai_news_accuracy/'),
    ('EBU/BBC「News Integrity in AI Assistants」', '2025年10月', '18か国22の公共放送が14言語で3千件超を調査。45%に重大な問題、出典の問題31%、正確さの大きな問題20%、Geminiは76%', 'https://www.ebu.ch/news/2025/10/ai-s-systemic-distortion-of-news-is-consistent-across-languages-and-territories-international-study-by-public-service-broadcaste'),
    ('Tow Center/CJR「ChatGPT検索は記事をどう誤って示すか」', '2024年11月', '引用200件のうち153件で出典を一部または全部誤った。自信がないと認めたのは7回だけ', 'https://www.cjr.org/tow_center/how-chatgpt-misrepresents-publisher-content.php'),
    ('Tow Center/CJR「8つのAI検索の引用比較」', '2025年3月', '1,600問で全体の60%超を誤る。Perplexity 37%、ChatGPT検索 67%、Grok 3 94%', 'https://www.cjr.org/tow_center/we-compared-eight-ai-search-engines-theyre-all-bad-at-citing-news.php'),
    ('NewsGuard「AI False Claim Monitor」1年目', '2025年9月', '主なAI10種がニュースの偽の主張を35%で繰り返した（前年18%）。回答を断る割合は31%→0%', 'https://www.newsguardtech.com/ai-monitor/august-2025-ai-false-claim-monitor/'),
    ('Forum AIの調査（ワシントン・ポスト報道）', '2026年5月', '4つのAIに3,100問超。選挙の質問の約36%に誤り（Grokは約52%）。採点は同社のAI', 'https://www.nzherald.co.nz/technology/chatbots-struggle-with-news-accuracy-and-sourcing-ahead-of-us-midterms/HBNFPTZZ3RHHZLLL2O4BY5UC2Q/'),
    ('英Full Factの分析', '2026年8月', '2026年2月から検証中の主張をAIに尋ね続け、5か月で大きな誤り39件・誤答延べ67件', 'https://fullfact.org/technology/full-fact-analysis--ai-chatbots-misinformation/'),
]
catalogs = [
    ('Press Gazette「AI in journalism: Live tracker of scandals and mistakes」', '34件（2026年10月13日更新）。媒体側の事例が中心で、今回いちばん役に立った', 'https://pressgazette.co.uk/publishers/digital-journalism/ai-journalism-mistakes/'),
    ('AI Incident Database', '全体1,700件超。報道関係は「journalism」などの関係者別ページ', 'https://incidentdatabase.ai/'),
    ('OECD AI Incidents Monitor', '報道に限らない総合DB', 'https://oecd.ai/en/incidents'),
    ('Vibe Graveyard「vibe-journalism」タグ', '43件。個人運営なので手がかりとしてだけ使う', 'https://vibegraveyard.ai/tags/vibe-journalism/'),
]
pending = [
    '独Tagesspiegelの元編集者がAIで書いたことを示さず論評（2026年6月）',
    '米ABCがAI加工の映像からレバノン大統領の偽の発言を伝えた（2026年3月）',
    'Gizmodoスペイン語版が記者をやめさせ機械翻訳に置き換え（2023年8月）',
    '豪ARNのラジオ局CADAがAIの司会者を明かさず使用（2025年4月）',
    'Clickout Media傘下のゲーム系サイトが記者を解雇し架空経歴のAI記者に（2026年2月）',
    'Brown Brothers Mediaが架空の筆者名でAI記事（2026年9月）',
    '架空の専門家が専門家紹介サービス経由でForbesなどに30回以上引用（2026年9月）',
    '英テレグラフの記事にAIの編集メモが残った（2026年5月、一次確認できず）',
    'マドゥロ氏拘束のAI画像を「複数のネット媒体が本物として報道」（2026年1月、媒体名が出ず）',
]

E = html.escape
groups = ['媒体が自分でAIを使った', '外部の書き手がAIを使った', 'ニュースを配る側のAI', '偽物の取り違え']
gc = Counter(r['group'] for r in rows)
rc = Counter(r['region'] for r in rows)
uc = Counter(r['use_tag'] for r in rows)
yc = Counter(r['date'][:4] for r in rows)
n_unc = sum(1 for r in rows if r['confidence'] != '確認済')
n_human = sum(1 for r in rows if r['human_done'])
n_closed = sum(1 for r in rows if r['all_sources_closed'])


from theme import head, mast

def src_html(r):
    out = []
    for u, c in zip(r['sources'], r['source_status']):
        dom = re.sub(r'^https?://(www\.)?', '', u).split('/')[0]
        badge = ''
        if c and c not in ('200', '308'):
            badge = f' <span class="st mono" title="こちらの環境から開けず">{E(c)}</span>'
        out.append(f'<li><a href="{E(u)}" target="_blank" rel="noopener">{E(dom)}</a>{badge}</li>')
    return '<ul class="src">' + ''.join(out) + '</ul>'

cards = []
for r in rows:
    flags = []
    if r['confidence'] == '争いあり':
        flags.append('<span class="flag unc">争いあり</span>')
    elif r['confidence'] != '確認済':
        flags.append('<span class="flag unc">一部未確認</span>')
    if r['border']:
        flags.append(f'<span class="flag bd" title="{E(r["border"])}">境界例</span>')
    if r['all_sources_closed']:
        flags.append('<span class="flag bad">出典が開けず</span>')
    if r['human_done']:
        flags.append('<span class="flag ok">人が確認・修正済み</span>')
    search = ' '.join(str(r.get(k, '')) for k in ['id', 'outlet', 'title_ja', 'what_happened', 'country', 'ai_role', 'notes'])
    def dd(label, key):
        v = r.get(key) or ''
        return f'<dt>{label}</dt><dd>{E(v)}</dd>' if v else ''
    gi = groups.index(r['group'])
    cards.append(f'''<details class="case" id="{E(r['id'])}" data-group="{E(r['group'])}" data-region="{E(r['region'])}" data-use="{E(r['use_tag'])}" data-human="{int(r['human_done'])}" data-q="{E(search.lower())}">
<summary><span class="date mono">{E(r['date'])}</span><span class="body"><span class="title">{E(r['title_ja'])}</span>
<span class="meta"><span class="g g{gi}">{E(r['group'])}</span>{'' if r['use_tag'] == r['group'] else '<span class="tag">' + E(r['use_tag']) + '</span>'}<span>{E(r['country'])}</span><span class="mono id">{E(r['id'])}</span></span></span><span class="flags">{''.join(flags)}</span></summary>
<dl>
<dt>媒体</dt><dd>{E(r['outlet'])}</dd>
{dd('何が起きたか','what_happened')}{dd('AIの使われ方','ai_role')}{dd('媒体側の確認','human_check')}{dd('見つけた人','discovered_by')}{dd('媒体の対応','response')}{dd('被害・影響','harm')}{dd('境界例の理由','border')}{dd('メモ','notes')}{dd('裏取り','verify_note')}{dd('点検','audit_note')}{dd('人の確認','human_text')}
<dt>出典</dt><dd>{src_html(r)}</dd>
</dl></details>''')

def chips(name, label, items):
    b = [f'<button type="button" class="chip" aria-pressed="true" data-f="{name}" data-v="">すべて</button>']
    for k, n in items:
        b.append(f'<button type="button" class="chip" aria-pressed="false" data-f="{name}" data-v="{E(k)}">{E(k)}<span class="mono">{n}</span></button>')
    return f'<div class="frow"><span class="label">{label}</span><div class="chips">{"".join(b)}</div></div>'

ymax = max(yc.values())
years = ''.join(f'<div class="yb"><i style="height:{yc[y]/ymax*100:.0f}%"></i><span class="mono">{yc[y]}</span><b class="mono">{y}</b></div>' for y in sorted(yc))
strip = ''.join(f'<div class="st1"><span class="mono n g{i}">{gc[g]}</span><span>{E(g)}</span></div>' for i, g in enumerate(groups))

CSS_I = """
.top{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:32px;align-items:end;padding-block:28px 4px}
.total{display:flex;align-items:baseline;gap:10px;margin-bottom:14px}
.total .n{font:500 52px/1 var(--f-mono);color:var(--accent);letter-spacing:-.03em}
.total span:last-child{color:var(--ink2)}
.strip{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:0;border-top:1px solid var(--rule)}
.st1{display:flex;flex-direction:column;gap:2px;padding:10px 14px 0 0;font-size:13px;color:var(--ink2);line-height:1.45}
.st1 .n{font-size:22px;color:var(--ink);font-weight:500}
.years{display:flex;gap:10px;align-items:flex-end;height:96px}
.yb{display:grid;grid-template-rows:1fr auto auto;justify-items:center;width:38px;height:100%;font-size:12px}
.yb i{width:100%;background:rgba(var(--accent-rgb),.25);align-self:end}
.yb span{color:var(--ink);padding-top:3px}.yb b{color:var(--ink3);font-weight:400}
.g{font-size:12px;padding:1px 8px;border-radius:3px;white-space:nowrap;border:1px solid currentColor}
.g0{color:var(--accent)}.g1{color:var(--note)}.g2{color:var(--ink2)}.g3{color:var(--warn)}
.st1 .n.g0,.st1 .n.g1,.st1 .n.g2,.st1 .n.g3{border:0}
.filters{background:var(--paper);padding-block:14px 10px;border-bottom:1px solid var(--rule);margin-top:24px}
@media (min-width:900px) and (min-height:700px){.filters{position:sticky;top:env(safe-area-inset-top,0px);z-index:5}}
@media (min-width:900px) and (max-width:1500px){.filters .search{width:calc(100% - 240px)}}
body::before{content:"";position:fixed;inset:0 0 auto;height:env(safe-area-inset-top,0px);z-index:10;background:var(--paper)}
.search{width:100%;padding:9px 12px;border:1px solid var(--rule);border-radius:4px;background:var(--sheet);color:var(--ink);font:inherit;font-size:14px}
.frow{display:grid;grid-template-columns:7.5em minmax(0,1fr);gap:10px;align-items:center;margin-top:8px}
.chips{display:flex;flex-wrap:wrap;gap:4px}
.chip{display:inline-flex;gap:6px;align-items:baseline;border:1px solid var(--rule);background:var(--sheet);color:var(--ink2);padding:3px 10px;border-radius:3px;font:13px/1.5 var(--f-body);cursor:pointer}
.chip span{font-size:11px;color:var(--ink3)}
.chip:hover{border-color:var(--accent);color:var(--ink)}
.chip[aria-pressed="true"]{background:var(--accent);border-color:var(--accent);color:var(--sheet)}
.chip[aria-pressed="true"] span{color:var(--sheet);opacity:.8}
.count{font-size:13px;color:var(--ink3);margin:12px 0 6px}
.list{background:var(--sheet);border:1px solid var(--rule);border-radius:4px}
.case{border-top:1px solid var(--rule)}.case:first-child{border-top:0}
.case summary{list-style:none;cursor:pointer;display:grid;grid-template-columns:6.6em minmax(0,1fr) auto;gap:4px 16px;padding:14px 18px;align-items:start}
.case summary::-webkit-details-marker{display:none}
.case summary:hover{background:var(--tint)}
.case[open] summary{background:var(--tint)}
.date{font-size:12px;color:var(--ink3);padding-top:3px}
.body{display:grid;gap:6px;min-width:0}
.title{font-weight:700;line-height:1.55}
.meta{display:flex;flex-wrap:wrap;gap:4px 10px;align-items:center;font-size:12px;color:var(--ink3)}
.id{font-size:11px}
.flags{display:flex;flex-direction:column;gap:2px;align-items:flex-end;padding-top:2px}
.case dl{margin:0;padding:6px 18px 18px calc(6.6em + 34px);display:grid;grid-template-columns:8em minmax(0,1fr);gap:8px 16px;font-size:14px}
.case dt{color:var(--ink3);font-size:12px;padding-top:3px}
.case dd{margin:0;max-width:46em}
ul.src{margin:0;padding:0;list-style:none;display:flex;flex-wrap:wrap;gap:4px 14px}
.st{font-size:10px;color:var(--alert);border:1px solid currentColor;padding:0 4px;border-radius:2px}
.side{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr));gap:16px}
.box{background:var(--sheet);border:1px solid var(--rule);border-radius:4px;padding:18px 20px;min-width:0}
.box h3{font:700 15px/1.5 var(--f-disp);margin:0 0 10px}
table.t{border-collapse:collapse;width:100%;font-size:14px}
table.t td{border-top:1px solid var(--rule);padding:10px 12px 10px 0;vertical-align:top}
table.t tr:first-child td{border-top:0}
table.t td:first-child{width:38%}
table.t .w{color:var(--ink3);font-size:12px;white-space:nowrap}
.tw{overflow-x:auto;background:var(--sheet);border:1px solid var(--rule);border-radius:4px;padding:6px 18px}
ul.plain{margin:0;padding-left:1.2em;color:var(--ink2);font-size:14px}ul.plain li{margin:5px 0}
@media (max-width:760px){.top{grid-template-columns:1fr}.strip{grid-template-columns:repeat(2,minmax(0,1fr))}
.case summary{grid-template-columns:1fr;padding:12px 14px}.flags{flex-direction:row;flex-wrap:wrap;gap:4px 12px;align-items:center}
.case dl{padding:6px 14px 16px;grid-template-columns:1fr;gap:2px}.case dd{margin-bottom:8px}.frow{grid-template-columns:1fr;gap:4px}}
"""

table_studies = ''.join(f'<tr><td><a href="{E(u)}" target="_blank" rel="noopener">{E(n)}</a></td><td class="w mono">{E(t)}</td><td>{E(s)}</td></tr>' for n, t, s, u in studies)
table_cat = ''.join(f'<tr><td><a href="{E(u)}" target="_blank" rel="noopener">{E(n)}</a></td><td>{E(s)}</td></tr>' for n, s, u in catalogs)
exc = ''.join(f'<li><span class="mono">{E(r["id"])}</span> {E(r["title_ja"])}：{E(r["excluded"])}</li>' for r in excluded) or '<li>なし</li>'

body = f'''
<main class="wrap">
<section class="top">
<div><div class="total"><span class="n">{len(rows)}</span><span>件の事例　うち日本{rc["日本"]}件、人が確認・修正済み{n_human}件</span></div>
<div class="strip">{strip}</div></div>
<div class="years" role="img" aria-label="年別の件数">{years}</div>
</section>

<div class="filters">
<input type="search" id="q" class="search" placeholder="媒体名・国・言葉で絞り込む" aria-label="絞り込み">
{chips('group', '分類', [(g, gc[g]) for g in groups])}
{chips('region', '地域', rc.most_common())}
{chips('use', 'AIの使われ方', uc.most_common())}
<div class="frow"><span class="label">人の確認</span><div class="chips"><button type="button" class="chip" id="unc" aria-pressed="false">人が確認・修正済みだけ</button></div></div>
</div>
<p class="count" id="cnt"></p>
<div class="list" id="list">{''.join(cards)}</div>

<section class="sec"><h2>AIのニュース回答の誤りを数えた調査</h2>
<p class="note">個々の事例とは分けて載せる。数字は各調査の公表値。</p>
<div class="tw"><table class="t">{table_studies}</table></div></section>

<section class="sec"><div class="side">
<div class="box"><h3>既にある事例集</h3><table class="t">{table_cat}</table></div>
<div class="box"><h3>掲載を見合わせた事例</h3><ul class="plain"><li>出典で確かめきれなかった{len(withheld) + len(excluded)}件は、この一覧に載せていない。確認が取れれば載せる。</li></ul></div>
<div class="box"><h3>この台帳の注意</h3><ul class="plain">
<li>「人の確認」は、人が出典を開いて記述を確かめたかどうか。確認の進み具合と結果は、リポジトリの human_review.csv に記録している。まだの事例は、記事に使う前に出典を開き直す。</li>
<li>「争いあり」は、AIを使ったかどうかで当事者の言い分が食い違う事例。</li>
<li>出典の横の数字は、こちらの環境からURLを開いた時の応答。403は取得を断られただけで、記事が無いとは限らない。</li>
<li>「外部の書き手がAIを使った」は、フリーランス・寄稿者・実在しない筆者がAIで書いたものを媒体が見抜けずに載せた例。媒体が自社の判断でAIや委託先を使った例は「媒体が自分でAIを使った」に入れた。</li>
<li>「AIの使われ方」は機械的に振った仮の分類。パターン分けは別ページ。</li>
<li>「境界例」は報道機関でない、または誤報ではない例。</li>
</ul></div>
</div></section>
</main>
<footer class="foot wrap">作成 2026-11-28 ／ 台帳 incidents.json</footer>
<script>
const st={{group:'',region:'',use:'',unc:false,q:''}};
const cases=[...document.querySelectorAll('.case')];
function apply(){{let n=0;for(const c of cases){{const ok=(!st.group||c.dataset.group===st.group)&&(!st.region||c.dataset.region===st.region)&&(!st.use||c.dataset.use===st.use)&&(!st.unc||c.dataset.human==='1')&&(!st.q||c.dataset.q.includes(st.q));c.hidden=!ok;if(ok)n++;}}document.getElementById('cnt').textContent=n+' 件を表示';}}
document.querySelectorAll('.chip[data-f]').forEach(b=>b.addEventListener('click',()=>{{const f=b.dataset.f;st[f]=b.dataset.v;document.querySelectorAll('.chip[data-f="'+f+'"]').forEach(x=>x.setAttribute('aria-pressed',x===b?'true':'false'));apply();}}));
document.getElementById('unc').addEventListener('click',e=>{{st.unc=!st.unc;e.currentTarget.setAttribute('aria-pressed',st.unc?'true':'false');apply();}});
document.getElementById('q').addEventListener('input',e=>{{st.q=e.target.value.trim().toLowerCase();apply();}});
apply();
if(location.hash){{const d=document.getElementById(decodeURIComponent(location.hash.slice(1)));if(d&&d.tagName==='DETAILS'){{d.open=true;d.scrollIntoView({{block:'start'}});}}}}
</script>
</body></html>'''

doc = (head('AI報道事故の事例集') + CSS_I + '</style></head><body>'
       + mast('index.html', 'AIを使った報道が招いた事故',
              '2023年から2026年11月までに、AIが関わって誤った内容や作り話が報道として世に出た事例の台帳。媒体が自分で使った例、外部の書き手が持ち込んだ例、ニュースを配る側のAIの例、AI製の偽物を本物と取り違えた例の4つに分けた。', human=(n_human, len(rows)))
       + body)
open(os.path.join(BASE, 'index.html'), 'w', encoding='utf-8').write(doc)
print('rows', len(rows), 'withheld', len(withheld), 'excluded', len(excluded), 'human', n_human, dict(gc), 'unc', n_unc, 'closed', n_closed)
