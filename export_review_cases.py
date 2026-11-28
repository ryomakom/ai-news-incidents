"""スマホの確認ページ（Claudeのアーティファクト）用に、確認する事例の一覧を review-app/cases.json に書き出す。
human_review.csv の順番・優先度・理由と、incidents.json の記述・出典を合わせる。"""
import csv, json, os
BASE = os.path.dirname(os.path.abspath(__file__))
inc = {r['id']: r for r in json.load(open(os.path.join(BASE, 'incidents.json'), encoding='utf-8'))}
out = []
for h in csv.DictReader(open(os.path.join(BASE, 'human_review.csv'), encoding='utf-8-sig')):
    r = inc[h['ID']]
    out.append({'id': r['id'], 'rank': int(h['優先順位']), 'pri': h['優先度'], 'why': h['優先の理由'],
                'title': r['title_ja'], 'date': r['date'], 'country': r['country'], 'outlet': r['outlet'],
                'what': r.get('what_happened', ''), 'ai': r.get('ai_role', ''), 'check': r.get('human_check', ''),
                'found': r.get('discovered_by', ''), 'resp': r.get('response', ''), 'harm': r.get('harm', ''),
                'conf': r['confidence'], 'sources': r['sources']})
os.makedirs(os.path.join(BASE, 'review-app'), exist_ok=True)
json.dump(out, open(os.path.join(BASE, 'review-app', 'cases.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(len(out))
