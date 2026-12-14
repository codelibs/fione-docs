---
title: "設定リファレンス"
description: "Fione のすべての設定を一覧します。FIONE_* 環境変数、Docker Compose の変数、Fione Serving と fione-sdk の設定、リバースプロキシ、秘密鍵、ストレージ。"
---

# 設定リファレンス

Fione は環境変数で設定します。Docker Compose の構成 (`docker/compose.yaml`) では大半がすでに設定済みで、記入するのは `docker/.env` だけです ([クイックスタート](/ja/guide/installation)を参照)。

Compose 構成で `docker/.env` が効くのは、[Compose の変数](#compose-の変数)に挙げた変数だけです。それ以外の Fione の設定 (たとえば `FIONE_TRUST_PROXY` や `FIONE_LLM_MAX_TOKENS`) は、`docker/compose.yaml` の `fione` サービスの `environment` に書きます。Compose を使わない場合、設定は Fione プロセスの環境変数です。

## Fione の設定

`fione` コンテナが起動時に読み込みます。真偽値は `true` / `false` を受け付けます。

### データとストレージ

| 変数 | 既定値 | 内容 | 変更する場面 |
|---|---|---|---|
| `FIONE_DATA_DIR` | `/data` | データディレクトリ。SQLite データベース、秘密鍵、ジョブのログ、一時ファイル、ストレージがローカルのときはオブジェクトも置かれます。 | コンテナイメージの外で動かすときのみ。 |
| `FIONE_STORAGE_URL` | `file://<データディレクトリ>/objects` | データセットとモデルの保存先。`file:///絶対パス` または `s3://バケット[/プレフィックス]`。Compose は `s3://fione` (SeaweedFS) を設定します。 | 別の S3 互換ストレージを使うとき。バケットが存在するか、S3 の認証情報で作成できる必要があります (コンテナが起動時に作成します)。 |
| `FIONE_SECRET_KEY_PATH` | `<データディレクトリ>/secret.key` | このインストールの秘密鍵 (ランダムな 32 バイト。初回起動時に作成、パーミッション 0600)。セッションとモデルファイルに署名します。Web ページで追加したデータベース接続のパスワードも、この鍵から作る鍵で暗号化します。 | ほとんど変更しません。[秘密鍵](#秘密鍵)を参照。 |
| `FIONE_S3_ENDPOINT` | 未設定 | S3 のエンドポイント URL (パス形式のアドレス指定)。Compose では `http://seaweedfs:8333`。 | 別の S3 サーバーを使うとき。 |
| `FIONE_S3_ACCESS_KEY` | 未設定 | S3 のアクセスキー。Compose は `docker/.env` から取ります。 | 必ず自分の値を設定してください。 |
| `FIONE_S3_SECRET_KEY` | 未設定 | S3 のシークレットキー。Compose は `docker/.env` から取ります。 | 必ず自分の値を設定してください。 |
| `FIONE_S3_REGION` | `us-east-1` | S3 のリージョン名。 | `us-east-1` 以外の AWS S3 を使うとき。 |
| `FIONE_MAX_UPLOAD_BYTES` | `1073741824` (1 GiB) | アップロードするファイルの最大サイズ。データセット (gzip で圧縮したものは展開後の大きさにも、[文書の ZIP](/ja/guide/zip-uploads)は展開した中身とそのテキストの大きさにも、画像の ZIP は展開した中身の大きさにも適用)、インポートするモデル (こちらも 512 MiB まで)、Python モジュール (こちらも 256 KB まで) に適用されます。 | 上限を増減したいとき ([一時領域](#一時領域)に注意)。 |

### ジョブとモデル

| 変数 | 既定値 | 内容 | 変更する場面 |
|---|---|---|---|
| `FIONE_MAX_CONCURRENT_TRAIN_JOBS` | `1` | 同時に実行する学習ジョブの数。残りはキューで待ちます。学習 1 件がすべての CPU コアを使います。 | 大きなマシンのときのみ。 |
| `FIONE_MAX_CONCURRENT_SHORT_JOBS` | `4` | 同時に実行するその他のジョブ (予測、説明、エクスポート、Python モジュール、データベースからの取り込み、画像の読み込み) の数。 | ほとんど変更しません。 |
| `FIONE_EXPLAIN_AFTER_TRAINING` | `true` | 学習のたびに説明ジョブをキューに入れます。入力列の重要度と、重要な上位 10 列の部分依存曲線を、学習データのサンプルで計算します。 | 依頼があったときだけ説明したいなら `false` (混み合う環境で CPU を節約できます)。 |
| `FIONE_IMAGE_TAG` | `dev` (イメージに埋め込み) | イメージのバージョンタグ。学習したモデルにはすべてこのタグが記録され、Fione Serving は自分のタグのモデルだけを読み込みます。 | 実行時ではなくビルド時に指定します (`--build-arg FIONE_IMAGE_TAG=…`)。 |
| `FIONE_SERVING_IMAGE` | `ghcr.io/codelibs/fione-serving` | UI が表示する `docker run` コマンドに書かれるサービングイメージ。 | サービングイメージを別の場所で公開するとき。 |
| `FIONE_RUNNER_ENABLED` | `true` | アプリ内でジョブキューを動かします。`false` にするとジョブはキューに入るだけで実行されません。 | 通常は使いません (テスト用)。 |

### サインインとネットワーク

| 変数 | 既定値 | 内容 | 変更する場面 |
|---|---|---|---|
| `FIONE_COOKIE_SECURE` | `false` | セッションと表示設定の Cookie に `Secure` を付けます (HTTPS のみ)。 | HTTPS で Fione にアクセスするときは `true`。 |
| `FIONE_SESSION_MAX_AGE_SECS` | `604800` (7 日) | サインインが続く時間。 | もっと早くサインアウトさせたいとき。 |
| `FIONE_LOGIN_MAX_FAILURES` | `5` | 期間内に、クライアントアドレスとユーザー名ごとにパスワード確認が失敗できる回数。超えると一定時間サインインを拒否します。IPv6 アドレスは、この上限と他のサインインの上限で /64 のネットワーク単位で数えます。 | ほとんど変更しません。 |
| `FIONE_LOGIN_WINDOW_SECS` | `900` (15 分) | この上限と次の上限の対象期間。 | ほとんど変更しません。 |
| `FIONE_LOGIN_MAX_FAILURES_PER_IP` | `50` | 期間内に、ユーザー名に関係なくクライアントアドレスごとにパスワード確認が失敗できる回数。 | [リバースプロキシの背後で使う](#リバースプロキシの背後で使う)を参照。 |
| `FIONE_TRUST_PROXY` | `false` | クライアントアドレスとホストを `X-Forwarded-For` / `X-Forwarded-Host` から取ります (最後の値、つまりプロキシが追加した値)。 | これらのヘッダーを付けるリバースプロキシの背後でのみ `true`。 |
| `FIONE_IMAGE_MODEL_PATH` | 未設定 (Docker イメージでは設定済み) | [画像の ZIP](/ja/guide/zip-uploads#images) を読むモデルファイル (ONNX)。リポジトリの `docker/image-model-NOTICE` に SHA-256 が書かれたファイルだけを実行します。ないと画像の ZIP は拒否されます。 | Fione をイメージの外で動かすとき。そこに書かれたファイルをダウンロードして、パスを指定します。 |
| `FIONE_SETUP_TOKEN` | 未設定 | 最初の管理者を作成するトークン (16 文字以上)。未設定のときは Fione が生成し、管理者ができるまで起動のたびにログへ出力します。 | 自分で決めたいとき (`docker/.env`)。 |
| `FIONE_PUBLIC_URL` | 未設定 | ブラウザから見た Fione 自身のオリジン (`scheme://host[:port]`、パスなし)。例: `https://fione.example.com`。MCP エンドポイントは、ブラウザからのリクエスト (`Origin`) をこのオリジンと `localhost`、`127.0.0.1`、`[::1]` からのものだけ受け付けます。`https` のアドレス、またはポートを含めた `http://localhost` や `http://127.0.0.1` を設定すると、MCP クライアントが [OAuth でサインイン](/ja/docs/mcp#connecting-with-oauth)できるようになります。 | MCP クライアントにサインインさせるときや、ブラウザ上の MCP クライアントが別のアドレスで Fione に接続するとき。TLS プロキシの背後では `https` のオリジンを指定してください。Fione には分かりません。また、MCP クライアントが受け取る一度だけの URL (`create_upload_url`、`train_and_predict`) のアドレスにもなります。未設定のときはリクエストの `Host` が使われ (`FIONE_TRUST_PROXY` の影響は受けません)、リバースプロキシが内部の名前に書き換えていることがよくあります。 |
| `FIONE_HISTORY_RETENTION_DAYS` | `365` | [操作履歴](/ja/guide/users-sharing#operation-history)を保存する日数。1 以上。これより古い行は、次の行を書き込むときに削除されます。 | 保存期間を長くする、または短くするとき。 |

### アシスタント (言語モデル) と MCP

これらの設定は[アシスタントの設定とプライバシー](/ja/docs/assistant)と [MCP](/ja/docs/mcp) で説明しています。

| 変数 | 既定値 | 内容 | 変更する場面 |
|---|---|---|---|
| `FIONE_LLM_PROVIDER` | `none` | `none` ではアシスタントはオフです。どのページにもチャット、コメント、リンクは表示されず、`FIONE_LLM_BASE_URL`、`FIONE_LLM_MODEL`、`FIONE_LLM_API_KEY`、`FIONE_LLM_EXTRA_BODY`、`FIONE_LLM_AUTO_PULL=true` は起動時に拒否されます。MCP と Fione のほかの機能には不要です。Ollama サーバーなら `ollama` (思考の出力は、`FIONE_LLM_EXTRA_BODY` で指定しない限りオフ)、Anthropic API 経由の Claude なら `claude` (`FIONE_LLM_API_KEY` が必要で、Claude 5 ファミリーのモデル向けに作られています)。 | アシスタントを使うとき (`ollama` か `claude`)。 |
| `FIONE_LLM_BASE_URL` | プロバイダーの既定値 | 言語モデルのサーバー。`http(s)://host[:port][/path]` で、認証情報・クエリ・フラグメントは付けられません。`ollama` と `claude` では空にはならず、未設定または空なら `ollama` では `http://host.docker.internal:11434/v1` (ホスト上の Ollama アプリ)、`claude` では `https://api.anthropic.com` です。`ollama` では `/v1` で終わる必要があります (Fione は `<ベース URL>/chat/completions` を呼びます)。`claude` では `<ベース URL>/v1/messages` を呼びます。Fione 自身の `HTTP_PROXY`、`HTTPS_PROXY`、`ALL_PROXY`、`NO_PROXY` はこの通信にも適用されます。Docker の外で Fione を動かすときは、既定の `host.docker.internal` を `http://localhost:11434/v1` に置き換えてください。 | 別の場所の Ollama や、Anthropic API の前に置いたプロキシ・ゲートウェイを使うとき。 |
| `FIONE_LLM_API_KEY` | 未設定 | サーバーのキー (表示可能な ASCII 文字)。`claude` では必須 (なければ Fione は起動しません) で、`x-api-key` として送られます。`ollama` では任意で、`Authorization: Bearer <キー>` として送られます。ログにも画面にも出ず、設定したホストにだけ送られます。 | `claude` を使うとき、またはキーを求めるプロキシの背後の Ollama を使うとき。 |
| `FIONE_LLM_MODEL` | `ollama` では `gemma4:12b-mlx`、`claude` では `claude-opus-5-5` | リクエストごとに送るモデル名 (表示可能な ASCII 文字で 1〜200 文字)。MLX モデルは、Apple Silicon の Mac のホストに入れた Ollama でだけ動き、Fione はその API 経由で使います。それ以外 (Linux やコンテナ内の Ollama) では `gemma4:12b` のような MLX ではないタグを使ってください。 | 別のモデルを使うとき、MLX が動かないマシンのとき。 |
| `FIONE_LLM_EXTRA_BODY` | 未設定 | `ollama` のみ (`claude` では拒否されます)。すべてのリクエストにマージする JSON オブジェクト。例: `{"reasoning_effort": "none"}`。キー `model`、`messages`、`tools`、`stream`、`stream_options`、`max_tokens` は指定できません。未設定のときは `{"reasoning_effort": "none"}` です。 | Ollama サーバーで思考をオンにしたり、サンプリングのオプションを指定したりするとき。 |
| `FIONE_LLM_AUTO_PULL` | `false` | `ollama` のとき、サーバーにモデルがなければダウンロードし、進み具合を**システムの状態**ページに表示します。`false` ならサーバーのモデルは利用者に任され、モデルがないときはページにダウンロードのボタンが出ます。`claude` では無視されます。 | 確認なしでダウンロードさせたいとき。たとえば Fione だけが使う Ollama サーバーなど。 |
| `FIONE_LLM_MAX_TOKENS` | `1024` (`claude` では `16000`) | 1 回の応答のトークン数の上限 (思考を含む)。64〜64000 で、`FIONE_LLM_CONTEXT_TOKENS` より 5560 以上小さくします。 | 長い答えが必要なとき、遅いモデルを抑えたいとき。 |
| `FIONE_LLM_CONTEXT_TOKENS` | `16384` (`claude` では `200000`) | 1 回のリクエストのトークン予算。Fione が送るプロンプトの最大長で、応答を含みます。262144 まで。`FIONE_LLM_CONTEXT_TOKENS` から `FIONE_LLM_MAX_TOKENS` を引いた値は 5560 以上が必要です。アシスタントのツールと指示で約 5,500 トークン使うため、それより小さいと質問を入れる余地がありません。モデルのコンテキストウィンドウを超えない値にしてください。Ollama では、Fione はサーバーがモデルを読み込んだときのコンテキストにも合わせます。Ollama の既定の 4096 でもツールには小さすぎます。Ollama サーバーに `OLLAMA_CONTEXT_LENGTH=16384` を設定してください (Compose の `ollama` プロファイルは設定済み。ホストの Ollama では自分で設定します)。 | モデルのコンテキストウィンドウに合わせるとき。 |
| `FIONE_LLM_MAX_TOOL_ROUNDS` | `6` | 1 つの答えがツールを呼べる回数。超えると「手順が多すぎる」として止まります。1〜20。 | 調べる回数が多い質問のとき。 |
| `FIONE_LLM_TURN_TIMEOUT_SECS` | `180` | 1 つの答えにかけられる時間 (ツールの全ラウンドを含む)。超えるとタイムアウトで終わります。10〜1800。 | モデルやハードウェアが遅いとき。 |
| `FIONE_LLM_MAX_CONCURRENT_TURNS` | `2` | 全ユーザー合計で同時に書く答えの数。超えた分は待ち行列に入ります。1〜16。 | 並列リクエストを処理できるサーバーのとき。 |
| `FIONE_MCP_ENABLED` | `true` | 読み取り専用のツールを、Fione 自身のポートの `/mcp` で [MCP](/ja/docs/mcp) として提供します (Streamable HTTP、POST 上の JSON-RPC、ステートレス)。クライアントには `Authorization: Bearer` の API トークンか [OAuth](/ja/docs/mcp#connecting-with-oauth) のアクセストークンが必要で、セッション Cookie は拒否されます。トークンのスコープで使える読み取り専用ツールを、ユーザーが読めるプロジェクトについて一覧・呼び出しでき、データセットの値の例は受け取りません。これだけでは、何かを開始・変更・削除することはできません。Fione 側の言語モデルは要りません (アシスタントはオフでかまいません)。管理者は**システムの状態**ページでもオフにし、またオンに戻せます。`false` なら、そのページの表示にかかわらずオフのままです。 | MCP をオフのままにするときは `false`。 |
| `FIONE_MCP_WRITE_ENABLED` | `true` | `FIONE_MCP_ENABLED` に加えて、MCP クライアントに次のツールを提供します。2 つのファイルから 1 つのコマンドで学習して予測する (`train_and_predict`)、プロジェクトを作る (`create_project`)、データセットを追加する (`upload_dataset`、`create_upload_url`、`import_from_database`)、学習 (`start_training`)・予測 (`start_batch_predict`)・モジュール実行 (`run_module`) を積む、行をすぐに予測する (`predict`)、モデルの入力を探す (`search_inputs`)、ジョブをキャンセルする (`cancel_job`)、そしてそれに続く `list_modules`、`get_job`、`wait_for_job`、`list_jobs`、`get_predictions` です。トークンのユーザーとして動作します。プロジェクトの作成 (`project_id` を指定しない `train_and_predict` を含む) には編集者または管理者のロールが必要です。アップロード、ジョブを積むこと、キャンセルには、REST API と同じくプロジェクトへの書き込み権限が必要です。`list_modules`、`get_job`、`wait_for_job`、`list_jobs`、`predict`、`search_inputs`、`get_predictions` は読み取り権限だけで使えます。何も削除しません。**システムの状態**ページでオフにし、またオンに戻せます。`false` なら、そのページの表示にかかわらずオフのままです。 | MCP クライアントに読み取りだけをさせるときは `false`。[MCP で AI ツールから AutoML を一通り実行する](/ja/guide/mcp)を参照。 |

### 言語モデルによるテキストのベクトル {#embedding}

TextEmbedding のモデル種類が学習と予測をする場所で、エンジンが読みます([言語モデルによるテキストのベクトル](/ja/guide/automl#text-embedding)を参照)。標準のイメージには埋め込みのバックエンドがないため、そこでは、ほかの場所で作ったキャッシュを読むときだけ意味があります。

| 変数 | 既定値 | 内容 | 変更する場面 |
|---|---|---|---|
| `FIONE_EMBEDDING_CACHE_DIR` | 未設定 | ベクトルのキャッシュのディレクトリ。未設定なら、ベクトルはそのプロセスのメモリにだけ置かれます。 | 実行をまたいでベクトルを使い回すとき、別のマシンで計算したベクトルを読むとき。 |
| `FIONE_EMBEDDING_MODEL_DIR` | 未設定 | `torch_lm` バックエンド (torch と transformers で読む Hugging Face のモデル) のモデルのディレクトリ。 | そのバックエンドを動かす場所で。 |

設定ではない固定の上限: モデルのインポートファイルは 512 MiB まで、アップロードする Python モジュールは 256 KiB までです。

## データベース接続 {#database-connections}

`FIONE_DATABASE_CONNECTIONS` は、[データベースからの取り込み](/ja/guide/database-import)の接続をサーバーの設定で指定します。管理者が**データベース接続**のページで追加する接続に加えて使えます。既定は未設定です。パスワードを含むので、`FIONE_S3_SECRET_KEY` と同じように秘密にしてください。接続名（64 文字まで）ごとの JSON オブジェクトです。

```json
{
  "sales": {
    "kind": "postgresql",
    "host": "db.example.com",
    "database": "sales",
    "user": "fione_readonly",
    "password": "...",
    "projects": ["sales-forecast-1a2b3c"]
  }
}
```

| キー | 既定値 | 意味 |
|---|---|---|
| `kind` | 必須 | `postgresql`、または `mysql`（MariaDB も）。 |
| `host`、`database`、`user` | 必須 | 接続先と、接続するアカウント。 |
| `port` | 5432 か 3306 | サーバーのポート。 |
| `password` | 空 | アカウントのパスワード。 |
| `tls` | `verify` | `verify`: 暗号化し、サーバーの証明書とホスト名を確認します。`require`: 確認せずに暗号化だけします。`off`: 暗号化しません。 |
| `ca_file` | システムのもの | サーバーを確認する証明書を入れた、コンテナー内のファイル。 |
| `projects` | すべてのプロジェクト | 接続を使えるプロジェクトの ID（ID はプロジェクトのアドレスにあります）。 |
| `timeout_secs` | `300` | 行の読み取りを含めた、1 つのクエリの時間の上限（1〜3600）。 |

**`tls: require` では、能動的な中間者攻撃からパスワードを守れません。** サーバーの証明書を確認しないため、Fione とデータベースの間に入った第三者がサーバーになりすまして、パスワードを取得できます。`off` も同じです。完全に信頼できるネットワーク以外では `verify` を使ってください（プライベート CA の場合は `ca_file` を指定します）。

Compose では、`docker/.env` に JSON を 1 行で書き、シングルクォートで囲みます。

## Compose の変数

`docker/compose.yaml` が使います。`docker/.env.example` を `docker/.env` にコピーして記入してください。

| 変数 | 必須 | 内容 |
|---|---|---|
| `FIONE_S3_ACCESS_KEY` | はい | Fione と SeaweedFS が共有する S3 の認証情報。たとえば `openssl rand -hex 16` で生成します。 |
| `FIONE_S3_SECRET_KEY` | はい | そのシークレット。たとえば `openssl rand -hex 32`。 |
| `FIONE_SETUP_TOKEN` | いいえ | 固定の最初の管理者用トークン (上記参照)。 |
| `FIONE_IMAGE_TAG` | いいえ | すべてのイメージをビルドするときのタグ (既定は `dev`)。 |
| `FIONE_PORT` | いいえ | Web UI のホスト側ポート (既定は `8080`、127.0.0.1 上)。 |
| `FIONE_PUBLIC_URL` | いいえ | ブラウザから見た Fione のオリジン。Fione に渡されます (上記参照)。 |
| `FIONE_DATABASE_CONNECTIONS` | いいえ | Fione に渡されます ([データベース接続](#database-connections)を参照)。 |
| `FIONE_SERVING_PORT` | いいえ | オプションの `fione-serving` サービスのホスト側ポート (既定は `8081`、127.0.0.1 上)。 |
| `FIONE_SERVING_API_KEY` | いいえ | オプションの `fione-serving` サービスの [API キー](/ja/docs/serving#api-key) (既定はなし。リクエストにキーは要りません)。 |
| `FIONE_MODEL_DIR` | いいえ | `fione-serving` サービスがマウントするモデルのディレクトリ (既定はリポジトリの `docker/model`)。 |
| `FIONE_LLM_BASE_URL` | いいえ | Fione に渡されます (上記参照)。空ならプロバイダーの既定値で、`ollama` ではホスト上の Ollama、`http://host.docker.internal:11434/v1` です。`ollama` プロファイルを使うときは `http://ollama:11434/v1` に設定します。 |
| `FIONE_LLM_PROVIDER` | いいえ | Fione に渡されます (既定は `none` でアシスタントはオフ。`ollama`、または下のキーと一緒に `claude`)。 |
| `FIONE_LLM_MODEL` | いいえ | Fione に渡されます。空ならプロバイダーの既定値 (`ollama` では `gemma4:12b-mlx`、`claude` では `claude-opus-5-5`)。`ollama` プロファイルでは `gemma4:12b` を指定します。 |
| `FIONE_LLM_API_KEY` | `claude` のとき | Fione に渡されます (上記参照)。 |
| `FIONE_LLM_AUTO_PULL` | いいえ | Fione に渡されます (既定は `false`。ボタンを押す人がいない `ollama` プロファイルでは `true` にします)。 |
| `FIONE_MCP_ENABLED` | いいえ | Fione に渡されます (既定は `true`、上記参照)。 |
| `FIONE_MCP_WRITE_ENABLED` | いいえ | Fione に渡されます (既定は `true`、上記参照)。 |
| `COMPOSE_PROFILES` | いいえ | Docker Compose 自身の変数。`ollama` を指定すると、`FIONE_LLM_PROVIDER=ollama` のアシスタント用に Compose 内で Ollama サーバーを起動します ([アシスタントの設定とプライバシー](/ja/docs/assistant)を参照)。 |

`FIONE_S3_ACCESS_KEY` または `FIONE_S3_SECRET_KEY` が空のままだと、Compose は起動を拒否します。この 2 つの S3 の値に使える文字は `A-Z a-z 0-9 / + = . _ -` だけで、それ以外だと SeaweedFS が起動を拒否します。

## Fione Serving の設定

サービングイメージは次の変数を読みます ([Fione Serving](/ja/docs/serving)を参照)。

| 変数 | 既定値 | 内容 |
|---|---|---|
| `FIONE_MODEL_DIR` | `/model` | モデルのディレクトリ (`manifest.json` と `model.joblib`)。 |
| `FIONE_IMAGE_TAG` | イメージのタグ | モデルに記録されたタグと同じである必要があります。 |
| `FIONE_SERVING_API_KEY` | 未設定 | `/invocations` と `/model` が `Authorization: Bearer <key>` で要求するキー。未設定か空なら不要です。[API キー](/ja/docs/serving#api-key)を参照。 |
| `FIONE_SERVING_MAX_BODY` | `10485760` (10 MiB) | `/invocations` のリクエストボディの最大サイズ (バイト)。 |
| `FIONE_SERVING_MAX_INSTANCES` | `10000` | 1 リクエストのインスタンスの最大数。 |
| `FIONE_SERVING_MAX_REQUESTS` | `16` | `/invocations` のリクエストを同時に実行またはモデル待ちにできる数。超えたリクエストはすぐに 503 になります。 |
| `FIONE_SERVING_MAX_CONTRIBUTION_INSTANCES` | `100` | 寄与を求める (`"contributions": true`) 1 リクエストのインスタンスの最大数。寄与の計算中は通常の予測が待たされるため、小さくすると待ち時間が短くなります。 |
| `FIONE_SERVING_MAX_CONTRIBUTION_REQUESTS` | `2` | 寄与を求めるリクエストを同時に実行できる数。超えたリクエストはすぐに 503 になります。 |
| `PORT` | `8080` | コンテナ内のポート。 |

`FIONE_SERVING_MAX_*` の値は 1 以上の整数、`FIONE_SERVING_API_KEY` は前後に空白のない表示可能な ASCII 文字でなければならず、そうでないとコンテナは 1 行のメッセージを出力して終了ステータス 1 で終了します。

## fione-sdk の変数

Python クライアント [fione-sdk](/ja/guide/sdk) は、引数なしで `Client` を作るときに次の変数を読みます。

| 変数 | 内容 |
|---|---|
| `FIONE_URL` | Fione サーバーのアドレス。例: `http://localhost:8080`。 |
| `FIONE_TOKEN` | API トークン (**アカウント**ページで作成します)。`Authorization: Bearer` として送られます。 |

## 内部用の変数

`FIONE_JOB_DB` と `FIONE_JOB_HANDLER_MODULES` は、Fione がジョブのワーカープロセス用に設定します。設定しないでください。

## デプロイのメモ

### ワーカープロセスは 1 つ

Fione は uvicorn のワーカー **1 つ**の**1 プロセス**で動かす必要があります (イメージはそのようになっています)。サインインの制限、アップロードとパスワードハッシュの上限、新しい API トークンの一度きりの表示、ジョブランナーは、すべてそのプロセスのメモリ上にあります。ワーカーを複数にすると、それぞれが別の制限を持ち、ジョブキューも二重に動いてしまいます。`fione` サービスをスケールさせないでください。

### リバースプロキシの背後で使う

ポートは `127.0.0.1` だけに公開されています。ほかのマシンに提供するには、HTTPS のリバースプロキシを `127.0.0.1:8080` の前に置き、`fione` サービスの `environment` に次を設定します。

```yaml
FIONE_TRUST_PROXY: "true"     # クライアントアドレスを X-Forwarded-For から取る
FIONE_COOKIE_SECURE: "true"   # Cookie を HTTPS のみにする
```

`FIONE_TRUST_PROXY` がないと、すべてのクライアントがプロキシのアドレスから来たように見えるため、全ユーザーが「15 分あたり 50 回のサインイン失敗」という 1 つの枠 (`FIONE_LOGIN_MAX_FAILURES_PER_IP`) を共有します。1 人の入力ミスで全員がサインインできなくなることがあります。設定すると、Fione は `X-Forwarded-For` の**最後**の値、つまりプロキシが見たアドレスを使います。プロキシが連なっている場合は、最も近いプロキシが見たアドレスです。クライアントが Fione に直接アクセスできるときは決して設定しないでください。クライアントが自分のアドレスを自由に決められてしまいます。

nginx の例:

```nginx
server {
    listen 443 ssl;
    server_name fione.example.com;
    # ssl_certificate ...; ssl_certificate_key ...;

    client_max_body_size 1100m;          # アップロード上限 1 GiB とフォームの分

    location / {
        proxy_pass http://127.0.0.1:8080;
        proxy_set_header Host $http_host;  # 必須: フォームは Origin と Host の一致を確認する
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Host $http_host;  # FIONE_TRUST_PROXY のとき、クライアントが送った値を置き換えます
        proxy_request_buffering off;       # 大きなアップロードをストリーミングする
        proxy_read_timeout 300s;
    }
}
```

`Host` の行は必ず残してください。サインインとすべてのフォーム送信は、ブラウザの `Origin` と Fione が見る `Host` を比べるため、ないと拒否されます (403)。

MCP エンドポイント (`/mcp`) は同じポートにあります。ネットワーク外の MCP クライアントを許可しないなら、プロキシでブロックしてください ([MCP](/ja/docs/mcp)を参照)。クライアントに [OAuth でサインイン](/ja/docs/mcp#connecting-with-oauth)させる場合は、`/.well-known/` と `/oauth/` も通してください。

### セットアップトークン

管理者がまだいない間、最初の管理者のページはセットアップトークンを求めます。`FIONE_SETUP_TOKEN` を設定していなければ、Fione がトークンを生成して `<データディレクトリ>/setup-token` に保存し、管理者ができるまで起動のたびにログへ出力します。

```sh
docker compose -f docker/compose.yaml --env-file docker/.env logs fione | grep "Setup token"
```

ログを読める人は、あなたが作成するまで管理者を作成できます。最初の起動のあとすぐに管理者を作成してください (または `FIONE_SETUP_TOKEN` を設定します)。管理者ができると、トークンは使えなくなります。

### 秘密鍵

`/data/secret.key` (`fione-data` ボリューム上) は、セッションと学習済みモデルのマニフェストに署名します。ボリュームと一緒にバックアップしてください。失うか置き換えると、全員がもう一度サインインする必要があり、すでに学習したモデルは Fione が読み込めなくなります (署名の検証に通らなくなるため)。ダウンロード済みのサービング用ファイルは、Fione Serving が署名ではなくファイルのハッシュを確認するので、そのまま使えます。Web ページで追加したデータベース接続のパスワードも読めなくなるので、ページで入力し直してください。

### 一時領域

アップロードとインポートは `TMPDIR` に一時保存されます。イメージはこれをデータボリューム上の `/data/tmp` に設定しています。アップロードは変換中 (CSV とその Parquet コピー) に約 2 倍の容量が必要です (gzip のアップロードは展開後の大きさで数え、圧縮ファイルの分も加わります)。既定の 1 GiB 上限なら 3 GiB 以上の空きを確保してください。文書の ZIP では、上限の最大で約 5 倍が必要になることがあります (ZIP、展開した PDF、そのテキスト、Parquet コピー)。

### ストレージ

SeaweedFS がデータセット、学習済みモデル、モデルのエクスポート、アップロードした Python モジュールを保存します (ボリューム `seaweed-data`。Docker は Compose プロジェクト名 `fione` にちなんで、ボリュームを `fione_seaweed-data` と `fione_fione-data` と名付けます)。S3 のポートはホストに公開されず、`fione` だけが Compose ネットワーク `backend` 経由で接続します。そのほかのポート (マスター、ファイラー、ボリューム) はそのネットワーク上では認証が不要ですが、そのネットワークに参加するのは `fione` と SeaweedFS だけです。オプションの `fione-serving` サービスは専用のネットワーク (`serving`) で動き、これらに接続できません。

### 言語モデルのサーバー

答えは、質問された時点から数えて `FIONE_LLM_TURN_TIMEOUT_SECS` で終わります。ユーザーが止めたときも、言語モデルのサーバーが応答しなくても、すぐに終わります。そのとき Fione はそのリクエストを待つのをやめますが、接続を必ず閉じられるとは限りません。1 バイトずつ送り続けるサーバーは、サーバー側のタイムアウトが来る (または Fione を再起動する) まで、そのリクエストの接続を握ったままにします。そうしたリクエストは共有プールの接続を 1 つずつ占有するため、おかしな動きをするサーバーのせいで、あとの答えがタイムアウトで終わることがあります。Fione が接続する言語モデルのサーバーは、自分で運用するものか信頼できるものだけにしてください。

Ollama がモデルのコンテキストを報告するのはモデルが読み込まれている間だけです。そのため、**システムの状態**ページの「サーバーのコンテキストが `FIONE_LLM_CONTEXT_TOKENS` より小さい」という警告も、モデルが読み込まれている間だけ表示されます。
