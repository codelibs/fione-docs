---
title: "実践ガイド: EC サイトの訪問から購入を予測する"
description: UCI の Online Shoppers データで、EC サイトの訪問が購入に至るかを予測するモデルを Fione で作り、結果を読み、API として動かすまでの手順です。
---

# EC サイトの訪問から購入を予測する

EC サイトには多くの訪問がありますが、購入に至るのはその一部です。このガイドでは、訪問ごとに「購入に至る確率」を出すモデルを Fione で作ります。オープンデータのダウンロードから、動かしたモデルを `curl` で呼ぶところまで進めます。

公開イメージでの Fione の起動と、API として動かす一般的な手順は [実践ガイドの概要](/ja/guide/practical/) にあります。このページでは、このユースケースに固有の内容を説明します。

## 業務の課題

ここで使うデータでは、訪問(セッション)のおよそ 15% が購入に至っています。訪問の最中に、その訪問が購入に至りそうかがわかれば、店舗は次のように動けます。

- 買いそうなのに迷っている訪問に、サポートや送料無料、クーポンを案内する
- どのみち買う訪問には余計な声をかけず、値引きも使わない
- キャンペーンやページを、購入しそうな訪問の割合で比べる

モデルが答えるのは、訪問ごとに 1 つの問い、「この訪問は購入に至るか」です。「はい/いいえ」の答えと、より役に立つ「はい」の確率を返します。

## データを入手する

データは、UCI Machine Learning Repository の Online Shoppers Purchasing Intention Dataset です。

- ページ: <https://archive.ics.uci.edu/dataset/468/online+shoppers+purchasing+intention+dataset>
- 作成者: C. Sakar、Yomi Kastro(2018 年)
- DOI: [10.24432/C5F88Q](https://doi.org/10.24432/C5F88Q)
- ライセンス: [クリエイティブ・コモンズ 表示 4.0 国際(CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/deed.ja)

帰属表示(UCI の引用表記): Sakar, C. & Kastro, Y. (2018). Online Shoppers Purchasing Intention Dataset [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5F88Q. 変更点: 予測を試すために最後の 20 行を取り分けました([CSV を準備する](#csv-を準備する) を参照)。値は変更していません。

空のディレクトリで、ダウンロードして展開します。

```sh
curl -LO https://archive.ics.uci.edu/static/public/468/online+shoppers+purchasing+intention+dataset.zip
unzip online+shoppers+purchasing+intention+dataset.zip
```

zip には `online_shoppers_intention.csv`(約 1 MB)が 1 つだけ入っています。カンマ区切りで 1 行目が列名、ASCII 文字だけのテキスト(UTF-8 としてもそのまま読めます)です。12,330 行 18 列で、空のセルはありません。UCI の説明では、各行は 1 年間のうちの、それぞれ別のユーザーのセッションです。

## データの中身

| 列 | 内容 |
|---|---|
| `Administrative`、`Informational`、`ProductRelated` | セッション中に見た、種類ごとのページ数 |
| `Administrative_Duration`、`Informational_Duration`、`ProductRelated_Duration` | 種類ごとのページに費やした合計時間 |
| `BounceRates`、`ExitRates` | 見たページの Google アナリティクスの直帰率と離脱率 |
| `PageValues` | 見たページについての Google アナリティクスの「ページの価値」。購入の前に見られたページの平均の価値 |
| `SpecialDay` | 母の日などの特別な日にどれだけ近いか(0〜1) |
| `Month` | 訪問した月(`Feb` … `Dec`。1 月と 4 月はなく、6 月は `June` と書かれています) |
| `OperatingSystems`、`Browser`、`Region`、`TrafficType` | 訪問者の OS、ブラウザー、地域、流入元を表すコード |
| `VisitorType` | `Returning_Visitor`(再訪問)、`New_Visitor`(新規)、`Other` |
| `Weekend` | 週末の訪問か(`TRUE`/`FALSE`) |
| `Revenue` | 答え: セッションが購入に至ったか(`TRUE`/`FALSE`) |

`Revenue` が `TRUE` なのは 12,330 セッション中 1,908(15.5%)です。ごく普通の 3 行を示します。購入のなかった訪問、購入のあった訪問、新規の訪問者です。

```csv
Administrative,Administrative_Duration,Informational,Informational_Duration,ProductRelated,ProductRelated_Duration,BounceRates,ExitRates,PageValues,SpecialDay,Month,OperatingSystems,Browser,Region,TrafficType,VisitorType,Weekend,Revenue
1,5,0,0,21,411.0833333,0.015789474,0.016140351,0,0,Nov,3,2,7,3,Returning_Visitor,FALSE,FALSE
3,16,3,86,15,2773.5,0,0.03,78.81172527,0,Dec,2,2,1,2,Returning_Visitor,FALSE,TRUE
3,100.5,0,0,95,1453.640882,0.002105263,0.012761333,0,0,Dec,2,2,3,2,New_Visitor,FALSE,FALSE
```

学習の前に `PageValues` を確かめておきます。答えに近い列だからです。購入したセッションの 81%、それ以外の 11% で 0 より大きくなっています。このような列を残すかどうかは、2 つの点で決めます。予測する時点でその値がわかるか、そして予測したい結果から計算された値ではないか、です。UCI は Page Value を「the average value for a web page that a user visited before completing an e-commerce transaction」(購入を完了する前にユーザーが訪れたページの平均の価値)と定義しています。私たちはこれを、そのページを見た後の購入から計算されるページごとの値で、訪問の最中でも、すでに見たページについて調べられる値だと読みました。この読み方に基づいて残しています。なお、あるセッションの値からそのセッション自身の購入が除かれているかどうかは、UCI には書かれていません。除かれていない場合、1 つ目の実行の数値は、実際のサイトで得られる値より高くなっている可能性があります。同じようにする前に、自分のサイトで 2 つのことを確かめてください。訪問の最中に、それまでに見た各ページについて、ページの価値を出せること、そしてその値が、予測したい訪問ではなく、それ以前の訪問から計算されていることです。そうでない場合は `PageValues` を除き、[結果を読む](#結果を読む) で示す 2 つ目の実行のような結果を見込んでください。

## CSV を準備する

このファイルは、そのまま Fione で読める CSV です。することは 1 つだけで、モデルが学習しなかった行を後で予測できるように、いくつかのセッションを取り分けます。列名の行と最後の 20 行を `new-sessions.csv` に、残りの 12,310 行を学習用の `train.csv` にします。

```sh
head -n 12311 online_shoppers_intention.csv > train.csv
{ head -n 1 online_shoppers_intention.csv; tail -n 20 online_shoppers_intention.csv; } > new-sessions.csv
```

取り分けた 20 セッションのうち、3 つが購入に至っています。

## モデルを学習する

1. **プロジェクト**でプロジェクトを作成し(私たちは `ecommerce-purchase` としました)、開きます。
2. **学習データをアップロード**を押し、`train.csv` を選んで**アップロードして分析**を押します。**データ分析**に 12,310 行、18 列、空のセル 0% と表示されます。
3. **何を予測しますか？** で `Revenue` を選びます。値が 2 種類なので、Fione は**分類**をすすめます。
4. **どの列から学びますか？(入力する列)** では、ほかの 17 列がすべてチェックされています。ここで Fione がチェックを外す列はありません。そのままにします。Fione は `OperatingSystems` と `Region` を**カテゴリ**、`Browser` と `TrafficType` を**数値**と判定します。4 列ともコードですが、ここではそのままにしました。
5. **予測の種類**は**分類**のままにします。
6. **最大実行時間**で **10 分**を選びます(初期値は 3 分です。長く実行すると、より良いモデルが見つかることがあります)。
7. **実行**を押します。

![train.csv のデータ分析。Revenue を予測し、ほかの列をすべて入力にして、分類、10 分を選んだところ](./img/ecommerce-purchase-analyze.png)

学習が終わると、ページは**予測結果サマリー**に進みます。

## 結果を読む

![私たちの実行の予測結果サマリー。5 段階中 2、正解率は約 90%(いつも最も多い答えを選ぶと 85%)、最も役に立った列は PageValues](./img/ecommerce-purchase-summary.png)

私たちの実行では次のとおりでした。

- **評価**: 5 段階中 2。「学習に使わなかった行で、モデルは約 90% 正解しました。いつも最も多い答えを選んだ場合の正解率は 85% です。」
- **ガイド**: 「当て推量より少し良い程度です。行を増やす、役立つ列を加える、実行時間を延ばすと良くなるかもしれません。」
- **このモデルについて**: 7 個のモデルの組み合わせ。試したモデル数 180、学習時間 6:16 です。
- **役に立った入力する列**: `PageValues` 51%、`Month` 16%、`ExitRates` 6%、`BounceRates` 4%、`Administrative` 3%。

なぜ星 2 つなのでしょうか。評価は、「いつも『買わない』と答える」場合(訪問の 85% は買わないので、ここでは 85% 正解します)から満点までのうち、モデルがどれだけ進んだかを表します。丸める前の値では、モデルの**正解率**(下で見る**指標**タブ)は 0.904、いつも「買わない」と答えた場合は学習データの 84.5% で正解するので、モデルが進んだのは (0.904 − 0.845) / (1 − 0.845) ≈ 0.38 です。0.2 以上 0.4 未満なので星 2 つになります(計算式と区切りはサマリーの**評価の計算方法**にあります)。答えが少数派のときは、正解率だけではあまり多くのことはわかりません。店舗にとって大事なのは、購入する訪問をモデルが上位に並べられるか、そして「買う」と言ったときにどれだけ当たるかです。

**詳細を開く**を押し、**指標**タブを開きます。モデルが学習に使わなかった行で測った値が並んでいます。私たちの実行では次のとおりでした。

- **AUC** 0.94(0.5 は当て推量、1 は完璧): 購入した訪問と購入しなかった訪問を 1 つずつ取り出すと、約 94% の割合で、購入した訪問のほうに高い確率を付けます。
- **上位 10% のリフト** 5.1: モデルが最も買いそうだと見た上位 10% の訪問は、平均の 5.1 倍の割合で購入していました。全訪問の 15% に対して、約 79% です。
- **混同行列**: 購入した 1,905 の訪問のうち、モデルは 1,160(61%)を `True` と答え、745 を見逃しました。購入しなかった 10,405 のうち、`True` と答えたのは 437(4%)です。`True` と答えた 1,597 の訪問のうち、1,160(73%)が実際に購入していました(**適合率** 0.726)。

`True`/`False` の答えは、2 つのうち確率の高いほうです(モデルの**予測クラスの決め方**の設定は**最も確率の高いクラス**です)。店舗がこの区切りに従う必要はありません。確率で訪問を並べて上から順に手を打つこともできますし、区切りを自分で決めることもできます。区切りを下げれば、より多くの購入者に届く代わりに、買わない訪問にも多く案内することになります。上げれば、案内は少なく、当たりやすくなります。

**役に立った入力する列**には「予測を最も動かした列と、全列の効果に対するその割合です。」という説明が付いています。Fione は学習のすぐ後に(私たちの実行では約 8 秒後)、学習データの行でモデルの予測を自動的に説明し、この割合を求めます。見たページについてのページの価値(`PageValues`)が効果のほぼ半分を占め、次が月(`Month`)、その次が離脱率と直帰率(`ExitRates`、`BounceRates`)と、見た管理系ページの数(`Administrative`)です。この説明が終わるまでは、サマリーに「モデルが最も頼りにした列と、その割合です。」という説明の付いた、学習そのものの尺度による別の一覧が表示されます。この一覧は**重要度**タブに残ります(私たちの実行では `PageValues` 46%、`Month` 15%、`ExitRates` 6%、`ProductRelated_Duration` 4%、`ProductRelated` 4%)。

モデルが `PageValues` にどれだけ頼っているかを見るため、この列を除いて同じ方法で 2 つ目のモデルを学習しました。結果は 5 段階中 1 でした。正解率は約 85% で、いつも「買わない」と答えた場合とほぼ同じです。それでも訪問を並べる力はあり、買いそうだと見た上位 10% の訪問は、平均の約 3 倍の割合で購入していました(**AUC** 0.79、**上位 10% のリフト** 3.0)。`PageValues` を使ったモデルでは 0.94 と 5.1 だったので、モデルが見分ける力の多くはこの列から来ています。

## 予測する

取り分けた 20 セッションを予測します。

1. **予測結果サマリー**で**予測する**を押します。
2. `new-sessions.csv` を選んで**アップロード**を押します。Fione は「new-sessions」(20 行)にモデルに必要な列がすべてあると表示し、`Revenue` に**モデルでは未使用**の印を付けます。**結果に含める列**でチェックしたままにしておくと、予測の横にコピーされ、実際の結果と比べられます。
3. **予測を実行**を押します。**予測結果**に 20 行 × 21 列と表示され、**predict_new-sessions.csv をダウンロード**が現れます。

`predict` が答え、`p_True` が購入の確率です。私たちの実行での 20 行のうち 5 行を示します。

| 行 | `PageValues` | `Month` | `p_True` | `predict` | `Revenue`(実際の結果) |
|---|---|---|---|---|---|
| 1 | 0 | Nov | 0.057 | False | False |
| 2 | 0 | Nov | 0.30 | False | True |
| 3 | 1.58 | Nov | 0.58 | True | True |
| 4 | 78.8 | Dec | 0.61 | True | True |
| 10 | 3.69 | Dec | 0.64 | True | False |

`p_True` の順に並べると、購入した 3 セッションは 20 行中の上位 4 行に入ります。ほかの 16 セッションの `p_True` はどれも 0.25 以下です。表の下の**なぜこの予測になったか**には、先頭 5 行それぞれの予測を最も動かした列が表示されます。1 行目は予測の平均 10.7% から始まり、`PageValues`(値 0.0)が確率を 10.6 ポイント下げ、`Month`(`Nov`)が 7.6 ポイント上げて、最終的に 5.7% になります。

## API として動かす

**自分のシステムで使う**の**サービング用ファイルをダウンロード**を押します。[概要](/ja/guide/practical/#モデルを-api-として動かす) のとおり、ファイルごとに専用のディレクトリへ展開し、そこでカードに表示されたコマンドを実行します。ファイル名は自分のものに置き換えてください。私たちのモデルでは次のとおりです。

```sh
unzip fione-serving-Revenue-model-2026-11-28-06-24-7.zip -d fione-serving-Revenue-model-2026-11-28-06-24-7
cd fione-serving-Revenue-model-2026-11-28-06-24-7
docker run --rm -p 8081:8080 -e FIONE_SERVING_API_KEY -v "$PWD/model:/model:ro" ghcr.io/codelibs/fione-serving:snapshot
```

別のターミナルで、モデルが求める列を調べます。

```sh
curl -s localhost:8081/model
```

```json
{"names":["Administrative","Administrative_Duration","Informational","Informational_Duration","ProductRelated","ProductRelated_Duration","BounceRates","ExitRates","PageValues","SpecialDay","Month","OperatingSystems","Browser","Region","TrafficType","VisitorType","Weekend","Revenue"],
 "domains":[null,null,null,null,null,null,null,null,null,null,["Aug","Dec","Feb","Jul","June","Mar","May","Nov","Oct","Sep"],null,null,null,null,["New_Visitor","Other","Returning_Visitor"],["False","True"],[false,true]],
 "responseColumn":"Revenue","category":"Binomial","nclasses":2,"nfeatures":17, ...}
```

`new-sessions.csv` の 1 行目と 4 行目、購入のなかった訪問とあった訪問を送ります。

```sh
curl -s -X POST localhost:8081/invocations -H 'Content-Type: application/json' -d '{"instances":[{"Administrative":1,"Administrative_Duration":5,"Informational":0,"Informational_Duration":0,"ProductRelated":21,"ProductRelated_Duration":411.0833333,"BounceRates":0.015789474,"ExitRates":0.016140351,"PageValues":0,"SpecialDay":0,"Month":"Nov","OperatingSystems":3,"Browser":2,"Region":7,"TrafficType":3,"VisitorType":"Returning_Visitor","Weekend":false},{"Administrative":3,"Administrative_Duration":16,"Informational":3,"Informational_Duration":86,"ProductRelated":15,"ProductRelated_Duration":2773.5,"BounceRates":0,"ExitRates":0.03,"PageValues":78.81172527,"SpecialDay":0,"Month":"Dec","OperatingSystems":2,"Browser":2,"Region":1,"TrafficType":2,"VisitorType":"Returning_Visitor","Weekend":false}]}'
```

```json
{"predictions":[{"label":false,"index":0,"class_probabilities":[0.9433868434999758,0.056613156500024235]},{"label":true,"index":1,"class_probabilities":[0.3855394427702635,0.6144605572297365]}]}
```

`class_probabilities` は `domains` にある `Revenue` のクラスの順(`false`、`true`)に並ぶので、2 つ目の数字が購入の確率です。0.057 と 0.61 で、**予測する**で得たこれらの行の `p_True` と同じです。サイトからは、その訪問のそれまでの値を送り、この数字に応じて手を打ちます。

`Weekend` は JSON の `true` か `false` で送ってください。私たちの実行では、文字列の `"FALSE"` や `"TRUE"` はどちらの値としても読まれませんでした。1 行目ではどちらも同じ確率(0.067)になり、`false`(0.057)とも `true`(0.061)とも違いました。どちらの応答にも `warnings`(`unseen_value`)が付きます。文字列の `"False"` は `false` と同じ結果になりましたが、JSON の真偽値で送るのが確実です。

## AI ツールから使う

Claude や Codex などの AI ツールも、Fione の MCP エンドポイントを通して同じことができます。CSV のアップロード、学習、結果の確認、予測です。少数の訪問なら、`predict` ツールに上の 2 行のような行を渡すと、行ごとに `predict`、`p_False`、`p_True` が返ります。上で学習したモデルについて MCP で直接呼ぶと、上の API と同じ確率(0.057 と 0.61)が返りました。クライアントのつなぎ方と頼み方は [MCP で AI ツールから AutoML を一通り実行する](/ja/guide/mcp) に、`predict` ツールは [新しい行を予測する](/ja/guide/mcp#新しい行を予測する) にあります。
