"""coding.json（事例ごとの振り分け）と incidents.json から、パターン分けと教訓のページ patterns.html を作る。
件数はすべて振り分けから数え直すので、事例や振り分けを変えたら実行し直す。
"""
import json, os, html, sys
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from theme import head, mast

BASE = os.path.dirname(os.path.abspath(__file__))
inc = {r['id']: r for r in json.load(open(os.path.join(BASE, 'incidents.json'), encoding='utf-8')) if r.get('published')}
import csv
HR = {r['ID']: r for r in csv.DictReader(open(os.path.join(BASE, 'human_review.csv'), encoding='utf-8-sig'))}
N_HUMAN = sum(1 for k in inc if HR.get(k, {}).get('確認した') == '済')
C = json.load(open(os.path.join(BASE, 'coding.json'), encoding='utf-8'))
cd, FL, BL = {k: v for k, v in C['cases'].items() if k in inc}, C['form_labels'], C['breach_labels']
assert set(cd) == set(inc), (set(inc) - set(cd), set(cd) - set(inc))
E = html.escape

def ids(pred):
    return sorted([k for k, v in cd.items() if pred(k, v)], key=lambda k: inc[k]['date'])

def link(k):
    r = inc[k]
    return f'<li><a href="index.html#{E(k)}">{E(r["title_ja"])}</a> <span class="d">{E(r["date"][:7])}</span></li>'

def short_list(ks, n=None):
    ks = ks if n is None else ks[:n]
    return '<ul class="ex">' + ''.join(link(k) for k in ks) + '</ul>'

N = len(cd)
media = [k for k, v in cd.items() if v['breach'] != 'platform']
fin_media = Counter(cd[k]['finder'] for k in media)
fc = Counter(v['form'] for v in cd.values())
bc = Counter(v['breach'] for v in cd.values())

# 言っていない言葉：照らさなかった型の年
q_trust = ids(lambda k, v: v.get('assist_quote'))  # AIに要約・抜き出しを任せ、元と照らさず引用にした例
q_all = ids(lambda k, v: v['form'] == 'Q')

# 処分の向き・決まりの有無：coding.json の person / system / policy_broken から数える（根拠は各事例の「媒体の対応」）
person_out = ids(lambda k, v: v.get('person'))
system_kept = ids(lambda k, v: v.get('system') == 'continued')
system_stop = ids(lambda k, v: v.get('system') == 'stopped')
policy_broken = ids(lambda k, v: v.get('policy_broken'))

PATTERNS = [
 dict(key='Q', title='言っていない言葉がカギカッコに入る',
  pred=lambda k, v: v['form'] == 'Q' or v.get('sub') == 'Q',
  what='AIにまとめさせた文や抜き出させた発言が、そのまま本人の談話として載る。実在しない専門家や幹部の名前が付くこともある。初めは記者がAIに記事ごと書かせて談話を作った例だった。取材の補助としてAIに資料や動画を要約させ、その要約を引用として使った例もある。大手紙や通信社、ファクトチェック団体でも起きている。',
  lessons=['AIの要約や抜き出しから引用符を付けない。カギカッコの中は録音・動画・原文と一語ずつ照らしたものだけにする。',
           '照らす作業を記者まかせにせず、デスクの確認項目に入れる。「この談話の元は何か」を出稿時に書かせる。',
           '談話の主がその場にいたか、実在するかを確かめる。架空の教授や幹部はAIがもっともらしく作る（Berlingske、NTB、El Espectador）。',
           '「AIで書かせない」決まりだけでは足りない。要約や文字起こしの補助として入り込む。']),
 dict(key='OUT', title='外から来た素材や原稿を確かめない',
  pred=lambda k, v: v['breach'] == 'outside',
  what='ネットに流れる出どころの分からない映像だけでなく、通信社が配った映像、警察の公式アカウントの写真、提供写真、配信会社の特集記事、寄稿者の原稿も、中身を確かめないまま通っていた。AI製の偽物や加工は、どの経路からも入ってきた。',
  lessons=['経路の信頼は中身の保証にならない。国営放送とロイターを経たパラグライダー映像も、タイ警察の公式投稿も、AIで作り変えられていた。',
           '提供写真は「加工したか、何で加工したか」を提供元に聞く。共同通信と朝日新聞が載せたタヌキの提供写真は、生成AIで鮮明にされたものだった。',
           '画面の隅の透かしを見る。OANの画像にはGrokの、ZDFの動画にはSoraの透かしが映っていた。',
           '寄稿者は掲載前に電話か対面で本人を確かめる。Wiredは支払いの手続きの段階で不審に思い、米Mississippi Free Pressは請求書の名前の食い違いで気づいた。',
           '配信を受けた記事も自社の紙面に載せる以上、自社の確認を通す（Sun-Timesの架空の読書リスト）。']),
 dict(key='AUTO', title='人が見ない仕組みで出す',
  pred=lambda k, v: v['breach'] == 'auto',
  what='経営の判断で、AIが書いた記事、要約、反論、音声番組、字幕を、人が一本ずつ確かめる手順が働かないまま出す。出す量が多いので、誤りも量で出る。Bloombergは3か月で要約36本以上を訂正した。ワシントン・ポストのAI音声番組は、台本を別のAIが点検する仕組みで、社員の一人は人の監督がないと問題視した。',
  lessons=['「試験版」「ベータ版」と表示しても、読者に届いた誤りは誤りとして扱う。',
           '誤りの率ではなく誤りの中身で判断する。Bloombergは「99%は基準を満たす」と説明したが、それまでに関税の時期を誤るなど36本以上を訂正していた。',
           '生中継の自動字幕は人が挟めない。地名の呼び方（NHKの「釣魚島」）や卑語（KBS）など、出してはいけない言葉を前もって止める。',
           'Gizmodo、ワシントン・ポスト、Politicoでは、公開後に社内の記者が問題を指摘した。現場の指摘を受け止めて機能を見直す窓口を作る。']),
 dict(key='W', title='書き手を偽る',
  pred=lambda k, v: v['form'] == 'W',
  what='AIが書いた記事に、実在しない記者の名前とAIの顔写真を付ける（スポーツ・イラストレイテッドは本文のAI使用を否定）。書いてもいない記者の署名を付ける。外部から実在しない筆者が売り込んでくる。署名で責任の所在を示す、という約束が崩れる。',
  lessons=['AIが書いた記事に人の名前を付けない。付けるなら書いた仕組みと確認した人を示す。',
           '記者本人が見ていない記事にその記者の署名を付けない（cleveland.com）。']),
 dict(key='P', title='「補正」で写真の中身が変わる',
  pred=lambda k, v: v['form'] == 'P',
  what='鮮明にする、色を直す、画面に合わせて広げる。AIが写っていないものを描き足し、表情、脚の位置、背景の人物まで変わった。豪Nine Newsの写真では服や体形が変わった（局は自動処理と説明、Adobeは人の操作が要ったと反論）。',
  lessons=['生成AIを使う補正は加工ではなく生成と考える。報道写真には使わない。',
           '補正後の写真は元の写真と並べて比べる。ノルウェーの地方紙は、色を直しただけで大臣の顔が変わったのを見逃した。',
           '暗い・粗い元の写真しかなければ、そのまま使うか、使わない。']),
 dict(key='F', title='AI製の偽物を本物として伝える',
  pred=lambda k, v: v['form'] == 'F',
  what='戦争、災害、政治の争点で、ネットに流れるAI製の画像や動画を本物として放送・掲載する。食料支援の受給者を悪く描くAI動画をフォックス・ニュースの電子版が使った例のように、伝えたい筋書きに合う映像が確かめられないまま流れた例もある。',
  lessons=['速報、戦争、災害のときほど、出どころの分からない映像は使わない。',
           '筋書きに合いすぎる映像を疑う。',
           '訂正は同じ場所で、分かるように出す。フォックスは見出しと本文を差し替え、注記は末尾に置いた。インドではNDTVなど3社が記事を消し、訂正やおわびは確認できなかった。']),
 dict(key='R', title='本物を偽物・別物と伝える',
  pred=lambda k, v: v['form'] == 'R' or v.get('sub') == 'R',
  what='逆向きの誤り。TBSの番組は、AI製と断定する根拠のない画像を「生成AIのフェイク」と断じた。AIに真偽を尋ねると、本物の写真や映像を「古い」「別の場所」「ネタ動画」と答える例が相次ぐ。',
  lessons=['「AIで作られた」と断じるのも誤報になりうる。偽物と言うときにも根拠を示す。',
           'AIの真偽判定を根拠にしない。州兵の写真では、AIの回答だとされる画面が実在の写真を「古い写真」とし、確認できない出典を挙げていた。']),
 dict(key='PF', title='配る側のAIがニュースをゆがめる',
  pred=lambda k, v: v['breach'] == 'platform',
  what='通知の要約、検索のAI回答、話題欄の見出し、記事の見出しの書き換え。報道機関の外で誤りが出る。アップルとBBC、PerplexityとWSJのように、報道機関の名前の下で出ることもある。事件や戦争の速報の直後に外れた例が多い。',
  lessons=['自社の名前で誤報が出ることを前提に、見つけたら記録して公に抗議する。BBCが苦情を申し立てた後、アップルはニュースの要約を一時止めた。ガーディアンの抗議の後、MSNは投票機能を止めた。',
           '止まらない例もある。グーグルは見出しの書き換えを、批判の後に正式な機能にした。',
           '速報時、読者はAIに真偽を尋ねている。自社の確認済みの情報を早く、はっきり出すことが対抗策になる。']),
 dict(key='L', title='AIを使ったことが紙面で露見する',
  pred=lambda k, v: v['form'] == 'L',
  what='「もっと切れのある版も作れます」といったAIの返答文が紙面に残る。寄稿者が、指針を知らされないままAIを使う。誤り自体は小さいが、決まりに反した、あるいは決まりが伝わっていない使い方が読者に見える。',
  lessons=['最後の目で読まれていない原稿がある、という警報として扱う。',
           '決まりは破られる前提で、出稿の手順に「AIを使ったか」を書く欄を設ける。']),
 dict(key='X', title='越えてはいけない線を越える',
  pred=lambda k, v: v['form'] == 'X' or v.get('sub') == 'X',
  what='事故で表に出られない元F1王者や、亡くなった詩人に、AIで「インタビュー」に答えさせる。AIで作った架空の人の写真集を売る。AIが他社の記事や他人の作品を写し込む。誤報でなくても信頼や権利を損なう。',
  lessons=['実在の人、とくに語れない人や亡くなった人に、AIで言葉を言わせない。表示を付けても許されない（Die Aktuelleの編集長は解任された）。',
           'AIの出力に他人の文章や作品が入り込む。盗用の点検を通す（CNET、The HEADLINE、NYT書評）。画像では権利の確認も要る（サライ.jp）。']),
]


finders = ['他媒体・調査者', '読者・視聴者', '当事者', '社内', '当局', '不明']

# 冒頭の図：誰が見つけたか（帯グラフ）
nm = len(media)
seg = ''.join(
    f'<span class="seg{" own" if f == "社内" else ""}" style="flex:{fin_media.get(f,0)}" title="{E(f)} {fin_media.get(f,0)}件"></span>'
    for f in finders if fin_media.get(f, 0))
legend = ''.join(
    f'<li class="{"own" if f == "社内" else ""}"><span class="sw"></span>{E(f)}<b class="mono">{fin_media.get(f,0)}</b></li>'
    for f in finders if fin_media.get(f, 0))

findings = [
    (f'{fin_media["社内"]}/{nm}', '見つけるのは外の人',
     f'配る側のAIを除く{nm}件のうち、出典で社内が見つけたと分かるのは{fin_media["社内"]}件。他媒体・調査者が{fin_media["他媒体・調査者"]}件、読者・視聴者が{fin_media["読者・視聴者"]}件、書かれた本人が{fin_media["当事者"]}件、出典から分からないのが{fin_media["不明"]}件だった。'),
    (f'{len(q_trust)}件', '書かせなくても、手伝わせて誤る',
     f'架空の引用・談話を主な誤りとする事例は{len(q_all)}件。そのうち{len(q_trust)}件は、記事ごと書かせたのではなく、AIに要約や抜き出しを任せ、元と照らさずにカギカッコに入れた例だった。NYT、ワシントン・ポスト、ノルウェー通信社、デンマークの有力紙、日本のファクトチェック団体で起きている。'),
    (f'{bc["outside"]}件', '外から来たものが素通りする',
     f'最も多い破れ方は、外から来た素材や原稿を確かめなかったことで{bc["outside"]}件。出どころの分からないネット動画だけでなく、通信社、警察の公式発表、提供写真、配信記事、寄稿者を経たものも通っていた。'),
    (f'{len(policy_broken)}件', '決まりはあっても破れる',
     f'社内にAIの決まりがあったのに破れたと確認できた例が{len(policy_broken)}件。決まりを作るだけでなく、出稿の手順の中で照らす工程が要る。'),
]
fhtml = ''.join(f'<li><span class="fig mono">{E(n)}</span><div><h3>{E(t)}</h3><p>{E(b)}</p></div></li>' for n, t, b in findings)

# 形×破れ方の表
forms = [k for k, _ in fc.most_common()]
breaches = ['outside', 'platform', 'trust', 'auto', 'rogue', 'decision']
cross = Counter((v['form'], v['breach']) for v in cd.values())
mx = max(cross.values())
thead = ''.join(f'<th scope="col">{E(BL[b])}</th>' for b in breaches)
rowsh = ''
for f in forms:
    cells = ''
    for b in breaches:
        n = cross.get((f, b), 0)
        a = 0 if n == 0 else 0.12 + 0.88 * n / mx
        cls = 'mono' + (' hi' if n and n / mx > 0.55 else '') + ('' if n else ' zero')
        cells += f'<td class="{cls}" style="--a:{a:.2f}">{n or "·"}</td>'
    rowsh += f'<tr><th scope="row">{E(FL[f])}</th>{cells}<td class="sum mono">{fc[f]}</td></tr>'
tfoot = ''.join(f'<td class="sum mono">{bc[b]}</td>' for b in breaches)
table = (f'<div class="xw"><table class="heat"><thead><tr><th></th>{thead}<th class="sum">計</th></tr></thead>'
         f'<tbody>{rowsh}</tbody><tfoot><tr><th scope="row">計</th>{tfoot}<td class="sum mono">{N}</td></tr></tfoot></table></div>')

def caselist(ks):
    return '<ul class="cases">' + ''.join(
        f'<li><span class="mono d">{E(inc[k]["date"][:7])}</span><a href="index.html#{E(k)}">{E(inc[k]["title_ja"])}</a></li>' for k in ks) + '</ul>'

maxp = max(len(ids(p['pred'])) for p in PATTERNS)
toc, secs = [], []
for i, p in enumerate(PATTERNS, 1):
    ks = ids(p['pred'])
    pid = f'p{i}'
    toc.append(f'<li><a href="#{pid}"><span class="mono n">P{i}</span><span class="t">{E(p["title"])}</span>'
               f'<span class="mono c">{len(ks)}</span><span class="mb"><i style="width:{len(ks)/maxp*100:.0f}%"></i></span></a></li>')
    lis = ''.join(f'<li>{E(x)}</li>' for x in p['lessons'])
    secs.append(f'''<article class="pat" id="{pid}">
<header><span class="mono n">P{i}</span><h3>{E(p['title'])}</h3><span class="mono cnt">{len(ks)}件</span></header>
<p class="what">{E(p['what'])}</p>
<div class="two"><div><p class="label">教訓</p><ul class="check">{lis}</ul></div>
<div><p class="label">事例</p>{caselist(ks)}</div></div></article>''')

CSS2 = """
.hero{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.5fr);gap:36px;align-items:center;padding-block:40px 8px}
.big{font:500 clamp(64px,11vw,116px)/.9 var(--f-mono);letter-spacing:-.04em;color:var(--accent);margin:0}
.big small{font-size:.34em;color:var(--ink3);letter-spacing:0;margin-left:.15em}
.hero h2{margin:0 0 4px}.hero p{margin:0;color:var(--ink2)}
.stack{display:flex;height:30px;gap:2px;margin:16px 0 10px}
.seg{background:rgba(var(--accent-rgb),.2)}.seg.own{background:var(--accent)}
.legend{list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;gap:6px 18px;font-size:13px;color:var(--ink2)}
.legend li{display:flex;align-items:center;gap:6px}.legend b{color:var(--ink);font-weight:500}
.legend .sw{width:10px;height:10px;background:rgba(var(--accent-rgb),.2)}.legend .own .sw{background:var(--accent)}.legend .own{color:var(--ink);font-weight:700}
.finds{list-style:none;margin:8px 0 0;padding:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,440px),1fr));gap:0 44px}
.finds li{display:grid;grid-template-columns:4.6em minmax(0,1fr);gap:16px;padding:18px 0;border-top:1px solid var(--rule)}
.fig{font-size:21px;font-weight:500;color:var(--accent);line-height:1.25;padding-top:1px}
.finds h3{font:700 16px/1.5 var(--f-disp);margin:0 0 4px}.finds p{margin:0;font-size:14px;color:var(--ink2)}
.xw{overflow-x:auto;background:var(--sheet);border:1px solid var(--rule);border-radius:4px}
table.heat{border-collapse:separate;border-spacing:3px;width:100%;min-width:720px;font-size:13px;padding:10px}
table.heat thead th{font-weight:500;color:var(--ink2);font-size:12px;line-height:1.45;vertical-align:bottom;padding:4px 6px 8px;text-align:center;width:11.5%}
table.heat th[scope=row]{text-align:left;font-weight:500;padding:4px 12px 4px 2px;line-height:1.45}
table.heat td{text-align:center;height:40px;border-radius:3px;background:rgba(var(--accent-rgb),var(--a,0));color:var(--ink);font-size:15px}
table.heat td.hi{color:var(--sheet);font-weight:500}
table.heat td.zero{color:var(--rule)}
table.heat .sum{background:none;color:var(--ink3);font-size:13px;font-weight:400}
table.heat tfoot th{text-align:left;color:var(--ink3);font-weight:400}
.layout{display:grid;grid-template-columns:260px minmax(0,1fr);gap:40px;align-items:start}
.toc{position:sticky;top:calc(env(safe-area-inset-top,0px) + 16px)}
.toc ol{list-style:none;margin:0;padding:0}
.toc a{display:grid;grid-template-columns:2.2em minmax(0,1fr) 1.8em;column-gap:6px;row-gap:4px;padding:8px 0;text-decoration:none;color:var(--ink);border-top:1px solid var(--rule);font-size:13px;line-height:1.45}
.toc a:hover .t{color:var(--accent)}
.toc .n{color:var(--ink3);font-size:11px;padding-top:2px}.toc .c{text-align:right;color:var(--ink2);font-size:12px}
.toc .mb{grid-column:2/3;height:3px;background:var(--rule)}.toc .mb i{display:block;height:100%;background:var(--accent)}
.pat{background:var(--sheet);border:1px solid var(--rule);border-radius:4px;padding:22px 26px;margin-bottom:16px;scroll-margin-top:16px}
.pat header{display:flex;align-items:baseline;gap:12px;margin-bottom:8px}
.pat header .n{color:var(--ink3);font-size:12px}
.pat h3{font:700 19px/1.4 var(--f-disp);margin:0;text-wrap:balance}
.pat .cnt{margin-left:auto;color:var(--accent);font-size:13px;white-space:nowrap}
.pat .what{margin:0 0 18px;max-width:46em;color:var(--ink2)}
.two{display:grid;grid-template-columns:minmax(0,1.3fr) minmax(0,1fr);gap:32px}
.two .label{margin:0 0 10px}
ul.check{list-style:none;margin:0;padding:0;display:grid;gap:10px}
ul.check li{position:relative;padding-left:24px;line-height:1.7}
ul.check li::before{content:"";position:absolute;left:0;top:.45em;width:11px;height:11px;border:1.5px solid var(--accent);border-radius:2px}
ul.cases{list-style:none;margin:0;padding:0;font-size:13px;line-height:1.55}
ul.cases li{display:grid;grid-template-columns:4.4em minmax(0,1fr);gap:8px;padding:6px 0;border-top:1px dashed var(--rule)}
ul.cases li:first-child{border-top:0;padding-top:0}
ul.cases .d{color:var(--ink3);font-size:12px}
ul.cases a{color:var(--ink);text-decoration:none}ul.cases a:hover{color:var(--accent);text-decoration:underline}
.three{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,280px),1fr));gap:16px}
.box{background:var(--sheet);border:1px solid var(--rule);border-radius:4px;padding:18px 20px}
.box h3{font:700 15px/1.5 var(--f-disp);margin:0 0 10px}
.box .k{font:500 30px/1 var(--f-mono);color:var(--accent);margin-bottom:8px;display:block}
.wide{margin-top:16px}
ul.limits{margin:0;padding-left:1.2em;max-width:46em;color:var(--ink2)}ul.limits li{margin:6px 0}
@media (max-width:860px){.layout{grid-template-columns:1fr}.toc{display:none}.hero{grid-template-columns:1fr;gap:8px}.two{grid-template-columns:1fr;gap:20px}}
@media (max-width:480px){.pat{padding:18px 16px}.finds li{grid-template-columns:1fr;gap:4px}}
"""

body = f'''
<main class="wrap">
<section class="hero">
<p class="big">{fin_media["社内"]}<small>／{nm}</small></p>
<div><h2>社内で見つけたと分かるのは{nm}件中{fin_media["社内"]}件</h2><p>配る側のAIを除く{nm}件（報道機関でない境界例を含む）を、出典に書かれた「最初に見つけた人」で分けた。多くは他媒体や読者、書かれた本人が見つけている。出典から分からない事例も{fin_media["不明"]}件あり、その中には社内で見つけたとみられる例もある。</p>
<div class="stack" role="img" aria-label="見つけた人の内訳">{seg}</div><ul class="legend">{legend}</ul></div>
</section>

<section class="sec"><h2>全体から見えること</h2><ul class="finds">{fhtml}</ul></section>

<section class="sec"><h2>誤りの形と、確認が破れた場所</h2>
<p class="note">縦が読者に届いた誤りの形、横が確認の破れた場所。色が濃いほど件数が多い。1件に1つずつ振った。</p>{table}</section>

<section class="sec"><h2>パターン別の教訓</h2>
<p class="note">パターンは誤りの形と確認が破れた場所の両方から立てたので、1件が複数のパターンに入る。副次的に振った形も含めるので、合計は{N}件を超える。事例の題を押すと一覧のその事例が開く。</p>
<div class="layout"><nav class="toc" aria-label="パターン"><ol>{"".join(toc)}</ol></nav><div>{"".join(secs)}</div></div></section>

<section class="sec"><h2>処分の向き</h2>
<p class="note">配る側のAIを除く報道機関の事例について、各事例の「媒体の対応」から拾った一覧で、傾向を示すものではない。個人の誤りでも書き手が外されなかった例や、報じられていない処分はありうる。</p>
<div class="three">
<div class="box"><span class="k">{len(person_out)}</span><h3>書き手・担当者が辞めた・外された・職務停止・自宅待機・召還</h3>{caselist(ids(lambda k,v:k in person_out))}</div>
<div class="box"><span class="k">{len(system_kept)}</span><h3>会社の仕組みを続けた</h3>{caselist(ids(lambda k,v:k in system_kept))}</div>
<div class="box"><span class="k">{len(system_stop)}</span><h3>会社の仕組みを止めた・やめた</h3>{caselist(ids(lambda k,v:k in system_stop))}</div>
</div>
<div class="box wide"><span class="k">{len(policy_broken)}</span><h3>社内の決まりがあったのに破れた</h3>{caselist(ids(lambda k,v:k in policy_broken))}</div>
</section>

<section class="sec"><h2>この分析の限界</h2><ul class="limits">
<li>集めたのは、見つかって報じられた事例だけ。見つからなかった誤りや、黙って直された誤りは入っていない。社内で出す前に止めた例は表に出にくいので、「社内で見つけたのは{fin_media["社内"]}件」はその分を割り引いて読む。</li>
<li>英語圏の事例が多い。海外の既存の一覧（Press Gazetteなど）に頼った部分がある。日本は確かめられた事例が{sum(1 for k in inc if k.startswith("JP"))}件にとどまる。</li>
<li>件数は傾向を見るためのもので、媒体や年の比較には使えない。年ごとの増減は、AIの普及と、報道が事故に目を向けるようになったことの両方を映している。</li>
<li>振り分けはAIが行い、誤りの形と確認が破れた場所を1件に1つずつ振った（副次的な形を足した事例もある）。人による二重の確認はしていない。境目の事例はどちらにも読める。</li>
</ul></section>
</main>
<footer class="foot wrap">事例 {N}件 ／ 出典は一覧の各事例に。作成 2026-11-28</footer>
</body></html>'''

doc = (head('AI報道事故のパターン') + CSS2 + '</style></head><body>'
       + mast('patterns.html', 'AIを使った報道の事故　10のパターンと教訓',
              f'事例集の{N}件を、読者に届いた誤りの形、確認が破れた場所、誰が見つけたかの3つで振り分けた。件数は振り分け（coding.json）から数え直している。', human=(N_HUMAN, N))
       + body)
open(os.path.join(BASE, 'patterns.html'), 'w', encoding='utf-8').write(doc)
print('ok', N, nm)
