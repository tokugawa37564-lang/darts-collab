#!/usr/bin/env python3
"""読み物（コラム）ページを guide/ 以下に作る。build.py のテンプレートを使う。
使い方: python3 guides.py  （そのあと python3 build.py で sitemap に載る）
"""
import os, json, re
import build

ROOT = build.ROOT
e = build.e

GUIDES = [
    ("digital-contents", "ダーツのデジタルコンテンツって何？　テーマ・ライブエフェクト・アワードムービーの違い",
     "ダーツライブのコラボでよく出てくる「テーマ」「ライブエフェクト」「アワードムービー」「ファンダーツ」が何なのかを、初めての人向けにまとめました。",
     """
<p>ダーツのコラボ情報を見ていると、「限定テーマ」「ライブエフェクト」「アワードムービー」といった言葉がよく出てきます。どれもダーツマシンの画面を自分好みに変えるための<strong>デジタルコンテンツ（デジコン）</strong>で、ダーツライブカードやアプリに登録したアカウントにひもづいて使えます。ここでは、それぞれの違いをざっくりまとめます。</p>

<h2>テーマ（ダーツライブテーマ）</h2>
<p>プレイ中に画面の後ろに表示される<strong>背景の絵</strong>です。止まった絵の「ピクチャーテーマ」と、動く「ムービーテーマ」があります。コラボでは、作品のキャラクターや名シーンを使ったテーマがよく出ます。カードを差してプレイすると、一緒に遊んでいる人の画面にも自分のテーマが出るので、好きな作品をさりげなくアピールできます。</p>
<p>コラボによっては、会員なら<strong>0Coin（無料）でもらえるテーマ</strong>が用意されていることがあります。まずはこれを取っておくのがおすすめです。</p>

<h2>ライブエフェクト</h2>
<p>ブルやトリプルなど、<strong>狙ったところに入ったときに出る演出</strong>です。ダーツが刺さった瞬間にキャラクターや効果音が出るので、テーマよりも「入れたときの気持ちよさ」が変わります。音付きの「サウンドライブエフェクト」もあります。</p>

<h2>アワードムービー</h2>
<p>1ラウンドでブルを3本入れる「ハットトリック」や、合計100点以上の「ロートン」など、<strong>アワード（ごほうびの役）を出したときに流れる短い動画</strong>です。コラボのアワードムービーは、アワードの種類ごとに別のキャラクターや場面になっていることが多く、全部そろえたくなる作りになっています。</p>

<h2>ファンダーツ</h2>
<p>ダーツライブ3の画面に表示される、<strong>3Dの飾りのようなデジタルコンテンツ</strong>です。ダーツの形をしたものだけでなく、食べ物や乗り物など色々な形があります。ファンダーツは基本的に売っておらず、キャンペーンの条件を達成したり、抽選に当たったりしてもらうものです。もらい方は<a href="../fundarts/">ファンダーツのもらい方</a>にまとめています。</p>

<h2>Coin（コイン）で買う</h2>
<p>多くのデジコンは、ダーツライブの<strong>Coinストア</strong>で「Coin」を使って買います。コラボのデジコンは、アワードムービーが1種1,000Coin前後、ライブエフェクトが900Coin前後のことが多く、全種セットだと割引になる場合もあります。正確な値段はコラボごとに違うので、当サイトの各コラボの「金額」欄か、公式の特設ページで確認してください。</p>

<h2>期間限定に注意</h2>
<p>コラボのデジコンは、<strong>販売期間が終わると買えなくなる</strong>ものがほとんどです。あとから復刻されることもありますが、いつになるかは分かりません。気になるコラボがあれば、<a href="../../">トップページ</a>の「開催中・予告」で期間をチェックしておきましょう。</p>
"""),
    ("how-to-buy", "コラボのダーツセット・ダーツライブカードの買い方　予約販売・受注販売・抽選の違い",
     "コラボのダーツセットやダーツライブカードは、予約販売・受注販売・抽選・会場限定など売り方がいろいろ。それぞれの違いと、買い逃さないコツをまとめました。",
     """
<p>アニメやゲームとのコラボでは、デジタルコンテンツだけでなく、<strong>オリジナルのダーツセットやダーツライブカード</strong>などのグッズもよく発売されます。ただ、売り方がコラボによってバラバラなので、気づいたら終わっていた…ということも少なくありません。ここでは、よくある売り方の違いと、買い逃さないためのコツをまとめます。</p>

<h2>主な売り方</h2>
<h3>予約販売</h3>
<p>決まった日時に予約が始まり、<strong>用意された数がなくなったら終わり</strong>という売り方です。人気のコラボでは、予約開始から短い時間で売り切れることもあります。予約開始の日時が発表されたら、メモしておくのが確実です。</p>
<h3>受注販売</h3>
<p>決まった期間のあいだ注文を受け付けて、<strong>注文された分だけ作る</strong>売り方です。期間内に注文すれば基本的に手に入りますが、届くのは期間が終わってしばらくしてから、ということが多いです。</p>
<h3>抽選・プレゼント</h3>
<p>公式Xのフォロー＆リポストや、コラボゲームのプレイなどで応募する<strong>非売品</strong>です。限定のカードやダーツセットが当たることがあります。当サイトでは【抽選】と書いて、販売品と分けています。</p>
<h3>会場限定・店舗限定</h3>
<p>イベント会場や、快活CLUB・自遊空間など<strong>特定のお店だけで手に入る</strong>ものです。行ける人だけのお楽しみになります。</p>

<h2>どこで買える？</h2>
<p>コラボのダーツグッズは、ダーツ専門の通販サイト（ダーツハイブなど）で扱われることが多いです。コラボによっては、ほかのダーツショップやアニメショップでも売られます。当サイトでは、確認できたお店の商品ページを各コラボの「買えるお店」に載せています。</p>

<h2>買い逃したら</h2>
<p>販売が終わったグッズは、フリマアプリなどに出品されることがあります。当サイトの各コラボにある「メルカリで探す」は、作品名でダーツのカテゴリを検索するリンクです。値段や状態をよく確かめてから買いましょう。</p>

<h2>買い逃さないコツ</h2>
<ul>
<li>気になる作品の<a href="../../tag/">作品別ページ</a>をブックマークしておく</li>
<li>予約開始の日時が出たら、カレンダーやリマインダーに入れておく</li>
<li>ダーツライブやダーツハイブの公式Xをフォローしておく</li>
</ul>
"""),
    ("fundarts", "ファンダーツのもらい方まとめ　コラボの抽選・条件達成・ご当地・プラン継続特典",
     "ダーツライブ3の画面を飾る「ファンダーツ」のもらい方を、コラボの抽選、条件達成、ご当地ファンダーツ、ダーツライブホーム、プラン継続特典などに分けてまとめました。",
     """
<p><strong>ファンダーツ</strong>は、ダーツライブ3の画面に表示される3Dのデジタルコンテンツです。テーマやアワードムービーと違って、基本的にお金を出して買うものではありません。キャンペーンの条件を達成したり、抽選に当たったりして手に入れます。ここでは、これまでにあったもらい方をタイプ別にまとめます。</p>

<h2>1. コラボゲームの条件達成</h2>
<p>コラボ期間中にダーツライブ3で<strong>コラボのゲームを決まった回数プレイすると、全員もらえる</strong>タイプです。たとえば過去には、コラボのカウントアップを7回プレイするともらえるものがありました。条件がはっきりしているので、いちばん確実に手に入ります。</p>

<h2>2. コラボゲームの抽選</h2>
<p>コラボのゲームを<strong>プレイした人の中から抽選</strong>で当たるタイプです。当選人数はコラボごとに違い、数千名規模のことが多いです。プレイ回数が多いほど当たりやすくなるわけではない場合もあるので、条件は各キャンペーンのページで確認してください。</p>

<h2>3. デジコンの購入特典</h2>
<p>コラボの<strong>アワードムービーを全種類買う</strong>など、デジタルコンテンツの購入が条件になっているタイプです。新作ライブエフェクトを買った人の中から抽選、というものもありました。</p>

<h2>4. ご当地ファンダーツ</h2>
<p>その地域のお店でプレイすると手に入る<strong>地域限定</strong>のファンダーツです。その土地の名物をモチーフにしたものがあり、新しい地域が少しずつ追加されています。旅行や出張のついでに集めるのも楽しみ方のひとつです。</p>

<h2>5. ダーツライブホームの「どちらかもらえる」</h2>
<p>家庭用の<strong>ダーツライブホーム</strong>で決まったゲームをプレイすると、2種類のうち好きな方がもらえるキャンペーンです。季節ごとに開かれることが多いです。</p>

<h2>6. プラン継続特典・イベント特典</h2>
<p>有料のプランを<strong>決まった月数続ける</strong>ともらえる特典や、大会の来場者・配信チケットの購入者がもらえる特典もあります。中には、設定して対戦すると相手にも小さなファンダーツがコピーされる、という遊び心のあるものもあります。</p>

<h2>今もらえるファンダーツは？</h2>
<p>いま開催中のキャンペーンや、過去のファンダーツの一覧は、<a href="../../#cat">トップページの「一覧で見る」→「ファンダーツ」</a>で確認できます。開始日・もらい方・人数をまとめています。</p>
"""),
    ("dartslive-phoenix", "ダーツライブとフェニックスの違い　コラボを楽しむならどっちのマシン？",
     "お店にあるダーツマシンは主に「ダーツライブ」と「フェニックス」の2種類。コラボを楽しむうえでの違いや、カードの使い分けをまとめました。",
     """
<p>ダーツバーやネットカフェに置いてあるダーツマシンは、ほとんどが<strong>ダーツライブ（DARTSLIVE）</strong>か<strong>フェニックス（PHOENIX）</strong>のどちらかです。見た目は似ていても会社が違い、カードやアプリ、コラボの中身も別々です。</p>

<h2>カードは別々</h2>
<p>ダーツライブのマシンではダーツライブカード、フェニックスのマシンではフェニックスカードを使います。<strong>カードに互換性はありません</strong>。成績やデジタルコンテンツもそれぞれのアカウントにたまるので、よく行くお店にどちらのマシンがあるかで選ぶのが基本です。</p>

<h2>コラボの数はダーツライブが多め</h2>
<p>当サイトでまとめているコラボのうち、多くはダーツライブのものです。アニメやゲームのテーマ、ライブエフェクト、アワードムービー、ファンダーツなど、<strong>画面を飾るデジタルコンテンツの種類が多い</strong>のが特徴です。フェニックスも作品とのコラボを行っていて、限定のカードやテーマが出ることがあります。</p>

<h2>コラボの探し方</h2>
<p>当サイトのトップページでは、<strong>DARTSLIVE／PHOENIX</strong>のボタンでマシンごとに絞り込めます。ダーツハイブなどのショップが窓口になっているコラボも、どちらのマシン向けかで振り分けています。</p>

<h2>どっちを選べばいい？</h2>
<ul>
<li>よく行くお店に置いてあるマシンに合わせる</li>
<li>好きな作品のコラボがある方を選ぶ</li>
<li>迷ったら、両方のカードを持っておくのもアリ（どちらも1枚数百円程度から）</li>
</ul>
<p>気になる作品があれば、<a href="../../tag/">作品・ジャンル別まとめ</a>から探してみてください。</p>
"""),
    ("darts-at-netcafe", "ネットカフェ・カラオケでダーツを始めよう　コラボを楽しむための最初の一歩",
     "ダーツバーに行かなくても、ネットカフェやカラオケでダーツは気軽に始められます。用意するもの、カードの作り方、コラボの楽しみ方をまとめました。",
     """
<p>「ダーツってバーでやるもの」と思われがちですが、実は<strong>ネットカフェやカラオケ、アミューズメント施設</strong>にもダーツマシンが置いてある店がたくさんあります。ひとりでも気軽に投げられるので、コラボをきっかけに始めたい人にもぴったりです。</p>

<h2>まずは手ぶらでOK</h2>
<p>多くのお店では<strong>ダーツの矢（ハウスダーツ）を貸し出し</strong>ています。最初は借りて投げてみて、続けたくなったら自分のダーツを買う、で十分です。</p>

<h2>カードを作ると楽しさが広がる</h2>
<p>ダーツライブカードやフェニックスカードを使うと、成績が記録されて上達が目に見えるようになります。コラボのテーマやライブエフェクトを使ったり、ファンダーツを受け取ったりするのにも<strong>カード（アカウント）が必要</strong>です。コラボデザインのカードが出ることもあるので、好きな作品のカードを最初の1枚にするのもおすすめです。</p>

<h2>お店限定のコラボもある</h2>
<p>ネットカフェのチェーンでは、<strong>そのお店だけのキャンペーン</strong>が開かれることがあります。限定カードがもらえたり、店内に装飾が出たりと、通う楽しみが増えます。当サイトでは「お店」タグでまとめています（<a href="../../tag/">作品・ジャンル別まとめ</a>）。</p>

<h2>マナーも少しだけ</h2>
<ul>
<li>投げる前に、前に人がいないか確認する</li>
<li>ボードに刺さったダーツは、投げ終わってから抜く</li>
</ul>
<p>マシンの違いは<a href="../dartslive-phoenix/">ダーツライブとフェニックスの違い</a>、自分のダーツを買うときは<a href="../how-to-buy/">コラボのダーツセットの買い方</a>も参考にしてください。</p>
"""),
    ("first-darts", "最初のマイダーツの選び方　コラボのダーツセットはアリ？",
     "初めて自分のダーツを買うときに見ておきたい重さ・素材・パーツの基本と、コラボのダーツセットを最初の1本にするときのポイントをまとめました。",
     """
<p>ハウスダーツで何回か遊んで楽しくなってきたら、<strong>自分のダーツ（マイダーツ）</strong>がほしくなります。ここでは最初の1セットを選ぶときに見ておきたいポイントをまとめます。</p>

<h2>ダーツの部品</h2>
<p>ダーツは、先から順に<strong>チップ・バレル・シャフト・フライト</strong>の4つの部品でできています。いちばん大事なのは手で持つ「バレル」で、ほかの部品は消耗品として気軽に交換できます。</p>

<h2>重さと素材</h2>
<p>ソフトダーツでは、バレルの重さはおおむね<strong>16〜20g前後</strong>がよく使われます。素材は、細くても重さを出せる<strong>タングステン</strong>の割合が高いほど高価になり、そのぶん投げやすいと感じる人が多いです。最初はタングステン80〜90%くらいのものが選ばれやすいです。</p>

<h2>コラボのダーツセットを最初の1本に</h2>
<p>コラボのダーツセットは、バレルに作品のロゴやカラーが入っていたり、フライトに描き下ろしイラストが使われていたりと、<strong>持っているだけでうれしい</strong>のが一番の魅力です。中身はダーツメーカーが作った本格的なものが多く、練習用として十分使えます。限定のカードやライブエフェクトが付いてくることもあります。</p>
<p>ただし、数量限定や受注販売が多く、<strong>買えるタイミングが限られる</strong>点には注意しましょう。売り方の違いは<a href="../how-to-buy/">コラボのダーツセットの買い方</a>にまとめています。</p>

<h2>消耗品はあとから好きなものに</h2>
<p>チップは折れたり曲がったりするので、予備を持っておくと安心です。フライトやシャフトを好きな色に替えるだけでも、雰囲気がずいぶん変わります。トップページ下の「ダーツ用品を探す」からも探せます。</p>
"""),
    ("anime-game-collabs", "これまでのアニメ・ゲームとのダーツコラボまとめ",
     "ダーツライブやフェニックスで行われた、アニメ・ゲーム作品とのコラボを年ごとにまとめました。当サイトのデータから自動で作っています。",
     "@@LIST:アニメ,ゲーム@@"),
    ("character-collabs", "サンリオ・ディズニーなどキャラクターとのダーツコラボまとめ",
     "サンリオやディズニーなど、人気キャラクターとのダーツコラボを年ごとにまとめました。かわいいデジタルコンテンツやカードが多いのが特徴です。",
     "@@LIST:キャラクター,サンリオ,ディズニー@@"),
    ("movie-collabs", "映画・特撮とのダーツコラボまとめ",
     "映画や特撮作品とのダーツコラボを年ごとにまとめました。公開に合わせたキャンペーンが多いのが特徴です。",
     "@@LIST:映画,特撮@@"),
    ("vtuber-collabs", "VTuberとのダーツコラボまとめ",
     "ホロライブ・にじさんじ・ぶいすぽっ！など、VTuberとのダーツコラボを年ごとにまとめました。ボイス入りの演出や描き下ろしイラストが楽しめます。",
     "@@LIST:VTuber@@"),
    ("trinidad-james", "TRiNiDAD『James』シリーズ紹介　管理人愛用のジェームス・ベイリーモデル",
     "オーストラリアのジェームス・ベイリー選手モデル、TRiNiDADのJamesシリーズ（初代Kシリーズ・Type2・Type3）を、スペックやカットの違いと一緒にまとめました。当サイト管理人の愛用バレルです。",
     """
<p>TRiNiDAD（トリニダード）の<strong>James（ジェームス）</strong>は、オーストラリアのプロダーツプレイヤー、<strong>ジェームス・ベイリー選手</strong>のシグネチャーバレルです。初代のKシリーズから、PROシリーズのType2、Type3と世代を重ねてきました。どの世代も<strong>最大径6.3mm・全長47〜48mmのセミロングストレート</strong>という骨格は共通で、「重くて長い王道ストレート」がシリーズの個性です。当サイト管理人が全世代愛用しているバレルでもあります。</p>

<h2>初代：Kシリーズ JAMES（2018年）</h2>
<p>シリーズの原点です。タングステン90%で、価格は8,963円（税込）でした。幅広のリングカットが全面に入った、クセのない正統派ストレートで、グリップ位置を選ばないのが特徴です。</p>
<ul>
<li><strong>2BA</strong>：バレル単体19.2g／全長47.0mm／最大径6.3mm</li>
<li><strong>STEEL</strong>：バレル単体19.7g／全長48.0mm／最大径6.3mm（2018年4月14日発売）</li>
</ul>
<p><a href="https://px.a8.net/svt/ejp?a8mat=4BGWQ7+EPVT6A+2BM0+BWGDT&a8ejpredirect=https%3A%2F%2Fwww.dartshive.jp%2Fshopdetail%2F000000002577%2F" target="_blank" rel="nofollow sponsored noopener"><img src="https://makeshop-multi-images.akamaized.net/dartshive/shopimages/77/25/1_000000002577.jpg" alt="TRiNiDAD Kシリーズ JAMES 2BA" style="max-width:320px;width:100%"></a><img border="0" width="1" height="1" src="https://www12.a8.net/0.gif?a8mat=4BGWQ7+EPVT6A+2BM0+BWGDT" alt=""></p>
<p>ダーツハイブでは現在どちらも品切れです。<a href="https://www.dartshive.jp/shopdetail/000000002577/" rel="noopener">Kシリーズ JAMES 2BA（ダーツハイブ）</a>／<a href="https://www.dartshive.jp/shopdetail/000000001138/" rel="noopener">Kシリーズ JAMES STEEL（ダーツハイブ）</a></p>

<h2>James Type2（2019年12月21日発売）</h2>
<p>PROシリーズになってタングステン95%に上がり、価格は11,000円（税込）。初代から重量がアップし、カット構成が見直されました。<strong>後方はしっかりかかるリングカット、前方は手離れを良くするために薄めの刻み＋ザラザラ感のあるカット</strong>で、前に持っても安定して飛ばせるバランス設計になっています。</p>
<ul>
<li><strong>2BA</strong>：バレル単体20.0g／全長47.0mm／最大径6.3mm</li>
<li><strong>STEEL</strong>：バレル単体20.5g／全長48.0mm／最大径6.3mm</li>
</ul>
<p><a href="https://px.a8.net/svt/ejp?a8mat=4BGWQ7+EPVT6A+2BM0+BWGDT&a8ejpredirect=https%3A%2F%2Fwww.dartshive.jp%2Fshopdetail%2F000000021672%2F" target="_blank" rel="nofollow sponsored noopener"><img src="https://makeshop-multi-images.akamaized.net/dartshive/itemimages/000000021672_svNDfBo.jpg" alt="TRiNiDAD PRO James Type2 2BA" style="max-width:320px;width:100%"></a><img border="0" width="1" height="1" src="https://www12.a8.net/0.gif?a8mat=4BGWQ7+EPVT6A+2BM0+BWGDT" alt=""></p>
<p>ダーツハイブでは現在どちらも品切れです。<a href="https://www.dartshive.jp/shopdetail/000000021672/" rel="noopener">James Type2 2BA（ダーツハイブ）</a>／<a href="https://www.dartshive.jp/shopdetail/000000021673/" rel="noopener">James Type2 STEEL（ダーツハイブ）</a></p>

<h2>James Type3（2024年2月23日発売）</h2>
<p>現行モデルです。価格は11,999円（税込）。スペックの数字はType2とほぼ同じまま、メインカットがリングカットから<strong>ステップカット</strong>に変わり、細やかなカット構成で「吸い付くようなグリップ感」になりました。フロントグリップのジェームス選手に合わせた設計ですが、リアのシャークカットをメイングリップにしても使えます。</p>
<ul>
<li><strong>2BA</strong>：タングステン95%／バレル単体20.0g／全長48.0mm／最大径6.3mm／重心センター</li>
<li><strong>STEEL</strong>：タングステン90%／単体重量20.5g（ポイント含む）／全長48.0mm／最大径6.3mm／重心セミフロント</li>
</ul>
<p><a href="https://px.a8.net/svt/ejp?a8mat=4BGWQ7+EPVT6A+2BM0+BWGDT&a8ejpredirect=https%3A%2F%2Fwww.dartshive.jp%2Fshopdetail%2F000000042468%2F" target="_blank" rel="nofollow sponsored noopener"><img src="https://makeshop-multi-images.akamaized.net/dartshive/itemimages/000000042468_mMCXREK.jpg" alt="TRiNiDAD PRO James Type3 2BA" style="max-width:320px;width:100%"></a><img border="0" width="1" height="1" src="https://www12.a8.net/0.gif?a8mat=4BGWQ7+EPVT6A+2BM0+BWGDT" alt=""></p>
<p>2026年12月時点、ダーツハイブでは2BAが品切れ、<strong>STEELは在庫あり</strong>です。<a href="https://www.dartshive.jp/shopdetail/000000042468/" rel="noopener">James Type3 2BA（ダーツハイブ）</a>／<a href="https://www.dartshive.jp/shopdetail/000000042467/" rel="noopener">James Type3 STEEL（ダーツハイブ）</a></p>

<h2>3世代の共通点と選び方</h2>
<p>3世代とも、最大径6.3mm・全長47〜48mm・バレル単体約20g前後という<strong>セミロングストレートの王道スペック</strong>でそろっています。世代ごとの違いは主にカットの感触で、初代は幅広リングカットの素直なかかり、Type2は前後のカットの役割分担、Type3はステップカットの吸い付くようなグリップ感が持ち味です。「長め・重めのストレートで、前を持ってしっかり飛ばしたい」という人に合うシリーズです。</p>
<p>ほかのTRiNiDADバレルも気になる人は、当サイトの<a href="../../barrel/quiz/">バレルゲッサー</a>で色々なバレルを眺めてみてください。</p>
"""),
]


INTRO = {
 "アニメ": "アニメやゲームとのコラボは、ダーツのコラボの中でいちばん数が多いジャンルです。キャラクターのボイスが入ったライブエフェクトや、名シーンを使ったアワードムービーなど、作品のファンならうれしい演出がたくさん出ています。",
 "キャラクター": "サンリオやディズニーなどのキャラクターコラボは、かわいいテーマやカードが多く、ダーツを始めたばかりの人にも人気です。",
 "映画": "映画とのコラボは、公開の時期に合わせて開かれることが多く、期間が短めなのが特徴です。特撮作品とのコラボもまとめています。",
 "VTuber": "VTuberとのコラボでは、本人のボイスが入った演出や描き下ろしイラストが楽しめます。",
}

def listing(tags):
    d = json.load(open(os.path.join(ROOT, "data.json"), encoding="utf-8"))
    its = [i for i in d["items"] if set(i.get("tg", [])) & set(tags)]
    its.sort(key=lambda i: i.get("s") or "", reverse=True)
    by = {}
    for i in its:
        y = (i.get("s") or "")[:4] or "時期不明"
        by.setdefault(y, []).append(i)
    out = [f"<p>{e(INTRO.get(tags[0], ''))}</p>",
           f"<p>当サイトで確認できたものを、<strong>新しい順に{len(its)}件</strong>のせています。くわしい内容（デジタルコンテンツ・グッズ・期間）は、タイトルを押すとトップページの該当コラボに移動して見られます。</p>"]
    for y, lst in by.items():
        out.append(f"<h2>{e(y)}年</h2><ul>" if y.isdigit() else f"<h2>{e(y)}</h2><ul>")
        for i in lst:
            mk = "・".join(m for m in i.get("m", []) if m in ("DARTSLIVE", "PHOENIX")) or "・".join(i.get("m", [])[:1])
            s = (i.get("s") or "")[:10].replace("-", "/")
            dig = (i.get("digital") or [""])[0]
            dig = dig[:60] + ("…" if len(dig) > 60 else "")
            im = ""
            for en in i.get("shops") or []:
                if len(en) > 2 and en[2] and "makeshop" not in en[2] and "akamaized" not in en[2]:
                    im = en[2]; break
            if not im and i.get("img") and "makeshop" not in i["img"] and "akamaized" not in i["img"]:
                im = i["img"]
            if not im:
                for en in i.get("yt") or []:
                    mm = re.search(r"(?:youtu\.be/|[?&]v=|/(?:embed|shorts|live)/)([\w-]{11})", en[1] or "")
                    if mm:
                        im = f"https://i.ytimg.com/vi/{mm.group(1)}/mqdefault.jpg"; break
            pic = f'<img src="{e(im)}" alt="" loading="lazy">' if im else ""
            out.append(f'<li class="lrow">{pic}<div><a href="../../#c-{e(i["id"])}"><b>{e(i["t"])}</b></a>（{e(mk)}{"・" + e(s) + "〜" if s else ""}）' + (f'<br><span style="font-size:14px;color:var(--sub)">{e(dig)}</span>' if dig else "") + "</div></li>")
        out.append("</ul>")
    out.append('<p>作品ごとのページは<a href="../../tag/">作品・ジャンル別まとめ</a>から見られます。</p>')
    return "\n".join(out)


def main():
    d = json.load(open(os.path.join(ROOT, "data.json"), encoding="utf-8"))
    upd = d.get("updated", "")
    gdir = os.path.join(ROOT, "guide")
    os.makedirs(gdir, exist_ok=True)
    for slug, title, desc, html_body in GUIDES:
        m = re.match(r"@@LIST:(.+)@@", html_body)
        if m: html_body = listing(m.group(1).split(","))
        body = f'''<header><a href="../../">← ダーツコラボ情報まとめ</a>　<a href="../">読み物一覧</a>
<h1>{e(title)}</h1><p class="lead">{e(desc)}</p></header><main class="article">{html_body}
<p class="back"><a href="../">読み物一覧へ</a>　<a href="../../tag/">作品・ジャンル別まとめへ</a></p></main>'''
        p = os.path.join(gdir, slug)
        os.makedirs(p, exist_ok=True)
        with open(os.path.join(p, "index.html"), "w", encoding="utf-8") as f:
            f.write(build.page(title, desc, f"guide/{slug}/", body, upd, "../../").replace("</style>", ".lrow{display:flex;gap:12px;align-items:flex-start;list-style:none;margin:14px 0}.lrow img{width:104px;height:78px;object-fit:cover;border-radius:8px;background:#1b1b1b;flex:none}.article ul{padding-left:0}.article h2{border-left:5px solid var(--red);padding-left:10px}.article h3{font-size:17px;margin:20px 0 6px}.article p,.article li{line-height:1.9}.article a{color:var(--green)}</style>", 1))
    import build as _b
    def gimg(slug, body_html):
        m = re.search(r"@@LIST:(.+)@@", body_html)
        if m:
            tags = m.group(1).split(",")
            its = sorted((i for i in d["items"] if set(i.get("tg", [])) & set(tags)), key=lambda i: i.get("s") or "", reverse=True)
            for i in its:
                for en in i.get("shops") or []:
                    if len(en) > 2 and en[2] and "makeshop" not in en[2] and "akamaized" not in en[2]:
                        return en[2]
            for i in its:
                for en in i.get("yt") or []:
                    mm = _b._YTID.search(en[1] or "")
                    if mm:
                        return f"https://i.ytimg.com/vi/{mm.group(1)}/mqdefault.jpg"
            return ""
        for mm in re.finditer(r'<img[^>]+src="([^"]+)"', body_html):
            if "makeshop" not in mm.group(1) and "akamaized" not in mm.group(1):
                return mm.group(1)
        return ""
    def gcard(slug, t, ds, body_html):
        im = gimg(slug, body_html)
        pic = f'<img src="{e(im)}" alt="" loading="lazy">' if im else '<span class="noimg">🎯</span>'
        return f'<a class="tcard" href="{slug}/">{pic}<span class="tn2">{e(t)}<small>{e(ds)}</small></span></a>'
    lis = "".join(gcard(s, t, ds, hb) for s, t, ds, hb in GUIDES)
    body = f'''<header><a href="../">← ダーツコラボ情報まとめ</a><h1>読み物</h1>
<p class="lead">ダーツのコラボをもっと楽しむための、デジタルコンテンツやグッズの基本をまとめた読み物です。</p></header><main><div class="tgrid">{lis}</div></main>'''
    with open(os.path.join(gdir, "index.html"), "w", encoding="utf-8") as f:
        f.write(build.page("読み物", "ダーツのコラボをもっと楽しむための読み物の一覧です。", "guide/", body, upd, "../"))
    print("guides:", len(GUIDES))


if __name__ == "__main__":
    main()
