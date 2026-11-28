---
title: "実践ガイド: どの顧客から電話するかを決める"
description: UCI の Bank Marketing データで、電話に「はい」と答えそうな順に顧客を並べるモデルを Fione で作ります。通話時間の列を除き、結果を読み、API として動かすまでの手順です。
---

# どの顧客から電話するかを決める

ある銀行が、定期預金を勧める電話のキャンペーンを行います。コールセンターが 1 日にかけられる電話の数には限りがあります。このガイドでは、顧客ごとに「定期預金を申し込む確率」を出すモデルを Fione で作り、見込みの高い顧客から電話できるようにします。オープンデータのダウンロードから、動かしたモデルを `curl` で呼ぶところまで進めます。あわせて、データの列のうち 1 つ、通話の長さを除かなければならない理由を示します。

公開イメージでの Fione の起動と、API として動かす一般的な手順は [実践ガイドの概要](/ja/guide/practical/) にあります。このページでは、このユースケースに固有の内容を説明します。

## 業務の課題

ここで使うデータでは、電話のおよそ 12% で、顧客が定期預金を申し込んでいます。電話をかける前に、どの顧客が「はい」と答えそうかを知れば、銀行は次のように動けます。

- キャンペーンの期間中に、見込みの高い顧客から順に電話する
- 見込みの高い電話を、成績のよい担当者に回す
- 「はい」と答えそうにない顧客への電話を減らす、またはやめる

モデルが答えるのは、顧客ごとに 1 つの問い、「この顧客は定期預金を申し込むか」です。「はい/いいえ」の答えと、より役に立つ「はい」の確率を返します。電話をかける順のリストは、この確率で並べます。

## データを入手する

データは、UCI Machine Learning Repository の Bank Marketing データセットです。

- ページ: <https://archive.ics.uci.edu/dataset/222/bank+marketing>
- 作成者: Sérgio Moro、Paulo Rita、Paulo Cortez
- DOI: [10.24432/C5K306](https://doi.org/10.24432/C5K306)
- ライセンス: [クリエイティブ・コモンズ 表示 4.0 国際(CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/deed.ja)

帰属表示(UCI の引用表記): Moro, S., Rita, P., & Cortez, P. (2014). Bank Marketing [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5K306. ここで使うファイルに付いている説明(`bank-names.txt`)は、別の論文の引用を求めています: S. Moro, R. Laureano and P. Cortez, "Using Data Mining for Bank Direct Marketing: An Application of the CRISP-DM Methodology", Proceedings of the European Simulation and Modelling Conference (ESM'2011), pp. 117–121, 2011. 変更点: 最後の 20 行を予測を試すために取り分けました([CSV を準備する](#csv-を準備する) を参照)。値は変更していません。

空のディレクトリで、ダウンロードして展開します。ダウンロードしたファイルの中にさらに zip ファイルが 2 つあり、ここで使うデータは `bank.zip` に入っています。

```sh
curl -LO https://archive.ics.uci.edu/static/public/222/bank+marketing.zip
unzip bank+marketing.zip
unzip bank.zip
```

1 つ目の `unzip` で `bank.zip` と `bank-additional.zip` が、2 つ目で `bank-full.csv`、`bank.csv`、`bank-names.txt` ができます。`unzip` が「End-of-central-directory signature not found」と表示したら、ダウンロードに失敗していて、ファイルが zip ではありません。ファイルを削除して `curl` をやり直してください。

UCI はこのデータの 4 つの版を説明しています。ここでは `bank-full.csv` を使います。45,211 件の電話がすべて入っていて(`bank.csv` はそこから無作為に選んだ 10%)、列は顧客と電話についてのものだけだからです。`bank-additional.zip` のファイル(41,188 件)には、雇用変動率など国全体の経済指標が 5 列加わっていて、その説明も必要になります。UCI は `bank-full.csv` を、入力の少ない古い版と呼んでいます。

`bank-full.csv` は 45,212 行(列名の行と 45,211 件の電話)、17 列のテキストファイルです。列の区切りはカンマではなくセミコロン(`;`)で、文字の値はダブルクォートで囲まれています。Fione はこのまま読み込めます。空のセルはありません。UCI の説明では、ポルトガルの銀行が行った電話による営業キャンペーンのデータで、行は日付の順、2008 年 5 月から 2010 年 11 月までです。

## データの中身

| 列 | 内容 |
|---|---|
| `age` | 年齢 |
| `job` | 職種: `admin.`、`blue-collar`、`entrepreneur`、`housemaid`、`management`、`retired`、`self-employed`、`services`、`student`、`technician`、`unemployed`、`unknown` |
| `marital` | `married`、`single`、`divorced` のどれか(`divorced` は死別も含みます) |
| `education` | `primary`、`secondary`、`tertiary`、`unknown` のどれか |
| `default` | 債務不履行中の借り入れがあるか。`yes` か `no` |
| `balance` | 年間の平均残高(ユーロ) |
| `housing` | 住宅ローンがあるか。`yes` か `no` |
| `loan` | 個人ローンがあるか。`yes` か `no` |
| `contact` | 連絡の手段: `cellular`(携帯電話)、`telephone`(固定電話)、`unknown` |
| `day` | 最後に連絡した日(月の何日か) |
| `month` | 最後に連絡した月。`jan`〜`dec`(年はありません) |
| `duration` | 最後の連絡の長さ(秒) |
| `campaign` | このキャンペーン中にこの顧客へ連絡した回数。最後の連絡を含みます |
| `pdays` | 以前のキャンペーンで最後に連絡してからの日数。連絡したことがなければ `-1` |
| `previous` | このキャンペーンより前に、この顧客へ連絡した回数 |
| `poutcome` | 以前のキャンペーンの結果: `success`、`failure`、`other`、`unknown` |
| `y` | 答え: 定期預金を申し込めば `yes`、申し込まなければ `no` |

`y` が `yes` なのは 45,211 件中 5,289 件(11.7%)です。`no` で終わったごく普通の電話 2 件と、`yes` で終わった電話 1 件を示します。

```csv
"age";"job";"marital";"education";"default";"balance";"housing";"loan";"contact";"day";"month";"duration";"campaign";"pdays";"previous";"poutcome";"y"
58;"management";"married";"tertiary";"no";2143;"yes";"no";"unknown";5;"may";261;1;-1;0;"unknown";"no"
44;"technician";"single";"secondary";"no";29;"yes";"no";"unknown";5;"may";151;1;-1;0;"unknown";"no"
59;"admin.";"married";"secondary";"no";2343;"yes";"no";"unknown";5;"may";1042;1;-1;0;"unknown";"yes"
```

学習の前に、3 つのことを確かめておきます。

1 つ目は、`duration` です。列を残すかどうかは、2 つの点で決めます。予測する時点でその値がわかるか、そして予測したい結果から計算された値ではないか、です。通話の長さは、電話が終わって初めてわかります。そのときには、顧客が「はい」と答えたかどうかも銀行はもう知っています。`bank-additional.zip` の説明(`bank-additional/bank-additional-names.txt`。同じデータの新しい版についてのもので、同じ列があります)は、はっきりそう書いています。

> Important note: this attribute highly affects the output target (e.g., if duration=0 then y="no"). Yet, the duration is not known before a call is performed. Also, after the end of the call y is obviously known. Thus, this input should only be included for benchmark purposes and should be discarded if the intention is to have a realistic predictive model.

(訳: 重要な注意: この属性は目的の出力に大きく影響します(例えば duration=0 なら y="no")。しかし、通話の長さは電話をかける前にはわかりません。また、通話が終われば y は当然わかります。したがって、この入力は比較の目的でだけ含め、現実的な予測モデルを作るのであれば除くべきです。)

`bank-full.csv` 自身の説明には、この注意は書かれていません。`bank-full.csv` では、`yes` で終わった電話の長さの中央値は 426 秒、`no` で終わった電話は 164 秒です。`duration` から学んだモデルは学習では高い点を取りますが、電話をかける順のリストを作るときにはまだ電話をしていないので、モデルに渡す `duration` がありません。この列は除きます。[結果を読む](#結果を読む) で、残した場合にどうなるかを示します。

2 つ目は、電話についてのほかの列です。`contact`、`day`、`month` はキャンペーンの最後の電話を表し、`campaign` はその最後の電話を含めた、この顧客への電話の回数です。どれも銀行はその電話の前に知っています。どう連絡するか、何日に電話するか、これまでに何回電話したかです。これらは残します。電話の前に顧客を予測するときは、`campaign` にはこれまでの回数ではなく、この電話を含めた回数を入れてください。`pdays`、`previous`、`poutcome` は以前のキャンペーンについての列なので、これもわかっています。自分のデータでは、これらの値が電話の前に記録されていること、後から書き込まれた値ではないことを確かめてください。

3 つ目は、行の順と `unknown` という値です。行は日付の順で、`yes` の割合はファイルの中で大きく変わります。最初の 10 分の 1 の行では約 3%、最後の 10 分の 1 では 47% です。ファイルに年はないので、`month` と `day` だけでは電話をいつかけたかはわかりませんが、それでも差があります。5 月の電話では 7%、3 月の電話では 52% が `yes` で終わっています。`contact` は、最初の 12,657 行ではすべて `unknown` で、その後は 363 行だけです。UCI のページは欠損値がないとしていますが、`job`、`education`、`contact`、`poutcome` には `unknown` という値があります(`poutcome` では 36,959 回。うち 36,954 回は、以前に連絡したことのない、`pdays` が `-1` の顧客です)。説明には、それぞれの列で `unknown` が何を表すのかも、`poutcome` の `other` が何を意味するのかも書かれていません。そこで、これらの値はそのままにして、モデルに学ばせます。

## CSV を準備する

`bank-full.csv` は変換の必要がありません。45,212 行あることを確かめます。

```sh
wc -l bank-full.csv
```

`wc` が `bank-full.csv` を開けないと表示したら、このディレクトリで 2 つ目の `unzip`(`bank.zip` の展開)を実行していません。

次に、モデルが学習しなかった行を後で予測できるように、いくつかの電話を取り分けます。列名の行と最後の 20 行を `new-clients.csv` に、残りの 45,191 行を学習用の `train.csv` にします。

```sh
head -n 45192 bank-full.csv > train.csv
{ head -n 1 bank-full.csv; tail -n 20 bank-full.csv; } > new-clients.csv
```

取り分けた 20 件はファイルの最後の電話で、11 月 16 日と 17 日にかけたものです。そのうち 15 件が `yes` で終わっていて、ファイル全体の 12% よりずっと多くなっています。予測を試すには十分ですが、電話全体を公平に代表するものではありません。

`duration` はどちらのファイルにも残しておきます。Fione でチェックを外し、予測の画面でモデルがこの列を使わないことを確かめられます。

## モデルを学習する

1. **プロジェクト**でプロジェクトを作成し(私たちは `bank-marketing` としました)、開きます。
2. **学習データをアップロード**を押し、`train.csv` を選んで**アップロードして分析**を押します。**データ分析**に 45,191 行、17 列、空のセル 0% と表示されます。
3. **何を予測しますか？** で `y` を選びます。値が 2 種類なので、Fione は**分類**をすすめます。また、データが 45,191 行 × 17 列あるため、最大実行時間を 10 分にしたと表示します。
4. **どの列から学びますか？(入力する列)** では、16 列すべてがチェックされています。Fione は `duration` に何も印を付けません。`duration` のチェックを外します。Fione は `age`、`balance`、`day`、`duration`、`campaign`、`pdays`、`previous` を**数値**、yes/no の列を含むほかの列を**カテゴリ**と判定します。
5. **予測の種類**は**分類**のままにします。
6. **最大実行時間**は **10 分**のままにします。
7. **実行**を押します。

![train.csv のデータ分析。y を予測し、duration のチェックを外し、ほかの列をすべて入力にして、分類、10 分を選んだところ](./img/bank-marketing-analyze.png)

学習が終わると、ページは**予測結果サマリー**に進みます。

## 結果を読む

![私たちの実行の予測結果サマリー。5 段階中 1、正解率は約 90%(いつも最も多い答えを選ぶと 88%)、役に立った入力する列の上位は contact と month](./img/bank-marketing-summary.png)

私たちの実行では次のとおりでした。

- **評価**: 5 段階中 1。「学習に使わなかった行で、モデルは約 90% 正解しました。いつも最も多い答えを選んだ場合の正解率は 88% です。」
- **ガイド**: 「まだ単純な当て推量を超えられていません。予測する列が正しいか、入力する列がそれに関係しているかを確認して、もう一度実行してみましょう。」
- **このモデルについて**: 5 個のモデルの組み合わせ。試したモデル数 44、学習時間 8:15 です。
- **役に立った入力する列**: `contact` 17%、`month` 16%、`poutcome` 12%、`balance` 9%、`housing` 9%。

評価とガイドは、正解の割合だけでモデルを判断しています。電話の 88% は `no` で終わっているので、いつも `no` と答える「モデル」でも 88% 正解し、しかも「はい」と答える顧客を 1 人も見つけられません。評価は、この当て方から満点までのうち、モデルがどれだけ進んだかを表します。丸める前の値では、モデルの**正解率**(下で見る**指標**タブ)は 0.900、いつも `no` と答えた場合は学習データの 88.3% で正解するので、モデルが進んだのは (0.900 − 0.883) / (1 − 0.883) ≈ 0.14 です。星 2 つが始まる 0.2 より下です(計算式と区切りはサマリーの**評価の計算方法**にあります)。ガイドの助言は、正しい「はい/いいえ」を答えるためのモデルに向けたものです。電話をかける順のリストにとっては適切な物差しではなく、予測する列や入力する列を変える必要はありません。大事なのは、「はい」と答える顧客をモデルがリストの上位に置けるかです。

**詳細を開く**を押し、**指標**タブを開きます。モデルが学習に使わなかった行で測った値が並んでいます。私たちの実行では次のとおりでした。

- **AUC** 0.81(0.5 は当て推量、1 は完璧): `yes` で終わった電話と `no` で終わった電話を 1 件ずつ取り出すと、約 81% の割合で、`yes` の電話のほうに高い確率を付けます。
- **上位 10% のリフト** 4.5: モデルが最も見込みがあると見た上位 10% の電話は、平均の 4.5 倍の割合で `yes` で終わっていました。全体の 12% に対して、約 53% です。この 10% に、`yes` で終わった電話全体の約 45% が入っています。
- **混同行列**: `yes` で終わった 5,274 件のうち、モデルは 1,471 件(28%)を `yes` と答え、3,803 件を見逃しました。`no` で終わった 39,917 件のうち、`yes` と答えたのは 723 件(2%)です。`yes` と答えた 2,194 件のうち、1,471 件(67%)が実際に `yes` で終わっていました(**適合率** 0.670)。

つまり、正解の割合では単純な当て推量をあまり上回りませんが、並べる力はあります。リストの上位 10% に電話すれば、無作為に電話するより約 4.5 倍の割合で「はい」と答える顧客に当たります。一方、`yes`/`no` の答えだけを見ると、そうした顧客の多くを見逃します。これらの値は、同じデータの行を順に取り分けながら学習して測ったもので、行は 2008〜2010 年の電話全体から取られています。後のキャンペーンでは、モデルの成績が下がるかもしれません(下の 3 つ目のモデルを参照)。銀行が実際に頼る前には、学習に使っていないキャンペーンで確かめるべきです。

`yes`/`no` の答えは、2 つのうち確率の高いほうです(モデルの**予測クラスの決め方**の設定は**最も確率の高いクラス**です)。つまりモデルは、「はい」のほうが「いいえ」より起こりやすいと見たときだけ `yes` と答えます。コールセンターがこの区切りに従う必要はありません。1 日にかけられる電話の数が決まっているなら、確率で顧客を並べて上から順に電話できます。

**役に立った入力する列**には「予測を最も動かした列と、全列の効果に対するその割合です。」という説明が付いています。Fione は学習のすぐ後に(私たちの実行では約 6 秒後)、学習データの行でモデルの予測を自動的に説明し、この割合を求めます。連絡の手段(`contact`)と電話をかけた月(`month`)が上位で、以前のキャンペーンの結果(`poutcome`)、残高(`balance`)、住宅ローンの有無(`housing`)が続きます。この説明が終わるまでは、サマリーに「モデルが最も頼りにした列と、その割合です。」という説明の付いた、学習そのものの尺度による別の一覧が表示されます。この一覧は**重要度**タブに残ります(私たちの実行では `month` 17%、`poutcome` 12%、`balance` 12%、`day` 11%、`contact` 10%)。

`duration` が何をするかを見るため、`duration` をチェックしたまま、同じ方法で 2 つ目のモデルを学習しました。結果は 5 段階中 2 で、約 92% 正解し、並べる力もずっと高くなりました(**AUC** 0.94、**上位 10% のリフト** 5.6)。役に立った入力する列の最上位は `duration` で、30% でした。`yes` で終わった 5,274 件のうち 2,835 件を見つけています(`duration` なしでは 1,471 件)。このモデルが良く見えるのは、通話がどれだけ続いたか、つまり電話が終わってから、答えと一緒にわかる値を教えられているからです。誰に電話するかを決めるのには使えないので、その点数は、電話をかける順のリストがどれだけうまくいくかについて何も語りません。

一覧の上位にある `contact` と `month` は、どちらも電話をかけた時期とも結び付いています。`contact` は初めのほうの行ではすべて `unknown` で、`yes` の割合は月によって 7% から 52% まで違います。モデルがこれらにどれだけ頼っているかを見るため、`contact`、`day`、`month` を除いて(`duration` も除いて)、同じ方法で 3 つ目のモデルを学習しました。結果は同じく 5 段階中 1 で、約 90% 正解しましたが、並べる力は下がりました(**AUC** 0.76、**上位 10% のリフト** 4.1)。`yes` で終わった 5,274 件のうち 1,177 件を見つけ(これらの列ありでは 1,471 件)、`no` で終わった電話のうち 601 件を `yes` と答えました(これらの列ありでは 723 件)。つまりこのデータでは、この 3 列はモデルの役に立っています。ただし、その一部は、携帯電話にかけるといった銀行が繰り返せることではなく、それぞれのキャンペーンをいつ行ったかから来ているのかもしれません。このデータでは両者を区別できません。これらの列は電話の前にわかるので残しますが、実際に頼る前に後のキャンペーンで確かめるべき理由がもう 1 つ増えます。

## 予測する

取り分けた 20 件を予測します。

1. **予測結果サマリー**で**予測する**を押します。
2. `new-clients.csv` を選んで**アップロード**を押します。Fione は「new-clients」(20 行)にモデルに必要な列がすべてあると表示し、`duration` と `y` に**モデルでは未使用**の印を付けます。**結果に含める列**で `y` をチェックしたままにしておくと、予測と実際の結果を比べられます。
3. **予測を実行**を押します。**予測結果**に 20 行 × 20 列と表示され、**predict_new-clients.csv をダウンロード**が現れます。

`predict` が答え、`p_yes` が「はい」の確率です。私たちの実行での 20 行のうち 5 行を示します。

| 行 | `age` | `job` | `poutcome` | `p_yes` | `predict` | `y`(実際の結果) |
|---|---|---|---|---|---|---|
| 1 | 75 | `retired` | `failure` | 0.26 | `no` | `yes` |
| 3 | 28 | `self-employed` | `success` | 0.65 | `yes` | `yes` |
| 5 | 68 | `retired` | `success` | 0.76 | `yes` | `yes` |
| 9 | 34 | `blue-collar` | `other` | 0.38 | `no` | `no` |
| 19 | 57 | `blue-collar` | `unknown` | 0.05 | `no` | `no` |

モデルは 20 件のうち 4 件を `yes` と答え、4 件とも `yes` で終わっていました。以前のキャンペーンの結果が `success` だった 4 人です。`p_yes` で並べると、上位 5 件はすべて `yes` で終わり、`no` で終わった 5 件は 6 番目、10 番目、14 番目、17 番目、20 番目でした。`yes` で終わった残りの 11 件は、`p_yes` が 0.06〜0.47 で、`predict` は `no` でした。ファイルの最後のこれらの電話は、モデルが学んだ電話よりずっと多く `yes` で終わっていて、モデルの確率はそれに追いついていません。確率の平均は 0.31 でしたが、実際には 20 件中 15 件が「はい」と答えています。確率の値そのものより、リストの順のほうがよく当たっていました。表の下の**なぜこの予測になったか**には、先頭 5 行それぞれの予測を最も動かした列が表示されます。1 行目は予測の平均 8.4% から始まり、`age`(値 75)が確率を 10.4 ポイント、`contact`(値 cellular)が 3.1 ポイント上げ、`poutcome`(値 failure)が 2.7 ポイント下げて、最終的に 26.0% になります。

## API として動かす

**自分のシステムで使う**の**サービング用ファイルをダウンロード**を押します。[概要](/ja/guide/practical/#モデルを-api-として動かす) のとおり、ファイルごとに専用のディレクトリへ展開し、そこでカードに表示されたコマンドを実行します。ファイル名は自分のものに置き換えてください。私たちのモデルでは次のとおりです。

```sh
unzip fione-serving-y-model-2026-11-28-08-00-14.zip -d fione-serving-y-model-2026-11-28-08-00-14
cd fione-serving-y-model-2026-11-28-08-00-14
docker run --rm -p 8081:8080 -v "$PWD/model:/model:ro" ghcr.io/codelibs/fione-serving:snapshot
```

別のターミナルで、モデルが求める列を調べます。

```sh
curl -s localhost:8081/model
```

```json
{"names":["age","job","marital","education","default","balance","housing","loan","contact","day","month","campaign","pdays","previous","poutcome","y"],
 "domains":[null,["admin.","blue-collar","entrepreneur","housemaid","management","retired","self-employed","services","student","technician","unemployed","unknown"],["divorced","married","single"],["primary","secondary","tertiary","unknown"],["no","yes"],null,["no","yes"],["no","yes"],["cellular","telephone","unknown"],null,["apr","aug","dec","feb","jan","jul","jun","mar","may","nov","oct","sep"],null,null,null,["failure","other","success","unknown"],["no","yes"]],
 "responseColumn":"y","category":"Binomial","nclasses":2,"nfeatures":15, ...}
```

`duration` は `names` にありません。モデルはこの列を使わないからです。`new-clients.csv` の 5 行目と 19 行目、`yes` で終わった電話と `no` で終わった電話を送ります。

```sh
curl -s -X POST localhost:8081/invocations -H 'Content-Type: application/json' -d '{"instances":[{"age":68,"job":"retired","marital":"married","education":"secondary","default":"no","balance":1146,"housing":"no","loan":"no","contact":"cellular","day":16,"month":"nov","campaign":1,"pdays":187,"previous":6,"poutcome":"success"},{"age":57,"job":"blue-collar","marital":"married","education":"secondary","default":"no","balance":668,"housing":"no","loan":"no","contact":"telephone","day":17,"month":"nov","campaign":4,"pdays":-1,"previous":0,"poutcome":"unknown"}]}'
```

```json
{"predictions":[{"label":"yes","index":1,"class_probabilities":[0.23891617786208774,0.7610838221379123]},{"label":"no","index":0,"class_probabilities":[0.9470038467333884,0.05299615326661148]}]}
```

`class_probabilities` は `domains` にある `y` のクラスの順(`no`、`yes`)に並ぶので、2 つ目の数字が「はい」の確率です。0.76 と 0.05 で、**予測する**で得たこれらの行の `p_yes` と同じです。銀行のシステムからは顧客ごとの値を送り、自社の顧客番号を答えの横に保ったまま、この数字で電話のリストを並べます。

`default`、`housing`、`loan` は、CSV と同じく文字列の `"yes"` と `"no"` で送ってください。私たちの実行では、`"no"` の代わりに JSON の `false` を送ると、エラーにはならずに違う確率(0.75 と 0.04)が返りました。行に `duration` や `y` を加えても、数値を `"68"` のような文字列で送っても、同じ確率になりました。

## AI ツールから使う

Claude や Codex などの AI ツールも、Fione の MCP エンドポイントを通して同じことができます。CSV のアップロード、学習、結果の確認、予測です。上と同じく、入力する列から `duration` を除くよう頼んでください。少数の顧客なら、`predict` ツールに上の 2 行のような行を渡すと、行ごとに `predict`、`p_no`、`p_yes` が返ります。上で学習したモデルについて MCP で直接呼ぶと、上の API と同じ確率(0.76 と 0.05)が返りました。クライアントのつなぎ方と頼み方は [MCP で AI ツールから AutoML を一通り実行する](/ja/guide/mcp) に、`predict` ツールは [新しい行を予測する](/ja/guide/mcp#新しい行を予測する) にあります。
