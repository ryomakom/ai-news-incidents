"""裏取り結果（verify_*.json）を raw/*.json に反映する。
使い方: python apply_verify.py verify_os.json verify_other.json
- confidence を verdict に置き換える（"外す" は excluded に理由を入れ、一覧からは別枠へ）
- verify_note に確かめたこと・残る疑問を入れる
- fixes の項目を上書き、add_sources を足し、dead_sources を外す
"""
import json, os, sys, datetime

BASE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(BASE, 'raw')
FILES = ['overseas_outlets.json', 'japan.json', 'platforms_and_fakes.json']
today = datetime.date.today().isoformat()

verdicts = {}
for p in sys.argv[1:]:
    for v in json.load(open(p, encoding='utf-8')):
        verdicts[v['id']] = v

applied = []
for fn in FILES:
    path = os.path.join(RAW, fn)
    data = json.load(open(path, encoding='utf-8'))
    for r in data:
        v = verdicts.get(r['id'])
        if not v:
            continue
        for k, val in (v.get('fixes') or {}).items():
            r[k] = val
        dead = set(v.get('dead_sources') or [])
        r['sources'] = [u for u in r['sources'] if u not in dead]
        for u in v.get('add_sources') or []:
            if u not in r['sources']:
                r['sources'].append(u)
        r['dead_sources'] = sorted(set(r.get('dead_sources', [])) | dead)
        verdict = v['verdict']
        if verdict == '外す':
            r['excluded'] = v.get('remaining') or v.get('confirmed') or '核心が確かめられない'
            r['confidence'] = '外す'
        else:
            r['confidence'] = verdict
            r.pop('excluded', None)
        note = f"裏取り({today})：{v.get('confirmed','')}"
        if v.get('remaining'):
            note += f" 残る点：{v['remaining']}"
        r['verify_note'] = note
        applied.append((r['id'], verdict))
    json.dump(data, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

missing = set(verdicts) - {a for a, _ in applied}
print('applied', len(applied), 'missing', sorted(missing))
for a, b in applied:
    print(a, b)
