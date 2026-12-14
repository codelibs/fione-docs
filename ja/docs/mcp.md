---
title: "MCP: AI ツール向けのエンドポイント"
description: "Claude Code や Codex などの AI ツールが使う Fione の MCP エンドポイント: オンとオフの切り替え、API トークン、ジョブを始めるツール、アップロードと予測。"
---

# MCP

Fione は MCP クライアント (Claude Code や Codex などの AI ツール、MCP に対応したエディター) にツールを提供します。読み取り専用のツールと、プロジェクトの作成、データセットのアップロード、ジョブの開始、予測を行うツールです ([MCP クライアントからジョブを開始する](#starting-jobs-from-an-mcp-client)を参照)。何を呼ぶかはクライアント自身の言語モデルが決めます。ツールは、提案する学習設定や Join の設定も含めて Fione 自身の計算なので、MCP には Fione 側の言語モデルは要らず、[アシスタント](/ja/docs/assistant)がオフでも動きます。想定している使い方は [MCP で AI ツールから AutoML を一通り実行する](/ja/guide/mcp)にあります。

エンドポイントは Fione 自身のポートの `/mcp` で、たとえば `http://127.0.0.1:8080/mcp` です。Streamable HTTP (POST 上の JSON-RPC、プロトコルバージョン 2025-03-26、2025-06-18、2025-11-25) で、セッションは持ちません。POST だけに JSON で応答し (イベントストリームとバッチはありません)、リクエストの本文は最大 1 MiB です。

## オンとオフ {#on-and-off}

MCP は**既定でオン**で、変更を行うツールも使えます。トークンがなければ何も答えません。トークンは、各自が自分で作る API トークンか、クライアントの利用者が [OAuth でサインイン](#connecting-with-oauth)してクライアントが受け取るトークンです。権限が REST API での持ち主を超えることはなく、[スコープと期限](#token-scopes)でさらに絞れます。

管理者は**システムの状態**ページの **MCP** カードで、MCP 全体、または変更を行うツールだけをオフにし、またオンに戻せます。項目は**プロジェクト・データセット・モデルの読み取り**と**プロジェクトの作成・データセットの追加・ジョブの開始**です。変更は次の呼び出しから効き、発行済みのアップロード URL にも及びます。上限はサーバーの設定で決まります。`FIONE_MCP_ENABLED=false` なら MCP は、`FIONE_MCP_WRITE_ENABLED=false` なら変更を行うツールは、システムの状態ページの表示にかかわらずオフのままです (Compose では `docker/.env`。[設定リファレンス](/ja/docs/configuration)を参照)。そのときカードには、どの設定でオフになっているかが表示されます。MCP がオフのとき、`/mcp` は 404 を返します。

## クライアントをつなぐ {#connecting-a-client}

クライアントは、ここで説明する API トークンで接続するか、利用者が[サインイン](#connecting-with-oauth)して接続します。

1. **アカウント**ページで API トークンを作成します。
2. クライアントに URL と `Authorization: Bearer <your-token>` ヘッダーを設定します。多くのクライアントは次のような設定を受け付けます。

   ```json
   {"mcpServers": {"fione": {"type": "http", "url": "http://127.0.0.1:8080/mcp",
                             "headers": {"Authorization": "Bearer <your-token>"}}}}
   ```

クライアントはトークンの持ち主として動作し、その人が読めるプロジェクトを見られます。プロジェクト、データセット、モデルの一覧と、その説明、結果、説明を読めるほか、提案された学習設定や Join の設定を受け取れます (保存はされません)。変更を行うツールがオフのときは、何かを開始したり変更したりはできません。読み取りツールが値の例を返すことはありません。セッション Cookie は拒否されます。トークンはあなたとして動作するので、秘密にしてください。

- リバースプロキシの背後では、ネットワーク外の MCP クライアントを許可しないなら `/mcp` をブロックしてください。Compose の構成は Fione を `127.0.0.1` にだけ公開します。
- ブラウザからのリクエスト (`Origin` ヘッダー付き) は、`localhost`、`127.0.0.1`、`[::1]` (ポートは問いません) または `FIONE_PUBLIC_URL` のオリジンからのものだけ受け付けます。ブラウザ上のクライアントが別のアドレスで Fione に接続するときは、これを設定してください。
- 同時に処理される MCP リクエストは最大 2 つです (`initialize` やツール一覧を含むすべてのリクエストが数えられます)。ほかのリクエストは最大 15 秒待ち、その後「busy」と返されます。

Claude Code や Codex にも、同じ URL とトークンを渡します。

```sh
claude mcp add --transport http fione http://127.0.0.1:8080/mcp \
  --header "Authorization: Bearer <your-token>"

# Codex はトークンを環境変数から読みます
export FIONE_TOKEN=<your-token>
codex mcp add fione --url http://127.0.0.1:8080/mcp --bearer-token-env-var FIONE_TOKEN
```

## OAuth で接続する {#connecting-with-oauth}

OAuth では、クライアントにはアドレスだけを設定します。接続する人がブラウザーで Fione にサインインして許可するので、トークンを手でコピーする必要はありません。

1. `FIONE_PUBLIC_URL` に、利用者とクライアントが使うアドレスを設定して Fione を再起動します。`https` のアドレス（例: `https://fione.example.com`）にしてください。平文の `http` は、同じマシンのクライアント向けの `localhost` と `127.0.0.1` でだけ使えます（Compose では `docker/.env` に `FIONE_PUBLIC_URL=http://127.0.0.1:8080`）。この設定がないときや、ほかの `http` アドレスのときは、OAuth は使えません。
2. クライアントに URL `<FIONE_PUBLIC_URL>/mcp` を、ヘッダーなしで設定します。アドレスはそのまま使ってください（`localhost` と `127.0.0.1` は別のアドレスです）。**アカウント**ページに表示されます。
3. クライアントがブラウザーを開きます。サインインし、プログラムが名乗る名前と戻り先のアドレスを確認し、許可する操作を選んで、**アクセスを許可**を押します。

Claude Code では、ヘッダーなしでサーバーを追加してサインインします。

```sh
claude mcp add --transport http fione https://fione.example.com/mcp
claude mcp login fione
```

Codex では、トークンなしで `~/.codex/config.toml` にサーバーを追加し、`codex mcp login fione` でサインインします。

```toml
[mcp_servers.fione]
url = "https://fione.example.com/mcp"
```

ブラウザーがないマシンでは、どちらの `login` コマンドにも `--no-browser` を指定します。

**プログラムに許可する操作**では、**データの変更**と**学習**を外せます。**読み取り**は常に許可され、ロールで許される以上は誰も許可できません。Fione はプログラムの名前を確認できないので、自分で接続を始めた直後の場合にだけ許可してください。**アカウント**ページには接続したクライアントが一覧表示され、そこで切断できます。パスワードの変更や再設定をすると、そのユーザーのすべてのクライアントが切断されます（API トークンは使えるままです）。ユーザーを削除しても同じです。30 日間使われない接続は終了します。

この方法でクライアントが受け取るトークンは `/mcp` でだけ使え、REST API や Web ページでは使えません。

クライアントを作る人向けの情報です。

| | |
|---|---|
| Protected resource metadata (RFC 9728) | `/.well-known/oauth-protected-resource/mcp`（`/mcp` なしでも可）。`/mcp` の 401 の `WWW-Authenticate` が示します |
| Authorization server metadata (RFC 8414) | `/.well-known/oauth-authorization-server` |
| 登録 (RFC 7591) | `/oauth/register`。公開クライアントだけ（`token_endpoint_auth_method` は `none`）。リダイレクト URI は 5 個まで、`https`、または `localhost`・`127.0.0.1`・`[::1]` の `http` |
| 認可 | `/oauth/authorize`: 認可コードと PKCE（`S256`）。リダイレクト URI は完全一致（ループバックの `http` はポートだけ違ってもかまいません） |
| トークン | `/oauth/token`: コードは 2 分間で 1 回だけ、アクセストークンは 1 時間、リフレッシュトークンは 30 日間で 1 回だけ使え、次のトークンを返します |
| Resource (RFC 8707) | `<FIONE_PUBLIC_URL>/mcp`。指定がない場合もこれとみなします |
| スコープ | `read`、`write`、`train`。`scope` を指定しないと 3 つすべてを要求します |

コードやリフレッシュトークンをもう一度使うと、接続全体が終了します。登録して一度も許可されないクライアントは 1 日で削除され、1 つのアドレスから登録できるのは 1 時間に 20 クライアントまでです。

## トークンのスコープと期限 {#token-scopes}

API トークンやサインインには[スコープ](/ja/guide/users-sharing#token-scopes)があります。`read`（常にあります）、`write`（データの変更）、`train`（学習の開始。`train_and_predict` には `write` も必要）です。MCP では、クライアントにはトークンで呼べるツールだけが一覧され、それ以外の呼び出しは拒否されます。API トークンには有効期限も付けられ、過ぎると拒否されます。トークンの期限切れや無効化の前にクライアントが受け取った一度だけの URL は、URL の有効期間の間は使えます。

## 読み取りのツール {#reading-tools}

どのクライアントも、変更を行うツールがオフのときも含めて、次の 14 のツールを使えます。プロジェクトの読み取り権限が必要で、何も変更しません。

| ツール | できること |
|---|---|
| `list_projects` | ユーザーが読めるプロジェクトと、それぞれのデータセットとモデルの数。 |
| `list_datasets` | プロジェクトのデータセット (ID、名前、タイプ、大きさ)。 |
| `describe_dataset` | データセットの列 (種類、空の割合、統計量)、強い相関と、`target` を指定したときは答えを漏らすおそれのある列。 |
| `get_column_stats` | 1 つの列の統計量。 |
| `find_table_links` | プロジェクトの中で結合できるデータセット (名前が関係し、値がほぼ同じ列)。結合はしません。 |
| `propose_join`、`propose_first_join` | 土台のデータセットへのデータセットの Join、または予測する列のための最初の Join ([提案](#proposals)を参照)。何も開始しません。 |
| `propose_training_config` | データセットと予測する列の学習設定 ([提案](#proposals)を参照)。何も開始しません。 |
| `list_models` | プロジェクトの学習済みモデル (新しい順)。 |
| `get_leaderboard` | モデルのリーダーボード、指標、タスク。 |
| `get_feature_importance` | モデルの重要な入力。学習時に記録したもの (`gain`) か、説明のジョブで求めたもの (`contributions`)。 |
| `get_model_diagnostics` | モデルの交差検証の予測から求めた診断 (混同行列とクラスごとのスコア、ROC 曲線と適合率・再現率曲線と較正、または残差)。 |
| `get_partial_dependence` | 1 つの入力によってモデルの予測の平均がどう変わるか (説明のジョブが保存したもの)。 |
| `get_training_events` | ジョブの最新の進み具合のイベント。 |

## MCP クライアントからジョブを開始する {#starting-jobs-from-an-mcp-client}

変更を行うツールがオンのとき、クライアントは、トークンのユーザーとして次のツールも使えます。`create_project` (と `project_id` を指定しない `train_and_predict`) は編集者または管理者のロールが必要です。`train_and_predict`、`upload_dataset`、`create_upload_url`、`import_from_database`、`start_training`、`start_batch_predict`、`run_module`、`cancel_job` はプロジェクトへの書き込み権限が必要です (REST API と同じく、管理者、またはロールが閲覧者でないそのプロジェクトの所有者・編集者)。`list_modules` はどのトークンでも使えます。ほかは読み取り権限だけで使えます。プロジェクトに属さないジョブを読んだり取り消したりできるのは管理者だけです。

| ツール | できること |
|---|---|
| `train_and_predict` | 学習用のファイルと予測するファイルを送り、学習して、予測を保存するシェルのコマンドを 1 つ返します ([1 つのコマンドで学習して予測する](#train-and-predict)を参照)。 |
| `create_project` | ユーザーが所有するプロジェクトを作り、`project_id` を返します。 |
| `upload_dataset` | `csv_text` にインラインで送った CSV の文章、または JSON Lines (1 行にオブジェクト 1 つ) (UTF-8 で 512 KiB まで) から、データセット (タイプ `train`、`test`、`predict`) を追加します。 |
| `create_upload_url` | `FIONE_MAX_UPLOAD_BYTES` までの大きさ (展開後の大きさで数えます) の CSV、JSON (オブジェクトの配列か JSON Lines)、Excel (`.xlsx`)、Parquet のファイル (JSON の配列は 200 MiB まで)、または[文書の ZIP](/ja/guide/zip-uploads)（画像の ZIP は Web 画面か REST API で送ります）を送るための、一度だけ使える URL を返します。gzip で圧縮したままでも送れます。 |
| `import_from_database` | [接続](/ja/guide/database-import)のデータベースへの `SELECT` 文 1 つからデータセットを作るジョブを積みます。`connection` を指定しないと、プロジェクトで使える接続名を返します。終了したジョブの結果に `dataset_id` があります。失敗したときのデータベースのメッセージは、ジョブのメッセージが MCP では送られないので、ジョブのページで確認します。 |
| `start_training`、`start_batch_predict`、`run_module` | ジョブを積み、`job_id` を返します。`start_training` は `project_id`、`dataset_id`、`config` (`target` を含む学習設定)、任意の `name` と、任意の `extra_dataset_ids` (学習だけに使う、プロジェクトのほかの学習データ。[追加の学習データ](/ja/guide/automl#extra-training-data)を参照) を受け取ります。 |
| `list_modules` | Python モジュールを、種類とパラメーターとともに一覧します。 |
| `get_job`、`wait_for_job`、`list_jobs` | ジョブの状態と、終了後はその結果 (学習の `model_id`、バッチ予測の `dataset_id`) を返します。`list_jobs` は新しい順に 50 件で、`project_id` と `status` (`queued`、`running`、`done`、`failed`、`cancelled`) で絞り込めます。 |
| `cancel_job` | 待機中または実行中のジョブをキャンセルします。 |
| `predict` | 1 行から 1000 行を、オブジェクトで受け取ってすぐに予測します。数値の予測には[幅](/ja/guide/automl#prediction-range) `predict_lower`〜`predict_upper` が付くことがあります。 学習した行と様子が違う行には `warnings` (`{"column", "problem"}` のリスト) も付きます。`problem` は `unseen_value` か `outside_range` です ([警告](/ja/docs/serving#warnings)を参照)。 |
| `search_inputs` | モデルの予測が高くなる、低くなる、ある値に近づく入力を探します ([入力を探す](#search-inputs)を参照)。 |
| `get_predictions` | 終わったバッチ予測の結果を、ページ単位で読みます (既定 100 行、最大 1000 行)。 |

どのツールも何も削除しません。`predict`、`search_inputs`、`get_predictions` は読み取り権限だけで使えます。`predict` と `get_predictions` は予測したラベルと `p_<class>` のクラス名を返し、`search_inputs` は値を変えることを許した列について、見つけた値を返します。Fione は人に確認できないので、確認はクライアント側の承認だけです。クライアントが承認を求めるように、`create_project`、`upload_dataset`、`create_upload_url`、`start_training`、`start_batch_predict`、`run_module`、`cancel_job`、`predict`、`search_inputs`、`import_from_database`、`train_and_predict` には「変更を行う」と印が付いています。ほかは読み取り専用の印です。学習を始めさせたくないクライアントには `train` スコープのないトークンを、何も変更させたくないクライアントには `read` だけのトークンを使ってください。

**ジョブを待つ。** `wait_for_job` は最長 `timeout_secs` (既定 10、最大 15) 秒待ち、ジョブが終わったかどうかを `done` で返します。`done` が false の間は、もう一度呼びます。待っている呼び出しは MCP の 2 つの枠の 1 つを使うので、待ちは短くしてあります。ジョブの `message` は MCP では送られません。`null` になり、ジョブにメッセージがあるときは `message_hidden` が `true` になります。何が起きたかは、状態と `get_training_events` でわかります (MCP では、イベントの種類、モデルの種類、例外の型は残りますが、メッセージの文面は除かれます)。

**データセットをアップロードする。** `upload_dataset` は小さなファイル向けです。大きなファイルでは、シェルのあるクライアントが `create_upload_url` を呼び、返された `example` のコマンド `curl -T file.csv '<url>'` (生のファイルを HTTP の PUT で送ります。認証は不要なので URL は秘密にします) でファイルを送ります。URL は 15 分間、アップロードが 1 回成功するまで有効です。失敗したアップロード (読み込めないファイル、上限を超えたファイル) では使い切られません。URL は、`FIONE_PUBLIC_URL` を設定していればその値で、なければリクエストのアドレスで始まります。リバースプロキシの背後では、公開用の URL になるように `FIONE_PUBLIC_URL` を設定してください。URL にはトークンが含まれます。Fione 自身のログとアクセスログでは伏せられますが、プロキシのアクセスログには記録されるので、`/api/v1/uploads/` と `/api/v1/runs/` で始まるパスはそこで伏せてください。

**バッチ予測で気づいたこと。** バッチ予測のジョブでは、予測する行が学習の行と異なる場合、`get_job` と `wait_for_job` が `notices` を返します。`columns_emptier`（学習では値があったのに、ほとんど空の列）、`inputs_outside`（学習の範囲外の数値）、`categories_unseen`（学習になかった値）、`rows_shifted`（分類器が学習の行と見分けられる。`auc` 付き）です。列の名前と、ある場合は行の割合を示し、値は出しません。結果のページにも同じ内容が出ます。

**予測する。** `predict` は `rows` を受け取ります。各行は、モデルが読むすべての列の値を持つオブジェクトです (ほかのキーは無視されます)。行の順に予測を 1 つずつ返します。`predict`、分類ではさらにクラスごとの `p_<class>` です (幅のある数値の予測では `predict_lower` と `predict_upper` も返します)。行は保存されません。結果は 32 KiB に収まる必要があり、超える要求は収まる行数の目安とともに断られます。もっと多くの行は、`predict` データセットをアップロードし、`start_batch_predict` を実行して、結果を `get_predictions` で読みます。このインストールが署名していないインポートしたモデルや、Web プロセスで読み込むには大きすぎるモデルは `predict` では断られるので、これも `start_batch_predict` を使います。`get_predictions` は `predict` と `p_<class>` だけを返し、数値の予測の幅と入力の値は返しません。`offset` から `limit` 行ずつです。ページが 32 KiB に収まるように切られたときは `truncated` が true になり、次のページは `offset` に返された行数を足した位置から始まります。

### 入力を探す {#search-inputs}

`search_inputs` は `vary`(値を変える列)を受け取ります。列ごとに範囲(`{"min": 0, "max": 10}`、整数は `"integer": true` を付けます)か `{"choices": [...]}` を指定し (列は 50 まで、選択肢は列ごとに 100 まで)、`goal` に `maximize`、`minimize`、`closest` (`value` を指定) のいずれかを指定します。分類では `class_name` で、確率を見るクラスを指定します。ほかの列は、`fixed` の値、なければ `dataset_id` の `row` 行目 (0 から) の値、なければ学習データの代表的な値に固定します。10 秒以内で最大 `trials` 行 (既定 200、最大 1000) を試し、互いに異なる上位 `candidates` 件 (既定 5、最大 20) を良い順に返します。固定した列の値は MCP では送りません。`warnings` は、学習データの範囲外になる範囲・選択肢・固定値と、モデルが学習範囲を持たない列 (日付、期間、時刻) を知らせます。REST API は同じ項目を [`POST /models/{model_id}/input-search`](/ja/docs/rest-api#input-search) で受け取ります。

### 1 つのコマンドで学習して予測する {#train-and-predict}

シェルがあり、答えのあるファイルと予測するファイルの 2 つの CSV を持つクライアントは、`train_and_predict` だけで済みます。このツールは、`curl` を使う POSIX シェル用の `command` を返します。コマンドは、2 つのファイルを一度だけ使える URL に送り、完了を待ち、予測を CSV で保存して、検証のスコア、使った列と除いた列、警告を表示します。実行が失敗するとコマンドも失敗します。もう一度実行すると、同じ実行を待ちます。ファイルと予測は、クライアントの言語モデルを通りません。

| パラメーター | 意味 |
|---|---|
| `target` | 予測する列 (必須)。 |
| `train_file`、`predict_file`、`output_file` | ファイル名。既定は `train.csv`、`test.csv`、`predictions.csv`。 |
| `project_id` | 使うプロジェクト。指定しないと新しく作ります。 |
| `sort_metric` | モデルを順位付けするスコア。 |
| `positive_class` | 値が複数ある目的変数で、目的とする値。要約は、ほかの値に対するその値の AUC と `p_` の列を最初に示します。目的変数は変換しません。 |
| `time_column` | 予測する行が後の時点のときの、日付または時刻の列。 |
| `ignored_columns`、`id_columns` | 学習に使わない列と、予測の結果に写す予測ファイルの列。 |
| `max_runtime_secs` | 学習時間。既定は 120 秒で、30 から 3600 まで。 |

予測の結果には、`predict`、分類ではクラスごとの `p_<class>`（幅のある数値の予測では `predict_lower` と `predict_upper`）、ID の列があります (ID の列がなければ、予測ファイルのすべての列)。予測ファイルはテストデータとして保存するので、そのファイルにない列や値が 1 つもない列は学習から除きます。

URL は 15 分間、1 回だけファイルを受け付けます (学習が始まらなかった要求では使い切られません)。その後は、学習時間に 1 時間を足した間、その実行の結果を返します。2 つのファイルの合計は `FIONE_MAX_UPLOAD_BYTES` 以下にします。URL はトークンなしで使えるので秘密にし、プロキシのアクセスログでは `/api/v1/runs/` で始まるパスを伏せてください。

## 提案 {#proposals}

`propose_join` の結果は、キー `proposal` (`true`)、`kind` (`join`)、`config` (Join モジュールのパラメーター)、`warnings`、`rationale` を持ちます。`time` と `other_time` を指定すると (`summarize` と一緒に。`span` は任意)、`config` にも入り、各行は相手のデータセットの前の行だけから集計されます ([結合](/ja/guide/python-modules#joining)を参照)。`propose_first_join` はプロジェクトと、予測する列 `target` を受け取り、同じキーに加えて、選んだ土台のデータセット `dataset_id` を返します。**結合を提案**ボタンが提案するのと同じ結合です ([データセットの結合](/ja/guide/automl#join-datasets)を参照)。

`propose_training_config` は `dataset_id` と `target`、任意で `notes`、`max_runtime_secs`、`decision` (`argmax`、`balanced`、`tuned`、`cost`)、`cost_miss` と `cost_false_alarm` (`cost` のとき。[予測クラスの決め方](/ja/guide/automl#choosing-the-predicted-class)を参照)、`target_transform`、`base_column` (**差を学習する基準の列**)、`sort_metric`、`group_column` (**同じ値の行をまとめる列**)、`event_column`、`time_column` (**行の時間順**) を受け取ります。結果は、キー `proposal` (`true`)、`config`、`ignored_suggestions`、`warnings`、`rationale` を持ちます。各警告は `{code, message, params}` のオブジェクトで、`message` は英語の文、`code` と `params` はどの言語の文でも組み立てられる形で警告を表します。`ignored_suggestions` の各要素は `{column, reason, code}` で、`reason` も英語です。

提案の `config` は、ID のような列を、除くほかの列とともに `ignored_columns` に入れてあるので (200 列まで。それより多い ID のような列が残るときは警告が出ます)、そのまま `start_training` に渡せます。学習は ID の列を自分では外さないので、設定を手で書くときは、提案の `config` から始めるか、そのような列を自分で `ignored_columns` に書いてください。
