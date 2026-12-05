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
MIN_ITEMS = 1  # タグは1件から全部ページを作る（城丘の指示で全件表示）

GENRES = ["アニメ", "ゲーム", "キャラクター", "映画", "VTuber", "特撮", "お店", "パチスロ",
          "食べ物・飲み物", "スポーツ・人物", "イラスト・クリエイター", "選手", "公式キャンペーン", "ダーツブランド", "祭り・大会"]
SLUG = {
    "アニメ": "anime", "ゲーム": "game", "キャラクター": "character", "映画": "movie", "VTuber": "vtuber",
    "特撮": "tokusatsu", "お店": "shop-campaign", "パチスロ": "pachislot", "食べ物・飲み物": "food-drink",
    "スポーツ・人物": "sports-person", "イラスト・クリエイター": "illustrator", "選手": "player", "公式キャンペーン": "official-campaign", "ダーツブランド": "darts-brand", "祭り・大会": "festival",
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


import re as _re
def lk(s):
    parts = _re.split(r'(\[[^\]]+\]\(https?://[^)\s]+\))', str(s))
    out = []
    for p in parts:
        m = _re.fullmatch(r'\[([^\]]+)\]\((https?://[^)\s]+)\)', p)
        if m:
            out.append(f'<a href="{e(m.group(2))}" target="_blank" rel="noopener">{e(m.group(1))}</a>')
        else:
            out.append(e(p))
    return "".join(out)


def block(cls, name, arr):
    if not arr:
        return ""
    return f'<div class="kind {cls}"><h4><i></i>{name}</h4><ul>' + "".join(f"<li>{lk(p)}</li>" for p in arr) + "</ul></div>"


def sec_v(cls, name, arr, vids, sec, imgs=None):
    groups = {}
    for en in vids or []:
        kind = en[2] if len(en) > 2 else ""
        c = "play" if kind == "プレイ特典" else "bonus" if kind == "グッズ特典" else "main"
        groups.setdefault((yt_grp(en), c), []).append(en)
    used_img = set()

    def pick(p, g):
        cs = [c for c in ("main", "play", "bonus") if (g, c) in groups]
        if not cs:
            return None
        if _re.search(r"付属|同梱", p) and "bonus" in cs:
            return "bonus"
        if _re.search(r"セット|カード", p) and _re.search(r"特典|収録|付き", p) and "bonus" in cs:
            return "bonus"
        if _re.search(r"プレイ|もらえる|条件|抽選|遊ぶ|店舗|ポスター|QR|累計", p) and "play" in cs:
            return "play"
        if _re.search(r"販売|購入|再販|ストア|Coin|全\d+種|特典|配布|無料|交換", p) and "main" in cs:
            return "main"
        if g == "ファンダーツ" and "main" in cs:
            return "main"
        return None

    def claims_for(p):
        ks = []
        if sec == "g":
            if _re.search(r"ファンダーツ", p) and ("ファンダーツ", "main") in groups:
                ks.append((("ファンダーツ", "main"), 0))
            if _re.search(r"セット|カード|グッズ|商品|フィギュア|アイテム|製品|販売|購入", p):
                for c in ("main", "bonus"):
                    if ("商品・特典", c) in groups:
                        ks.append((("商品・特典", c), 0))
        else:
            hits = []
            for rex, g in ((r"ファンダーツ", "ファンダーツ"), (r"ライブエフェクト", "ライブエフェクト"), (r"アワード", "アワード"), (r"テーマ", "テーマ")):
                m = _re.search(rex, p)
                if m and not (g == "テーマ" and p[max(0, m.start() - 5):m.start()] == "ピクチャー"):
                    hits.append((m.start(), g))
            for _, g in sorted(hits):
                c = pick(p, g)
                if c:
                    ks.append(((g, c), 0))
            if _re.search(r"プレイ|ポイント|もらえる", p) and ("その他", "play") in groups:
                ks.append((("その他", "play"), 0))
            have = {k for k, _ in ks}
            for nm in [n for n, _ in _YTG] + ["その他"]:
                c = pick(p, nm)
                if c and (nm, c) in groups and (nm, c) not in have:
                    ks.append(((nm, c), 1))
                    have.add((nm, c))
            if _re.search(r"デジタルコンテンツ|販売|再販|ストア|交換", p):
                have = {k for k, _ in ks}
                for nm in [n for n, _ in _YTG] + ["その他"]:
                    if nm != "ファンダーツ" and (nm, "main") in groups and (nm, "main") not in have:
                        ks.append(((nm, "main"), 1))
        return ks

    STOP = ("ライブエフェクト", "ムービーテーマ", "アワード", "ダーツライブ", "コラボ", "クリケット", "01ゲーム", "プレイ", "ゲーム", "特典", "日本ダーツ祭り", "ファンダーツ", "ピクチャーテーマ", "サウンド", "dartslive")
    WORDS = ("コンプリート", "特典", "抽選", "プレイ", "もらえる", "セット", "カード", "同梱", "カウントアップ", "投票", "勝利", "秋葉原", "シリアル", "店舗", "祭り", "対象", "再販", "新作", "販売", "ロゴ", "ムービーテーマ", "アワード", "復刻")

    def score(p0, t0, cls=None):
        p = _re.sub(r"\s+", "", p0.lower())
        t = _re.sub(r"\s+", "", t0.lower())
        toks = set(_re.findall(r"「([^」]{2,})」", p))
        weak = set()
        for w in WORDS:
            if w in p:
                toks.add(w)
                weak.add(w)
        toks.update(_re.findall(r"\d+(?:億|万)?回|\d+pt|第\d+弾", p))
        for w in _re.findall(r"[a-zμ][a-z0-9'!.-]{1,}", p0.lower()):
            if w not in ("and", "the", "ver", "dartslive"):
                toks.add(w)
        for a, b in (("スパイダーマン", "spider-man"), ("キャプテン・アメリカ", "captainamerica"), ("ハルク", "hulk"), ("アイアンマン", "ironman"), ("サラウンド", "surround"), ("ボード", "board"), ("ケース", "case")):
            if a in p:
                toks.add(b)
        for w in _re.findall(r"[ァ-ヶー]{2,}", p):
            if w in ("ライブエフェクト", "サウンドライブエフェクト", "ファンダーツ", "クリケット", "ゲーム", "プレイ", "サウンド", "ダーツライブ", "カード", "セット", "テーマ"):
                continue
            toks.add(w)
            w2 = _re.sub(r"(ブース|セット|テーマ|エフェクト|ムービー)$", "", w)
            if len(w2) >= 4 and w2 != w and w2 not in ("テーマ", "ムービー", "エフェクト"):
                toks.add(w2)
        sc = sum(3 if w in weak else 10 for w in toks if w and w in t)
        if cls == "main" and _re.search(r"販売|再販|ストア", p):
            sc += 6
        best = 0
        for i in range(len(p)):
            for j in range(i + 4, len(p) + 1):
                s = p[i:j]
                if len(s) > best and s in t and not any(w in s or s in w for w in STOP):
                    best = len(s)
        return sc + best

    all_claims = [claims_for(p) for p in arr or []]
    assign = {}
    leftovers = {}
    for key, vids2 in groups.items():
        claimers = []
        for bi, ks in enumerate(all_claims):
            for k, wild in ks:
                if k == key:
                    claimers.append((bi, wild))
        if not claimers:
            leftovers[key] = vids2
            continue
        per = {}
        if len(claimers) == 1:
            per[claimers[0][0]] = list(vids2)
        else:
            spec = [c for c in claimers if not c[1]]
            wild = [c for c in claimers if c[1]]
            pool = spec if spec else wild
            rest = []
            for en in vids2:
                bb, bs = -1, 0
                for bi, _w in pool:
                    s = score((arr or [])[bi], en[0], key[1])
                    if s > bs:
                        bs, bb = s, bi
                if bb >= 0:
                    per.setdefault(bb, []).append(en)
                else:
                    rest.append(en)
            if rest:
                if spec:
                    per.setdefault(spec[0][0], []).extend(rest)
                elif wild:
                    per.setdefault(wild[0][0], []).extend(rest)
                else:
                    leftovers[key] = rest
        assign[key] = per

    body = ""
    for bi, p in enumerate(arr or []):
        body += f"<ul><li>{lk(p)}</li></ul>"
        for nm in [n for n, _ in _YTG] + ["その他"]:
            for c in ("main", "play", "bonus"):
                vs = assign.get((nm, c), {}).get(bi)
                if vs:
                    body += yt_html(vs)
        for ix, im in enumerate(imgs or []):
            if ix in used_img:
                continue
            cap = im[1] if len(im) > 1 else ""
            if any(k in cap and k in p for k in ("ライブエフェクト", "ファンダーツ", "アワード", "テーマ")):
                used_img.add(ix)
                body += f'<figure class="rfig"><img src="{e(im[0])}" alt="" loading="lazy"><figcaption>{e(cap)}</figcaption></figure>'
    for nm in [n for n, _ in _YTG] + ["その他"]:
        for c in ("main", "play", "bonus"):
            rest = leftovers.get((nm, c)) or []
            if rest:
                body += yt_html(rest)
    for ix, im in enumerate(imgs or []):
        if ix not in used_img:
            cap = im[1] if len(im) > 1 else ""
            body += f'<figure class="rfig"><img src="{e(im[0])}" alt="" loading="lazy"><figcaption>{e(cap)}</figcaption></figure>'
    if not body and not arr:
        return ""
    return f'<div class="kind {cls}"><h4><i></i>{name}</h4>{body}</div>'


_YTID = _re.compile(r"(?:youtu\.be/|[?&]v=|/(?:embed|shorts|live)/)([\w-]{11})")


_YTG = [
    ("アワード", lambda t, k: k == "アワードムービー" or "アワード" in t or "AWARD MOVIE" in t.upper()),
    ("ライブエフェクト", lambda t, k: k == "ライブエフェクト" or "ライブエフェクト" in t or "LIVE EFFECT" in t.upper() or "LE-DARTSLIVE" in t.upper()),
    ("テーマ", lambda t, k: k == "テーマ" or "テーマ" in t or "MOVIE THEME" in t.upper() or "MT-DARTSLIVE" in t.upper()),
    ("ファンダーツ", lambda t, k: k == "ファンダーツ" or "ファンダーツ" in t or "FUN DARTS" in t.upper()),
    ("商品・特典", lambda t, k: k in ("グッズ特典", "商品", "製品紹介")),
]


def yt_grp(en):
    t, u, k = (list(en) + ["", "", ""])[:3]
    for name, f in _YTG:
        if f(t or "", k or ""):
            return name
    return "その他"


def dcimg_html(x):
    out = []
    for en in x.get("dcimg") or []:
        u = en[0]
        lb = en[1] if len(en) > 1 else ""
        out.append(f'<figure class="rfig"><img src="{e(u)}" alt="" loading="lazy">{"<figcaption>" + e(lb) + "</figcaption>" if lb else ""}</figure>')
    return "".join(out)


def yt_html(arr):
    if not arr:
        return ""
    def one(en):
        t, u, k = (list(en) + ["", "", ""])[:3]
        prc = en[3] if len(en) > 3 else ""
        m = _YTID.search(u or "")
        if not m:
            return f'<a href="{e(u)}" target="_blank" rel="noopener">▶ {e(k or "動画")}：{e(t)}{("（" + e(prc) + "）") if prc else ""} ↗</a>'
        vid = m.group(1)
        cap = (f"<b>{e(k)}</b>" if k else "") + (f"<b class=\"prc\">{e(prc)}</b>" if prc else "") + e(t)
        return (f'<figure class="ytc"><a class="ytp" href="{e(u)}" target="_blank" rel="noopener" data-yt="{vid}" aria-label="再生：{e(t)}">'
                f'<img src="https://i.ytimg.com/vi/{vid}/mqdefault.jpg" alt="" loading="lazy"><span class="ytb">▶</span></a>'
                f"<figcaption>{cap}</figcaption></figure>")
    if len(arr) <= 2:
        return '<div class="ytg">' + "".join(one(en) for en in arr) + "</div>"
    groups = {}
    for en in arr:
        groups.setdefault(yt_grp(en), []).append(en)
    parts = []
    for name in [n for n, _ in _YTG] + ["その他"]:
        if name not in groups:
            continue
        g = groups[name]
        parts.append(f'<div class="ytgh">{e(name)}（{len(g)}本）</div><div class="ytg">' + "".join(one(en) for en in g[:4]) + "</div>")
        if len(g) > 4:
            parts.append(f'<details class="ytm"><summary>ほかの{e(name)}（{len(g) - 4}本）▾</summary><div class="ytg">' + "".join(one(en) for en in g[4:]) + "</div></details>")
    return "".join(parts)


def card(x, aff, prefix):
    st = state(x)
    when = fmt(x["s"]) + ("ごろ" if x.get("sApprox") else "") + "〜" + (fmt(x["e"]) if x.get("e") else "")
    tags = "".join(f'<a class="tg" href="{prefix}{slug(t)}/">#{e(t)}</a>' for t in x.get("tg", []))
    mk = "".join(f'<span class="tag mk">{e(MK.get(m, m))}</span>' for m in x["m"])
    inl = set(_re.findall(r"\((https?://[^)\s]+)\)", " ".join(sum([x.get(f) or [] for f in ("digital", "goods", "other", "pr")], []))))
    shop_urls = {en[1] for en in x.get("shops", [])}
    seen_l = set()
    link_pairs = []
    for n, u in x.get("l", []):
        if u in shop_urls or u in inl or u in seen_l:
            continue
        seen_l.add(u)
        link_pairs.append((n, u))
    sec_has = {"d": bool(x.get("digital")), "g": bool(x.get("goods")), "o": bool(x.get("other"))}
    camp_txt = {f: " ".join(x.get(f) or []) for f in ("digital", "goods", "other")}
    bucket = {"top": [], "d": [], "g": [], "o": [], "s": []}
    for n, u in link_pairs:
        b = "top"
        if "dartshive.jp" in u or _re.search(r"ハイブ|セット|グッズ", n):
            b = "g" if sec_has["g"] else ("s" if x.get("shops") else "top")
        elif "x.com" in u or "twitter.com" in u or _re.search(r"応募|フォロー|リポスト", n):
            for f, key in (("digital", "d"), ("goods", "g"), ("other", "o")):
                if _re.search(r"抽選|応募|フォロー|リポスト", camp_txt[f]):
                    b = key
                    break
        elif _re.search(r"デジコン|テーマ|エフェクト|Coin", n, _re.I):
            b = "d"
        if b in ("d", "g", "o") and not sec_has[b]:
            b = "top"
        bucket[b].append(f'<a href="{e(u)}" target="_blank" rel="noopener">{e(n)} ↗</a>')
    def links_div(a):
        return f'<div class="links">{"".join(a)}</div>' if a else ""
    shops = ""
    if x.get("shops"):
        def shp(en):
            n, u = en[0], en[1]
            im = en[2] if len(en) > 2 else ""
            bh = banner_href(u) if im else ""
            if im and bh:
                return f'<a class="shop" href="{bh}" target="_blank" rel="nofollow sponsored noopener"><span class="pr">PR</span><img src="{e(im)}" alt="" loading="lazy">{e(n)} ↗</a>' + banner_pixel()
            return f'<a class="shop noi" href="{e(u)}" target="_blank" rel="noopener">{e(n)} ↗</a>'
        shops = '<div class="shops" style="margin-top:8px">' + "".join(shp(en) for en in x["shops"]) + "</div>" + links_div(bucket["s"])
    _kw = kw_of(x)
    if isinstance(_kw, list):
        _kw = _kw[0] if _kw else ""
    ads = ad_links(_kw, aff) if x.get("goods") and st != "soon" else ""
    th = x.get("img") if x.get("img") and not is_hive_img(x["img"]) else ""
    if not th:
        for en in x.get("yt") or []:
            m = _YTID.search(en[1] or "")
            if m:
                th = f"https://i.ytimg.com/vi/{m.group(1)}/mqdefault.jpg"
                break
    if not th:
        for en in x.get("shops") or []:
            if len(en) > 2 and en[2] and not is_hive_img(en[2]):
                th = en[2]
                break
    cimg = f'<a class="cimg" href="{e(x["l"][0][1])}" target="_blank" rel="noopener"><img src="{e(x["img"])}" alt="" loading="lazy"></a>' if x.get("img") and not is_hive_img(x["img"]) and not x.get("yt") and x.get("l") else (f'<span class="cimg"><img src="{e(x["img"])}" alt="" loading="lazy"></span>' if x.get("img") and not is_hive_img(x["img"]) and not x.get("yt") else "")
    ads_div = f'<div class="links">{ads}</div>' if ads else ""
    _yt = x.get("yt") or []
    v_d = [en for en in _yt if yt_grp(en) != "商品・特典"]
    v_g = [en for en in _yt if yt_grp(en) == "商品・特典"]
    shops_seg = shops if sec_has["g"] else ""
    shops_tail = "" if sec_has["g"] else shops
    return f'''<details class="card" id="{e(x["id"])}">
<summary><span class="sm1">{f'<img class="sthumb" src="{e(th)}" alt="" loading="lazy">' if th else ""}<span class="sm1t"><span class="top"><span class="tag st-{st}">{label(x, st)}</span>{mk}</span><h3>{e(x["t"])}</h3><span class="when">{when}</span><span class="tgs">{tags}</span><span class="tog2">詳しく</span></span></span></summary>
<div class="in">
{cimg}
{links_div(bucket["top"])}
{sec_v("k-d", "デジタルコンテンツ", x.get("digital"), v_d, "d", x.get("dcimg"))}{links_div(bucket["d"])}
{sec_v("k-g", "ダーツグッズ", x.get("goods"), v_g, "g")}{links_div(bucket["g"])}{shops_seg}{ads_div if sec_has["g"] else ""}
{block("k-o", "イベント・その他", x.get("other"))}{links_div(bucket["o"])}
{block("k-p", "金額", x.get("pr"))}{shops_tail}{"" if sec_has["g"] else ads_div}
<p class="back"><a href="../../#c-{e(x["id"])}">トップページで見る</a></p>
</div>
</details>'''


CSS = """:root{color-scheme:light dark;--bg:light-dark(#fff,#0d0f0e);--ink:light-dark(#121413,#eef1ee);--sub:light-dark(#5a605c,#a3aca6);--line:light-dark(#e3e6e3,#262b28);--card:light-dark(#fff,#151917);--red:#d3202c;--green:#12804a;--chip:light-dark(#f1f3f1,#1d221f)}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.7 "Hiragino Sans","Noto Sans JP",sans-serif}
a{color:inherit}.ribbon{background:#f2b31b;color:#111;text-align:center;font-size:13px;font-weight:700;padding:6px 12px}
header{background:#111312;color:#eef1ee;padding:28px max(5vw,16px)}header a{color:#2fbf71;text-decoration:none;font-weight:700}
h1{font-size:clamp(26px,6vw,40px);line-height:1.3;margin:10px 0}.lead{color:#c8cfca;max-width:46em}
main{max-width:860px;margin:0 auto;padding:20px max(5vw,16px) 40px}h2{font-size:22px;margin:32px 0 12px}
.card{border:1px solid var(--line);border-radius:16px;padding:18px;margin:14px 0;background:var(--card)}
details.card summary{cursor:pointer;list-style:none;display:block}details.card summary::-webkit-details-marker{display:none}
.card .sm1{display:flex;gap:10px;align-items:flex-start}.card .sthumb{width:92px;aspect-ratio:16/9;object-fit:cover;border-radius:8px;flex:none;background:#1b1b1b}.card .sm1t{display:block;min-width:0}.card .tog2{display:inline-block;margin-top:5px;font-size:12px;color:var(--sub);border:1px solid var(--line);border-radius:999px;padding:1px 10px}.card .tog2::after{content:" ▾"}details.card[open] .tog2{display:none}.card .in{padding-top:6px}
.top{display:flex;gap:6px;flex-wrap:wrap}.tag{font-size:12px;font-weight:700;padding:3px 9px;border-radius:999px}
.st-on{background:var(--red);color:#fff}.st-soon{background:var(--green);color:#fff}.st-end,.st-check{background:var(--chip);color:var(--sub)}.mk{border:1px solid var(--line);color:var(--sub)}
h3{font-size:16.5px;margin:2px 0 1px;line-height:1.4}.when{color:var(--sub);font-size:14px}
.tgs{display:flex;flex-wrap:wrap;gap:4px 10px}.tg{color:var(--green);font-size:13px;text-decoration:none}
.kind{border-top:1px solid var(--line);margin-top:12px;padding-top:10px}.kind h4{margin:0;font-size:14px}.kind ul{margin:6px 0 0;padding-left:1.3em}
.links{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px}.links a{font-size:14px;border:1px solid var(--line);border-radius:10px;padding:8px 12px;text-decoration:none}
.ad{border-color:#f0c2c6!important}.pr{font-size:10px;border:1px solid var(--line);border-radius:4px;padding:0 4px;margin-right:6px;color:var(--sub)}
.ytgh{font-size:13px;font-weight:700;color:var(--sub);margin:10px 0 0}.ytg{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:10px;margin-top:6px}.rfig{margin:8px 0 0}.rfig img{width:100%;border-radius:10px;display:block}.rfig figcaption{font-size:12px;color:var(--sub);margin-top:2px}
.ytc{margin:0}.ytp{display:block;position:relative;border-radius:8px;overflow:hidden;aspect-ratio:16/9;background:#1b1b1b}
.ytp img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.ytb{position:absolute;top:50%;left:50%;transform:translate(-50%,-50%);width:52px;height:36px;border-radius:10px;background:#e00;color:#fff;font-size:16px;line-height:36px;text-align:center;box-shadow:0 2px 8px rgba(0,0,0,.4)}
.ytc figcaption{font-size:12.5px;line-height:1.45;margin-top:4px}.ytc figcaption b{font-size:11px;border:1px solid var(--line);border-radius:4px;padding:0 4px;margin-right:4px;color:var(--sub)}.ytc figcaption b.prc{background:#f2b31b;color:#111;border-color:#f2b31b;font-weight:700}
.ytm{margin-top:6px}.ytm>summary{cursor:pointer;font-size:13px;color:var(--sub);display:inline-block;border:1px solid var(--line);border-radius:999px;padding:3px 12px}
.shops{display:flex;flex-wrap:wrap;gap:8px;margin-top:6px}
.shop{display:inline-flex;align-items:center;gap:8px;border:1px solid var(--line);border-radius:10px;padding:6px 10px 6px 6px;text-decoration:none;font-size:14px}
.shop img{width:44px;height:44px;object-fit:cover;border-radius:6px;background:#fff}
.shop.noi{padding:8px 12px}
.back{font-size:13px;margin:10px 0 0}.back a{color:var(--sub)}
.cimg{display:block;margin:10px 0 4px;border-radius:10px;overflow:hidden}
.cimg img{width:100%;aspect-ratio:16/9;object-fit:cover;display:block;background:#1b1b1b}
.tgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:10px}
.tcard{display:block;border:1px solid var(--line);border-radius:12px;overflow:hidden;text-decoration:none;background:var(--card)}
.tcard img{width:100%;aspect-ratio:16/10;object-fit:cover;display:block;background:#1b1b1b}
.tcard .tn2{display:block;padding:8px 10px;font-weight:700;font-size:14px;line-height:1.4}
.tcard .tn2 small{display:block;font-weight:400;color:var(--sub);font-size:12px}
.tcard .noimg{width:100%;aspect-ratio:16/10;display:flex;align-items:center;justify-content:center;background:linear-gradient(135deg,#262b28,#151917);color:#8a938c;font-size:26px}
.idx{display:flex;flex-wrap:wrap;gap:8px;padding:0;list-style:none}.idx a{display:block;border:1px solid var(--line);border-radius:999px;padding:6px 14px;text-decoration:none;background:var(--chip);font-size:14px}
footer{border-top:1px solid var(--line);padding:24px max(5vw,16px);font-size:13px;color:var(--sub);max-width:860px;margin:0 auto}"""

GA = """<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-1091838407476257" crossorigin="anonymous"></script>
<script>try{var q=location.search;if(/[?&]notrack=1/.test(q))localStorage.setItem('notrack','1');if(/[?&]notrack=0/.test(q))localStorage.removeItem('notrack');if(localStorage.getItem('notrack')==='1')window['ga-disable-G-WKXVBQMM8J']=true}catch(e){}</script>
<script async src="https://www.googletagmanager.com/gtag/js?id=G-WKXVBQMM8J"></script>
<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}gtag('js',new Date());gtag('config','G-WKXVBQMM8J');</script>"""

FOOT = """<footer><p>当サイトは個人が運営する非公式のまとめで、各社の公式サイトではありません。期間や内容は変わることがあるので、参加・購入の前に各リンク先の公式ページで確認してください。作品名・商標は各権利者のものです。</p>
<p>当サイトはアフィリエイトプログラムに参加しており、リンク経由の購入で運営者が紹介料を受け取ることがあります。Amazonのアソシエイトとして、当サイトは適格販売により収入を得ています。</p>
<p><a href="{up}privacy.html">運営者情報・プライバシーポリシー</a>　<a href="{up}">トップページ</a>　<a href="{up}tag/">作品・ジャンル一覧</a>　<a href="{up}video/">動画一覧</a>　<a href="{up}guide/">読み物</a>　<a href="{up}setting/">ランダムセッティング</a>　<a href="{up}barrel/">ランダムバレル</a>　<a href="{up}barrel/quiz/">バレルゲッサー</a>　<a href="{up}arrange/">アレンジゲーム</a></p>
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
        pre = _re.sub(r'\s+rel="[^"]*"', "", m.group(1) or "")
        post = _re.sub(r'\s+rel="[^"]*"', "", m.group(3) or "")
        return f'<a{pre} href="https://px.a8.net/svt/ejp?a8mat={mat}&amp;a8ejpredirect={urllib.parse.quote(u, safe="")}"{post} rel="sponsored noopener"><span class="pr">PR</span>'
    js = ('<script>(function(){var i=new Image();i.onerror=function(){document.querySelectorAll(\'a[href*="a8ejpredirect="]\').forEach(function(a){var m=a.href.match(/a8ejpredirect=([^&]+)/);if(m){a.href=a.dataset.direct||decodeURIComponent(m[1]);var p=a.querySelector(".pr");if(p)p.remove()}})};i.src="https://www12.a8.net/0.gif?a8mat=' + mat + '"})();</script>')
    html = html + js
    return re.sub(r'<a\b([^>]*?)\shref="(https?://(?:www\.)?dartshive\.jp[^"]*)"([^>]*)>', rep, html)


def is_hive_img(u):
    return bool(u) and ("makeshop" in u or "akamaized" in u)

_BMAT = None
def banner_mat():
    global _BMAT
    if _BMAT is None:
        try:
            _BMAT = json.load(open(os.path.join(ROOT, "data.json"), encoding="utf-8")).get("aff", {}).get("dartshive_a8mat_banner", "")
        except Exception:
            _BMAT = ""
    return _BMAT

def banner_href(u):
    m = banner_mat()
    if not m or not u or "dartshive.jp" not in u:
        return ""
    return f"https://px.a8.net/svt/ejp?a8mat={m}&a8ejpredirect={urllib.parse.quote(u, safe='')}"

def banner_pixel():
    m = banner_mat()
    return f'<img border="0" width="1" height="1" src="https://www12.a8.net/0.gif?a8mat={m}" alt="">' if m else ""

def a8_banner(u, img, alt="", cls=None):
    bh = banner_href(u)
    if not bh or not img:
        return ""
    c = f' class="{cls}"' if cls else ""
    return (f'<a href="{bh}" target="_blank" rel="nofollow sponsored noopener"><img{c} src="{e(img)}" alt="{e(alt)}" loading="lazy"></a>'
            + banner_pixel())

def page(title, desc, path, body, upd, up, img=None):
    img = img or SITE + "ogp.png"
    body = a8dh(body)
    url = SITE + path
    return f"""<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}｜ダーツコラボ情報まとめ</title><meta name="description" content="{e(desc)}">
<link rel="canonical" href="{e(url)}"><meta property="og:type" content="article"><meta property="og:site_name" content="ダーツコラボ情報まとめ">
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{e(url)}">
<meta property="og:image" content="{e(img)}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta name="twitter:card" content="summary_large_image"><meta name="twitter:image" content="{e(img)}">
{GA}<style>{CSS}</style></head><body>
<div class="ribbon">非公式のファンまとめサイトです。ダーツライブ・フェニックス・各ダーツショップとは関係ありません。</div>
{body}
{FOOT.format(up=up, upd=e(upd))}
<script>(function(){{function sw(b,ap){{if(!b.isConnected)return;var f=document.createElement("iframe");f.src="https://www.youtube-nocookie.com/embed/"+b.dataset.yt+(ap?"?autoplay=1&rel=0&playsinline=1":"?rel=0&playsinline=1");f.allow="autoplay; encrypted-media; picture-in-picture; fullscreen";f.allowFullscreen=true;f.title=b.getAttribute("aria-label")||"YouTube";f.className="ytf";b.replaceWith(f)}}var io="IntersectionObserver" in window?new IntersectionObserver(function(es){{es.forEach(function(en){{if(!en.isIntersecting)return;io.unobserve(en.target);var b=en.target,im=b.querySelector("img");if(!im)return;if(im.complete&&im.naturalWidth)sw(b,false);else im.addEventListener("load",function(){{sw(b,false)}},{{once:true}})}})}},{{rootMargin:"200px"}}):null;document.querySelectorAll(".ytp[data-yt]").forEach(function(b){{if(io)io.observe(b)}});document.addEventListener("click",function(ev){{var b=ev.target.closest(".ytp[data-yt]");if(!b)return;ev.preventDefault();ev.stopPropagation();sw(b,true)}},true)}})();</script>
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
.bl .links{margin-top:6px}.bl .links a{font-size:13px;padding:6px 10px}.bl .bimg{display:block;width:100%;height:auto;border-radius:10px;margin:0 0 8px;background:#fff}"""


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
        im = a8_banner(x["u"], x["img"], x["n"], "bimg") if x.get("img") else ""
        lis.append(f'''<li class="bl" data-g="{x.get("g") or ""}" data-p="{x.get("p") or ""}" data-k="{kind}">
<div class="bb">{e(x["b"])}</div><h3>{e(x["n"])}</h3>{im}
<div class="sp"><span>重さ <b>{num(x.get("g"), "g")}</b></span><span><b>{e(mat)}</b></span><span>長さ <b>{num(x.get("len"), "mm")}</b></span><span>最大径 <b>{num(x.get("dia"), "mm")}</b></span><span>価格 <b>{price}</b></span>{pl}</div>
<div class="links"><a href="{e(x["u"])}" target="_blank" rel="noopener">ダーツハイブで見る ↗</a></div></li>''')
    flt = lambda key, opts: f'<div class="flt" data-f="{key}">' + "".join(f'<button type="button" data-v="{v}" aria-pressed="{"true" if v == "all" else "false"}">{t}</button>' for v, t in opts) + "</div>"
    body = f'''<header><a href="../">← ダーツコラボ情報まとめ</a>
<h1>ランダムバレル</h1><p class="lead">次のバレル、運にまかせてみませんか。ボタンを押すと、ソフトダーツ用（2BA）のバレルを{len(bs)}本の中から1本ランダムで選びます。重さ・値段・素材でしぼりこみもできます。</p><p class="lead">🎯 写真を見て値段・メーカー・重さを当てる<a href="quiz/" style="color:#2fbf71">「バレルゲッサー」</a>もあります。</p></header><main>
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
else{{res.innerHTML="";var cl=li.cloneNode(true);var w=document.createElement("div");w.className="bl";w.innerHTML=cl.innerHTML;var im=w.querySelector("img.bimg");if(im){{im.loading="eager"}}res.appendChild(w);go.disabled=false;go.textContent="もう1本引く 🎯"}}}})()}});
upd()}})();</script>
</main>'''
    os.makedirs(os.path.join(ROOT, "barrel"), exist_ok=True)
    html = page("ランダムバレル（ソフトダーツ）", f"ソフトダーツ用（2BA）のバレル{len(bs)}本から1本をランダムで選ぶページです。重さ・値段・素材でしぼりこみもでき、気になったバレルはそのままダーツハイブで見られます。", "barrel/", body, upd, "../")
    html = html.replace("</style>", BARREL_CSS + "</style>", 1)
    with open(os.path.join(ROOT, "barrel", "index.html"), "w", encoding="utf-8") as fo:
        fo.write(html)
    urls.append((SITE + "barrel/", bd.get("updated") or upd))


QUIZ_CSS = """.qz{max-width:560px;margin:0 auto}.qh{display:flex;justify-content:space-between;align-items:baseline;font-weight:800;margin:6px 0 10px}.qh small{color:var(--sub);font-weight:700}
.ph{border:1px solid var(--line);border-radius:16px;background:#fff;min-height:220px;display:flex;align-items:center;justify-content:center;overflow:hidden;padding:8px}.ph{position:relative}.ph img{transition:filter .4s;max-width:100%;max-height:340px;height:auto;display:block;margin:0 auto}.ph a{display:block}
.hint{display:flex;flex-wrap:wrap;gap:6px;margin:12px 0}.hint span{background:var(--chip);border-radius:999px;padding:4px 12px;font-size:14px}.hint b{font-weight:800}
.gv{font-size:34px;font-weight:900;text-align:center;margin:8px 0 0;font-variant-numeric:tabular-nums}.gv small{font-size:16px}
input[type=range]{width:100%;accent-color:var(--red);height:32px}
.qb{display:block;width:100%;font:inherit;font-size:18px;font-weight:800;background:var(--red);color:#fff;border:0;border-radius:999px;padding:13px;margin:10px 0;cursor:pointer}.qb.sub{background:var(--ink);color:var(--bg)}
.rv{border:2px solid var(--line);border-radius:16px;padding:14px 16px;margin:12px 0;background:var(--card)}.rv h3{margin:0 0 4px;font-size:17px;line-height:1.4}.rv .pt{font-size:28px;font-weight:900;color:var(--red)}
.bar{position:relative;height:10px;background:var(--chip);border-radius:999px;margin:12px 0 22px}.bar i{position:absolute;top:-4px;width:4px;height:18px;border-radius:2px}.bar .a{background:var(--green)}.bar .g{background:var(--red)}.bar em{position:absolute;top:16px;font-size:11px;font-style:normal;color:var(--sub);transform:translateX(-50%);white-space:nowrap}
.stp{display:grid;grid-template-columns:repeat(4,1fr);gap:6px;margin:10px 0 0}.stp button{font:inherit;font-weight:800;font-size:15px;border:1px solid var(--line);background:var(--chip);color:var(--ink);border-radius:10px;padding:10px 0;cursor:pointer}.qt{background:var(--red);color:#fff;border-radius:999px;padding:2px 10px;font-size:13px;margin-left:4px}.chs{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin:12px 0}.ch{font:inherit;font-weight:700;font-size:15px;border:2px solid var(--line);background:var(--card);color:var(--ink);border-radius:12px;padding:12px 8px;cursor:pointer}.ch.ok{border-color:var(--green);background:var(--green);color:#fff}.ch.ng{border-color:var(--red);color:var(--red)}.rv .links a{font-size:14px}.fin{text-align:center}.fin .tot{font-size:44px;font-weight:900}.fin ol{text-align:left;padding-left:1.4em;font-size:14px}.mfx{position:fixed;inset:0;z-index:60;pointer-events:none;overflow:hidden;display:flex;align-items:center;justify-content:center}.mfx .msky{position:absolute;inset:0;background:linear-gradient(180deg,rgba(20,8,24,.55) 0%,rgba(120,20,40,.35) 45%,rgba(255,122,26,.45) 100%)}.mfx .mrays{position:absolute;left:50%;bottom:-32vmax;width:64vmax;height:64vmax;margin-left:-32vmax;border-radius:50%;background:repeating-conic-gradient(from -90deg,rgba(255,170,40,.35) 0 8deg,rgba(255,255,255,0) 8deg 16deg);animation:mspin 14s linear infinite}.mfx .msun{position:absolute;left:50%;bottom:-15vmax;width:34vmax;height:34vmax;margin-left:-17vmax;border-radius:50%;background:radial-gradient(circle at 50% 38%,#ffb03a 0%,#ff7a1a 45%,#e60026 100%);box-shadow:0 0 80px rgba(255,122,26,.8);animation:mrise 1.1s cubic-bezier(.2,.8,.3,1) both}.mfx .mtxt{position:relative;text-align:center;animation:mpop .45s cubic-bezier(.2,2.2,.4,1)}.mfx .mrs{font-size:clamp(34px,9vw,64px);font-weight:900;letter-spacing:.14em;color:#fff;text-shadow:0 3px 0 #b3001b,0 10px 34px rgba(230,0,38,.65)}.mfx .mjp{display:inline-block;margin-top:10px;font-size:clamp(16px,4.4vw,24px);font-weight:900;color:#fff;background:linear-gradient(180deg,#e60026,#b3001b);padding:9px 20px;border-radius:999px;border:3px solid #ffd94d;box-shadow:0 10px 40px rgba(230,0,38,.5)}.mfx.off{opacity:0;transition:opacity .6s}@keyframes mrise{from{transform:translateY(46%)}to{transform:translateY(0)}}@keyframes mspin{to{transform:rotate(360deg)}}@keyframes mpop{from{transform:scale(.4);opacity:0}}.mglow img{box-shadow:0 0 0 3px #ffd94d,0 0 34px rgba(255,180,0,.85);border-radius:12px}"""


QUIZ_JS = r'''(function(){
var B=__DATA__,BR=__BRANDS__,TM="__TM__",PM="4BGWQ7+EPVT6A+2BM0+BWGDT",AID="4B28jDk-g7-vCDp6ZO";
var R=5,qs=[],k=0,sum=0,hist=[],el=document.getElementById("qz");
var TN={p:"値段",b:"メーカー",g:"重さ"};
function esc(s){return String(s).replace(/[&<>"]/g,function(c){return{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]})}
function yen(v){return Math.round(v).toLocaleString("ja-JP")+"円"}
var A8=true;(function(){var i=new Image();i.onerror=function(){A8=false;document.querySelectorAll('#qz a[href*="a8ejpredirect="]').forEach(function(x){var m=x.href.match(/a8ejpredirect=([^&]+)/);if(m){x.href=decodeURIComponent(m[1]);var pr=x.querySelector(".pr");if(pr)pr.remove()}})};i.src="https://www12.a8.net/0.gif?a8mat="+TM})();
function a8(u,m){return A8?"https://px.a8.net/svt/ejp?a8mat="+(m||TM)+"&a8ejpredirect="+encodeURIComponent(u):u}
function shuf(a){a=a.slice();for(var i=a.length-1;i>0;i--){var j=Math.floor(Math.random()*(i+1)),t=a[i];a[i]=a[j];a[j]=t}return a}
function pick(){var xs=shuf(B).slice(0,R),ts=shuf(["p","b","g",["p","b","g"][Math.floor(Math.random()*3)],["p","b","g"][Math.floor(Math.random()*3)]]);
 return xs.map(function(x,i){var t=ts[i];if(t==="g"&&x.g==null)t="p";return{x:x,t:t}})}
var LO=Math.log(1000),HI=Math.log(100000),GL=10,GH=26;
function v2p(v){return Math.round(Math.exp(LO+(HI-LO)*v/1000)/100)*100}
function p2v(p){return Math.max(0,Math.min(1000,(Math.log(p)-LO)/(HI-LO)*1000))}
function v2g(v){return Math.round((GL+(GH-GL)*v/1000)*10)/10}
function g2v(g){return Math.max(0,Math.min(1000,(g-GL)/(GH-GL)*1000))}
function spFx(x){var TTL=x.n.indexOf("RAPIER")>=0?"RAPIER":(x.n.indexOf("RISING")>=0?"RISING SUN":"村松治樹");var o=document.createElement("div");o.className="mfx";o.innerHTML='<div class="msky"></div><div class="mrays"></div><div class="msun"></div><div class="mtxt"><div class="mrs">'+TTL+'</div><div class="mjp">\uD83C\uDF05 村松治樹 使用バレル出現！</div></div>';el.appendChild(o);var ph=document.getElementById("ph");if(ph)ph.classList.add("mglow");setTimeout(function(){o.classList.add("off");if(ph)ph.classList.remove("mglow");setTimeout(function(){o.remove()},600)},2600)}
function photo(x){var box=document.getElementById("ph");box.innerHTML='<a href="'+esc(a8(x.u,PM))+'" target="_blank" rel="nofollow sponsored noopener"><img src="'+esc(x.i)+'" alt="バレルの写真"></a><img border="0" width="1" height="1" src="https://www12.a8.net/0.gif?a8mat='+PM+'" alt="">';if(x.pl&&String(x.pl).indexOf("村松")===0)spFx(x);
 var im=box.querySelector("img");if(im){im.onerror=function(){box.innerHTML='<p style="color:#666">写真を読み込めませんでした</p>'}}}
function chip(t,v){return v==null||v===""?"":'<span>'+t+' <b>'+esc(v)+'</b></span>'}
function q(){var Q=qs[k],x=Q.x,t=Q.t;
 var h='<div class="qh"><span>第'+(k+1)+'問 / '+R+'　<span class="qt">'+TN[t]+'を当てろ</span></span><small>合計 '+sum.toLocaleString()+' 点</small></div><div class="ph" id="ph"></div>'+
 '<div class="hint">'+(t!=="b"?chip("メーカー",x.b):"")+(t!=="g"?chip("重さ",x.g!=null?x.g+"g":null):"")+chip("素材",x.w?"タングステン"+x.w+"%":x.m)+chip("長さ",x.l!=null?x.l+"mm":null)+chip("最大径",x.d!=null?x.d+"mm":null)+(t!=="p"?chip("値段",yen(x.p)):"")+'</div>';
 if(t==="b"){var ch=shuf([x.b].concat(shuf(BR.filter(function(b){return b!==x.b})).slice(0,3)));
  h+='<div class="chs">'+ch.map(function(b){return '<button type="button" class="ch" data-b="'+esc(b)+'">'+esc(b)+'</button>'}).join("")+'</div>';
  el.innerHTML=h;photo(x);el.querySelectorAll(".ch").forEach(function(btn){btn.onclick=function(){ans(btn.dataset.b)}});return}
 var p=t==="p",lab=p?'<span>1,000円</span><span>10,000円</span><span>100,000円</span>':'<span>10g</span><span>18g</span><span>26g</span>';
 h+='<div class="gv" id="gv"></div><input type="range" id="rg" min="0" max="1000" value="'+Math.round(p?p2v(10000):g2v(18))+'" aria-label="'+TN[t]+'"><div style="display:flex;justify-content:space-between;font-size:12px;color:var(--sub)">'+lab+'</div><div class="stp">'+(p?[-1000,-100,100,1000]:[-1,-0.1,0.1,1]).map(function(d){return '<button type="button" data-d="'+d+'">'+(d>0?"+":"−")+(p?Math.abs(d).toLocaleString():Math.abs(d)+"g")+'</button>'}).join("")+'</div><button class="qb" id="ok">これで決定 🎯</button>';
 el.innerHTML=h;photo(x);var rg=document.getElementById("rg"),gv=document.getElementById("gv");
 var cur=p?v2p(+rg.value):v2g(+rg.value);function sh(){gv.innerHTML=p?cur.toLocaleString("ja-JP")+'<small>円</small>':cur.toFixed(1)+'<small>g</small>'}
 rg.oninput=function(){cur=p?v2p(+rg.value):v2g(+rg.value);sh()};sh();
 el.querySelectorAll(".stp button").forEach(function(bt){bt.onclick=function(){var d=+bt.dataset.d;cur=p?Math.min(100000,Math.max(1000,cur+d)):Math.min(GH,Math.max(GL,Math.round((cur+d)*10)/10));rg.value=Math.round(p?p2v(cur):g2v(cur));sh()}});
 document.getElementById("ok").onclick=function(){el.querySelectorAll(".stp button").forEach(function(x){x.disabled=true});ans(cur)}}
function ans(g){var Q=qs[k],x=Q.x,t=Q.t,s,ga,aa,bar="";
 if(t==="p"){s=Math.round(5000*Math.exp(-2*Math.abs(Math.log(g/x.p))));ga=yen(g);aa=yen(x.p);bar=[p2v(x.p)/10,p2v(g)/10]}
 else if(t==="g"){s=Math.round(5000*Math.exp(-Math.abs(g-x.g)/1.5));ga=g.toFixed(1)+"g";aa=x.g+"g";bar=[g2v(x.g)/10,g2v(g)/10]}
 else{s=g===x.b?5000:0;ga=g;aa=x.b;el.querySelectorAll(".ch").forEach(function(btn){btn.disabled=true;if(btn.dataset.b===x.b)btn.classList.add("ok");else if(btn.dataset.b===g)btn.classList.add("ng")})}
 sum+=s;hist.push([x,t,ga,aa,s]);
 var ok=document.getElementById("ok");if(ok)ok.remove();var rg=document.getElementById("rg");if(rg)rg.disabled=true;
 var r=document.createElement("div");r.className="rv";
 r.innerHTML='<div class="pt">+'+s.toLocaleString()+' 点</div><h3>'+esc(x.b)+'　'+esc(x.n)+'</h3><div>正解 <b>'+esc(aa)+'</b>　あなた '+esc(ga)+'</div>'+
 (bar?'<div class="bar"><i class="a" style="left:'+bar[0]+'%"></i><i class="g" style="left:'+bar[1]+'%"></i><em style="left:'+bar[0]+'%">正解</em><em style="left:'+bar[1]+'%;top:-20px">あなた</em></div>':'')+
 '<div class="links"><a href="'+esc(a8(x.u))+'" target="_blank" rel="nofollow sponsored noopener"><span class="pr">PR</span>ダーツハイブで見る ↗</a></div>';
 el.appendChild(r);var b=document.createElement("button");b.className="qb";b.textContent=k+1<R?"次の問題へ →":"結果を見る";b.onclick=function(){k++;k<R?q():fin();go(el)};el.appendChild(b);go(r)}
function go(t){var y=t.getBoundingClientRect().top+window.pageYOffset-12;window.scrollTo({top:Math.max(0,y),behavior:"smooth"})}
function fin(){var t=sum,rank=t>=20000?"バレルソムリエ 🏆":t>=15000?"ダーツショップ店員級 🎯":t>=10000?"なかなかの目利き 👍":t>=5000?"これから伸びる 🔰":"バレル沼の入口 🌀";
 var share="バレルゲッサーで "+t.toLocaleString()+" / 25,000点でした（"+rank+"）";
 el.innerHTML='<div class="fin"><p>あなたの合計</p><div class="tot">'+t.toLocaleString()+'<small style="font-size:18px"> / 25,000</small></div><p><b>'+rank+'</b></p></div><ol>'+
 hist.map(function(h){return '<li>【'+TN[h[1]]+'】'+esc(h[0].n)+'：正解 '+esc(h[3])+' / あなた '+esc(h[2])+'（'+h[4].toLocaleString()+'点）　<a href="'+esc(a8(h[0].u))+'" target="_blank" rel="nofollow sponsored noopener">見る↗</a></li>'}).join("")+'</ol>'+
 '<button class="qb" id="again">もう一回 🎯</button><a class="qb sub" style="text-align:center;text-decoration:none" target="_blank" rel="noopener" href="https://x.com/intent/post?text='+encodeURIComponent(share)+'&url='+encodeURIComponent("https://darts-collab.com/barrel/quiz/?utm_source=x&utm_campaign=quiz_share")+'&hashtags=ダーツ">Xで結果をシェア</a>';
 document.getElementById("again").onclick=function(){start();go(el)}}
function start(){qs=pick();k=0;sum=0;hist=[];q()}
start()})();'''


def _quiz_ogp(path, count):
    """バレルゲッサーのOGP画像（1200x630）を本数入りで生成する。失敗しても続行。"""
    try:
        from PIL import Image, ImageDraw, ImageFont
        import math
        BOLD = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
        REG = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
        def F(p, sz):
            try:
                return ImageFont.truetype(p, sz, index=0)
            except Exception:
                return ImageFont.truetype(p, sz)
        W, H = 1200, 630
        img = Image.new("RGB", (W, H), (13, 15, 18))
        dr = ImageDraw.Draw(img)
        # dartboard (right)
        cx, cy, R = 945, 315, 262
        order = [20, 1, 18, 4, 13, 6, 10, 15, 2, 17, 3, 19, 7, 16, 8, 11, 14, 9, 12, 5]
        dr.ellipse([cx - R - 14, cy - R - 14, cx + R + 14, cy + R + 14], fill=(30, 32, 36))
        for i in range(20):
            a0 = -90 - 9 + i * 18
            a1 = a0 + 18
            base = (16, 16, 16) if i % 2 == 0 else (232, 220, 192)
            ring = (200, 30, 45) if i % 2 == 0 else (20, 140, 80)
            for r1, col in [(1.0, ring), (0.93, base), (0.62, ring), (0.55, base), (0.14, base)]:
                dr.pieslice([cx - R * r1, cy - R * r1, cx + R * r1, cy + R * r1], a0, a1, fill=col)
        dr.ellipse([cx - R * 0.14, cy - R * 0.14, cx + R * 0.14, cy + R * 0.14], fill=(20, 140, 80))
        dr.ellipse([cx - R * 0.065, cy - R * 0.065, cx + R * 0.065, cy + R * 0.065], fill=(200, 30, 45))
        # pill
        dr.rounded_rectangle([55, 48, 330, 112], radius=32, fill=(208, 24, 40))
        dr.ellipse([78, 66, 110, 98], outline=(255, 255, 255), width=5)
        dr.ellipse([88, 76, 100, 88], fill=(255, 255, 255))
        dr.text((122, 62), "ソフトダーツ", font=F(BOLD, 34), fill=(255, 255, 255))
        # title
        dr.text((50, 140), "バレル", font=F(BOLD, 118), fill=(255, 255, 255))
        dr.text((50, 268), "ゲッサー", font=F(BOLD, 118), fill=(255, 255, 255))
        dr.text((55, 412), "写真を見て", font=F(BOLD, 38), fill=(200, 204, 210))
        dr.text((55, 458), "値段・メーカー・重さを当てろ！", font=F(BOLD, 40), fill=(53, 194, 110))
        # chips
        chips = [f"{count}本", "全5問", "25,000点満点"]
        x = 55
        for c in chips:
            fnt = F(BOLD, 30)
            tw = dr.textlength(c, font=fnt)
            dr.rounded_rectangle([x, 522, x + tw + 36, 574], radius=12, fill=(35, 38, 44))
            dr.text((x + 18, 532), c, font=fnt, fill=(255, 255, 255))
            x += tw + 52
        dr.text((55, 592), "darts-collab.com ・ ダーツコラボ情報まとめ", font=F(REG, 24), fill=(150, 155, 163))
        img.save(path, "PNG")
    except Exception:
        pass

def quiz_page(upd, urls):
    """barrels.json の写真付きバレルで、値段当てゲーム（barrel/quiz/）を作る。"""
    p = os.path.join(ROOT, "barrels.json")
    if not os.path.exists(p):
        return
    bs = [x for x in json.load(open(p, encoding="utf-8"))["barrels"] if x.get("img") and x.get("p") and not x.get("noimg")]
    if len(bs) < 5:
        return
    try:
        aff = json.load(open(os.path.join(ROOT, "data.json"), encoding="utf-8")).get("aff", {})
    except Exception:
        aff = {}
    data = [{"n": x["n"], "b": x["b"], "g": x.get("g"), "w": x.get("w"), "m": x.get("mat"), "l": x.get("len"), "d": x.get("dia"), "p": x["p"], "u": x["u"], "i": x["img"], "pl": x.get("player")} for x in bs]
    js_data = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    text_mat = aff.get("dartshive_a8mat", "")
    allb = json.load(open(p, encoding="utf-8"))["barrels"]
    brands = sorted({x["b"] for x in allb})
    js_brands = json.dumps(brands, ensure_ascii=False).replace("</", "<\\/")
    body = f'<header><a href="../">← ランダムバレル</a>\n<h1>バレルゲッサー</h1><p class="lead">ダーツハイブで売っているソフトダーツ用バレルの写真とスペックを見て、<b>値段・メーカー・重さ</b>のどれかを当てるゲームです。問題ごとに何を当てるかが変わります。全5問、1問5,000点。</p></header><main>\n<div class="qz" id="qz"><p style="text-align:center;color:var(--sub)">読み込み中…</p></div>\n<p class="note" style="color:var(--sub);font-size:13px;margin-top:24px">写真・値段・スペックはダーツハイブの商品ページのものです（{len(data)}本・{e(upd)}時点）。値段は変わることがあります。重さはバレル単体の重さです。写真はA8.netの商品リンクで表示しています。</p>\n<script src="//statics.a8.net/ad/ad.js"></script>\n<script>' + QUIZ_JS.replace("__DATA__", js_data).replace("__BRANDS__", js_brands).replace("__TM__", text_mat) + '</script>\n</main>'
    os.makedirs(os.path.join(ROOT, "barrel", "quiz"), exist_ok=True)
    _quiz_ogp(os.path.join(ROOT, "barrel", "quiz", "ogp.png"), len(data))
    html = page("バレルゲッサー（値段・メーカー・重さ当て）", "ダーツハイブで売っているソフトダーツ用バレルの写真とスペックを見て、値段・メーカー・重さを当てるゲーム。全5問、1問5,000点。", "barrel/quiz/", body, upd, "../../", img=SITE + "barrel/quiz/ogp.png?c=" + str(len(data)))
    html = html.replace("</style>", QUIZ_CSS + "</style>", 1)
    with open(os.path.join(ROOT, "barrel", "quiz", "index.html"), "w", encoding="utf-8") as fo:
        fo.write(html)
    urls.append((SITE + "barrel/quiz/", upd))

ARRANGE_JS = r"""
var D=[];
for(var n=1;n<=20;n++){D.push({l:""+n,v:n,d:0,t:0});D.push({l:"D"+n,v:2*n,d:1,t:0});D.push({l:"T"+n,v:3*n,d:0,t:1});}
D.push({l:"BULL",v:50,d:0,t:0,bull:1});D.push({l:"OUTER BULL",v:25,d:0,t:0,bull:0});
var PREF=["T20","T19","T18","T17","BULL","T16","T15","20","19","18","T14","T13","T12","17","16","15","T11","T10","14","13","12","11","10","OUTER BULL","9","8","7","6","5","4","3","2","1"];
function byLabel(l){for(var i=0;i<D.length;i++)if(D[i].l===l)return D[i];}
var SET={out:"double",bull:"fat",darts:"any",show:true};
function isFin(d){if(SET.out==="master"){return d.d||d.t||d.bull;}return d.d||(d.bull&&SET.bull==="fat");}
function dartVal(l){var d=byLabel(l);if(d.bull&&SET.bull==="fat")return 50;return d.v;}
function fin(r,k){
  if(k===1){for(var i=0;i<D.length;i++){var d=D[i];if(isFin(d)&&dartVal(d.l)===r)return [d];}return null;}
  for(var pi=0;pi<PREF.length;pi++){var dd=byLabel(PREF[pi]);var v=dartVal(dd.l);if(v<r-1){var rest=fin(r-v,k-1);if(rest)return [dd].concat(rest);}}
  return null;
}
function route(r){var ks=SET.darts==="2"?[2]:[1,2,3];for(var i=0;i<ks.length;i++){var f=fin(r,ks[i]);if(f)return f;}return null;}
function fmt(rt){return rt.map(function(d){return d.l}).join(" \u2192 ");}
function rnd(a){return a[Math.floor(Math.random()*a.length)];}
var POOL=[170,167,164,161,160,140,136,132,130,127,124,121,120,117,116,110,108,107,104,101,100,99,98,97,96,95,90,88,85,84,81,80,78,76,75,72,70,68,66,65,64,62,61,60,58,57,56,54,52,51,50,48,46,45,44,42,41,40,39,38,36,34,33,32,30,28,27,26,24,22,20,18,16,14,12,10,8,6,4,2];
function pool(){return POOL.filter(function(r){var rt=route(r);if(!rt)return false;if(SET.darts==="2")return rt.length===2;return true;});}
var S={screen:"settings",qi:0,score:0,target:0,thrown:[],phase:"play",msg:""};
function start(){var p=pool();if(!p.length)p=POOL;S={screen:"play",qi:1,score:0,target:rnd(p),thrown:[],phase:"play",msg:""};render();}
function remain(){var r=S.target;for(var i=0;i<S.thrown.length;i++)r-=dartVal(S.thrown[i]);return r;}
function maxDarts(){return SET.darts==="2"?2:3;}
function throwDart(l){
  if(S.phase!=="play")return;
  S.thrown.push(l);
  var r=remain(),last=byLabel(l);
  if(r===0){
    if(isFin(last)){S.phase="judged";S.msg="\u2b55 上がり！ "+fmt(S.thrown.map(byLabel));S.score+=1000;}
    else{S.phase="judged";S.msg="\u274c 0になったけど上がり目じゃない…（おすすめ: "+fmt(route(S.target))+"）";}
  }else if(r<0||r===1){S.phase="judged";S.msg="\u274c バースト…（おすすめ: "+fmt(route(S.target))+"）";}
  else if(S.thrown.length>=maxDarts()){S.phase="judged";S.msg="\u274c 上がれなかった…（おすすめ: "+fmt(route(S.target))+"）";}
  render();
}
function undo(){if(S.phase!=="play")return;S.thrown.pop();render();}
function nextQ(){
  if(S.qi>=5){S.screen="done";render();return;}
  var p=pool();if(!p.length)p=POOL;
  S.qi++;S.target=rnd(p);S.thrown=[];S.phase="play";S.msg="";render();
}
var ORDER=[20,1,18,4,13,6,10,15,2,17,3,19,7,16,8,11,14,9,12,5];
function pol(cx,cy,r,a){var rad=(a-90)*Math.PI/180;return [cx+r*Math.cos(rad),cy+r*Math.sin(rad)];}
function sector(cx,cy,r1,r2,a0,a1){
  var p1=pol(cx,cy,r2,a0),p2=pol(cx,cy,r2,a1),p3=pol(cx,cy,r1,a1),p4=pol(cx,cy,r1,a0);
  return "M"+p1[0].toFixed(1)+" "+p1[1].toFixed(1)+" A"+r2+" "+r2+" 0 0 1 "+p2[0].toFixed(1)+" "+p2[1].toFixed(1)+" L"+p3[0].toFixed(1)+" "+p3[1].toFixed(1)+" A"+r1+" "+r1+" 0 0 0 "+p4[0].toFixed(1)+" "+p4[1].toFixed(1)+" Z";
}
function board(){
  var cx=130,cy=130,svg="";
  svg+='<circle cx="130" cy="130" r="128" fill="#1a1a1a"/>';
  for(var i=0;i<20;i++){
    var n=ORDER[i],a0=i*18-9,a1=i*18+9,even=i%2===0;
    var cS=even?"#e8dcc0":"#222222",cD=even?"#c1272d":"#1e7d46";
    svg+='<path class="seg" data-l="D'+n+'" d="'+sector(cx,cy,88,112,a0,a1)+'" fill="'+cD+'"/>';
    svg+='<path class="seg" data-l="'+n+'" d="'+sector(cx,cy,64,88,a0,a1)+'" fill="'+cS+'"/>';
    svg+='<path class="seg" data-l="T'+n+'" d="'+sector(cx,cy,40,64,a0,a1)+'" fill="'+cD+'"/>';
    svg+='<path class="seg" data-l="'+n+'" d="'+sector(cx,cy,20,40,a0,a1)+'" fill="'+cS+'"/>';
    var tp=pol(cx,cy,121,i*18);
    svg+='<text x="'+tp[0].toFixed(1)+'" y="'+(tp[1]+4).toFixed(1)+'" font-size="11" font-weight="700" fill="#f4f6f4" text-anchor="middle">'+n+'</text>';
  }
  if(SET.bull==="fat"){
    svg+='<circle class="seg" data-l="BULL" cx="130" cy="130" r="20" fill="#1e7d46"/>';
    svg+='<circle class="seg" data-l="BULL" cx="130" cy="130" r="11" fill="#c1272d"/>';
  }else{
    svg+='<circle class="seg" data-l="OUTER BULL" cx="130" cy="130" r="20" fill="#1e7d46"/>';
    svg+='<circle class="seg" data-l="BULL" cx="130" cy="130" r="11" fill="#c1272d"/>';
  }
  return '<svg viewBox="0 0 260 260" style="width:100%;max-width:400px;display:block;margin:6px auto;">'+svg+'</svg>';
}
function chip(g,v,label){
  var on=SET[g]===v;
  return '<button class="agchip'+(on?" on":"")+'" data-g="'+g+'" data-v="'+v+'">'+label+'</button>';
}
function render(){
  var el=document.getElementById("ag");if(!el)return;
  if(S.screen==="settings"){
    el.innerHTML='<div class="agset">'
    +'<div class="aglab">アウト方式</div><div>'+chip("out","double","ダブルアウト")+chip("out","master","マスターアウト")+'</div>'
    +'<div class="aglab">ブル</div><div>'+chip("bull","fat","ファットブル（全部50）")+chip("bull","sep","セパレートブル（25/50）")+'</div>'
    +'<div class="aglab">本数</div><div>'+chip("darts","any","おまかせ（1〜3本）")+chip("darts","2","2本で上がる")+'</div>'
    +'<div class="aglab">残り点数の表示</div><div>'+chip("show",true,"表示する")+chip("show",false,"隠す（上級者）")+'</div>'
    +'<div style="text-align:center;margin-top:16px;"><button class="agbtn" id="agStart">このルールでスタート</button></div></div>';
    var cs=el.querySelectorAll(".agchip");
    for(var i=0;i<cs.length;i++){cs[i].onclick=function(){var g=this.dataset.g,v=this.dataset.v;if(g==="show")SET.show=(v==="true");else SET[g]=v;render();};}
    document.getElementById("agStart").onclick=start;return;
  }
  if(S.screen==="done"){
    el.innerHTML='<div style="text-align:center;"><div style="font-size:20px;font-weight:900;">結果発表</div><div style="font-size:44px;font-weight:900;margin:10px 0;">'+S.score+'<span style="font-size:18px;"> 点</span></div><p>'+(S.score>=5000?"全問上がり！アレンジ完璧やで":"なかなかやるなあ")+'</p><button class="agbtn" id="agBack">ルール選択に戻る</button></div>';
    document.getElementById("agBack").onclick=function(){S.screen="settings";render();};return;
  }
  var r=remain();
  var chips=S.thrown.map(function(l,i){return '<span class="agthrown">'+(i+1)+'本目 '+l+'</span>';}).join("");
  for(var k=S.thrown.length;k<maxDarts();k++){chips+='<span class="agthrown empty">'+(k+1)+'本目 ―</span>';}
  var remShow=(S.phase==="play"&&!SET.show)?"？？？":(S.phase==="play"?r:S.target);
  el.innerHTML='<div style="display:flex;justify-content:space-between;font-size:13px;color:var(--sub);"><span>第'+S.qi+'問 / 5問</span><span>'+S.score+'点</span></div>'
    +'<div style="text-align:center;"><span style="font-size:14px;color:var(--sub);">残り</span> <span style="font-size:44px;font-weight:900;">'+remShow+'</span> <span style="font-size:14px;color:var(--sub);">点'+(S.phase==="play"?"":"（出題 "+S.target+"）")+'</span></div>'
    +board()
    +'<div style="text-align:center;margin-top:2px;">'+chips+'</div>'
    +(S.phase==="play"
      ?'<div style="text-align:center;margin-top:10px;"><button class="agundo" id="agUndo">\u21a9 1本戻す</button></div>'
      :'<div style="margin-top:12px;font-size:15px;text-align:center;">'+S.msg+'</div><div style="text-align:center;"><button class="agbtn" id="agNext">'+(S.qi>=5?"結果を見る":"次の問題")+'</button></div>');
  var segs=el.querySelectorAll(".seg");
  for(var i=0;i<segs.length;i++){segs[i].style.cursor="pointer";segs[i].onclick=function(){throwDart(this.dataset.l);};}
  var u=document.getElementById("agUndo");if(u)u.onclick=undo;
  var nx=document.getElementById("agNext");if(nx)nx.onclick=nextQ;
}
render();
"""

ARRANGE_CSS = """
.aglab{margin-top:14px;font-size:13px;font-weight:700;color:var(--sub)}
.agchip{font:inherit;font-size:14px;font-weight:700;border-radius:999px;padding:8px 14px;margin:0 6px 6px 0;cursor:pointer;border:1px solid var(--line);background:var(--chip);color:var(--ink)}
.agchip.on{background:var(--red);border-color:var(--red);color:#fff}
.agbtn{font:inherit;font-weight:900;font-size:16px;background:var(--red);color:#fff;border:0;border-radius:999px;padding:12px 28px;cursor:pointer;margin-top:10px}
.agundo{font:inherit;font-size:13px;background:none;border:1px solid var(--line);border-radius:999px;padding:6px 16px;color:var(--ink);cursor:pointer}
.agthrown{display:inline-block;border:1px solid var(--line);border-radius:999px;padding:2px 10px;margin-right:6px;font-size:13px;font-weight:700}
.agthrown.empty{border-style:dashed;color:var(--sub);font-weight:400}
"""


def arrange_page(upd, urls):
    body = ('<header><a href="../">← ダーツコラボ情報まとめ</a>\n<h1>アレンジゲーム</h1>'
            '<p class="lead">残り点数を、ダーツボードをタップして3本以内に上がる練習ゲームです。'
            'アウト方式（ダブルアウト／マスターアウト）、ブルの数え方、本数の縛り、残り点数を隠す上級者モードが選べます。全5問、1問1,000点。</p></header>'
            '<main>\n<div id="ag"><p style="text-align:center;color:var(--sub)">読み込み中…</p></div>\n'
            '<script>' + ARRANGE_JS + '</script>\n</main>')
    os.makedirs(os.path.join(ROOT, "arrange"), exist_ok=True)
    html = page("アレンジゲーム（上がり方の練習）", "残り点数をダーツボードのタップで上がる練習ゲーム。ダブルアウト／マスターアウト、ファットブル／セパレートブル、2本縛り、残り点数隠しモード対応。", "arrange/", body, upd, "../")
    html = html.replace("</style>", ARRANGE_CSS + "</style>", 1)
    with open(os.path.join(ROOT, "arrange", "index.html"), "w", encoding="utf-8") as fo:
        fo.write(html)
    urls.append((SITE + "arrange/", upd))

SETTING_CSS = """.sform{border:2px solid var(--line);border-radius:20px;padding:18px;margin:18px 0;background:var(--card)}
.srow{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:0 0 10px}.srow b{min-width:52px}
.srow select{font:inherit;font-size:15px;padding:7px 10px;border-radius:10px;border:1px solid var(--line);background:var(--chip);color:var(--ink)}
.sres .bl{border:1px solid var(--line);border-radius:14px;padding:12px 14px;background:var(--card);margin:12px 0}
.sres .bl h3{font-size:18px;margin:2px 0 6px;line-height:1.4}.sres .bb{font-size:12px;color:var(--sub);font-weight:700}
.sres .bimg{display:block;width:100%;height:auto;border-radius:10px;margin:0 0 8px;background:#fff}
.sres table{width:100%;border-collapse:collapse;font-size:14px}.sres td{padding:6px 4px;border-top:1px solid var(--line)}
.sres td:first-child{color:var(--sub);width:96px}.sres .tot{font-size:16px;font-weight:800}
"""


def setting_page(upd, urls):
    try:
        sd = json.load(open(os.path.join(ROOT, "setting_data.json"), encoding="utf-8"))
    except Exception:
        return
    tags, parts = sd.get("tags", {}), sd.get("parts", {})
    bd = json.load(open(os.path.join(ROOT, "barrels.json"), encoding="utf-8"))
    mat = json.load(open(os.path.join(ROOT, "data.json"), encoding="utf-8")).get("aff", {}).get("dartshive_a8mat", "")
    def a8(u):
        if not mat:
            return u
        return f"https://px.a8.net/svt/ejp?a8mat={mat}&a8ejpredirect={urllib.parse.quote(u, safe='')}"
    cand = []
    colors = set()
    for x in bd["barrels"]:
        m = _re.search(r"/(?:shopdetail|view/item)/(\d+)", x.get("u") or "")
        tg = tags.get(m.group(1)) if m else None
        if not tg:
            continue
        col = tg.get("color") or []
        if isinstance(col, str):
            col = [col]
        for c in col:
            colors.add(c)
        if tg.get("shape") or col:
            cand.append([x["n"], x["b"], x["g"], x["len"], x["dia"], x["p"], a8(x["u"]), x.get("img") or "", tg.get("shape"), col, banner_href(x["u"])])
    def shaft_label(s):
        return f'{s["brand"]} {s["series"]} {s.get("size") or ""}'.strip()
    shafts = [[shaft_label(s), s["length_mm"], s["weight_g"]] for s in parts.get("shafts", []) if s.get("length_mm") and s.get("weight_g")]
    flights = [[f'{f["brand"]} {f["series"]}', f["weight_g"]] for f in parts.get("flights", []) if f.get("weight_g")]
    tips = [[f'{t["brand"]} {t["name"]}', t["length_mm"], t["weight_g"]] for t in parts.get("tips", []) if t.get("length_mm") and t.get("weight_g")]
    rings = [[f'{r["brand"]} {r["name"]}', r["weight_g"]] for r in parts.get("rings", []) if r.get("weight_g")]
    js = ("var B=" + json.dumps(cand, ensure_ascii=False) + ",S=" + json.dumps(shafts, ensure_ascii=False)
          + ",F=" + json.dumps(flights, ensure_ascii=False) + ",T=" + json.dumps(tips, ensure_ascii=False)
          + ",R=" + json.dumps(rings, ensure_ascii=False) + ";var BM=" + json.dumps(banner_mat()) + ";" + SETTING_JS)
    copts = "".join(f'<option value="{e(c)}">{e(c)}</option>' for c in sorted(colors))
    body = ('<header><a href="../">← ダーツコラボ情報まとめ</a>\n<h1>ランダムセッティング</h1>'
            '<p class="lead">重さ・色・形の条件を選ぶと、条件に合うバレルと、シャフト・フライト・ティップ・シャンパンリングの組み合わせをランダムで出します。'
            f'対象バレルは形・色が確認できた{len(cand)}本です（順次追加中）。全長はシャフトの長さの測り方がメーカーで違うため目安です。</p></header>'
            '<main>\n<div class="sform">'
            '<div class="srow"><b>重さ</b><select id="sw"><option value="">指定なし</option><option value="0-16.9">〜16.9g</option><option value="17-18.9">17.0〜18.9g</option><option value="19-20.9">19.0〜20.9g</option><option value="21-99">21.0g〜</option></select><span style="color:var(--sub);font-size:13px">バレル単体の重さ</span></div>'
            '<div class="srow"><b>色</b><select id="sc"><option value="">指定なし</option>' + copts + '</select></div>'
            '<div class="srow"><b>形</b><select id="ss"><option value="">指定なし</option><option>ストレート</option><option>トルピード</option><option>樽型</option><option>その他</option></select></div>'
            '<p class="cnt" id="scnt"></p>'
            '<div style="text-align:center"><button class="go" id="sgo">この条件でセッティングを出す</button></div></div>'
            '<div class="sres" id="sres"></div>\n'
            '<script>' + js + '</script>\n</main>')
    os.makedirs(os.path.join(ROOT, "setting"), exist_ok=True)
    html = page("ランダムセッティング", "重さ・色・形の条件から、バレルとシャフト・フライト・ティップ・シャンパンリングの組み合わせをランダムで提案します。", "setting/", body, upd, "../")
    html = html.replace("</style>", SETTING_CSS + "</style>", 1)
    with open(os.path.join(ROOT, "setting", "index.html"), "w", encoding="utf-8") as fo:
        fo.write(html)
    urls.append((SITE + "setting/", upd))


SETTING_JS = r"""
function $(i){return document.getElementById(i)}
function pool(){var w=$('sw').value,c=$('sc').value,s=$('ss').value;return B.filter(function(x){
 if(w){var p=w.split('-');if(!(x[2]>=+p[0]&&x[2]<=+p[1]))return false}
 if(c&&x[9].indexOf(c)<0)return false;
 if(s&&x[8]!==s)return false;return true})}
function upd(){$('scnt').textContent='対象バレル：'+pool().length+'本'}
['sw','sc','ss'].forEach(function(i){$(i).addEventListener('change',upd)});upd();
function pick(a){return a[Math.floor(Math.random()*a.length)]}
function num(v,d){return v==null?'—':(+v).toFixed(d)}
$('sgo').addEventListener('click',function(){var p=pool(),res=$('sres');
 if(!p.length){res.innerHTML='<p class="spin">条件に合うバレルがまだ登録されていません。条件をゆるめてみてください。</p>';return}
 var b=pick(p),s=pick(S),f=pick(F),t=pick(T),r=pick(R);
 var tl=(b[3]||0)+s[1]+t[1],tw=b[2]+s[2]+f[1]+t[2]+r[1];
 res.innerHTML='<div class="bl"><div class="bb">'+b[1]+'</div><h3>'+b[0]+'</h3>'
 +(b[7]&&b[10]?'<a href="'+b[10]+'" target="_blank" rel="nofollow sponsored noopener"><img class="bimg" src="'+b[7]+'" alt=""></a><img border="0" width="1" height="1" src="https://www12.a8.net/0.gif?a8mat='+BM+'" alt="">':'')
 +'<p class="sp"><span>バレル単体 <b>'+num(b[2],1)+'g</b></span><span>全長 <b>'+num(b[3],1)+'mm</b></span><span>最大径 <b>'+num(b[4],1)+'mm</b></span>'
 +(b[8]?'<span>形 <b>'+b[8]+'</b></span>':'')+(b[9].length?'<span>色 <b>'+b[9].join('・')+'</b></span>':'')
 +'<span>価格 <b>'+(b[5]?'¥'+b[5].toLocaleString():'—')+'</b></span></p>'
 +'<p class="links"><a href="'+b[6]+'" target="_blank" rel="sponsored noopener">ダーツハイブで見る</a></p></div>'
 +'<div class="bl"><h3>セッティング</h3><table>'
 +'<tr><td>シャフト</td><td>'+s[0]+'（'+num(s[1],1)+'mm／'+num(s[2],2)+'g）</td></tr>'
 +'<tr><td>フライト</td><td>'+f[0]+'（'+num(f[1],2)+'g）</td></tr>'
 +'<tr><td>ティップ</td><td>'+t[0]+'（'+num(t[1],1)+'mm／'+num(t[2],2)+'g）</td></tr>'
 +'<tr><td>シャンパンリング</td><td>'+r[0]+'（'+num(r[1],2)+'g）</td></tr>'
 +'<tr><td>合計</td><td class="tot">全長 約'+num(tl,1)+'mm／総重量 約'+num(tw,2)+'g</td></tr>'
 +'</table><p style="color:var(--sub);font-size:12px">全長はバレル+シャフト+ティップの合計の目安です。</p></div>'});
"""


VIDEO_TYPES = [("アワード", "award", "アワードムービー一覧", "コラボのアワードムービー（ONE BULL・LOW TON・HAT TRICKなど）を全コラボ分まとめて見られるページです。"),
               ("ライブエフェクト", "liveeffect", "ライブエフェクト一覧", "コラボのライブエフェクト動画を全コラボ分まとめて見られるページです。"),
               ("テーマ", "theme", "テーマ一覧", "コラボのダーツライブテーマ／ムービーテーマ動画を全コラボ分まとめて見られるページです。"),
               ("ファンダーツ", "fundarts", "ファンダーツ一覧", "コラボのファンダーツ動画を全コラボ分まとめて見られるページです。")]


def video_pages(items, upd, urls):
    os.makedirs(os.path.join(ROOT, "video"), exist_ok=True)
    for x in items:
        x["_st"] = state(x)
    cur = sorted([x for x in items if x["_st"] != "end"], key=lambda x: (P(x["s"]) is not None, P(x["s"]) or NOW), reverse=True)
    past = sorted([x for x in items if x["_st"] == "end"], key=lambda x: P(x["s"]) or NOW, reverse=True)
    items = cur + past
    def one(en):
        t, u, k = (list(en) + ["", "", ""])[:3]
        prc = en[3] if len(en) > 3 else ""
        m = _YTID.search(u or "")
        if not m:
            return ""
        vid = m.group(1)
        cap = (f"<b>{e(k)}</b>" if k else "") + (f"<b class=\"prc\">{e(prc)}</b>" if prc else "") + e(t)
        return (f'<figure class="ytc"><a class="ytp" href="{e(u)}" target="_blank" rel="noopener" data-yt="{vid}" aria-label="再生：{e(t)}">'
                f'<img src="https://i.ytimg.com/vi/{vid}/mqdefault.jpg" alt="" loading="lazy"><span class="ytb">▶</span></a>'
                f"<figcaption>{cap}</figcaption></figure>")
    AWKEYS = [("onebull", "ONE BULL"), ("lowton", "LOW TON"), ("hattrick", "HAT TRICK"), ("highton", "HIGH TON"),
              ("bed", "3 IN A BED"), ("ton80", "TON 80"), ("whitehorse", "WHITE HORSE"), ("black", "3 IN THE BLACK")]
    def awkey(t):
        u = t.upper()
        if ("アワード" in t or "AWARD" in u) and ("３種" in t or "3種" in t):
            return "onebull lowton hattrick"
        if "IN THE BLACK" in u or "IN THE BALCK" in u: return "black"
        if re.search(r"ONE\s?BULL", u) or "ワンブル" in t: return "onebull"
        if "LOW TON" in u or "ロートン" in t: return "lowton"
        if "HAT TRICK" in u or "ハットトリック" in t: return "hattrick"
        if "HIGH TON" in u or "ハイトン" in t: return "highton"
        if "IN A BED" in u or "IN THE BED" in u: return "bed"
        if re.search(r"TON\s?80", u) or "トンパチ" in t: return "ton80"
        if "WHITE HORSE" in u or "ホワイトホース" in t: return "whitehorse"
        return "other"
    hub = []
    for gname, sl, title, desc in VIDEO_TYPES:
        secs = []
        total = 0
        first_thumb = ""
        for x in items:
            vs = [en for en in (x.get("yt") or []) if yt_grp(en) == gname]
            if not vs:
                continue
            total += len(vs)
            if not first_thumb:
                m = _YTID.search(vs[0][1] or "")
                if m:
                    first_thumb = f"https://i.ytimg.com/vi/{m.group(1)}/mqdefault.jpg"
            tg = (x.get("tg") or [None])[0]
            link = f'../../tag/{slug(tg)}/' if tg else "../../"
            figs = []
            for en in vs:
                fg = one(en)
                if gname == "アワード" and fg:
                    fg = fg.replace('<figure class="ytc">', f'<figure class="ytc" data-aw="{awkey(en[0])}">', 1)
                figs.append(fg)
            secs.append(f'<h2><a href="{link}">{e(x["t"])}</a>（{len(vs)}本）</h2><div class="ytg">' + "".join(figs) + "</div>")
        if gname == "アワード":
            chips = "".join(f'<button data-f="{k}">{e(lb)}</button>' for k, lb in [("all", "すべて")] + AWKEYS + [("other", "セット・紹介ほか")])
            secs.insert(0, f'''<style>#awf{{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0}}#awf button{{font:inherit;font-size:13px;border:1px solid var(--line);background:var(--chip);color:var(--ink);border-radius:999px;padding:6px 12px;cursor:pointer}}#awf button[aria-pressed=true]{{background:var(--ink);color:var(--bg);border-color:var(--ink)}}#awc{{color:var(--sub);font-size:13px}}</style><div class="flt" id="awf">{chips}</div><p class="cnt" id="awc"></p><script>
(function(){{var bs=document.querySelectorAll('#awf button');function go(k){{bs.forEach(function(b){{b.setAttribute('aria-pressed',b.dataset.f===k?'true':'false')}});var n=0;document.querySelectorAll('figure.ytc[data-aw]').forEach(function(f){{var on=(k==='all'||(' '+f.dataset.aw+' ').indexOf(' '+k+' ')>=0);f.style.display=on?'':'none';if(on)n++}});document.querySelectorAll('main h2').forEach(function(h){{var g=h.nextElementSibling;if(!g||!g.classList.contains('ytg'))return;var vis=[].some.call(g.querySelectorAll('figure'),function(f){{return f.style.display!=='none'}});h.style.display=vis?'':'none';g.style.display=vis?'':'none'}});document.getElementById('awc').textContent=(k==='all'?'全':'')+n+'本'}}bs.forEach(function(b){{b.addEventListener('click',function(){{go(b.dataset.f)}})}});go('all')}})();
</script>''')
        body = f'''<header><a href="../../">← ダーツコラボ情報まとめ</a>　<a href="../">動画一覧</a>
<h1>{e(title)}</h1><p class="lead">{e(desc)}全{total}本です。サムネイルをタップするとその場で再生できます。</p></header><main>
{"".join(secs)}
</main>'''
        p = f"video/{sl}/"
        os.makedirs(os.path.join(ROOT, p), exist_ok=True)
        with open(os.path.join(ROOT, p, "index.html"), "w", encoding="utf-8") as f:
            f.write(page(title, desc, p, body, upd, "../../"))
        urls.append((SITE + p, upd))
        pic = f'<img src="{e(first_thumb)}" alt="" loading="lazy">' if first_thumb else '<span class="noimg">🎯</span>'
        hub.append(f'<a class="tcard" href="{sl}/">{pic}<span class="tn2">{e(title)}<small>{total}本</small></span></a>')
    body = f'''<header><a href="../">← ダーツコラボ情報まとめ</a><h1>動画一覧</h1>
<p class="lead">コラボの動画を種類ごとにまとめたページの一覧です。アワードムービーだけ、ライブエフェクトだけ、という見方ができます。</p></header><main>
<div class="tgrid">{"".join(hub)}</div></main>'''
    with open(os.path.join(ROOT, "video", "index.html"), "w", encoding="utf-8") as f:
        f.write(page("動画一覧", "ダーツコラボの動画を種類ごとにまとめたページの一覧です。", "video/", body, upd, "../"))
    urls.append((SITE + "video/", upd))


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
        cur = sorted([x for x in xs if x["_st"] != "end"], key=lambda x: (P(x["s"]) is not None, P(x["s"]) or NOW), reverse=True)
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
    def rep_img(t):
        if d.get("tagimg", {}).get(t):
            return d["tagimg"][t]
        xs = sorted((x for x in items if t in x.get("tg", [])), key=lambda x: P(x["s"]) or NOW, reverse=True)
        for x in xs:
            for en in x.get("shops") or []:
                if len(en) > 2 and en[2] and not is_hive_img(en[2]) and t in (en[0] or ""):
                    return en[2]
        for x in xs:
            for en in x.get("shops") or []:
                if len(en) > 2 and en[2] and not is_hive_img(en[2]):
                    return en[2]
        for x in xs:
            if x.get("img") and not is_hive_img(x["img"]):
                return x["img"]
        for x in xs:
            for en in x.get("yt") or []:
                m = _YTID.search(en[1] or "")
                if m:
                    return f"https://i.ytimg.com/vi/{m.group(1)}/mqdefault.jpg"
        return ""

    def lis(ts):
        def one(t):
            im = rep_img(t)
            pic = f'<img src="{e(im)}" alt="" loading="lazy">' if im else '<span class="noimg">🎯</span>'
            return f'<a class="tcard" href="{slug(t)}/">{pic}<span class="tn2">{e(t)}<small>{cnt[t]}件</small></span></a>'
        return '<div class="tgrid">' + "".join(one(t) for t in ts) + "</div>"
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
    video_pages(items, upd, urls)
    setting_page(upd, urls)
    barrel_page(upd, urls)
    quiz_page(upd, urls)
    arrange_page(upd, urls)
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
