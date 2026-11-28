"""人の目による確認の台帳 human_review.csv を作る・更新する。

- 掲載している事例ごとに、確認の優先順位と、その理由を機械的に付ける。
- 「確認した」「確認した人」「確認日」「結果」「直した点・メモ」の列は人が書き込む欄で、
  このスクリプトを何度実行しても上書きしない（優先順位と理由の列だけ作り直す）。
- 結果に書ける言葉：問題なし／要修正／掲載取りやめ／判断保留
- Excelで開けるよう、UTF-8（BOM付き）で書く。

優先の決め方（点数の高い順）：
  実在の個人が名指しで不利益を受けた事例 +3 ／ 日本の事例 +3 ／ 当事者の言い分が食い違う事例 +2
  教訓ページで名前を挙げた事例 +2 ／ AIの点検で指摘された数（1件につき+1、最大+4）
  出典が1本しかない +1 ／ こちらから開けない出典がある +1
"""
import csv, json, os, glob, re
from collections import Counter

BASE = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(BASE, 'human_review.csv')
HUMAN_COLS = ['確認した', '確認した人', '確認日', '結果', '直した点・メモ']
COLS = ['優先順位', '優先度', 'ID', '題', '優先の理由', '出典'] + HUMAN_COLS

# 実在の個人が名指しで不利益を受けた（架空の発言をさせられた、取り違えられた等）
PERSON = {'OS-03', 'OS-08', 'OS-10', 'OS-12', 'OS-23', 'OS-24', 'OS-28', 'OS-30', 'OS-35', 'OS-36', 'OS-37',
          'PF-06', 'PF-07', 'PF-08', 'PF-16', 'FK-05', 'FK-10', 'JP-08'}
# 教訓ページで名前を挙げて論じた事例
CITED = {'OS-36', 'OS-23', 'OS-26', 'FK-06', 'FK-12', 'JP-06', 'JP-07', 'FK-07', 'FK-11', 'OS-22', 'OS-34', 'OS-16',
         'OS-14', 'JP-05', 'OS-33', 'OS-05', 'OS-27', 'OS-18', 'OS-37', 'OS-17', 'OS-08', 'FK-09', 'FK-05', 'JP-03',
         'PF-12', 'PF-10', 'PF-02', 'PF-15', 'PF-09', 'OS-03', 'OS-01', 'JP-02', 'OS-31', 'JP-09', 'OS-07'}

def published_rows():
    rows = json.load(open(os.path.join(BASE, 'incidents.json'), encoding='utf-8'))
    # 掲載取りやめにした事例も記録を残すため、出典で確かめられた事例はすべて載せる
    return [r for r in rows if r.get('confidence') in ('確認済', '争いあり') and not r.get('excluded')]

def audit_counts():
    c = Counter()
    for p in glob.glob(os.path.join(BASE, 'raw', 'audit*', 'result[0-9].json')):
        for r in json.load(open(p, encoding='utf-8')):
            c[r['id']] += len(r.get('issues', []))
    return c

def url_status():
    st = {}
    p = os.path.join(BASE, 'raw', 'url_status.tsv')
    for line in open(p, encoding='utf-8-sig'):
        a = line.rstrip('\n').split('\t')
        if len(a) == 3:
            st[a[2]] = a[1]
    return st

def main():
    rows = published_rows()
    ac, st = audit_counts(), url_status()
    old = {}
    if os.path.exists(PATH):
        for r in csv.DictReader(open(PATH, encoding='utf-8-sig')):
            old[r['ID']] = r
    scored = []
    for r in rows:
        k = r['id']; s = 0; why = []
        if k in PERSON: s += 3; why.append('実在の個人が名指しで不利益')
        if k.startswith('JP'): s += 3; why.append('日本の事例')
        if r['confidence'] == '争いあり': s += 2; why.append('当事者の言い分が食い違う')
        if k in CITED: s += 2; why.append('教訓ページで名前を挙げた')
        n = min(ac.get(k, 0), 4)
        if n: s += n; why.append(f'AIの点検で指摘{ac.get(k, 0)}か所')
        if len(r['sources']) <= 1: s += 1; why.append('出典が1本')
        if any(st.get(u, '200') not in ('200', '308') for u in r['sources']): s += 1; why.append('開けない出典あり')
        scored.append((s, r['date'], k, r, why))
    scored.sort(key=lambda x: (-x[0], x[1]))
    out = []
    for i, (s, _, k, r, why) in enumerate(scored, 1):
        pri = 'A' if i <= 15 else ('B' if i <= 40 else 'C')
        row = {'優先順位': i, '優先度': pri, 'ID': k, '題': r['title_ja'], '優先の理由': '、'.join(why) or '特になし',
               '出典': ' '.join(r['sources'])}
        o = old.get(k, {})
        for c in HUMAN_COLS:
            row[c] = o.get(c, '') or ('未' if c == '確認した' else '')
        out.append(row)
    with open(PATH, 'w', encoding='utf-8-sig', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=COLS)
        w.writeheader(); w.writerows(out)
    print('rows', len(out), 'A', sum(1 for r in out if r['優先度'] == 'A'))
    render()



def render():
    """確認の順番を一覧にした review.html を作る（出典をクリックで開けるように）。"""
    import html as H, sys
    sys.path.insert(0, BASE)
    from theme import head, mast
    E = H.escape
    rows = list(csv.DictReader(open(PATH, encoding='utf-8-sig')))
    done = sum(1 for r in rows if r['確認した'] == '済')
    def srcs(s):
        return ' '.join(f'<a href="{E(u)}" target="_blank" rel="noopener">{E(re.sub(r"^https?://(www\.)?", "", u).split("/")[0])}</a>' for u in s.split())
    trs = ''.join(
        f'<tr class="{"done" if r["確認した"] == "済" else ""}"><td class="mono">{E(r["優先順位"])}</td><td><span class="pri p{E(r["優先度"])}">{E(r["優先度"])}</span></td>'
        f'<td><a href="index.html#{E(r["ID"])}">{E(r["題"])}</a><div class="why">{E(r["優先の理由"])}</div><div class="srcs">{srcs(r["出典"])}</div></td>'
        f'<td>{E(r["確認した"])}{("<div class=why>" + E(r["確認日"]) + "</div>") if r["確認日"] else ""}</td><td>{E(r["結果"])}{("<div class=why>" + E(r["直した点・メモ"]) + "</div>") if r["直した点・メモ"] else ""}</td></tr>'
        for r in rows)
    css = """
.rv{width:100%;border-collapse:collapse;background:var(--sheet);border:1px solid var(--rule);font-size:14px}
.rv th{font:500 12px/1.4 var(--f-body);color:var(--ink3);text-align:left;padding:10px 12px;border-bottom:1px solid var(--rule)}
.rv td{padding:12px;border-top:1px solid var(--rule);vertical-align:top;line-height:1.6}
.rv td:first-child{width:3em;color:var(--ink3)}.rv td:nth-child(2){width:3.5em}.rv td:nth-child(4){width:6em}.rv td:nth-child(5){width:12em}
.rv a{color:var(--ink);text-decoration:none}.rv a:hover{color:var(--accent);text-decoration:underline}
.rv .why{font-size:12px;color:var(--ink3);margin-top:3px}.rv .srcs{display:flex;flex-wrap:wrap;gap:2px 12px;font-size:12px;margin-top:4px}.rv .srcs a{color:var(--accent)}
.rv tr.done td{background:var(--tint)}
.pri{display:inline-block;width:1.8em;text-align:center;font:700 12px/1.7 var(--f-mono);border-radius:3px;border:1px solid currentColor}
.pA{color:var(--alert)}.pB{color:var(--warn)}.pC{color:var(--ink3)}
.howto{max-width:46em;color:var(--ink2);font-size:14px}.howto li{margin:4px 0}
.rw{overflow-x:auto}.rw table{min-width:720px}
"""
    body = f'''<main class="wrap"><section class="sec">
<h2>人の確認の進み具合　{done}／{len(rows)}件</h2>
<ol class="howto">
<li>上から順に、出典を開いて事例の記述と照らす。優先度Aは、実在の人が名指しで不利益を受けた事例、日本の事例、AIの点検で指摘が多かった事例など。</li>
<li>結果をリポジトリの <code>human_review.csv</code>（Excelで開ける）に書く。「確認した」に「済」、確認日、結果（問題なし／要修正／掲載取りやめ／判断保留）、直した点やメモ。</li>
<li><code>python build.py raw/url_status.tsv</code> と <code>python analyze.py</code> を実行すると、一覧の各事例と右上の説明に反映される。「掲載取りやめ」にした事例は一覧から外れる。</li>
</ol>
<div class="rw"><table class="rv"><thead><tr><th>順</th><th>優先度</th><th>事例・優先の理由・出典</th><th>確認</th><th>結果</th></tr></thead><tbody>{trs}</tbody></table></div>
</section></main><footer class="foot wrap">確認の記録 human_review.csv</footer></body></html>'''
    doc = head('AI報道事故の確認台帳') + css + '</style></head><body>' + mast(
        'review.html', '人の目による確認', '掲載している事例を、人が出典を開いて確かめる順番と、その結果。', human=(done, len(rows))) + body
    open(os.path.join(BASE, 'review.html'), 'w', encoding='utf-8').write(doc)

if __name__ == '__main__':
    main()
