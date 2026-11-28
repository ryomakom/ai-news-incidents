"""2回目の独立した点検（まっさらな担当5本、2026-11-28）の指摘を raw/*.json に反映する。
指摘ファイル raw/audit2/result1-4.json の current を suggest に置き換える。
WHOLE に挙げた指摘は、suggest が項目全体の書き直しなので項目ごと置き換える。
あわせて、削った跡の句読点の乱れを直し、保存サイト経由の出典URLを元記事のURLに戻す。
"""
import json, os, re, sys

BASE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(BASE, 'raw')
FILES = ['overseas_outlets.json', 'japan.json', 'platforms_and_fakes.json']
WHOLE = {('OS-03', 'what_happened'), ('OS-38', 'what_happened'), ('OS-38', 'human_check'), ('JP-05', 'response'),
         ('OS-34', 'response'), ('OS-16', 'response'), ('JP-01', 'human_check'), ('PF-10', 'human_check'),
         ('OS-31', 'response')}

data = {fn: json.load(open(os.path.join(RAW, fn), encoding='utf-8')) for fn in FILES}
by = {r['id']: r for d in data.values() for r in d}
miss, done = [], set()
for i in range(1, 5):
    for r in json.load(open(os.path.join(RAW, 'audit2', f'result{i}.json'), encoding='utf-8')):
        for x in r.get('issues', []):
            k, f, cur, sug = r['id'], x['field'], x['current'], x['suggest']
            rec = by[k]; val = rec.get(f, '') or ''
            if cur not in val:
                miss.append((k, f, cur)); continue
            rec[f] = sug if (k, f) in WHOLE else val.replace(cur, sug, 1)
            done.add(k)

# 1回目の直しで残った継ぎ目
SEAM = [('FK-11', 'harm'), ('JP-08', 'harm')]
for k, f in SEAM:
    print('SEAM', k, f, ':', by[k].get(f))
for rec in by.values():
    for f in ['what_happened', 'human_check', 'discovered_by', 'response', 'harm', 'outlet', 'title_ja']:
        v = rec.get(f)
        if isinstance(v, str):
            v = re.sub(r'。{2,}', '。', v)
            v = re.sub(r'、$', '。', v.strip())
            rec[f] = v
    srcs = []
    for u in rec['sources']:
        m = re.match(r'https?://web\.archive\.org/web/[^/]+/(https?://.+)$', u)
        u2 = m.group(1) if m else u
        if u2 not in srcs:
            srcs.append(u2)
    rec['sources'] = srcs
for k in done:
    by[k]['audit_note'] = '2026-11-28 独立した点検を2回行い、出典と照合して出典に無い記述を削るか弱めた。'

if miss:
    print('NOT FOUND:'); [print(' ', m) for m in miss]; sys.exit(1)
for fn, d in data.items():
    json.dump(d, open(os.path.join(RAW, fn), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('cases', len(done))
