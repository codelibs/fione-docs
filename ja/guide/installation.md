---
title: インストールとクイックスタート
description: Docker Compose で Fione をインストールし、シークレットを設定して起動します。セットアップトークンで管理者を作成し、試用の CSV を用意するまでの手順です。
---

# インストールとクイックスタート

このページでは、Docker を使って、何もない状態から管理者アカウントのある Fione が動くところまで進めます。初回のビルドには数分かかります。

## 必要なもの

- Docker と Compose v2(Docker Desktop、または compose プラグイン付きの Docker Engine)。
- イメージとビルドキャッシュ用に約 6 GB のディスク空き容量と、データ用の空き容量。
- `git`、`openssl` (Fione Serving と REST API の例には `unzip` と `curl` も)。
- 現在のブラウザ。ダークモードには Chrome または Edge 123 以降、Firefox 120 以降、Safari 17.5 以降が必要です(それより古いブラウザではライトテーマだけ使えます)。

イメージは、Fione のリポジトリからお使いのマシン上でビルドします。amd64 と arm64(Apple シリコン)で動きます。ビルド済みの `snapshot` タグのイメージも公開していて、[実践ガイド](/ja/guide/practical/) ではそれで Fione を起動します。

## 1. Fione を取得してシークレットを設定する

```sh
git clone https://github.com/codelibs/fione.git
cd fione
printf 'FIONE_S3_ACCESS_KEY=%s\nFIONE_S3_SECRET_KEY=%s\n' "$(openssl rand -hex 16)" "$(openssl rand -hex 32)" > docker/.env
```

`docker/.env` には、Fione とストレージ(SeaweedFS)が共有する認証情報が入ります。Git の管理対象外なので、外に漏れないように保管してください。どちらかの値が空のままだと、Compose は起動を拒否します。ほかの任意の値は `docker/.env.example` に、すべての設定は [設定](/ja/docs/configuration) にまとめています。

## 2. 起動する

```sh
docker compose -f docker/compose.yaml --env-file docker/.env up -d --build --wait
```

![最初の管理者を作成するページ](./img/setup.png)

初回は機械学習ライブラリをダウンロードしてインストールするため、ビルドに数分かかります。`--wait` は、コンテナ(`fione` と `seaweedfs`)が正常になると戻ります。Fione は <http://127.0.0.1:8080/> で開きます。このポートは、このマシンだけに公開されています。ほかの人にも使ってもらうには、HTTPS のリバースプロキシを前に置いてください([設定](/ja/docs/configuration)のリバースプロキシの項を参照)。

## 3. 管理者を作成する

Fione に既定のパスワードはありません。管理者ができるまでは、起動のたびにセットアップトークンをログへ出力します。

```sh
docker compose -f docker/compose.yaml --env-file docker/.env logs fione | grep "Setup token"
```

<http://127.0.0.1:8080/> を開くと、**管理者アカウントの作成**のページが表示されます。次の項目を入力します。

- ログに出ている**セットアップトークン**
- **管理者のユーザー名**(半角英数字とドット・アンダースコア・ハイフン、64 文字まで)
- **パスワード**(8 文字以上)と**パスワード(確認)**

**管理者を作成**を押すと、そのままログインした状態になります。

この操作は起動後なるべく早く行ってください。管理者ができるまでは、ログを読める人なら誰でも管理者を作れてしまいます。トークンを自分で決めたい場合は、起動前に `docker/.env` に `FIONE_SETUP_TOKEN`(16 文字以上)を設定します。この場合、Fione はログにトークンを出力しないので、上の `grep` では何も見つかりません。管理者ができると、トークンは使えなくなります。

以降は、ログインのページでユーザー名とパスワードを入力してログインします。ほかのユーザーは管理者が追加します。詳しくは [ユーザーと共有](/ja/guide/users-sharing) をご覧ください。

## 4. 試用する CSV を用意する

1 行目に列名がある CSV なら何でも使えます。定番のアヤメのデータで試すには、scikit-learn に付属するデータを、動作中のコンテナから書き出します。

```sh
docker compose -f docker/compose.yaml --env-file docker/.env exec -T fione python -c "from sklearn.datasets import load_iris; d = load_iris(as_frame=True); f = d.frame; f['species'] = d.target_names[f.pop('target')]; f.to_csv('/dev/stdout', index=False)" > iris.csv
```

これで `iris.csv` ができます。150 行で、4 つの測定値と `species` の列があります。Fione は、UTF-8、Shift_JIS、EUC-JP、Windows-1252 の CSV を読み込めます。列の区切りはカンマ・セミコロン・タブ・`|` が使え、列名は 1 行目に入れます。見出しよりフィールドが少ない行は、末尾が空のセルになります。UTF-8 の JSON も読み込めます。オブジェクトの配列か、JSON Lines (1 行にオブジェクト 1 つ) で、キーごとに 1 つの列になります。JSON の配列は一度に読むので 200 MiB までです。それより大きいファイルは JSON Lines か CSV で保存してください。JSON Lines の 1 行は約 2 億文字まで、1 ファイルのキーは 10 万個までで、できる表のセル数 (行数 × キーの数) はアップロードの上限のバイト数までです。ID をキーにした 1 つのオブジェクト (`{"7": [...], "12": [...]}`) は受け付けません。JSON Lines かオブジェクトの配列にしてください。どの形式も gzip で圧縮したまま (`.csv.gz`、`.jsonl.gz`) アップロードできます。アップロードできるサイズの既定の上限は 1 GiB で、圧縮したファイルは展開後の大きさで数えます。

Excel と Parquet のファイルも使えます。Excel ブック (`.xlsx` か `.xlsm`) は先頭のシートを読みます。値のある最初の行が見出しで (その上にある、先頭のセルだけに文字があるタイトル行は、1 行なら読み飛ばします。空行をはさむか空行が続く場合は 3 行まで読み飛ばします)、空の行は読み飛ばし、数式は保存されている値として読みます。最後の列名より右に値があるファイルは受け付けません。`.xls` とパスワード付きのブックも受け付けません。Parquet は列の型をそのまま使い、リストとオブジェクトは JSON の文字列になります。どちらも、アップロードの上限は展開後の大きさに適用します。独自の DTD を宣言する部分があるブック (Excel は書き出しません) や、1 行が 16,384 セルを超えるなど、シートに収まるはずのない内容を持つブックも受け付けません。

## AI ツールから使う

MCP はオンなので、Claude Code や Codex などの AI ツールからすぐにこの Fione を使えます。**アカウント**ページで API トークンを作り、`http://127.0.0.1:8080/mcp` というアドレスと一緒に AI ツールに渡します。言語モデルは AI ツールの側のものを使います。詳しくは [MCP で AI ツールから AutoML を一通り実行する](/ja/guide/mcp) をご覧ください。

## アシスタント(任意)

Fione に言語モデルは要りません。学習・予測・説明・公開・MCP は言語モデルなしで動きます。データとモデルについての質問にブラウザで答えるチャットのアシスタントは、オフになっています。オンにするには、`docker/.env` に `FIONE_LLM_PROVIDER` を設定してスタックを起動し直します。Mac の Ollama アプリや Linux の Compose 内の Ollama なら `ollama`、Anthropic API のキーを使うなら `claude` です。詳しくは [アシスタントの設定とプライバシー](/ja/docs/assistant) をご覧ください。

## 次のステップ

[EasyML ウィザード](/ja/guide/easyml) に進み、`iris.csv` で最初のモデルを学習しましょう。あとで Fione を止めたり、バックアップやアップグレードをしたりするときは、[運用](/ja/docs/operations) をご覧ください。
