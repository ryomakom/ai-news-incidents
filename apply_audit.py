"""独立した点検（2026-11-28、出典との照合）の指摘を raw/*.json に反映する。
各行は (事例ID, 項目, 今の文字列, 直した文字列)。今の文字列が見つからなければ止まる。
直し方の決まり：出典に無い記述は削るか出典どおりに弱める。書き足すのは点検で出典を開いて確かめた中身だけ。
"""
import json, os, sys

BASE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(BASE, 'raw')
FILES = ['overseas_outlets.json', 'japan.json', 'platforms_and_fakes.json']

FIX = [
 ('OS-02', 'human_check', '記事は「専門家が確認」と示していたが', '記事は「編集部が確認・事実確認した」と表示していたが'),
 ('OS-03', 'what_happened', 'AIの対話サービス（Character.AI）に答えさせた作り物', 'AIの対話プログラムに答えさせた作り物'),
 ('OS-03', 'discovered_by', '読者・当事者家族・他媒体', '出典では不明（掲載後に批判が広がり、家族が法的措置を予告）'),
 ('OS-04', 'what_happened', '投稿者は後に文章の約8割をGPT-4で、写真をDALL-E 2で作ったと語ったと報じられた。', ''),
 ('OS-04', 'human_check', '数日間メールでやりとりし、修正にも応じていたため善意で扱った。本人確認の手順に穴があったと社が認めた。', '数日間やりとりし、修正にも応じていたため善意で扱った。掲載前の手順に穴があったと社が認めた。'),
 ('OS-04', 'discovered_by', '読者・記者が筆者写真に疑問', '出典では不明（掲載から24時間以内に社が把握）'),
 ('FK-01', 'what_happened', 'ロシア国営RTがXで「爆発の報道がある」と投稿し', 'ロシア国営RTがXで爆発があったとする投稿を共有し（数時間後に削除）'),
 ('JP-01', 'harm', '実在のモデルの仕事との関係も議論になった。', ''),
 ('OS-05', 'human_check', '副編集長が18項目の問題点を会社に送った。', '副編集長（ジェームズ・ウィットブルック氏）が会社に問題点を伝え、記事を強く批判した。'),
 ('OS-05', 'discovered_by', '社内（io9の副編集長）と読者', '社内（io9の副編集長）'),
 ('JP-02', 'title_ja', '生成AIで作った記事49本に日経などからの盗用、ネットメディアが謝罪', '生成AIで作った記事49本を調査、15本で明らかな盗用 ネットメディアが謝罪'),
 ('JP-02', 'what_happened', '日本経済新聞や日経クロステックの記事の文章をそのまま使った箇所が見つかった。', 'うち1本（8月22日公開）で日本経済新聞・日経クロステックの記事の文章をそのまま使っていたことが見つかった。'),
 ('JP-02', 'human_check', '問題の確認は公開後に人の目視調査で行った。', '問題の確認は公開後に社内で調査した。'),
 ('OS-06', 'response', 'LedeAIは「千本超のうちごく一部の誤り」と説明。', ''),
 ('OS-06', 'what_happened', '選手名もなく同じ言い回しが繰り返された。', '大事な情報が抜け、同じ言い回しが繰り返された。'),
 ('PF-01', 'what_happened', 'MSNは配信元の記事を自動で選び載せる仕組みで', 'MSNは2020年に記事を選ぶ人間の記者を解雇しており'),
 ('PF-01', 'human_check', None, 'MSNは2020年に記事を選ぶ記者を解雇していた。Futurismは人の監視のない仕組みによるものとみている。'),
 ('PF-02', 'what_happened', '21歳の水球コーチ', '20代の水球コーチ'),
 ('PF-02', 'what_happened', '読者はガーディアンが作った投票だと思い、記者が批判された。', ''),
 ('JP-03', 'response', '12日の放送でもアナウンサーが謝罪した。', ''),
 ('JP-03', 'human_check', None, '番組は「生成AIが作ったと断定できる根拠はなく、断定した表現は誤りだった」と認めた。'),
 ('PF-03', 'title_ja', '米で最も読まれるニュースアプリ', '米で最もダウンロードされたニュースアプリ'),
 ('OS-09', 'what_happened', '地域の人口構成に合わせたような名前がそろえられていた。', '有色人種を思わせる名前が多いとの指摘があった（会社は人物像を無作為に生成し、意図したものではないと説明）。'),
 ('OS-09', 'response', 'CEOは「筆名」と説明し継続。', 'CEOは「古い画面写しで今のやり方をゆがめている」と反論し、記事は人の編集者が確認していると説明して継続。'),
 ('OS-09', 'discovered_by', None, '他媒体（Gazetteer SF、Bloomberg、CNNなど）'),
 ('PF-07', 'discovered_by', None, '出典では明らかにされていない（トランプ氏の支持者が隠蔽だとSNSで非難）'),
 ('PF-08', 'discovered_by', '独The Register', '独SWR、英The Register'),
 ('PF-08', 'harm', '本人は「人間の尊厳を侵された」と述べている', ''),
 ('PF-08', 'what_happened', 'テュービンゲンで長年裁判を取材してきた記者', 'テュービンゲン周辺で長年裁判を取材してきた記者'),
 ('PF-06', 'response', 'Grokの修正と、選挙情報は公的サイトCanIVote.orgへ案内するよう要求', 'Grokの修正を要求'),
 ('OS-10', 'response', 'AI使用の方針と検出の仕組みを導入', 'AI使用の方針を週内に作るとし、発行人はAI製記事を見分ける仕組みを設けたと説明'),
 ('OS-11', 'discovered_by', '2万3千人超の署名', '1万5千人超の署名（10月23日朝時点）'),
 ('OS-11', 'what_happened', 'AIで作った3人の若者風の司会者', '若い聴取者向けにAIで作った3人の司会者'),
 ('PF-09', 'response', 'Perplexityは原告が示したやりとりは4件だけだと反論（報道による）', ''),
 ('PF-09', 'response', 'Perplexityは応じなかった', 'Perplexityは返答しなかった'),
 ('JP-04', 'response', '発信を停止', '発信を一時停止'),
 ('JP-04', 'outlet', '運営：ファーストイノベーション', '運営：つながり応援プロジェクト（ファーストイノベーションが推進）'),
 ('PF-10', 'response', 'アップルは当初、AIの要約と分かる表示にすると説明したが、', 'アップルは'),
 ('PF-10', 'response', '要約は斜体で表示し、アプリごとに切れるようにした。', '今後の更新でAIの要約だと明示するとした。'),
 ('OS-12', 'outlet', '（フリーランス編集者）', ''),
 ('OS-12', 'human_check', None, '編集者がAIで書いた文章を確認せず掲載（雑誌側は「不注意な編集者」と説明）。'),
 ('OS-12', 'response', '当初は訂正文もAI使用の説明もなかった', '当初は誤りがあったとだけ説明し、訂正文やAI使用の説明はなかった'),
 ('OS-13', 'what_happened', 'NASAの宇宙飛行士が船外活動をしたと見出しから誤って伝えた', 'ボーイング機の飛行士2人が「初めて」船外活動をしたと見出しで誤って伝えた（実際は2人とも経験者）'),
 ('OS-13', 'what_happened', '引用元はAIで作られたとみられる要約サイトが多かった', 'AI要約サイトとみられるDevdiscourseや、MSN・Yahooなど転載先を出典にすることがあった'),
 ('OS-13', 'response', 'のちに記者を解雇しAI中心の運営になったと報じられた。', ''),
 ('OS-13', 'outlet', None, 'Quartz（G/O Media）'),
 ('OS-15', 'response', None, '当該コラムから機能を外したが、Insightsは他の論説で使われ続けた。約1か月後、別の構想だったAIの偏り判定機能は見送られた。'),
 ('OS-15', 'outlet', 'Perplexityと提携', 'Particle.newsとPerplexityの技術を使用'),
 ('FK-03', 'discovered_by', None, 'Press Gazetteが報道（Facebookのコメント欄でも批判）'),
 ('FK-03', 'what_happened', '中国の遊具の動画', '中国・綿陽の絶叫マシンの動画'),
 ('OS-14', 'human_check', '記者が要約を出すかどうか判断できる仕組みとされるが、', ''),
 ('OS-17', 'what_happened', '大臣の笑顔や歯、背景の人物、テーブルのグラスの位置まで変わった', '大臣の笑顔、背景の人物が変わり、テーブルのグラスが増えた'),
 ('FK-05', 'discovered_by', None, 'BOOM、ベリングキャット、Alt Newsなどのファクトチェック'),
 ('OS-16', 'what_happened', '同じ特集の他の記事にも実在が確認できない専門家が登場した。', 'Sun-Timesは特集の他の記事の正確さも調べるとした。'),
 ('OS-16', 'human_check', '配信社も新聞社も掲載前に編集の確認をしなかった', '新聞社の編集部は掲載前に確認しなかった'),
 ('OS-16', 'discovered_by', None, 'SNSへの投稿、404 Mediaが報道'),
 ('FK-06', 'outlet', 'NBCニュース（BBC、ガーディアン、CNN、豪ABCなども削除と報道）', 'NBCニュース（CNN、NYTの記事は当時残っていた）'),
 ('FK-06', 'what_happened', '映像の冒頭の数秒がAI製とみられることが分かり', '映像の一部がAI製と判断され'),
 ('FK-06', 'discovered_by', None, '出典では不明（NBCニュースが自ら判断して削除）'),
 ('FK-06', 'response', None, 'NBCは編集者注で、CCTV提供・ロイター配信の映像の一部がAI製だったとして削除し、真偽の取材を続けると説明。'),
 ('PF-12', 'discovered_by', None, 'PolitiFact（ファクトチェック団体）'),
 ('PF-11', 'what_happened', '2025年6月12日にインド西部アーメダバードで', '2025年6月に'),
 ('PF-11', 'what_happened', '報道記事がボーイングの競合としてエアバスに触れていたのを取り違えたとみられる。', 'エアバスとボーイングの両方に触れた報道を混同した可能性があるとBGRは推測した。'),
 ('PF-11', 'discovered_by', None, '検索利用者（Redditへの投稿）。Ars Technica等が報道'),
 ('PF-13', 'what_happened', '6月12〜15日のGrokの投稿約13万件の戦争関連分を分析', '6月12〜15日のGrokの投稿約45万件のうち、戦争関連の約13万件を分析'),
 ('OS-19', 'what_happened', 'Elleでは4〜5月の記事の半数超', 'Elleでは直近3か月（3〜5月）の記事の半数超'),
 ('OS-19', 'what_happened', '1人で数百本を「書いた」ことになっていた', 'Psychologiesでは6月のネット記事46本中44本が架空の心理士「Femke」名義だった'),
 ('OS-19', 'response', '心理学者の団体は報道評議会への苦情を表明。', 'Femkeを心理士として示したのは誤りだったと発行元が認めた。'),
 ('OS-21', 'discovered_by', '掲載4日後に紙面側が対応', '掲載3日後の7月16日に紙面側が取り下げ'),
 ('FK-07', 'discovered_by', None, 'CNNが報道（最初の発見者は不明）'),
 ('OS-22', 'what_happened', '同種の疑いで他の筆者名義も含め38本を削除し19人の筆者ページを消した', '疑わしい筆者名義のエッセー38本を削除した'),
 ('PF-14', 'outlet', '（他にPerplexityのXアカウントも）', ''),
 ('PF-14', 'response', '誤った投稿は一時残っていたと報じられた。', ''),
 ('OS-24', 'human_check', None, '掲載各誌の談話の確認では見抜けなかった（手順は不明）。'),
 ('JP-06', 'outlet', '配信先の加盟社：日本経済新聞、毎日新聞、東京新聞、地方紙など', '配信先の加盟社：日本経済新聞など複数'),
 ('FK-09', 'what_happened', '動画の一部はAI製で、元の投稿にAI表示があったものもあった。', '動画の一部はAI製だった。'),
 ('FK-09', 'human_check', '制作補助の契約スタッフの署名記事', 'フリーランスの制作補助の署名記事'),
 ('FK-09', 'response', '同じURL・同じ日時のまま書き換えたことに批判が出た。', '同じURLのまま書き換えられた。'),
 ('FK-09', 'harm', None, '受給者への偏見を強める作り物を事実として報じた。'),
 ('FK-09', 'discovered_by', None, 'X上の指摘（アンドルー・カジンスキー氏ら）、TheWrapが報道'),
 ('OS-26', 'what_happened', '健康欄の実習記者', '暮らし・健康（Bienestar）欄の実習記者'),
 ('JP-07', 'discovered_by', None, '出典では不明（共同通信の取り消しの後に取り消し）'),
 ('PF-15', 'discovered_by', 'The Verge（ショーン・ホリスター記者）', 'The Verge'),
 ('OS-27', 'what_happened', '公開前の試験で台本の3分の2超が基準を満たしていなかったと報じられた。', ''),
 ('OS-27', 'human_check', None, '台本は別のAIが点検する仕組みで、人は個々の台本を確認しない（社員が問題視）。'),
 ('OS-27', 'response', None, '社はヘルプページで初期のベータ版と説明。広報は社内議論への論評を断った。'),
 ('PF-16', 'what_happened', '事件当日に登録された偽サイトの記事にあった架空の人物名を挙げたり、イスラエル人の人質だとしたりした例も報じられた。', ''),
 ('PF-16', 'response', None, 'xAIは公式に説明していない（Engadget報道時点）。'),
 ('PF-16', 'discovered_by', None, 'Gizmodo（Engadgetが追報）'),
 ('FK-10', 'what_happened', '元の写真より肩幅が広く、肌が日焼けして見えるなどの違いが指摘された。', '元の写真と顔立ちが違い、より見栄えよく加工されていたと指摘された。'),
 ('FK-10', 'response', 'が、1月29日時点で番組内の訂正は確認されず、ウェブとMSNの版には画像が残っていた。', '。'),
 ('OS-28', 'response', '記者を解雇し、社のAI方針を改めた。', '記者は解雇されたと報じられた（社は人事への論評を拒否）。社は読者向けのAI利用指針を公表するとした。'),
 ('FK-11', 'harm', '文化担当の国務相も批判。', ''),
 ('OS-31', 'date', None, '2026-03-30'),
 ('OS-31', 'what_happened', '評者はAIで下書きを作り', '評者は自分の下書きにAIツールを使い'),
 ('OS-31', 'response', 'その後フリー筆者へのAI使用禁止を改めて通知。', ''),
 ('OS-33', 'what_happened', '管制の専門用語（ロール、ピッチ）を発音の似た韓国語の卑語に訳して表示した。', '管制の交信「Roger, roll, pitch」のうち「pitch」を発音の似た英語の罵り言葉と誤認し、韓国語の卑語で表示した。'),
 ('OS-33', 'response', '臨時の理事会も開かれたと報じられた。', ''),
 ('OS-34', 'what_happened', '4月7日に載せたギグ経済についての論説', '4月7日に載せた論説'),
 ('OS-34', 'what_happened', '同じ筆者から別の編集者も以前に投稿を受けていた。', '同じ筆者は他媒体にも投稿していたが、そこの編集者は掲載前に見抜いていた。'),
 ('OS-35', 'date', None, '2026-05'),
 ('OS-35', 'discovered_by', None, '出典では不明'),
 ('OS-35', 'response', '2週間以上後の5月1日に編集注記を付け', '編集注記を付け'),
 ('OS-36', 'discovered_by', None, '他媒体（競合紙Information）'),
 ('FK-12', 'what_happened', '逮捕は本当だったが、写真はTシャツ姿の元写真をAIで加工したものだった。', '逮捕は本当だったが、写真は元の写真をAIで加工したもので、署は後に加工前の写真を投稿した。'),
 ('FK-12', 'discovered_by', '。Full Factも検証', ''),
 ('JP-08', 'response', '9項目の再発防止計画', '再発防止計画'),
 ('JP-08', 'harm', '投開票の3日前に', '選挙期間中に'),
 ('OS-38', 'outlet', 'Montreal Gazette、', ''),
 ('OS-38', 'title_ja', 'カナダ6媒体', 'カナダの複数媒体'),
 ('OS-38', 'what_happened', '「サイバー犯罪の専門家」を名乗る筆者が2025年夏から約1年', '過激主義やサイバー犯罪を扱う独立系記者を名乗る筆者が、少なくとも2025年8月から2026年9月まで'),
 ('OS-38', 'human_check', None, '掲載前に本人確認をしていなかった。筆者は歯の病気を理由にビデオ通話を拒み、経歴の確認にも応じなかった。'),
 ('OS-38', 'response', 'Ottawa Citizenは注記なしで削除し、のちに本人確認の規則を追加。', 'Ottawa Citizenは注記なしで削除。The Hubは6本を削除し、新しい筆者の本人確認の手順を加えた。'),
 ('OS-38', 'discovered_by', None, 'トルコのTürkiye Todayの編集者の問い合わせを受けたPolicy Options編集長が9月24日に公表'),
 ('OS-39', 'discovered_by', None, '出典では不明（声明に記載なし）'),
]
DROP_SOURCES = {'OS-26': ['https://www.elespectador.com/opinion/columnistas/fidel-cano/escribir-columnas-con-ia-es-pisotear-el-privilegio-de-escribir-en-el-espectador/']}

data = {fn: json.load(open(os.path.join(RAW, fn), encoding='utf-8')) for fn in FILES}
by = {r['id']: r for d in data.values() for r in d}
miss = []
for k, f, old, new in FIX:
    r = by[k]
    cur = r.get(f, '') or ''
    if old is None:
        r[f] = new
    elif old in cur:
        r[f] = cur.replace(old, new, 1)
    else:
        miss.append((k, f, old))
        continue
    r[f] = ' '.join(r[f].split()).replace('。 ', '。').strip()
for k, us in DROP_SOURCES.items():
    by[k]['sources'] = [u for u in by[k]['sources'] if u not in us]
for k in {k for k, *_ in FIX}:
    by[k]['audit_note'] = '2026-11-28 独立した点検で出典と照合し、出典に無い記述を削るか弱めた。'
if miss:
    print('NOT FOUND:'); [print(' ', m) for m in miss]; sys.exit(1)
for fn, d in data.items():
    json.dump(d, open(os.path.join(RAW, fn), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('applied', len(FIX), 'cases', len({k for k, *_ in FIX}))
