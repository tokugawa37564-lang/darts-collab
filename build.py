#!/usr/bin/env python3
"""data.json から作品別・ジャンル別のまとめページと sitemap.xml を作る。
使い方: python3 build.py  （リポジトリのルートで実行）
"""
import json, os, re, hashlib, html, shutil, urllib.parse
from datetime import datetime, timedelta, timezone
from collections import Counter

ROOT = os.path.dirname(os.path.abspath(__file__))
SITE = "https://darts-collab.com/"
JST = timezone(timedelta(hours=9))
NOW = datetime.now(JST)
SALE_DAYS = 30
MIN_ITEMS = 2  # 作品タグはこの件数以上でページを作る

GENRES = ["アニメ", "ゲーム", "キャラクター", "映画", "VTuber", "特撮", "お店", "パチスロ",
          "食べ物・飲み物", "スポーツ・人物", "イラスト・クリエイター", "ダーツ"]
SLUG = {
    "アニメ": "anime", "ゲーム": "game", "キャラクター": "character", "映画": "movie", "VTuber": "vtuber",
    "特撮": "tokusatsu", "お店": "shop-campaign", "パチスロ": "pachislot", "食べ物・飲み物": "food-drink",
    "スポーツ・人物": "sports-person", "イラスト・クリエイター": "illustrator", "ダーツ": "darts-brand",
    "ソニック": "sonic", "ぷよぷよ": "puyopuyo", "仮面ライダー": "kamen-rider", "ストリートファイター": "street-fighter",
    "アイドルマスター": "idolmaster", "ペルソナ": "persona", "ディズニー": "disney", "サンリオ": "sanrio",
    "ルパン三世": "lupin", "ジャグラー": "juggler", "モンスターハンター": "monster-hunter", "龍が如く": "yakuza",
    "東京リベンジャーズ": "tokyo-revengers", "北斗の拳": "hokuto", "進撃の巨人": "attack-on-titan",
    "ずんだもん": "zundamon", "初音ミク": "hatsune-miku", "モンスト": "monst", "バキ": "baki",
    "ぶいすぽっ！": "vspo", "ホロライブ": "hololive", "にじさんじ": "nijisanji", "ゴジラ": "godzilla",
    "ペルソナ": "persona", "鬼滅の刃": "kimetsu", "BLEACH": "bleach", "ラブライブ！": "lovelive",
}
MK = {"DARTSLIVE": "ダーツライブ", "PHOENIX": "フェニックス", "ダーツハイブ": "ダーツハイブ"}
WD = "月火水木金土日"

e = lambda s: html.escape(str(s), quote=True)


def slug(t):
    return SLUG.get(t) or "t-" + hashlib.md5(t.encode()).hexdigest()[:8]


def P(s):
    if not s:
        return None
    s = str(s)
    try:
        if "T" in s:
            return datetime.strptime(s, "%Y-%m-%dT%H:%M").replace(tzinfo=JST)
        return datetime.strptime(s, "%Y-%m-%d").replace(tzinfo=JST)
    except ValueError:
        return None


def end_of(s):
    d = P(s)
    if d and "T" not in str(s):
        d = d + timedelta(days=1) - timedelta(minutes=1)
    return d


def fmt(s):
    d = P(s)
    return f"{d.year}/{d.month}/{d.day}（{WD[d.weekday()]}）" if d else ""


def state(x):
    s, en = P(x.get("s")), end_of(x.get("e"))
    if en and en < NOW:
        return "end"
    if s and s > NOW:
        return "soon"
    if x.get("state") == "check":
        return "check"
    if not x.get("e"):
        return "on" if x.get("state") != "end" and s and (NOW - s).days < SALE_DAYS else "end"
    return "end" if x.get("state") == "end" else "on"


def label(x, st):
    if not x.get("e"):
        return {"on": "発売中", "end": "発売済み", "soon": "予告"}.get(st, "確認中")
    return {"on": "開催中", "soon": "予告", "end": "終了", "check": "確認中"}[st]


def short(t):
    m = re.search(r"[『「〈]([^』」〉]+)[』」〉]", t)
    if m:
        s = m.group(1)
    else:
        parts = re.split(r"[×✕]", re.sub(r"[（(].*?[）)]", "", t))
        s = next((p for p in parts if not re.search(r"ダーツライブ|DARTSLIVE|ダーツハイブ|PHOENIX|フェニックス|快活|自遊空間|Disney Collection|Pixar Collection", p, re.I)), t)
    s = re.sub(r"Disney Collection|Pixar Collection|ダーツライブカード|ダーツセット|ダーツグッズ|コラボ.*$|TVアニメ|劇場版|映画", "", s)
    return re.sub(r"[『』「」]", "", s).strip() or t


def kw_of(x):
    if x.get("mq"):
        return x["mq"]
    ser = [t for t in x.get("tg", []) if t not in GENRES]
    return ser[-1] if ser else short(x["t"])


def ad_links(q, aff):
    if isinstance(q, list):
        return "".join(ad_links(x, aff) for x in q)
    mer = "https://jp.mercari.com/search?" + (f"afid={urllib.parse.quote(aff['mercari'])}&" if aff.get("mercari") else "") + "keyword=" + urllib.parse.quote(q) + "&category_id=773"
    out = f'<a class="ad" href="{e(mer)}" target="_blank" rel="sponsored noopener"><span class="pr">PR</span>メルカリで「{e(q)}」を探す ↗</a>'
    if aff.get("rakuten_a8"):
        u = "https://search.rakuten.co.jp/search/mall/" + urllib.parse.quote(q + " ダーツ") + "/"
        inner = aff["rakuten_hgc"] + "?pc=" + urllib.parse.quote(u, safe="") + "&m=" + urllib.parse.quote(u, safe="")
        r = f"https://rpx.a8.net/svt/ejp?a8mat={aff['rakuten_a8']}&rakuten=y&a8ejpredirect=" + urllib.parse.quote(inner, safe="")
        out += f'<a class="ad" href="{e(r)}" data-direct="{e(u)}" target="_blank" rel="sponsored noopener"><span class="pr">PR</span>楽天で「{e(q)}」を探す ↗</a>'
    elif aff.get("moshimo_a_id"):
        u = "https://search.rakuten.co.jp/search/mall/" + urllib.parse.quote(q + " ダーツ") + "/"
        r = f"https://af.moshimo.com/af/c/click?a_id={urllib.parse.quote(aff['moshimo_a_id'])}&p_id=54&pc_id=54&pl_id=616&url=" + urllib.parse.quote(u, safe="")
        out += f'<a class="ad" href="{e(r)}" target="_blank" rel="sponsored noopener"><span class="pr">PR</span>楽天で「{e(q)}」を探す ↗</a>'
    return out


def block(cls, name, arr):
    if not arr:
        return ""
    return f'<div class="kind {cls}"><h4><i></i>{name}</h4><ul>' + "".join(f"<li>{e(p)}</li>" for p in arr) + "</ul></div>"


def card(x, aff, prefix):
    st = state(x)
    when = fmt(x["s"]) + ("ごろ" if x.get("sApprox") else "") + "〜" + (fmt(x["e"]) if x.get("e") else "")
    tags = "".join(f'<a class="tg" href="{prefix}{slug(t)}/">#{e(t)}</a>' for t in x.get("tg", []))
    mk = "".join(f'<span class="tag mk">{e(MK.get(m, m))}</span>' for m in x["m"])
    links = "".join(f'<a href="{e(u)}" target="_blank" rel="noopener">{e(n)} ↗</a>' for n, u in x.get("l", []) if u not in {v for _, v in x.get("shops", [])})
    shops = ""
    if x.get("shops"):
        shops = '<div class="kind k-s"><h4><i></i>買えるお店</h4><div class="links">' + "".join(f'<a href="{e(u)}" target="_blank" rel="noopener">{e(n)} ↗</a>' for n, u in x["shops"]) + "</div></div>"
    ads = ad_links(kw_of(x), aff) if x.get("goods") and st != "soon" else ""
    return f'''<article class="card" id="{e(x["id"])}">
<div class="top"><span class="tag st-{st}">{label(x, st)}</span>{mk}</div>
<h3>{e(x["t"])}</h3><div class="tgs">{tags}</div>
<div class="when">{when}</div>
{block("k-d", "デジタルコンテンツ", x.get("digital"))}{block("k-g", "ダーツグッズ", x.get("goods"))}{block("k-o", "イベント・その他", x.get("other"))}{block("k-p", "金額", x.get("pr"))}{shops}
<div class="links">{links}{ads}</div>
<p class="back"><a href="../../#c-{e(x["id"])}">トップページで見る</a></p>
</article>'''


CSS = """:root{color-scheme:light dark;--bg:light-dark(#fff,#0d0f0e);--ink:light-dark(#121413,#eef1ee);--sub:light-dark(#5a605c,#a3aca6);--line:light-dark(#e3e6e3,#262b28);--card:light-dark(#fff,#151917);--red:#d3202c;--green:#12804a;--chip:light-dark(#f1f3f1,#1d221f)}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.7 "Hiragino Sans","Noto Sans JP",sans-serif}
a{color:inherit}.ribbon{background:#f2b31b;color:#111;text-align:center;font-size:13px;font-weight:700;padding:6px 12px}
header{background:#111312;color:#eef1ee;padding:28px max(5vw,16px)}header a{color:#2fbf71;text-decoration:none;font-weight:700}
h1{font-size:clamp(26px,6vw,40px);line-height:1.3;margin:10px 0}.lead{color:#c8cfca;max-width:46em}
main{max-width:860px;margin:0 auto;padding:20px max(5vw,16px) 40px}h2{font-size:22px;margin:32px 0 12px}
.card{border:1px solid var(--line);border-radius:16px;padding:18px;margin:14px 0;background:var(--card)}
.top{display:flex;gap:6px;flex-wrap:wrap}.tag{font-size:12px;font-weight:700;padding:3px 9px;border-radius:999px}
.st-on{background:var(--red);color:#fff}.st-soon{background:var(--green);color:#fff}.st-end,.st-check{background:var(--chip);color:var(--sub)}.mk{border:1px solid var(--line);color:var(--sub)}
h3{font-size:19px;margin:8px 0 4px;line-height:1.4}.when{color:var(--sub);font-size:14px}
.tgs{display:flex;flex-wrap:wrap;gap:4px 10px}.tg{color:var(--green);font-size:13px;text-decoration:none}
.kind{border-top:1px solid var(--line);margin-top:12px;padding-top:10px}.kind h4{margin:0;font-size:14px}.kind ul{margin:6px 0 0;padding-left:1.3em}
.links{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px}.links a{font-size:14px;border:1px solid var(--line);border-radius:10px;padding:8px 12px;text-decoration:none}
.ad{border-color:#f0c2c6!important}.pr{font-size:10px;border:1px solid var(--line);border-radius:4px;padding:0 4px;margin-right:6px;color:var(--sub)}
.back{font-size:13px;margin:10px 0 0}.back a{color:var(--sub)}
.idx{display:flex;flex-wrap:wrap;gap:8px;padding:0;list-style:none}.idx a{display:block;border:1px solid var(--line);border-radius:999px;padding:6px 14px;text-decoration:none;background:var(--chip);font-size:14px}
footer{border-top:1px solid var(--line);padding:24px max(5vw,16px);font-size:13px;color:var(--sub);max-width:860px;margin:0 auto}"""

GA = """<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-1091838407476257" crossorigin="anonymous"></script>
<script>try{var q=location.search;if(/[?&]notrack=1/.test(q))localStorage.setItem('notrack','1');if(/[?&]notrack=0/.test(q))localStorage.removeItem('notrack');if(localStorage.getItem('notrack')==='1')window['ga-disable-G-WKXVBQMM8J']=true}catch(e){}</script>
<script async src="https://www.googletagmanager.com/gtag/js?id=G-WKXVBQMM8J"></script>
<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}gtag('js',new Date());gtag('config','G-WKXVBQMM8J');</script>"""

FOOT = """<footer><p>当サイトは個人が運営する非公式のまとめで、各社の公式サイトではありません。期間や内容は変わることがあるので、参加・購入の前に各リンク先の公式ページで確認してください。作品名・商標は各権利者のものです。</p>
<p>当サイトはアフィリエイトプログラムに参加しており、リンク経由の購入で運営者が紹介料を受け取ることがあります。Amazonのアソシエイトとして、当サイトは適格販売により収入を得ています。</p>
<p><a href="{up}privacy.html">運営者情報・プライバシーポリシー</a>　<a href="{up}">トップページ</a>　<a href="{up}tag/">作品・ジャンル一覧</a>　<a href="{up}guide/">読み物</a>　<a href="{up}barrel/">ランダムバレル</a></p>
<p>最終更新：{upd}</p></footer>"""


def a8dh(html):
    try:
        mat = json.load(open(os.path.join(ROOT, "data.json"), encoding="utf-8")).get("aff", {}).get("dartshive_a8mat", "")
    except Exception:
        mat = ""
    if not mat:
        return html
    def rep(m):
        u = m.group(2).replace("&amp;", "&")
        return f'<a href="https://px.a8.net/svt/ejp?a8mat={mat}&amp;a8ejpredirect={urllib.parse.quote(u, safe="")}"{m.group(3) or ""} rel="sponsored noopener"><span class="pr">PR</span>'
    js = ('<script>(function(){var i=new Image();i.onerror=function(){document.querySelectorAll(\'a[href*="a8ejpredirect="]\').forEach(function(a){var m=a.href.match(/a8ejpredirect=([^&]+)/);if(m){a.href=a.dataset.direct||decodeURIComponent(m[1]);var p=a.querySelector(".pr");if(p)p.remove()}})};i.src="https://www12.a8.net/0.gif?a8mat=' + mat + '"})();</script>')
    html = html + js
    return re.sub(r'<a href="()(https?://(?:www\.)?dartshive\.jp[^"]*)"(\s+target="[^"]*")?\s+rel="[^"]*">', rep, html)


def page(title, desc, path, body, upd, up):
    body = a8dh(body)
    url = SITE + path
    return f"""<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}｜ダーツコラボ情報まとめ</title><meta name="description" content="{e(desc)}">
<link rel="canonical" href="{e(url)}"><meta property="og:type" content="article"><meta property="og:site_name" content="ダーツコラボ情報まとめ">
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{e(url)}">
<meta property="og:image" content="{SITE}ogp.png"><meta name="twitter:card" content="summary_large_image">
{GA}<style>{CSS}</style></head><body>
<div class="ribbon">非公式のファンまとめサイトです。ダーツライブ・フェニックス・各ダーツショップとは関係ありません。</div>
{body}
{FOOT.format(up=up, upd=e(upd))}
</body></html>
"""


BARREL_CSS = """.gacha{border:2px solid var(--line);border-radius:20px;padding:20px;margin:18px 0;background:var(--card);text-align:center}
.flt{display:flex;flex-wrap:wrap;gap:6px;justify-content:center;margin:0 0 10px}.flt button{font:inherit;font-size:13px;border:1px solid var(--line);background:var(--chip);color:var(--ink);border-radius:999px;padding:5px 12px;cursor:pointer}
.flt button[aria-pressed=true]{background:var(--ink);color:var(--bg);border-color:var(--ink)}
.go{font:inherit;font-size:18px;font-weight:800;background:var(--red);color:#fff;border:0;border-radius:999px;padding:12px 34px;margin:8px 0 4px;cursor:pointer}.go:disabled{opacity:.6}
.cnt{color:var(--sub);font-size:13px;margin:4px 0 0}#res{text-align:left;min-height:20px}#res .bl{border:0;padding:0;margin:14px 0 0}#res .bl h3{font-size:22px}
.spin{color:var(--sub);font-weight:700;padding:18px 0;text-align:center}
.bls{list-style:none;padding:0;margin:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:10px}
.bl{border:1px solid var(--line);border-radius:14px;padding:12px 14px;background:var(--card)}.bl .bb{font-size:12px;color:var(--sub);font-weight:700}.bl h3{font-size:16px;margin:2px 0 6px;line-height:1.4}
.sp{display:flex;flex-wrap:wrap;gap:4px 12px;font-size:13px;color:var(--sub);margin:0 0 8px}.sp b{color:var(--ink)}
.bl .links{margin-top:6px}.bl .links a{font-size:13px;padding:6px 10px}"""


def barrel_page(upd, urls):
    """barrels.json からソフトダーツのランダムバレルページ（barrel/）を作る。"""
    p = os.path.join(ROOT, "barrels.json")
    if not os.path.exists(p):
        return
    bd = json.load(open(p, encoding="utf-8"))
    bs = bd["barrels"]
    def num(v, unit, nd=1):
        return f"{v:g}{unit}" if isinstance(v, (int, float)) else "—"
    lis = []
    for i, x in enumerate(bs):
        mat = f'タングステン{x["w"]:g}%' if x.get("w") else (x.get("mat") or "—")
        kind = "w" if x.get("w") else "b"
        price = f'{x["p"]:,}円' if x.get("p") else "—"
        pl = f'<span>選手モデル：<b>{e(x["player"])}</b></span>' if x.get("player") else ""
        lis.append(f'''<li class="bl" data-g="{x.get("g") or ""}" data-p="{x.get("p") or ""}" data-k="{kind}">
<div class="bb">{e(x["b"])}</div><h3>{e(x["n"])}</h3>
<div class="sp"><span>重さ <b>{num(x.get("g"), "g")}</b></span><span><b>{e(mat)}</b></span><span>長さ <b>{num(x.get("len"), "mm")}</b></span><span>最大径 <b>{num(x.get("dia"), "mm")}</b></span><span>価格 <b>{price}</b></span>{pl}</div>
<div class="links"><a href="{e(x["u"])}" target="_blank" rel="noopener">ダーツハイブで見る ↗</a></div></li>''')
    flt = lambda key, opts: f'<div class="flt" data-f="{key}">' + "".join(f'<button type="button" data-v="{v}" aria-pressed="{"true" if v == "all" else "false"}">{t}</button>' for v, t in opts) + "</div>"
    body = f'''<header><a href="../">← ダーツコラボ情報まとめ</a>
<h1>ランダムバレル</h1><p class="lead">次のバレル、運にまかせてみませんか。ボタンを押すと、ソフトダーツ用（2BA）のバレルを{len(bs)}本の中から1本ランダムで選びます。重さ・値段・素材でしぼりこみもできます。</p></header><main>
<section class="gacha" aria-label="ランダムで選ぶ">
{flt("p", [("all", "値段すべて"), ("lo", "〜5,000円"), ("mid", "5,000〜15,000円"), ("hi", "15,000円〜")])}
{flt("g", [("all", "重さすべて"), ("light", "〜17g"), ("std", "17〜19g"), ("heavy", "19g〜")])}
{flt("k", [("all", "素材すべて"), ("w", "タングステン"), ("b", "ブラス・ステンレス")])}
<button type="button" class="go" id="go">バレルを引く 🎯</button>
<p class="cnt" id="cnt"></p>
<div id="res" aria-live="polite"></div>
</section>
<h2>掲載しているバレル（{len(bs)}本）</h2>
<p class="note" style="color:var(--sub);font-size:14px">重さはバレル単体の重さです（商品名の重さはシャフト・フライトなどを付けた全体の重さのことがあります）。値段・在庫は変わるので、買う前にダーツハイブの商品ページで確かめてください。{e(bd.get("updated", ""))}時点。</p>
<ul class="bls" id="bls">{"".join(lis)}</ul>
<script>(function(){{
var all=[].slice.call(document.querySelectorAll("#bls .bl")),f={{p:"all",g:"all",k:"all"}},res=document.getElementById("res"),go=document.getElementById("go"),cnt=document.getElementById("cnt");
function ok(li){{var p=+li.dataset.p,g=+li.dataset.g,k=li.dataset.k;
if(f.p!=="all"&&(!p||(f.p==="lo"&&p>=5000)||(f.p==="mid"&&(p<5000||p>=15000))||(f.p==="hi"&&p<15000)))return false;
if(f.g!=="all"&&(!g||(f.g==="light"&&g>=17)||(f.g==="std"&&(g<17||g>=19))||(f.g==="heavy"&&g<19)))return false;
if(f.k!=="all"&&k!==f.k)return false;return true}}
function list(){{return all.filter(ok)}}
function upd(){{var n=list().length;cnt.textContent="この条件で"+n+"本";go.disabled=!n}}
document.querySelectorAll(".flt").forEach(function(box){{box.addEventListener("click",function(ev){{var b=ev.target.closest("button");if(!b)return;
box.querySelectorAll("button").forEach(function(x){{x.setAttribute("aria-pressed",x===b?"true":"false")}});f[box.dataset.f]=b.dataset.v;upd()}})}});
go.addEventListener("click",function(){{var c=list();if(!c.length)return;go.disabled=true;var t=0,n=12;
(function tick(){{var li=c[Math.floor(Math.random()*c.length)];
if(t<n){{res.innerHTML='<div class="spin">'+li.querySelector("h3").textContent+'</div>';t++;setTimeout(tick,60+t*12)}}
else{{res.innerHTML="";var cl=li.cloneNode(true);var w=document.createElement("div");w.className="bl";w.innerHTML=cl.innerHTML;res.appendChild(w);go.disabled=false;go.textContent="もう1本引く 🎯"}}}})()}});
upd()}})();</script>
</main>'''
    os.makedirs(os.path.join(ROOT, "barrel"), exist_ok=True)
    html = page("ランダムバレル（ソフトダーツ）", f"ソフトダーツ用（2BA）のバレル{len(bs)}本から1本をランダムで選ぶページです。重さ・値段・素材でしぼりこみもでき、気になったバレルはそのままダーツハイブで見られます。", "barrel/", body, upd, "../")
    html = html.replace("</style>", BARREL_CSS + "</style>", 1)
    with open(os.path.join(ROOT, "barrel", "index.html"), "w", encoding="utf-8") as fo:
        fo.write(html)
    urls.append((SITE + "barrel/", bd.get("updated") or upd))


def main():
    d = json.load(open(os.path.join(ROOT, "data.json"), encoding="utf-8"))
    items, aff, upd = d["items"], d.get("aff", {}), d.get("updated", "")
    cnt = Counter(t for x in items for t in x.get("tg", []))
    tags = [t for t in GENRES if cnt[t]] + sorted([t for t in cnt if t not in GENRES and cnt[t] >= MIN_ITEMS], key=lambda t: -cnt[t])
    out = os.path.join(ROOT, "tag")
    if os.path.isdir(out):
        shutil.rmtree(out)
    os.makedirs(out)
    urls = [(SITE, upd)]
    for t in tags:
        xs = [x for x in items if t in x.get("tg", [])]
        for x in xs:
            x["_st"] = state(x)
        cur = sorted([x for x in xs if x["_st"] != "end"], key=lambda x: P(x["s"]) or NOW)
        past = sorted([x for x in xs if x["_st"] == "end"], key=lambda x: P(x["s"]) or NOW, reverse=True)
        years = sorted({P(x["s"]).year for x in xs if P(x["s"])})
        makers = sorted({MK.get(m, m) for x in xs for m in x["m"]})
        g = t in GENRES
        title = f"{t}のダーツコラボまとめ" if not g else f"{t}系のダーツコラボまとめ"
        span = f"{years[0]}年〜{years[-1]}年" if len(years) > 1 else (f"{years[0]}年" if years else "")
        desc = f"{t}{'系' if g else ''}のダーツコラボ・キャンペーン{len(xs)}件を、期間・値段・デジタルコンテンツ・ダーツグッズつきでまとめています（{span}）。"
        lead = (f"{'ジャンル「' + t + '」' if g else '「' + t + '」'}に関係するダーツのコラボ・キャンペーンを{len(xs)}件まとめています。"
                f"{span}の{('・'.join(makers))}のものを載せていて、"
                + (f"いま開催中・予告のものが{len(cur)}件あります。" if cur else "いま開催中のものはありません。")
                + "期間・値段・もらえるデジタルコンテンツ・ダーツグッズを、公式のお知らせをもとに毎日更新しています。")
        body = f'''<header><a href="../../">← ダーツコラボ情報まとめ</a>　<a href="../">作品・ジャンル一覧</a>
<h1>{e(title)}</h1><p class="lead">{e(lead)}</p></header><main>
{"<h2>開催中・予告（" + str(len(cur)) + "件）</h2>" + "".join(card(x, aff, "../") for x in cur) if cur else ""}
{"<h2>終了したコラボ（" + str(len(past)) + "件）</h2>" + "".join(card(x, aff, "../") for x in past) if past else ""}
</main>'''
        p = f"tag/{slug(t)}/"
        os.makedirs(os.path.join(ROOT, p), exist_ok=True)
        with open(os.path.join(ROOT, p, "index.html"), "w", encoding="utf-8") as f:
            f.write(page(title, desc, p, body, upd, "../../"))
        urls.append((SITE + p, upd))
    # 一覧ページ
    def lis(ts):
        return '<ul class="idx">' + "".join(f'<li><a href="{slug(t)}/">{e(t)}（{cnt[t]}）</a></li>' for t in ts) + "</ul>"
    body = f'''<header><a href="../">← ダーツコラボ情報まとめ</a><h1>作品・ジャンル別まとめ</h1>
<p class="lead">ダーツライブ・フェニックス・ダーツハイブのコラボを、作品やジャンルごとにまとめたページの一覧です。（　）の中は掲載件数です。</p></header><main>
<h2>作品・シリーズ</h2>{lis([t for t in tags if t not in GENRES])}
<h2>ジャンル</h2>{lis([t for t in tags if t in GENRES])}</main>'''
    with open(os.path.join(out, "index.html"), "w", encoding="utf-8") as f:
        f.write(page("作品・ジャンル別まとめ", "ダーツのコラボを作品・ジャンルごとにまとめたページの一覧です。", "tag/", body, upd, "../"))
    urls.insert(1, (SITE + "tag/", upd))
    for extra in sorted(os.listdir(os.path.join(ROOT))):
        if extra == "guide" and os.path.isdir(os.path.join(ROOT, "guide")):
            urls.append((SITE + "guide/", upd))
            for g in sorted(os.listdir(os.path.join(ROOT, "guide"))):
                if os.path.exists(os.path.join(ROOT, "guide", g, "index.html")):
                    urls.append((SITE + f"guide/{g}/", upd))
    barrel_page(upd, urls)
    urls.append((SITE + "privacy.html", upd))
    with open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n')
        for u, m in urls:
            f.write(f"  <url><loc>{e(u)}</loc>{f'<lastmod>{e(m)}</lastmod>' if m else ''}</url>\n")
        f.write("</urlset>\n")
    with open(os.path.join(ROOT, "robots.txt"), "w", encoding="utf-8") as f:
        f.write(f"User-agent: *\nAllow: /\nSitemap: {SITE}sitemap.xml\n")
    print(f"tag pages: {len(tags)} / sitemap urls: {len(urls)}")


if __name__ == "__main__":
    main()
