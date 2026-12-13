---
title: Python クライアント fione-sdk
description: Python クライアント fione-sdk で、ノートブックやスクリプトから Fione を操作します。インストール、API トークンの設定、学習、ジョブの待機、予測、モジュールの実行を説明します。
---

# Python クライアント `fione-sdk`

`fione-sdk` は、Fione API 用の小さな Python クライアントです。ノートブックやスクリプトから、データセットのアップロード、AutoML による学習、リーダーボードの取得、予測、[Python モジュール](/ja/guide/python-modules)の実行ができます。データは pandas の DataFrame で受け渡します。Python 3.12 以上が必要です。

[API トークン](/ja/guide/users-sharing)を使って [REST API](/ja/docs/rest-api) と通信するので、トークンの持ち主ができることだけが実行でき、それ以上のことはできません。

## インストール

クライアントは Fione リポジトリの `sdk/` フォルダーにあります。クローンからインストールします。

```sh
git clone https://github.com/codelibs/fione.git
pip install ./fione/sdk
```

依存する `httpx` と `pandas` は pip が一緒にインストールします。

## 設定

**アカウント**画面で API トークンを作成し（[ユーザー・ロール・共有](/ja/guide/users-sharing)を参照）、サーバーのアドレスとトークンをクライアントに渡します。`Client()` は 2 つの環境変数を読みます。

| 変数 | 内容 |
|---|---|
| `FIONE_URL` | Fione サーバーのアドレス。例: `http://localhost:8080` |
| `FIONE_TOKEN` | API トークン |

```sh
export FIONE_URL=http://localhost:8080
export FIONE_TOKEN=<your-token>
```

同じ 2 つの値は、`Client(url=..., token=...)` のように引数でも渡せます。そのほかのオプションは次の 2 つです。

- `timeout=` はリクエストのタイムアウト（秒）です。初期値は 60 です。
- `http=` には、クライアント自身のものの代わりに使う `httpx.Client` を渡します。このとき `url` と `timeout` は無視され、トークンはその `httpx.Client` の送信先に送られます。

トークンやアドレスがないと、`Client()` はコード `config` の `FioneError` を送出します。共有するコードにトークンを書かず、環境変数やシークレット管理から読み込んでください。

## 例

```python
import pandas as pd
from fione_sdk import Client

fione = Client()
project = fione.create_project("demo")
dataset = fione.upload(project["id"], pd.read_csv("train.csv"), "train")
print(fione.profile(project["id"], dataset["id"]))
frame = fione.read(project["id"], dataset["id"])
```

`create_project` と `upload` は、API が返す内容を辞書として返します。プロジェクトの `id` は `demo-1a2b3c` のような文字列、データセットの `id` は数値です。`upload` には DataFrame か、そのまま送るファイルのパス (CSV、JSON、Excel、Parquet。gzip 圧縮の有無は問いません。または[文書や画像の ZIP](/ja/guide/zip-uploads)で、この場合は応答の `skipped` に読まなかったファイルの件数が理由ごとに入ります) を渡します。画像の ZIP では、`upload` は読み込みのジョブを待ち、失敗すると `JobFailed` を送出します。4 番目の引数でデータセットの `type` を指定できます。`"train"`（初期値）、`"test"`、`"predict"` のどれかです。

## 学習・待機・予測

`train` は AutoML の学習をキューに入れ、`Job` を返します。`wait` はジョブが終わるまで待ちます。

```python
job = fione.train(project["id"], dataset["id"], "species", max_runtime_secs=300)
for event in job.events(follow=True):  # ジョブが終わるまで進捗を受け取る
    print(event["type"], event["data"])
job.wait()
model_id = job.result["model_id"]
print(fione.leaderboard(model_id))  # AutoML が試したモデルが 1 行ずつ
print(fione.models(project["id"]))  # プロジェクトのモデルが 1 行ずつ

new_rows = pd.read_csv("new_rows.csv")  # 同じ入力列。"species" は含めない
predictions = fione.predict(project["id"], model_id, new_rows)  # "predict" 列つき
```

`train(project_id, dataset_id, target, *, name=None, extra_dataset_ids=None, **config)` は、予測する列と、そのほかの学習オプションをキーワード引数で受け取ります。データセットは `train` タイプである必要があります。`extra_dataset_ids` には、学習だけに使い、検証には使わない、プロジェクトのほかの `train` データセットを指定します([追加の学習データ](/ja/guide/automl#extra-training-data)を参照)。オプションは次のとおりです。

| オプション | 初期値 | 意味 |
|---|---|---|
| `task` | `"auto"` | `"auto"`、`"classification"`、`"regression"` のどれか。 |
| `max_runtime_secs` | `3600` | この時間で学習を止め、それまでの最良のモデルを残します。 |
| `max_runtime_secs_per_model` | なし | 1 つのモデルの学習時間の上限。 |
| `max_models` | なし | この数のモデルを試したら止めます。 |
| `nfolds` | `5` | 交差検証の分割数（2 以上）。 |
| `cv_repeats` | 行数による | 別のシードで分割をやり直す回数（1〜10）。既定では 2,000 行までは 3、5,000 行までは 2、それ以上は 1。 |
| `cv_group_column` | なし | この列の値が同じ行は同じ分割に入ります（顧客ごとに複数行がある場合など）。 |
| `time_column` | なし | 時間の先を検証します。この数値または日付の列で並べた行をいくつかに区切り、各分割は予測する部分より前の部分から学習します。 |
| `time_window` | なし | `time_column` と一緒に使います。時間の列のこの長さ（日付なら日数）の最後の `nfolds` 個の窓で検証し、各分割は窓より前の全行から学習します。0 より大きい数です。 |
| `seed` | `0` | 同じ値なら同じ分割と探索になります。 |
| `balance_classes` | `False` | 少数のクラスに大きな重みを付けて学習します。 |
| `calibrate_probabilities` | `True` | 分類で、対数損失が下がる場合に、確率を 1 つの温度で調整します([確率の較正](/ja/guide/automl#calibrated-probabilities)を参照)。 |
| `decision` | `"argmax"` | `"argmax"`、`"balanced"`（クラスの大きさで調整。`balance_classes` とは併用できません）、`"tuned"`（判定のしきい値を `sort_metric` に合わせます。2 クラス、または順序のあるクラスで `qwk` のとき）、`"cost"`（コストが最小になるしきい値。2 クラス）。回帰では無視されます。 |
| `cost_miss`、`cost_false_alarm` | なし | `decision="cost"` のときだけ使い、そのときはどちらも必須です。後ろに並ぶクラスの行を別のクラスと予測したときのコストと、その逆のコスト（0 より大きく 1e12 以下、同じ単位）。 |
| `target_transform` | `"none"` | `"none"`、`"log1p"`、`"auto"`（時間の半分ずつで両方を探索します）のどれか（回帰のみ。分類では無視されます）。 |
| `base_column` | なし | 目的変数からこの数値の列を引いた差を学習し、予測に足し戻します（回帰のみ。[列との差の学習](/ja/guide/automl#base-column)を参照）。 |
| `quantile` | なし | 回帰の目的変数の平均ではなく、この分位点（0 と 1 の間）を pinball 損失で学習します。 |
| `event_column` | なし | 生存時間：目的変数は途中で打ち切られうる時間で、この 0/1 の列はその時点でイベントが起きたかを示します。モデルは `concordance` で順位付けされます。`quantile` や `target_transform` とは併用できません。 |
| `feature_engineering` | `True` | 明らかに効果のある派生特徴量を追加します。 |
| `stopping_rounds`、`stopping_metric`、`stopping_tolerance` | `10`、`"auto"`、`0.001` | モデルの種類ごとの早期停止。 |
| `sort_metric` | `"auto"` | リーダーボードの順位付けに使うスコア（後述）。 |
| `keep_cv_predictions`、`keep_cv_models`、`keep_cv_fold_assignment` | `False` | 交差検証の結果を残します（モデルを残すとモデルファイルがかなり大きくなります）。 |
| `ignored_columns` | `[]` | 入力として使わない列。 |
| `extra_weight` | `1` | 学習での `extra_dataset_ids` の行の重み（0 より大きく 1e6 以下）。スコアに重みは付けません。 |
| `embedding_backend`、`embedding_model`、`embedding_layer`、`embedding_max_length`、`embedding_extra` | なし、`""`、`0.667`、`384`、`[]` | TextEmbedding のモデル種類が使う、テキストの列の言語モデルによるベクトル。[言語モデルによるテキストのベクトル](/ja/guide/automl#text-embedding)を参照してください。 |

学習は ID の列を自分では外しません(外すのは空の列と値が 1 種類の列だけです)。自分で書いた設定では、たとえば行番号も、ほかの数値と同じく入力になります。ID のような列は `ignored_columns` に書くか、それを除いた設定から列を取ってください。学習の設定のページはそれらのチェックを外し、MCP のツール `propose_training_config`([MCP](/ja/docs/mcp#proposals)を参照)は、それらを 200 列まで `ignored_columns` に入れます。

`sort_metric` と `stopping_metric` に指定できるのは、`auto`、または `logloss`、`auc`、`aucpr`、`accuracy`、`balanced_accuracy`、`f1`、`macro_f1`、`precision`、`recall`、`mcc`、`kappa`、`qwk`、`rounded_qwk`、`brier`、`balanced_logloss`、`top3_accuracy`、`map3`、`gini`、`normalized_gini`、`lift_top_group`、`misclassification`、`mean_per_class_error`、`rmse`、`mse`、`mae`、`medae`、`r2`、`rmsle`、`mape`、`rmspe`、`smape`、`explained_variance`、`pearson`、`spearman`、`poisson`、`pinball`（`quantile` と併用）、`concordance`（`event_column` と併用）のうちタスクに合うものです。設定と指標の説明は [AutoML 画面](/ja/guide/automl#training-settings)にあります。

Web アプリの学習画面にも同じ設定があります（[AutoML 画面](/ja/guide/automl)を参照）。エンジンが受け付けない設定（未知のオプション、欠損のある、または値が 1 種類しかない目的列など）は、HTTP ステータス 422 の `FioneError` になり、ジョブはキューに入りません。

### ジョブ

時間のかかる処理（学習、バッチ予測、モジュール）はすべてサーバー上のジョブです。`Job` には次のものがあります。

- `job.id`、`job.data`（最後に取得したジョブ）、`job.data` から読み取る `job.status`（`queued`、`running`、`done`、`failed`、`cancelled`）と `job.result`。
- `job.data` を更新する `job.refresh()` と `job.cancel()`。終了済みのジョブをキャンセルすると `FioneError`（409）になります。`fione.job(job_id)` で、あとからジョブを取得し直せます。
- `job.events(after=0, follow=False)`。ジョブのイベントを古いものから、`id`、`type`、`ts`、`data` を持つ辞書として返します。`follow=True` にすると、ジョブが終わるまで新しいイベントを待ちます。
- `job.wait(timeout=None, poll=1.0, max_poll=10.0)`。ポーリング間隔は `poll` 秒から始まり、`max_poll` まで倍々に増えます。ジョブが `done` になるとそのジョブを返します。ジョブが失敗またはキャンセルされると `fione_sdk.JobFailed`（`FioneError` の一種）を送出します。`code` は `"failed"` か `"cancelled"`、`message` はジョブのメッセージ、`job` はそのジョブ、`status` は 0（HTTP 応答がないため）です。`timeout` 秒たつと `TimeoutError` を送出し、ジョブは動き続けます。**待機を中断する（ノートブックで Ctrl-C を押す）と、ジョブはキャンセルされます。**

### 予測

`predict(project_id, model_id, df, *, include_columns=None, timeout=None)` は、DataFrame を一時的なデータセットとしてアップロードし、サーバー上で予測し、結果を行の順序どおりに読み戻して、一時的なデータセットを削除します。予測が失敗したりタイムアウトしたりしたときも、アップロードしたデータセットは削除されます。`timeout` 秒後には、バッチ予測のジョブをキャンセルして `TimeoutError` を送出します。ジョブが失敗したときは `JobFailed` を送出します。プロジェクトへの書き込み権限が必要です。`model_id` には `"production"` などの名前も指定できます。

結果には、予測値またはクラスを表す `predict` 列があり、分類ではクラスごとの確率を表す `p_<クラス名>` 列も付きます。数値の予測には[幅](/ja/guide/automl#prediction-range)の `predict_lower` と `predict_upper` が付くこともあります。既定では入力列が続きます。一部だけを含めたいときは `include_columns=[...]` を渡します。結果のデータセット（名前は `predict_sdk_predict_<8 文字>`）はプロジェクトに残るので、プロジェクトのデータセットからあとで見つけられます。不要になったものは削除してください。

## データセットとモデル

| 呼び出し | 戻り値 |
|---|---|
| `projects()`、`project(project_id)`、`create_project(name)` | 見られるプロジェクト一覧、1 つのプロジェクト、新しいプロジェクト（辞書）。 |
| `datasets(project_id)`、`dataset(project_id, dataset_id)` | プロジェクトのデータセット一覧、または列のスキーマ付きの 1 つのデータセット。 |
| `upload(project_id, data, name, type="train")` | 新しいデータセット。 |
| `read(project_id, dataset_id)` | データセットの DataFrame。 |
| `preview(project_id, dataset_id, rows=50)` | 先頭の行（最大 200）を `{"columns": ..., "rows": ...}` の形で。 |
| `profile(project_id, dataset_id)`、`column_profile(project_id, dataset_id, column)` | データセットの統計量・ヒストグラム・相関、または 1 列のプロファイル。 |
| `delete_dataset(project_id, dataset_id)` | なし。 |
| `models(project_id)` | プロジェクトのモデルが 1 行ずつ入った DataFrame。 |
| `model(model_id)` | 指標、設定、リーダーボード、変数の重要度を含む 1 つのモデル。 |
| `leaderboard(model_id)` | AutoML が試したモデルが良い順に 1 行ずつ入った DataFrame。 |
| `retrain(model_id, dataset_id, name=None)` | モデルと同じ設定で別の `train` データセットを学習する `Job`。 |
| `update_model(model_id, name=None, description=None)` | 名前や説明を変えたモデル。 |
| `set_model_alias(project_id, name, model_id)`、`model_aliases(project_id)` | `production` などの名前をモデルに付けた結果(`previous_model_id` 付き)、またはプロジェクトの名前の一覧。 |
| `revert_model_alias(project_id, name)`、`delete_model_alias(project_id, name)` | 直前のモデルに戻した名前、またはなし。 |
| `tokens()` | 自分の API トークン。`scopes`、`expires_at`、`last_used_at` があり、トークン本体は含みません。 |
| `create_token(name, *, scopes=None, expires_at=None)` | 新しいトークン。`token` はここでだけ表示されます。`scopes` には `write` と `train` を指定します（`read` は常に付きます）。`expires_at` はタイムゾーン付きの `datetime` です。 |

## モジュール

`modules()` は、サーバーが実行できるモジュールの一覧を返します。`run_module` はデータセットに対するモジュールをキューに入れ、`Job` を返します。モジュールはノートブックではなくサーバー上で動くので、手元に追加のパッケージは必要ありません。

```python
job = fione.run_module(project["id"], "sort", dataset["id"], {"column": "age"})
job.wait()
sorted_frame = fione.read(project["id"], job.result["dataset_id"])
```

`run_module(project_id, module_id, dataset_id, params=None, *, name=None)` は、モジュールのパラメーターを辞書で受け取り、必要なら新しいデータセットの名前も指定できます。組み込みモジュールと独自モジュールの書き方は [Python モジュール](/ja/guide/python-modules)を参照してください。

## エラーと制限

- 2xx 以外の応答は `fione_sdk.FioneError` になり、HTTP の `status`、API のエラー `code`、`message` を持ちます。たとえば、見られないプロジェクトを指定すると `FioneError: project not found (not_found, HTTP 404)` になります。
- リダイレクトもエラーです。たいていは `FIONE_URL` を `https` のアドレスにすべきという意味です。クライアントはリダイレクトを決して辿らないので、トークンがほかのアドレスに送られることはありません。
- 通信エラー（`httpx.ConnectError`、タイムアウト）はラップされず、そのまま送出されます。
- データフレームは CSV で受け渡すため、データ型は完全には往復しません。`read` は型を推測し直します（たとえば日付は文字列で返ります）。

```python
from fione_sdk import Client, FioneError, JobFailed

fione = Client()
try:
    fione.train(project_id, dataset_id, "species", max_runtime_secs=120).wait()
except JobFailed as e:
    print(e.code, e.message)  # "failed" か "cancelled" と、ジョブのメッセージ
except FioneError as e:
    print(e.status, e.code, e.message)
```

これらの呼び出しの元になっているエンドポイントや、Python を使わずに API を呼ぶ方法は、[REST API](/ja/docs/rest-api)を参照してください。
