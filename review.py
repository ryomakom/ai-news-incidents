"""人の目による確認の台帳 human_review.csv を作る・更新する。

- 掲載している事例ごとに、確認の優先順位と、その理由を機械的に付ける。
- 「確認した」「確認した人」「確認日」「結果」「直した点・メモ」の列は人が書き込む欄で、
  このスクリプトを何度実行しても上書きしない（優先順位と理由の列だけ作り直す）。
- 結果に書ける言葉：確認・修正済み（記述が出典どおりになった）／掲載見送り。まだの事例は「確認した」を「未」にしたまま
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
    # 掲載見送りにした事例も記録を残すため、出典で確かめられた事例はすべて載せる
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
        w = csv.DictWriter(fh, fieldnames=COLS, lineterminator=chr(10))
        w.writeheader(); w.writerows(out)
    print('rows', len(out), 'A', sum(1 for r in out if r['優先度'] == 'A'))
    render()



def render():
    """確認ページ review.html を作る（記入はGitHubのトークンで human_review.csv を直接書き換える）。"""
    import review_page
    review_page.render(BASE, PATH)


if __name__ == '__main__':
    main()
