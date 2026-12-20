---
title: "実践ガイド: オープンデータで業務の課題に Fione を使う"
description: 業務の課題を題材に、オープンデータの CSV からモデルを作り API として動かすまでを示す実践ガイドです。起動方法、共通の手順、API での利用、データの扱いをまとめています。
---

# 実践ガイド

このガイドでは、業務の課題に Fione を使う様子を示します。どんなデータから始め、Fione でどう学習し、モデルから何がわかり、Docker イメージで予測 API としてどう動かすかです。各ガイドは 1 つのユースケースについて、オープンデータのダウンロードから、動かしたモデルを `curl` で呼ぶところまで進めます。

ガイドの手順・ラベル・コマンド・出力は、どれも公開されている `snapshot` イメージ(`ghcr.io/codelibs/fione:snapshot` と `ghcr.io/codelibs/fione-serving:snapshot`)で実際に実行したものです。スコア、重要な列の順位、行ごとの予測は、その実行で得られた値です。`snapshot` イメージは Fione の変更に合わせて作り直され、学習は最大実行時間の中で試せたモデルから作るので、お手元の実行では値が変わり、順位や一部の行の答えが入れ替わることもあります。

このページには、すべてのガイドに共通する内容をまとめています。公開イメージでの Fione の起動、どのガイドでも行う手順、モデルを API として動かす方法、データの扱いです。

## 公開イメージで Fione を起動する

Compose v2 付きの Docker、`git`、`openssl`、`unzip`、`curl` が必要です。一部のガイドでは、データの準備や API の呼び出しに `python3` も使います。イメージは amd64 と arm64(Apple シリコン)向けに公開されているので、手元でのビルドは要りません。

[クイックスタート](/ja/guide/installation) と同じように Compose ファイルを取得してシークレットを設定し、`snapshot` イメージを指定します。

```sh
git clone https://github.com/codelibs/fione.git
cd fione
printf 'FIONE_S3_ACCESS_KEY=%s\nFIONE_S3_SECRET_KEY=%s\n' "$(openssl rand -hex 16)" "$(openssl rand -hex 32)" > docker/.env
echo 'FIONE_IMAGE_TAG=snapshot' >> docker/.env
```

イメージをダウンロードして Fione を起動します。

```sh
docker compose -f docker/compose.yaml --env-file docker/.env pull
docker compose -f docker/compose.yaml --env-file docker/.env up -d --wait
```

`pull` で `ghcr.io/codelibs/fione:snapshot` とストレージのイメージをダウンロードします。イメージがあれば、`up` は何もビルドせずに起動します。`--wait` は、コンテナが正常になると戻ります。Fione は <http://127.0.0.1:8080/> で開きます。管理者は、[クイックスタートの手順 3](/ja/guide/installation#_3-管理者を作成する) のとおりセットアップトークンで作成します。

モデルを予測 API として動かすサービング用イメージもダウンロードしておきます。

```sh
docker pull ghcr.io/codelibs/fione-serving:snapshot
```

モデルは、学習した Fione イメージと同じタグのサービング用イメージでしか読み込めません。そのため、ここではどちらも `snapshot` にしています([既知の制限](/ja/docs/known-limitations) を参照)。

## どのガイドにも共通する手順

ガイドでは EasyML ウィザードを使います。各ステップの詳しい説明は [EasyML ウィザード](/ja/guide/easyml) にあります。流れは次のとおりです。

1. データセットを元の配布元からダウンロードし、必要なら 1 行目に列名がある CSV にします。コマンドは各ガイドに載せています。
2. **プロジェクト**で、**新しいプロジェクト**に名前を入力して**プロジェクトを作成**を押し、プロジェクトを開きます。
3. **学習データをアップロード**を押し、CSV を選んで**アップロードして分析**を押します。
4. **データ分析**で、**何を予測しますか？** を設定し、**どの列から学びますか？(入力する列)** を確認し、**予測の種類**(**分類**または**回帰**)を確かめ、**最大実行時間**を選んで**実行**を押します。
5. **モデルを学習中**に進行状況が表示されます。学習が終わると、ページは自動で**予測結果サマリー**に進みます。終わった実行のページにも**予測結果サマリーを見る**があります。
6. **予測結果サマリー**には、**評価**、スコアの意味、**このモデルについて**、**役に立った入力する列**が表示されます。
7. **予測する**で、同じ入力する列をもつ CSV から予測結果のファイルを作ります。
8. **自分のシステムで使う**の**サービング用ファイルをダウンロード**を押し、下のようにモデルを API として動かします。

ウィザードにない設定(**行の時間順**など)が必要なガイドでは、**学習の設定**を使います。アカウントのメニュー(右上の自分の名前)の**表示**で**詳細**を選び、**データ分析**の**詳細設定(すべての学習パラメーター)** を開いて、そこで**学習を開始**を押します。該当するガイドには、その旨を書いています。

## モデルを API として動かす

**自分のシステムで使う**のカードに、実行するコマンドが表示されます。`snapshot` イメージで学習したモデルでは次のとおりです。

```sh
docker run --rm -p 8081:8080 -e FIONE_SERVING_API_KEY -v "$PWD/model:/model:ro" ghcr.io/codelibs/fione-serving:snapshot
```

ダウンロードされるファイルの名前は `fione-serving-<モデル名>-<モデルの番号>.zip` で、`manifest.json` と `model.joblib` が入った `model/` ディレクトリがあります。ダウンロードしたディレクトリで、ファイルごとに専用のディレクトリへ展開し(いくつものガイドのファイルが混ざらないようにするためです)、そこでこのコマンドを実行します。ファイル名は自分のものに置き換えてください。クイックスタートの `iris.csv` で私たちが学習したモデルでは次のとおりです。

```sh
unzip fione-serving-species-model-2026-11-28-05-57-5.zip -d fione-serving-species-model-2026-11-28-05-57-5
cd fione-serving-species-model-2026-11-28-05-57-5
docker run --rm -p 8081:8080 -e FIONE_SERVING_API_KEY -v "$PWD/model:/model:ro" ghcr.io/codelibs/fione-serving:snapshot
```

別のターミナルで、サーバーが動いていることを確かめ、モデルが求める列を調べ、予測したい行を送ります。このアヤメのモデルでは次のようになります。

```sh
curl -s -o /dev/null -w '%{http_code}\n' localhost:8081/ping
```

```text
200
```

```sh
curl -s localhost:8081/model
```

```json
{"names":["sepal length (cm)","sepal width (cm)","petal length (cm)","petal width (cm)","species"],
 "domains":[null,null,null,null,["setosa","versicolor","virginica"]],
 "responseColumn":"species","category":"Multinomial","nclasses":3,"nfeatures":4, ...}
```

```sh
curl -s -X POST localhost:8081/invocations -H 'Content-Type: application/json' -d '{"instances":[{"sepal length (cm)":5.1,"sepal width (cm)":3.5,"petal length (cm)":1.4,"petal width (cm)":0.2},{"sepal length (cm)":6.3,"sepal width (cm)":3.3,"petal length (cm)":6.0,"petal width (cm)":2.5}]}'
```

```json
{"predictions":[
  {"label":"setosa","index":0,"class_probabilities":[0.9994453764261167,0.0005546235738832667,1.4460925166096807e-18]},
  {"label":"virginica","index":2,"class_probabilities":[1.3214517158026447e-11,3.7432707265099512e-06,0.9999962567160591]}]}
```

`GET /model` は入力する列(`names`。最後が予測する列)とクラスを返します。完全な応答にある `instance` は、リクエストする行のひな形です。`POST /invocations` は行ごとに 1 つの予測を順に返します。分類では `label`、その `index`、`class_probabilities`、回帰では `value` です。回帰のモデルに[予測の幅](/ja/guide/automl#prediction-range)があれば、下限の `lower` と上限の `upper` も返ります。学習した行と様子が違う行には、[`warnings`](/ja/docs/serving#warnings) も付きます。サーバーを止めるには Ctrl+C を押します。

この API は、`docker run` の前に `export FIONE_SERVING_API_KEY` しない限りキーを求めません([API キー](/ja/docs/serving#api-key)を参照)。キーを設定した場合は、ガイドの `/model` と `/invocations` への `curl` に `-H "Authorization: Bearer $FIONE_SERVING_API_KEY"` を足してください。`-p 8081:8080` ではこのマシンのすべてのネットワークインターフェースに公開されます。このマシンだけで使うなら `-p 127.0.0.1:8081:8080` にしてください。すべてのエンドポイント、エラーの応答、列ごとの寄与、上限については [Fione Serving](/ja/docs/serving) をご覧ください。

## データとライセンス

- ガイドでは、オープンなライセンスで公開されているデータセットを使います。データセットは各自が元の配布元からダウンロードします。このサイトのページはデータファイルを複製しません。
- 各ガイドには、配布元、ライセンス、帰属表示と、変更した点(形式の変換や除いた列など)を書いています。ページに載せるのは、列名、数行のデータ、スクリーンショット、私たちの実行の結果です。
- ライセンスの条件は変わることがあります。データを使う前に、特に商用利用では、配布元のページでライセンスを確認してください。ガイドは法的な助言ではありません。

## ユースケース

やさしいものから順に並べています。

| ユースケース | データ | 予測の種類 | 内容 |
|---|---|---|---|
| [EC サイトの購入予測](/ja/guide/practical/ecommerce-purchase) | UCI Online Shoppers Purchasing Intention | 分類 | 一通りの流れを順に |
| [通信サービスの解約予測](/ja/guide/practical/telecom-churn) | UCI Iranian Churn | 分類 | 重複した行を含む小さなデータ |
| [支払い遅延のリスク](/ja/guide/practical/credit-default) | UCI Default of Credit Card Clients | 分類 | Excel ファイルを CSV にする、ID の列 |
| [営業電話の優先順位](/ja/guide/practical/bank-marketing) | UCI Bank Marketing | 分類 | 電話の後にしかわからない列(`duration`)を除く |
| [設備の故障予測](/ja/guide/practical/predictive-maintenance) | UCI AI4I 2020 Predictive Maintenance | 分類 | 答えを教えてしまう列、まれな故障 |
| [カード不正利用の検知](/ja/guide/practical/fraud-detection) | ULB Credit Card Fraud | 分類 | ごくまれな陽性、コストからしきい値を決める |
| [レンタル需要の予測](/ja/guide/practical/bike-demand) | UCI Bike Sharing | 回帰 | 時間順の行、足すと答えになる列 |
| [家電の消費電力(応用)](/ja/guide/practical/energy-consumption) | UCI Appliances Energy Prediction | 回帰 | 時間順の検証、ランダムな列 |
| [不動産の取引価格](/ja/guide/practical/real-estate-price) | 国土交通省 不動産情報ライブラリ(取引価格情報) | 回帰 | Shift_JIS の日本語 CSV、桁外れの価格 1 件、価格の対数での学習 |
| [エリアマーケティング](/ja/guide/practical/area-marketing) | 統計センター SSDSE-A(市区町村) | 回帰 | 3 行の見出し、人口あたりの目的値、答えを含む数の列を除く |
| [メッセージの振り分けとスパム判定](/ja/guide/practical/inquiry-classification) | UCI SMS Spam Collection | 分類 | テキストの列、タブ区切りファイルの引用符、繰り返し出てくるメッセージ |

Claude や Codex などの AI ツールから、同じ Fione で学習や予測をさせるには、[MCP で AI ツールから AutoML を一通り実行する](/ja/guide/mcp) をご覧ください。
