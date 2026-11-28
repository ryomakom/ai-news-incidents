"""スマホの確認ページ（Claudeのアーティファクト）で記入した結果を human_review.csv に取り込む。

使い方：
  1. Claudeに ArtifactData の list で reviews を out_dir 付きで書き出させる
     （<dir>/reviews/<事例ID>.json ができる）
  2. python import_reviews.py <dir>/reviews
  3. python build.py raw/url_status.tsv && python analyze.py
確認ページの記録が正本。ページで「まだに戻す」にした事例は、CSVでも「未」に戻す。
"""
import csv, json, os, sys, glob

BASE = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(BASE, 'human_review.csv')
src = sys.argv[1]
rev = {}
for p in glob.glob(os.path.join(src, '*.json')):
    d = json.load(open(p, encoding='utf-8'))
    d = d.get('data', d)
    rev[os.path.splitext(os.path.basename(p))[0]] = d

rows = list(csv.DictReader(open(PATH, encoding='utf-8-sig')))
cols = list(rows[0].keys())
changed = 0
for r in rows:
    d = rev.get(r['ID'])
    new = ({'確認した': '済', '確認した人': d.get('who', ''), '確認日': d.get('date', ''), '結果': d.get('result', ''),
            '直した点・メモ': d.get('memo', '')} if d and d.get('status') == '済'
           else {'確認した': '未', '確認した人': '', '確認日': '', '結果': '', '直した点・メモ': ''})
    if any(r[k] != v for k, v in new.items()):
        r.update(new); changed += 1
unknown = sorted(set(rev) - {r['ID'] for r in rows})
with open(PATH, 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.DictWriter(f, fieldnames=cols, lineterminator=chr(10)); w.writeheader(); w.writerows(rows)
print('records', len(rev), 'changed', changed, 'unknown ids', unknown)
