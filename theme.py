"""一覧（index.html）と分析（patterns.html）で共有する見た目。
考え方：デスクの事故報告書。冷たい灰色の紙に藍のインク。赤は「誤り」を示す印だけに使う。
"""

FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
         '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&'
         'family=Noto+Sans+JP:wght@400;500;700&family=Zen+Kaku+Gothic+New:wght@700;900&display=swap">')

CSS = r"""
/* レイアウト：細い縦の目次＋本文の2段。机の上の報告書のように、余白を広く、線は少なく */
:root{
  --paper:#f3f4f6; --sheet:#ffffff; --ink:#151d27; --ink2:#4b5665; --ink3:#7b8592; --rule:#dfe3e8;
  --accent:#23467a; --accent-rgb:35,70,122; --tint:rgba(35,70,122,.07);
  --alert:#b8322a; --warn:#9a5b00; --note:#5a4f9c;
  --f-disp:"Zen Kaku Gothic New","Hiragino Kaku Gothic ProN","Yu Gothic UI",sans-serif;
  --f-body:"Noto Sans JP","Hiragino Sans","Yu Gothic UI",sans-serif;
  --f-mono:"IBM Plex Mono",ui-monospace,Consolas,monospace;
}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){
  --paper:#0f141a; --sheet:#161d26; --ink:#e5e9ee; --ink2:#a3adba; --ink3:#77828f; --rule:#27313c;
  --accent:#8eb0e8; --accent-rgb:142,176,232; --tint:rgba(142,176,232,.10);
  --alert:#f08174; --warn:#e2a24a; --note:#b3a8f2; color-scheme:dark}}
:root[data-theme="dark"]{
  --paper:#0f141a; --sheet:#161d26; --ink:#e5e9ee; --ink2:#a3adba; --ink3:#77828f; --rule:#27313c;
  --accent:#8eb0e8; --accent-rgb:142,176,232; --tint:rgba(142,176,232,.10);
  --alert:#f08174; --warn:#e2a24a; --note:#b3a8f2; color-scheme:dark}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--paper);color:var(--ink);font:15px/1.8 var(--f-body);font-feature-settings:"palt" 0}
a{color:var(--accent);text-underline-offset:3px;text-decoration-thickness:1px}
a:focus-visible,button:focus-visible,summary:focus-visible,input:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.wrap{max-width:1080px;margin:0 auto;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}
.mono{font-family:var(--f-mono);font-variant-numeric:tabular-nums}

/* 見出し帯 */
.mast{background:var(--sheet);border-bottom:1px solid var(--rule)}
.mast .wrap{padding-block:28px 0}
.eyebrow{font:500 12px/1 var(--f-mono);letter-spacing:.08em;color:var(--ink3);margin:0 0 12px}
h1{font:900 clamp(24px,3.6vw,34px)/1.3 var(--f-disp);letter-spacing:.01em;margin:0 0 10px;text-wrap:balance}
.lede{max-width:44em;color:var(--ink2);margin:0 0 20px}
.tabs{display:flex;gap:4px;margin-top:8px}
.tabs a{padding:10px 14px 12px;font:700 14px/1 var(--f-body);color:var(--ink2);text-decoration:none;border-bottom:3px solid transparent}
.tabs a[aria-current]{color:var(--ink);border-bottom-color:var(--accent)}
.tabs a:hover{color:var(--ink)}

h2{font:700 20px/1.4 var(--f-disp);margin:0 0 6px;text-wrap:balance}
.sec{padding-block:40px 8px}
.sec>.note{color:var(--ink2);margin:0 0 18px;max-width:46em;font-size:14px}
.label{font:500 11px/1.2 var(--f-mono);letter-spacing:.08em;color:var(--ink3);text-transform:uppercase}

/* 状態の印 */
.flag{display:inline-flex;align-items:center;gap:5px;font:500 12px/1.6 var(--f-body);color:var(--ink2);white-space:nowrap}
.flag::before{content:"";width:7px;height:7px;border-radius:50%;background:currentColor}
.flag.ok{color:var(--accent)} .flag.unc{color:var(--warn)} .flag.bad{color:var(--alert)} .flag.bd{color:var(--note)}
.tag{font-size:12px;color:var(--ink2);background:var(--tint);padding:1px 8px;border-radius:3px;white-space:nowrap}

.aibadge{position:fixed;z-index:20;right:max(16px,calc(env(safe-area-inset-right,0px) + 12px));top:calc(env(safe-area-inset-top,0px) + 12px);}
.aibadge summary{list-style:none;cursor:pointer;display:inline-flex;align-items:center;gap:7px;background:var(--sheet);color:var(--ink2);border:1px solid var(--rule);border-radius:999px;padding:6px 12px 6px 9px;font:500 12px/1.4 var(--f-body);box-shadow:0 2px 8px rgba(0,0,0,.08)}
.aibadge summary::-webkit-details-marker{display:none}
.aibadge summary::before{content:"";width:8px;height:8px;border-radius:50%;background:var(--warn)}
.aibadge summary:hover,.aibadge[open] summary{color:var(--ink);border-color:var(--warn)}
.aibadge .panel{position:absolute;right:0;top:calc(100% + 8px);width:min(420px,calc(100vw - 32px));background:var(--sheet);border:1px solid var(--rule);border-top:3px solid var(--warn);border-radius:6px;padding:14px 16px;font-size:13px;line-height:1.75;color:var(--ink2);box-shadow:0 6px 24px rgba(0,0,0,.14);max-height:min(60vh,520px);overflow:auto}
.aibadge .panel b{display:block;color:var(--ink);font:700 14px/1.5 var(--f-disp);margin-bottom:4px}
.aibadge .panel p{margin:0 0 8px}.aibadge .panel p:last-child{margin:0}
@media print{.aibadge{display:none}}
@media (max-width:640px){.mast .wrap{padding-top:52px}}
footer.foot{padding-block:40px 60px;color:var(--ink3);font-size:13px}
@media (prefers-reduced-motion:reduce){*{transition:none!important;scroll-behavior:auto!important}}
"""

def head(title):
    return (f'<!doctype html><html lang="ja"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
            f'<meta name="claude:viewport-fit-sides" content="cover"><title>{title}</title>{FONTS}<style>{CSS}')

def mast(current, h1, lede, human=None):
    tabs = [('index.html', '事例一覧'), ('patterns.html', 'パターンと教訓'), ('review.html', '人の確認')]
    cur = ' aria-current="page"'
    t = ''.join(f'<a href="{h}"{cur if h == current else ""}>{n}</a>' for h, n in tabs)
    return (f'<header class="mast"><div class="wrap"><p class="eyebrow">AI報道事故の事例集 ／ 2023–2026</p>'
            f'<h1>{h1}</h1><p class="lede">{lede}</p><nav class="tabs" aria-label="ページ">{t}</nav></div></header>' + NOTICE.replace('{HUMAN}', HUMAN.format(*human) if human else ''))

NOTICE = ('<details class="aibadge" id="aibadge"><summary>このサイトはAIが作りました</summary><div class="panel" role="note">'
          '<b>このサイトはAIが作りました</b>'
          '<p>事例の収集と裏取り、分類、教訓の文章、ページの作成まで、AI（AnthropicのClaude）が行いました。人が出したのは、何を集めてどう分けるかの指示です。</p>'
          '<p>公開後、作成に関わっていない別のAIの担当に、各事例の出典を開いて記述と照らし合わせる点検を3回させ、出典に無い記述や言い過ぎなど1回目で114か所、2回目で44か所、3回目で28か所を直しました。それでも、個々の事例の出典を人が一本ずつ確かめたものではありません。</p>'
          '{HUMAN}'
          '<p>AIの事故を扱うこのサイト自体が、ここに挙げたのと同じ種類の誤り（実在しない出典、ゆがんだ要約、取り違え）を含んでいるおそれがあります。事例を使うときは、必ず出典を開いて確かめてください。誤りに気づいたら '
          '<a href="https://github.com/ryomakom/ai-news-incidents/issues" target="_blank" rel="noopener">GitHubのIssues</a> で知らせてください。</p>'
          '</div></details>'
          '<script>(function(){var d=document.getElementById("aibadge");'
          'document.addEventListener("keydown",function(e){if(e.key==="Escape"&&d.open){d.open=false;d.querySelector("summary").focus();}});'
          'document.addEventListener("click",function(e){if(d.open&&!d.contains(e.target))d.open=false;});})();</script>')

HUMAN = '<p>このため、人が出典を開いて記述を確かめる作業を、優先順位を付けて進めています。現在、掲載{1}件のうち{0}件を人が確認し、必要な所を直しました。各事例の「人の確認」の欄に、確認したかどうかと結果を示しています。出典で確かめきれなかった事例は載せていません。</p>'
