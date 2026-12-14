---
title: データ操作のための Python モジュール
description: Fione 組み込みの Python モジュール（結合、計算列、予測の行の作成、テキストマイニング、k-means）の使い方と、独自モジュールのアップロードを説明します。
---

# データ操作のための Python モジュール

**Python モジュール**は、サーバー上のジョブとして実行されるデータ操作です。データセットといくつかのパラメーターを受け取り、新しいデータセットを作ります。Fione には、表の基本的な操作（結合、形の変換、計算列、前の時点の値、移動統計量、順位、複数期間先を予測するための行の作成）、k-means と混合ガウス分布のクラスタリング、低ランク分解、テキストマイニング（日本語対応）の組み込みモジュールがあり、管理者は独自のモジュールをアップロードできます。

モジュールは入力を変更しません。結果は同じプロジェクトの新しいデータセットとして保存されるので、中身を確認したり、学習に使ったり、別のモジュールに渡したりできます。

## モジュールの場所

アカウントメニューから **Python モジュール**を選びます。管理者には常にこの項目が表示され、ほかのユーザーには、同じメニューの**表示**を**詳細**にしたときに表示されます。ページには、すべてのモジュールのモジュール ID、名前、種類、パラメーター、提供元（**組み込み**または**アップロード**）、アップロードしたものはサイズとアップロード日時が一覧で表示されます。

![Python モジュールのページ](./img/modules.png)

ログインできるユーザーなら誰でも一覧を見られます。モジュールの実行にはプロジェクトの書き込み権限が、アップロードと削除には管理者ロールが必要です。

モジュールはジョブとして実行します。[Web 画面](#run-from-the-web-app)のほか、[Python クライアント](/ja/guide/sdk)、[REST API](/ja/docs/rest-api)、[MCP クライアント](/ja/guide/mcp)から開始できます。プロジェクトの**データセットの結合**カードは、言語モデルを使わずに結合を提案し、あなたが確認して実行できます（[データセットの結合](/ja/guide/automl#join-datasets)を参照）。任意機能の[アシスタント](/ja/guide/assistant)も結合を提案できます。

## Web 画面からモジュールを実行する {#run-from-the-web-app}

プロジェクトの書き込み権限があれば、データセットを開いて**モジュールを実行**を押し、モジュールを選びます。または、**Python モジュール**のページでモジュールの横の**実行**を押してから、データセットを選びます。

フォームには、モジュールのパラメーターごとに、このページや API と同じ名前の欄があります。列の名前を指定するパラメーターではデータセットの列を、2 つ目のデータセットではプロジェクトのデータセットを、`predict` モジュールでは学習済みのモジュールモデルを選べます。リストは 1 行に 1 つ入力し、空欄にした項目はモジュールの既定値になります。**モジュールを実行する**を押すとジョブが始まります。終わったら、**結果を見る**で新しいデータセットを開きます。失敗した場合は、**モジュールの設定に戻る**で、入力したままのフォームとジョブのメッセージが表示されます。

## モジュールの種類

| 種類 | ページでの表示 | 内容 |
|---|---|---|
| `frame` | データ操作 | データセットを別のデータセットに変換します。 |
| `train` | モデルの学習 | データセットを新しいデータセットに変換し、**同時に**小さな学習済みの状態（Fione ではモジュールモデルと呼びます）を保存します。 |
| `predict` | 予測 | モジュールモデルの状態をデータセットに適用します。状態の ID は `module_model_id` で渡します。 |

`predict` モジュールの結果は `predict` タイプのデータセット、ほかのモジュールの結果は `train` タイプのデータセットとして保存されます。`name` を指定しない場合、新しいデータセットの名前は `<モジュール ID>_<入力データセット名>` になります。

## 組み込みモジュール

### データ操作

| ID | 名前 | 内容 |
|---|---|---|
| `cbind` | Combine columns | 2 つ目のデータセット（`other_dataset_id`）の列を、1 つ目の列の右に並べます。行数が同じである必要があります。 |
| `rbind` | Combine rows | 2 つ目のデータセット（`other_dataset_id`）の行を、1 つ目の下に積みます。列の集合が同じである必要があります（順序は問いません）。 |
| `concat` | Concatenate datasets | 2 つのデータセットを横に並べる（`axis` が 1、初期値）か、縦に積みます（`axis` が 0。片方にしかない列は、もう片方の行では空になり、ジョブがその列名を示します）。 |
| `join` | Join datasets by key columns | キーが同じ行に、もう一方のデータセットの列を追加します。1 つ目の行はすべて残ります。[結合](#joining)を参照してください。 |
| `group` | Summarize rows by key | 同じキーを持つ行を 1 行にまとめます。[キーごとの行の集約](#grouping)を参照してください。 |
| `cslice` | Slice columns | 指定した `columns` だけを残します。 |
| `rslice` | Slice rows | `row_conditions` に合う行だけを残します。 |
| `replace` | Replace values | `row_conditions` に合う行（空ならすべての行）の `column` を `value` に置き換えます。 |
| `rename` | Rename columns | 指定した `columns` の名前を、同じ順の `names` に変えます。列名が違うファイルを縦に積む前などに使います。 |
| `sort` | Sort | `column` で並べ替えます（`ascending`、初期値は `true`）。空の値は最後に並びます。 |
| `fillna` | Fill missing values | 欠損値を前の値（`method` が `forward`、初期値）または次の値（`backward`）で、列の方向（`axis` が 0）または行の方向（`axis` が 1）に、連続する欠損を最大 `maxlen` セル（初期値 1）まで埋めます。 |
| `floor` | Apply floor | 数値の `columns` だけを、切り捨てて返します。 |
| `cor` | Compute correlation | 数値の `columns` の相関行列を返します（`method` は `pearson` か `spearman`）。 |
| `pivot` | Pivot table | `index` の値ごとに 1 行、`column` の値ごとに 1 列を作り、`value` で埋めます。[形の変換](#reshaping)を参照してください。 |
| `unpivot` | Unpivot columns into rows | 列を行に変換します。入力の 1 行・1 列ごとに 1 行になります。[形の変換](#reshaping)を参照してください。 |
| `calc` | Add a calculated column | ほかの列から `expression` で計算した列 `name` を追加します。[計算列](#calculated-columns)を参照してください。 |
| `lag` | Add values from earlier times | `columns` の、`time` で見て前の時点の値を追加します。[時間と順序](#time-and-order)を参照してください。 |
| `rolling` | Add statistics of nearby values | `order` の順で各行の前・前後・後の行について、`columns` の統計量を追加します。[時間と順序](#time-and-order)を参照してください。 |
| `rank` | Add the rank within a group | `by` のグループ内での `column` の順位を追加します。[時間と順序](#time-and-order)を参照してください。 |
| `forecast_rows` | Rows to forecast several periods ahead | 複数期間先の数値を予測するために、1 つのモデルが学習し予測する行を作ります。[複数期間先を予測する](#forecasting)を参照してください。 |
| `split` | Split into train, valid and test | `train_ratio`、`valid_ratio`、`test_ratio`（相対的な重み。初期値は 70、15、15）と `seed` によるランダム分割のうち、`part`（`train`、`valid`、`test`）の 1 つを返します。行の順序は保たれます。 |
| `tokenize` | Tokenize text | テキスト列（`target_column`）を 1 行 1 語に分割します。各テキストの後ろに空行が入ります。分け方は `mode` で、[テキストマイニング](#text-mining)と同じです。 |

`row_conditions` は `age >= 30 & country == JP` のような文字列です。`列 演算子 値` の形の条件（演算子は `==`、`!=`、`<`、`<=`、`>`、`>=` で、前後に空白が必要です）または `列 is empty` / `列 is not empty` を、`&`（かつ）と `|`（または）でつなぎます。`&` のほうが先に評価されます。括弧は使えません。空白、`&`、`|` を含む値は引用符で囲みます（`country == "Trinidad & Tobago"`。それ以外は引用符を省略できます）。列のどの行にもない文字列の値は、ジョブが通知します。空のセルはどの比較にも（`!=` にも）一致しません。空の文字列は、すべての行に一致します。日付の列は、年-月-日で書いた日付と比べます。`ordered >= 2015-07-01`、時刻を付けるなら `ordered < 2015-07-01 08:30` です（時刻がなければ午前 0 時で、列にタイムゾーンがあればそのタイムゾーンです）。`replace` も、日付の列には同じ書き方の日付を書き込みます。

列を使って計算するモジュール（`calc`、`lag`、`rolling`、`rank`、`floor`、`cor` と後述のクラスタリングのモジュール）には、整数または浮動小数点の列が必要です（`calc` では真偽値を 1 と 0 として扱い、日付の列は `days` を通して読みます）。テキスト列や日付列を指定するとジョブは失敗し、その列の名前が示されます。列名と列の型はジョブの実行時に検証されます。

#### 結合 {#joining}

`join` は、1 つ目のデータセットのキーと、もう一方のデータセットのキーを照合します。キー列が 1 つなら `key` に、複数の列の組み合わせで行が決まるなら `keys` に指定します。もう一方のデータセットでは `other_key` または `other_keys` に指定します（どちらも空なら同じ名前の列）。キーが空の行はどの行とも一致しません。数値のキーは同じ文字列と一致します（`7` は `"7"` と一致）。

もう一方のデータセットでは、同じキーが 1 行にだけ現れる必要があります。複数行に現れる場合は `summarize` を `true` にします。もう一方のデータセットがキーごとの 1 行にまとめられ、行数（`rows`）、数値列ごとに `stats` の統計量（`mean`、`min`、`max`、`sum`、`std`、`last`、`counts` から選びます。初期値は `mean,min,max,sum,counts`。`last` は行の順で最後の値です）、その他の列の値の種類数が追加されます。`counts` は、テキストの列の値ごとの行数（`kind_refund` など）を追加します。値が 500 種類以下ならすべての値、それより多ければ、2 つ以上のキーにある値のうち、キーの多い 500 個です。`product_id` のように ID らしい名前の整数はテキストの列と同じように集約し、ほぼすべてのキーで値が 1 つのテキストの列は、その値も元の列名で追加します。結果がセル数の上限を超えるときは、値ごとの行数の列を省いて通知します。`columns` を指定すると、もう一方のデータセットのその列だけが追加（または集計）されます。ジョブは、一致する行がなかった行数を報告します。

`summarize` を指定するときは、`time` (1 つ目のデータセットで、各行を予測する時点の列) と `other_time` (相手のデータセットで、記録の日時の列) を指定すると、各行は同じキーの記録のうち、自分の `time` より**前**のものだけから集計されます。`span` を指定すると、その期間より古い記録は使いません (日付どうしなら日数、それ以外は列の単位)。2 つの列は、両方が日付か、両方が数値である必要があります。前の記録がない行と `time` が空の行は空の値になり、その件数はジョブに表示されます。記録は時刻の順に集計するので、`last` はいちばん新しい値です。

#### キーごとの行の集約 {#grouping}

`group` は、予測したい対象ごとに複数の行がある表（センサーごとの測定値、インシデントごとのイベントなど）を、対象ごとに 1 行にします。`key` の列、または組み合わせで対象が決まる `keys` を指定します。`keep` の列（キーの行で繰り返される予測する列など）は、元の列名のまま値が残ります。ほかの列は、まとめる結合と同じように集約します。行数、各数値列の平均・最小・最大・合計、テキストの列の値の種類数です。ほかの統計量にするには `stats`（`std`、`last`、値が 500 種類以下のテキストの列の値ごとの行数 `counts` も使えます）を、一部の列だけにするには `columns` を指定します。キーが空の行は除きます。予測する行は、同じ設定で `keep` から予測する列を外して集約してください。`counts` の列は、各データセットにある値で決まります。

#### 形の変換 {#reshaping}

`pivot` は `index`、`column`、`value` を取ります。1 つのセルに複数の行が当たる場合、その値は `agg` で決まります。`first`（初期値。複数の値があったセルの数をジョブが報告します）、`sum`、`mean`、`min`、`max`、`count` です。`index` または `column` が空の行は除かれます。

`unpivot` は `keep` の列を各行に残し、それ以外の列（または `columns` の列だけ）を 2 つの列に変換します。列名が入る `name`（初期値 `variable`）と、その値が入る `value`（初期値 `value`）です。

#### 計算列 {#calculated-columns}

`calc` は、`expression` から浮動小数点の列 `name`（まだない名前）を追加します。たとえば `price * quantity` や `where(age >= 65, 1, 0)` です。

- 列名はそのまま書きます。空白や記号を含む名前や、単純な単語でない名前は `col("unit price")` と書きます。
- 四則演算と累乗 `+ - * / **`。比較 `== != < <= > >=` と論理演算 `&`、`|`、`~` は 1 か 0 になります。比較を `&` や `|` でつなぐときは、それぞれを括弧で囲みます。テキストの列は、`team == "home"` のように引用符で囲んだ文字列と `==` か `!=` で比較できます。
- 関数: `abs`、`sqrt`、`log`、`log1p`、`exp`、`floor`、`sin`、`cos`、`radians`、`min2(a, b)`、`max2(a, b)`、`mod2(a, b)`、`atan2(y, x)`、`clip(x, lo, hi)`、`isnull(x)`、`where(cond, x, y)` と定数 `nan`。
- `days(列)` は、日付の列、年-月-日で書いた文字列の列（`2015-07-01`。時刻を付けてもかまいません）、または学習が日付として読む整数の列（`20150701`、Unix 時間の秒やミリ秒）の、1970-01-01 からの日数を返します。時刻は日の小数になり、日付がなければ空です。2 つの列の差は、その間の日数です。たとえば `days(shipped) - days(ordered)` です。ほかの順の文字列（`7/1/2015`）は、2 通りの日に読めるので受け付けません。
- 行の関数 `rowsum`、`rowmean`、`rowcount`、`rowmax`、`rowmin` は、値と、`rowsum("score_*")` や `rowmax("p_*")` のように引用符で囲んだ列名のパターンを取り、空の値は飛ばします。
- `rownumber()` は行の位置で、最初の行が 1 です。
- `number(列)` は、各文字列の値の最初の数値です（`-3.5 kg` は -3.5）。カンマで数値が終わるので、`1,200` は 1 になります。
- `listmean`、`listmin`、`listmax`、`liststd`、`listquantile(列, q)`（q は 0〜1）は、値が `[1.5, 2, 3]` のような数値の JSON リストの列を集約します。

結果が無限大になった値（0 での除算、`log(0)` など）は空になり、それが起きた行数をジョブが報告します。

#### 時間と順序 {#time-and-order}

`lag` は `<列>_lag<k>` を追加します。`by` のグループごとに、`columns` の各列の、`time` で `k` ステップ前の値です（`k` は `lags` にカンマ区切りで指定、初期値 `1`）。`time` には整数、`step` 間隔の数値、または日付（1 ステップは 1 日なので、週ごとのデータでは `step` を 7 にします）を使えます。グループ内で時間が同じ行は、まず平均または合計（`how` が `mean` か `sum`）にまとめられます。その前の時点の行がなければ値は空になり、ほとんどの行で空になったラグ列はジョブが報告します。

`rolling` は、`by` のグループごとに `order`（数値または日付）で並べて、`columns` の各列について `<列>_<side><window>_<stat>`（または `<列>_<side>_span<span>_<stat>`）を追加します。

- `window` は行数で、`span` は `order` での距離（日付なら日数）で範囲を指定します。どちらか一方だけを指定します。
- `side` は `before`（その行を含まない前の行。初期値）、`after`（後の行）、`around`（その行を中心とする奇数の `window`。その行を含みます）です。`after` と `around` は後の行を読むので、将来の予測には向きません。
- `stats` は `mean`、`std`、`min`、`max`、`sum`、`count` からカンマ区切りで選びます（初期値 `mean`）。

`rank` は、`by` のグループごとに、1/n から 1 までの割合で表した順位 `<列>_rank`（`how` が `percent`、初期値）、または同じ値が同じ順位になる 1, 2, 3 の順位 `<列>_dense_rank`（`how` が `dense`）を追加します。`among` を指定すると、`among` のグループごとにまず平均をとり、1 つとして順位を付けます。

### テキスト列を分析する {#text-mining}

テキスト列（`target_column`）の語を読むモジュールです。テキストの内容を調べるためのもので、[学習はテキストの列](/ja/guide/automl#text-columns)をそのまま読みます。

| ID | 名前 | 作るもの |
|---|---|---|
| `term_frequency` | Term frequency and TF-IDF | `term`、`count`、その語を含む行数（`documents`）、`tfidf`（出現回数に、少ない行にしか出ない語ほど大きい重みを掛けた値）の表。列全体、または `group_column` の値ごとに作ります。出現回数の多い `max_terms`（1000）語を残します。 |
| `cooccurrence` | Word co-occurrence | 同じ行に現れる語の組: `term_1`、`term_2`、行数（`documents`）、Jaccard 係数（`jaccard`）。行数の多い `max_terms`（500、最大 2000）語だけを組にします。組には `min_documents`（2）行以上が必要で、残すのは `max_pairs`（1000）組までです。 |
| `topics_train` | Topics (train) | 一緒に使われる語のまとまりを `n_topics`（5、最大 100）個見つけます。各行に、主な `topic`、そのトピックの `topic_words`、トピックごとの重み（`topic_1`、`topic_2` など）を付け、終了したジョブには各トピックの上位の語が表示されます。モジュールモデルを保存します。 |
| `topics_predict` | Topics (assign) | そのモデル（`module_model_id`）をほかの行に適用します。 |

トピックの 2 つのモジュールで入力の列を残すには、`output_columns` に指定します。

`mode` パラメーターで、テキストを語に分ける方法を決めます。指定できるのは `term_frequency`、`cooccurrence`、`topics_train`、`tokenize` で、`topics_predict` はモデルと同じ分け方をします。

- `auto`（既定）: テキストの 1 割以上にひらがなかカタカナがある列は日本語として、それ以外は `word` として読みます。
- `japanese`: 日本語を語に分けます。動詞と形容詞は辞書の形にそろえ、空白と句読点は除きます。全角の英数字と半角カナは、通常の形にそろえます。
- `word`: 文字・数字・`_` の連なりを語にします。`whitespace`: 空白で区切ります。どちらも語を空白で区切る言語向けです。`delimiter`: `delimiter` に指定した文字列で区切ります。

ほかのパラメーターは、`lower_case`、`min_word_len`、`stop_words`（除く語）、`use_stop_words`（よく使われる英単語を除く）と、`japanese` モードの `content_words`（名詞（数を除く）、動詞、形容詞、副詞だけを残し、「する」「こと」などのありふれた語も除く）です。`tokenize` では `lower_case`、`use_stop_words`、`content_words` の既定はオフで、`term_frequency`、`cooccurrence`、`topics_train` ではオンです。`topics_predict` はモデルの設定を使います。

### 複数期間先を予測する {#forecasting}

数値を複数の期間まとめて予測する（たとえば全店舗の今後 12 か月の売上）には、`forecast_rows` を使います。系列ごとに日付 1 つにつき 1 行の表を読みます。

| パラメーター | |
|---|---|
| `time` | 日付の列。日付型の列か、`2015-07-01` のような文字列 |
| `target` | 予測する数値の列 |
| `by` | 系列を識別する列（店舗など）。系列が 1 つなら空 |
| `horizon` | 何期間先まで予測するか（1〜1000） |
| `mode` | `train`（既定）: 学習する行を作る。`forecast`: 予測する行を作る |
| `lags` | 各行に持たせる直近の値の数（既定 7、最大 100） |
| `season` | 1 周期の期間数。0（既定）は、日次で 7、週次で 52、月次で 12、2 か月ごとで 6、四半期で 4。1 は周期なし |
| `known` | その日付より前に値が決まる列（価格、予定している販促、祝日など。最大 50 列）。各行は予測する日付の値を持ちます |

系列の中で変わらない属性（店舗の地域など）は、系列の列と一緒に `by` に指定すると、すべての行に入ります。表のほかの列は使いません。

1. `mode` を `train` にして実行します。結果の各行は、ある日付の時点で系列について分かっていたこと、何期間先か（`steps_ahead`）、その先の日付（日付の列の名前で入ります）、その日付の値（予測する列の名前で入ります）です。分かっていたことは、直近の値（`sales_last1`〜`sales_last7`）とその平均です。周期がある場合は、直近の 1 周期の平均と、予測する日付から周期の整数倍だけ前の最新の値（月次なら `sales_season12` など）も持ちます。
2. このデータセットでモデルを学習します。[詳細表示](/ja/guide/automl#detailed-view)に切り替えてデータセットを開き、**このデータセットで学習**を押して、予測する列に対象の列を、**行の時間順**（`time_column`）に**日付の列**を指定します。これは必ず指定してください。同じ日付の値が複数の行にあるため、行をシャッフルした検証では、スコアが大幅に高く出ます。**同じ値の行をまとめる列**は指定しません。入力はすべてチェックしたままにします。周期の列は予測する値の繰り返しに見えることがありますが、入っているのは過去の値だけです。
3. 同じ履歴に対して、`mode` を `forecast` にし、ほかの設定は同じにしてもう一度実行します。結果は系列ごとに予測する期間 1 つにつき 1 行で、予測する列はありません。`known` の列がある場合は、先に、系列ごとに予測する期間 1 つにつき 1 行を、その値を入れて予測する列を空にして履歴に追加します。行がない期間は値が空のまま予測され、ジョブがその数を示します。
4. モデルで**予測する**を押し、そのデータセットを選び（**このデータセットを使う**）、系列と日付の列を結果に含めて、予測します。

日付は時刻のない日で、すべての系列で同じように等間隔である必要があります。日次、週次、暦の月次（毎月同じ日か月末）、そのほかの一定の日数や月数です。日付の差の最小値が 1 期間になります。行がない期間や、予測する列が空の期間は空のままで、埋めたり飛ばしたりしません。各系列はその系列の最後の値から予測するので、末尾の予測する列が空の行は、予測する期間に含まれます。予測の良さを確かめるには、直近の期間を履歴から外して予測し、実績と比べます。拒否される系列については[既知の制限](/ja/docs/known-limitations#forecasting)を参照してください。

### クラスタリングと低ランク分解

どちらも組になっています。`train` モジュールがデータセットから学習し、`predict` モジュールが同じ列を持つ任意のデータセットに学習結果を適用します。

| ID | 名前 | 主なパラメーター |
|---|---|---|
| `kmeans_train` | K-means (train) | `columns`（空なら、後述の除外する列を除く数値列）、`k`（初期値 3）、`init`、`max_iterations`、`standardize`（初期値 `true`）、`seed`、`output_columns` |
| `kmeans_predict` | K-means (assign clusters) | `module_model_id`（`kmeans_train` の状態）、`output_columns` |
| `gmm_train` | Gaussian mixture (train) | `columns`、`n_components`（初期値 3）、`covariance`（`full`（初期値）か `diag`）、`bayesian`（初期値 `false`）、`n_init`（初期値 1）、`max_iterations`、`power_transform`（初期値 `false`）、`standardize`（初期値 `true`）、`probability`（初期値 `false`）、`seed`、`output_columns` |
| `gmm_predict` | Gaussian mixture (assign clusters) | `module_model_id`（`gmm_train` の状態）、`probability`、`output_columns` |
| `lowrank_train` | Low-rank projection (train) | `columns`、`method`（`svd` か `nmf`）、`n_components`（初期値 2）、`error`（初期値 `false`）、`seed`、`output_columns` |
| `lowrank_predict` | Low-rank projection (project) | `module_model_id`（`lowrank_train` の状態）、`error`、`output_columns` |
| `isolation_train` | Isolation forest (train) | `columns`、`n_estimators`（初期値 100）、`sample_size`（初期値 256）、`seed`、`output_columns` |
| `isolation_predict` | Isolation forest (score) | `module_model_id`（`isolation_train` の状態）、`output_columns` |
| `uplift_train` | Uplift (train) | `target`、`treatment`、`columns`（空なら、ほかの列のうち読めるものすべて）、`seed`、`output_columns` |
| `uplift_predict` | Uplift (predict) | `module_model_id`（`uplift_train` の状態）、`output_columns` |
| `uplift_curve` | Uplift curve | `score`、`treatment`、`target` |

k-means と混合ガウス分布は `cluster` 列（0 からの番号）を追加します。`probability` を指定すると、混合ガウス分布はそのクラスターの確率の `cluster_probability` 列も追加します。低ランク分解は `component_1`、`component_2` などの列を追加します。`error` を指定すると、行と、成分から再構成した値との差の 2 乗和 `reconstruction_error` も追加します。結果にはこれらの列と、`output_columns` で指定した入力列だけが含まれます。`columns` が空のとき、`train` モジュールは数値列だけを読み、ID のように見える列と値が 1 つしかない列を除いて、読まなかった列の名前を通知で示します。それらを使うときは `columns` に列挙してください。欠損値は学習時の列の平均値で置き換えられます。選んだ列はすべて整数または浮動小数点の列（テキスト、日付、真偽値は不可）である必要があり、そうでないとジョブは失敗し、該当する列の名前が示されるので、数値列を `columns` に列挙してください。`nmf` には 0 以上の値が必要です。`gmm_train` は最大 200,000 行（サンプル。そのあとすべての行を割り当てます）で学習し、`power_transform`（Yeo-Johnson）で各列を正規分布に近づけてから学習することもできます。各クラスターの行数と当てはまりの BIC（同じ列で `n_components` を変えた実行どうしを比べるとき、小さいほど良い値）を通知に残します。`full` の混合は、`n_components` と列数の 2 乗の積が 250,000 を超えると受け付けません。`diag` にするか列を減らしてください。`predict` モジュールは、同じプロジェクトにある、対応する `train` モジュールの状態だけを受け付けます。

各モジュールのパラメーターの全一覧（型、初期値、上限・下限）は、`GET /api/v1/modules` で取得できます。

### 欠損値の補完 {#fill-missing}

学習は欠損値をそのまま読むので、学習の前に埋める必要はありません。次の 2 つのモジュールは、エクスポート、計算列、列の平均で埋めてしまうクラスタリングや射影など、ほかの用途のために数値の欠損を埋めます。

| ID | 名前 | 主なパラメーター |
|---|---|---|
| `impute_train` | Fill missing numbers (train) | `columns`、`method`（`iterative`（初期値）、`mean`、`median`）、`max_iterations`（初期値 10、最大 100）、`seed` |
| `impute_predict` | Fill missing numbers (apply) | `module_model_id`（`impute_train` の状態） |

`iterative` では、数値の列をそれぞれ、選んだほかの列から学習します(罰則付きの線形回帰を、最大 `max_iterations` 回繰り返します)。関係のある列があれば、欠けた値は行に合った値になります。`mean` と `median` は、列の平均か中央値で埋めます。埋めた値は学習で現れた範囲に収まり、ほかの列と値は変わりません。整数の列でも、埋めた値は小数になることがあります。`impute_predict` は同じ規則でほかの行を埋めるので、予測する行を学習データと同じように埋められます。

`columns` には、埋めて学習に使う数値の列を指定します。指定しないと、ID のような列と値が 1 種類だけの列を除くすべての数値の列を使います。予測したい値がデータセットに含まれるときは、`columns` を指定してその列を外してください。外さないと、その値が埋める値に影響します。`iterative` は 200 列までで、最大 50,000 行で当てはめます。時系列のように前後の行から欠損を埋めるには、**Fill missing values**(`fillna`)を使います。

## 使い方の例 {#recipes}

専用の予測の種類がない問いは、これらのモジュールと通常の学習で答えます。

### 通常と違う行を見つける {#unusual-rows}

どの行が通常と違うか（不正、故障など）を示す列がないときは、数値列で `lowrank_train` を学習し（`n_components` は列数より十分小さくし、`error` を指定）、調べる行に `error` を指定して `lowrank_predict` を実行し、`reconstruction_error` の大きい順に並べます。桁が大きく違う金額などの列は、先に `calc` の `log1p(amount)` で対数にします。通常と違う行にラベルがあるなら、そこから分類を学習するほうが、たいていはるかに良くなります。

別の方法が `isolation_train` です。大部分の行が少数の方向に沿うことを前提にしません。数値列をランダムに分割し、0 から 1 の `anomaly_score` を追加します。少ない分割で 1 行に分かれる行ほど高くなります。大きい順に並べて使います。`isolation_predict` は、同じ木でほかの行を採点します。どこから異常とするかは利用者が決めます。

### 施策の効果を予測する（アップリフト） {#uplift}

施策を行った行と行わなかった行（できればランダムに分けたもの）と、それぞれの結果が必要です。

数値列とテキスト列なら、組み込みの 3 つのモジュールでできます。

- `uplift_train` は、結果（`target`: 1 と 0、または数値）と、施策の有無の列（`treatment`: 1 と 0）を指定します。施策を行った行と行わなかった行から別々のモデルを学習し、各行に `uplift`、`outcome_if_treated`、`outcome_if_not` を付けます。学習に使った行は、その行を学習していないモデルで採点します。ID の列と、施策の後に記録された列は `columns` に入れないでください。入力は数値か、値が 1,000 種類以下のテキストです。`columns` が空の場合、日付などそれ以外の列は除き、ジョブが列名を示します。各群は 20 行以上必要です。
- `uplift_predict` は、そのモデルでほかの行を採点します。
- `uplift_curve` は、テストの行で順位付けの良さを測ります。`score` に順位付けする列を、あわせて `treatment` と `target` を指定します。上位 1 % ごとに `uplift`、`qini`（未実施の割合を超えて得られた結果の数）、`qini_random` を返し、ジョブの通知に AUUC と Qini 係数を示します。ランダムな順なら 0 で、順位付けが良いほど大きくなります。ここでも各群は 20 行以上必要で、上位の行に片方の群がないあいだは `uplift` と `qini` は 0 です。学習に使った行で測るときは、`uplift_train` の `output_columns` で `treatment` と `target` を結果に残します。

モジュールを使わない場合は、学習 1 回と予測 2 回でできます。入力の列の種類は問いません。

1. `calc` で 0/1 の列を作ります（`group == "email"` を `treated` にするなど）。
2. `treated` を入力の 1 つにして、結果を予測する学習をします。フラグの元の列と、施策の後に記録された列は入力から外します。
3. 対象の行を、`treated` を 1 にした場合と 0 にした場合の 2 回予測します。ID の列を結果に残してください。
4. 2 つの結果を ID で結合し、確率（または値）の差を取ります。差が大きい行が対象です。

検証のスコアが示すのは結果の予測の良さで、効果の良さではありません。効果は、学習に使わなかった行で確かめてください。

### グループごとに予測を比べる {#fairness}

予測がグループ(性別、年代、地域など)で違うかどうかは、組み込みモジュール **Fairness by group**(`fairness`)を予測結果のファイルに対して実行して確かめます。バッチ予測の結果には入力の列が残るので、モデルに渡していない列でも比較に使えます。誤りも比べるには、予測する行に正解の列を残し、モデルが学習に使っていない行を使ってください。

| パラメーター | |
|---|---|
| `group` | 比べる単位の列 |
| `prediction` | 予測の列(既定は `predict`) |
| `target` | 正解の列(任意) |
| `positive` | 注目するクラス。指定しないと、列は数値として扱います |

グループごとに 1 行が出ます。行には、行数 `rows` と全体に占める割合 `share` があり、ほかに次の列が付きます。

- クラスの場合: `positive` と予測された割合 `selection_rate` と、それを最も高いグループの値で割った `ratio_to_highest`。`target` を指定すると `actual_rate`、`true_positive_rate`、`false_positive_rate`、`accuracy` も出ます。
- 数値の場合: `mean_prediction`。`target` を指定すると `mean_actual`、`mean_error`(予測 − 正解)、`rmse` も出ます。

グループの値が空の行は、まとめて 1 つのグループになります。30 行未満のグループには `few_rows` が付きます。その数値は偶然の可能性があります。グループが 100 を超える列(年齢など)は、先に少ない区分にまとめてください。グループ間の差は詳しく調べるきっかけであり、不公平の証明ではありません。数値が近くても、公平であることの証明にはなりません。

### 分布を予測する {#distribution}

整数の区間をクラスとして予測します。`calc` で区間の列を作り（`clip(floor(days), 0, 30)` など。各区間に学習行が 2 行以上必要です）、**予測の種類**を分類にして、元の列は入力から外します。`p_` の列を小さい区間から足していくと、結果が各区間以下になる確率になります。

### 学習データにない種類の行 {#unknown-kinds}

分類は学習データにあるクラスしか知らないので、新しい種類の行もそのどれかになります。そのような行は、たいてい最大の確率が低くなります。`calc` の `rowmax("p_*")` で最大の確率を追加し、しきい値より低い行に印を付けます。しきい値は、確認する行ではなく学習データで決めます。既知のクラスを 1 つ除いて学習し、そのクラスの行がどこに来るかを見てください。既知のクラスによく似た新しい種類は、ほとんど見つかりません。

### 掛け算になる量 {#multiply}

予測する値が入力の積、比、累乗になる場合、モデルは学習データの範囲内ではよく当たりますが、範囲の外では外れます。これは検証では分かりません。`calc` で各入力の `log(x)` と目的変数の `log(y)` を作り（すべて 0 より大きいこと）、対数の列を入力にして `log(y)` を学習し、予測は `exp(predict)` で戻します。和や差の関係には使わないでください。

## スクリプトからモジュールを実行する

モジュールの実行はジョブです。[Python クライアント](/ja/guide/sdk)では次のようにします。

```python
from fione_sdk import Client

fione = Client()
job = fione.run_module(
    "<project-id>", "sort", dataset_id, {"column": "age"}, name="sorted by age"
)
job.wait()
sorted_frame = fione.read("<project-id>", job.result["dataset_id"])
```

[REST API](/ja/docs/rest-api) では、`POST /api/v1/projects/<project-id>/jobs/module` にモジュール、データセット、パラメーターを渡します。

```sh
curl -X POST http://localhost:8080/api/v1/projects/<project-id>/jobs/module \
  -H "Authorization: Bearer <your-token>" \
  -H "Content-Type: application/json" \
  -d '{"module_id": "sort", "dataset_id": 1, "params": {"column": "age"}}'
```

ジョブが完了すると、`result.dataset_id` が新しいデータセットです。`train` モジュールは `result.module_model_id` も返します。これを対応する `predict` モジュールの `module_model_id` に渡します。

```python
train = fione.run_module(
    project_id, "kmeans_train", train_id, {"k": 3, "columns": ["sepal_length", "sepal_width"]}
).wait()
clusters = fione.run_module(
    project_id, "kmeans_predict", new_rows_id, {"module_model_id": train.result["module_model_id"]}
).wait()
```

パラメーターはジョブをキューに入れる前に検証されます。未知のパラメーター名、必須パラメーターの不足、型の違いや範囲外の値、別のプロジェクトのデータセットやモジュールモデルはその場で拒否されます。列名と列の型はジョブの実行時に検証されます。モジュールによっては、結合で一致しなかった行数などの通知を、完了したジョブに追加します。ジョブは短時間ジョブのキューで実行され（同時実行数は `FIONE_MAX_CONCURRENT_SHORT_JOBS`）、データセット全体をメモリに読み込みます。

## 独自のモジュールをアップロードする（管理者）

モジュールは、UTF-8 で 256 KB までの Python ファイル 1 つです。モジュールを説明する辞書 `MODULE` と、処理を行う関数 `run(df, params, ctx)` の 2 つを定義します。

```python
# sepal_area.py
MODULE = {
    "name": "Add sepal area",
    "kind": "frame",
    "params": {
        "properties": {
            "scale": {"type": "number", "default": 1.0},
        },
        "required": [],
    },
}


def run(df, params, ctx):
    return df.assign(sepal_area=df["sepal_length"] * df["sepal_width"] * params["scale"])
```

### `MODULE`

`MODULE` には 3 つのキーがすべて必要です。

| キー | 意味 |
|---|---|
| `name` | ページに表示する名前です（100 文字を超えると短縮されます）。 |
| `kind` | `"frame"`、`"train"`、`"predict"` のどれか。 |
| `params` | パラメーターを `{"properties": {...}, "required": [...]}` の形で記述します。各プロパティには `type` が必要で、`default`、`description`、`enum`、`minimum`、`maximum`、`maxLength`、`maxItems`、`items` も指定できます。 |

パラメーターの `type` は `string`、`integer`、`number`、`boolean`、`array`（文字列の配列）のいずれかで、これ以外は使えません。入れ子の辞書は受け取れません。Fione はジョブごとに、この記述に沿ってパラメーターを検証し、`run` を呼ぶ前に初期値を補います。

`string` や `array` のパラメーターで [Web 画面のフォーム](#run-from-the-web-app)に列を選ばせるには、パラメーターに `"column_of": "dataset"` を指定します。`other_dataset_id` のデータセットの列なら `"other_dataset"` です。

次の 2 つのパラメーター名には特別な意味があり、型は整数にする必要があります。

- `other_dataset_id`: `ctx.other` に、そのデータセットが 2 つ目のデータフレームとして入ります。
- `module_model_id`: `ctx.state` に、`train` モジュールが保存した状態が入ります。`predict` モジュールでは必ず宣言します。

### `run(df, params, ctx)`

- `df` は入力データセットで、pandas の DataFrame です。
- `params` は検証済みのパラメーターで、初期値が補われています。
- `ctx` には `other`（2 つ目のデータセット。なければ `None`）と `state`（保存された状態。なければ `None`）があります。
- `frame` と `predict` のモジュールは DataFrame を返します。`train` モジュールは `(DataFrame, state)` の組を返します。`state` は JSON オブジェクト（文字列、数値、真偽値、リスト、辞書でできた辞書）で、8 MB までです。pickle は使いません。状態は単なる JSON なので、読み込んでもコードは実行されません。

返す DataFrame には 1 列以上が必要で、列名は重複しない文字列にし、セル数（行数 × 列数）は 1 億 5,000 万以下にします（入力データセットのセル数がそれより多い場合は、その数まで）。この上限は組み込みモジュールにも適用されます。`run` が例外を送出するとジョブは失敗し、メッセージには例外の種類が含まれます。メッセージからはファイルパスが取り除かれます。

`train` と `predict` の組は次のようになります。

```python
# column_mean_train.py
MODULE = {
    "name": "Column mean (train)",
    "kind": "train",
    "params": {
        "properties": {"column": {"type": "string"}},
        "required": ["column"],
    },
}


def run(df, params, ctx):
    column = params["column"]
    return df, {"column": column, "mean": float(df[column].mean())}
```

```python
# column_mean_apply.py
MODULE = {
    "name": "Center on the column mean",
    "kind": "predict",
    "params": {
        "properties": {"module_model_id": {"type": "integer"}},
        "required": ["module_model_id"],
    },
}


def run(df, params, ctx):
    column, mean = ctx.state["column"], ctx.state["mean"]
    return df.assign(**{column + "_centered": df[column] - mean})
```

### アップロードする

Web アプリでは、**Python モジュール**を開き、**モジュールをアップロード**を選び、**モジュール ID** を入力し、**Python ファイル(.py)** を選びます。コードがサンドボックスなしで実行されることを理解したことを確認するチェックを入れて、**モジュールをアップロード**を選びます。ID は 1〜40 文字の英小文字・数字・`_` で、英字から始めます。組み込みモジュールや、すでにあるモジュールの ID は使えません。

API では、`id` と `file` のフィールドを持つ multipart フォームでファイルをアップロードします。

```sh
curl -X POST http://localhost:8080/api/v1/modules \
  -H "Authorization: Bearer <your-token>" \
  -F id=sepal_area \
  -F file=@sepal_area.py
```

Fione は、ファイルを短時間だけ動く別プロセスで 1 度インポートして `MODULE` を読み取り、記述を検証します（10 秒以内に読み込める必要があるため、ファイルの先頭レベルの処理は軽くしてください）。構文エラー、`MODULE` や `run` の欠落、未知の `kind`、整数の `module_model_id` を持たない `predict` モジュールは、メッセージ付きで拒否されます。

モジュールを置き換えるには、先に削除してからアップロードし直します。モジュールの削除（ページの**削除**、または `DELETE /api/v1/modules/<module-id>`）では、そのモジュールが学習した状態も削除されます。データセットと完了したジョブの結果は残ります。組み込みモジュールは削除できません。

::: warning アップロードしたモジュールはサンドボックス化されていません
アップロードしたモジュールは、ジョブのワーカーで Fione 自身と同じ権限で実行されます。インストールの秘密鍵、環境変数、すべてのプロジェクトのデータを読めます。内容を確認して信頼できるコードだけをアップロードしてください。そのため、アップロードできるのは、警告を確認した管理者だけです。組み込みモジュールには影響しません。
:::

モジュールを置き換えたとき、まだ待機中のジョブは、キューに入れた時点のソースではなく、新しいソースで実行されます。この点とモジュールに関するその他の注意は、[既知の制限](/ja/docs/known-limitations)を参照してください。
