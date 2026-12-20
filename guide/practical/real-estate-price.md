---
title: "Practical guide: estimate condominium prices in Tokyo"
description: "Train a Fione model on MLIT's Japanese transaction price data to estimate used condominium prices in Tokyo, and check it on a later quarter's sales."
---

# Estimate condominium prices in Tokyo

Someone selling, buying, lending against or valuing a used condominium needs a fair price before the sale: an agent setting an asking price, a buyer judging an offer, a bank checking a loan. This guide trains a Fione model that estimates the price of a used condominium unit in Tokyo from where it is, its size, its age and its floor plan. The data is open data of the Japanese government, the transaction prices that Japan's Ministry of Land, Infrastructure, Transport and Tourism (MLIT) publishes. It goes from the download to a `curl` call of the served model, and checks the model on sales of a later quarter than the ones it learned from.

The file is a Japanese CSV: Shift_JIS text with Japanese column names and values. Fione reads it as it is, and this page explains each column in English next to its Japanese name. It is a regression, read as errors in yen, like the [rental demand guide](/guide/practical/bike-demand). Starting Fione from the published images and the general serving steps are in the [practical guides overview](/guide/practical/). This page shows what is particular to this use case.

## The business question

In the data used here, used condominium units in Tokyo sold in 2025 for 250,000 yen to 16,000,000,000 yen; half of them sold for 37,000,000 yen (3,700万円) or less. A business that can estimate the price of a unit from its description can act on it:

- set an asking price, or judge an offer, against what similar units sold for;
- check a valuation or a loan amount before it is approved;
- spot sales far above or below the usual price for a closer look.

The model answers one question per unit: what would it sell for? It returns a number in yen, such as 133,532,738 for a 70 ㎡ three-bedroom unit (3LDK) built in 2019, 7 minutes from Ariake station in Koto ward.

## Get the data

The data is the transaction price information (不動産取引価格情報) that MLIT publishes on its Real Estate Information Library site (不動産情報ライブラリ):

- Site: <https://www.reinfolib.mlit.go.jp/> (in Japanese; an English version is under "Language")
- Publisher: Ministry of Land, Infrastructure, Transport and Tourism (国土交通省)
- Terms: the site's terms of use (利用約款, in the site's menu) apply the [Public Data License 1.0 (公共データ利用規約（第1.0版）, PDL1.0)](https://www.digital.go.jp/resources/open_data/public_data_license_v1.0) to its content, which allows commercial use. The site's list of content sources (コンテンツの出典, in the menu) marks 不動産取引価格情報 as available for commercial use. The terms state that the Japanese text is authoritative.

The terms ask for this credit when you use the content, and, when you edit or process it, a separate note of the name of the content used and of the fact that it was edited or processed. We wrote the second line, the note, in the form of the terms' example:

> 出典：国土交通省　不動産情報ライブラリ（<https://www.reinfolib.mlit.go.jp/>）
>
> 「不動産取引価格情報」（国土交通省）をもとに CodeLibs, Inc. 作成

The first line reads "Source: MLIT, Real Estate Information Library"; the second, "Created by CodeLibs, Inc. from MLIT's 'transaction price information'". What we changed: we left out one sale (see [The data](#the-data)) and set the sales of the fourth quarter of 2025 aside to try predictions on (see [Prepare the CSV](#prepare-the-csv)); no value was changed. The rows, figures and predictions on this page come from that processed data, not from MLIT. The site also offers contract price information (成約価格情報) from another source; this guide does not use it.

The download is not a fixed link: you choose what you want on a search page and press a button. On the site's top page, under 「不動産価格の情報をご覧になりたい方へ」 (for property price information), press 「データの検索・ダウンロード」 (search and download data). On the page that opens, 「不動産価格（取引価格・成約価格）情報の検索・ダウンロード」, set the search conditions (検索条件設定). We used the Japanese version of the site; the labels below are its own:

1. 地域 (area): keep 「住所からの場合」 (by address), choose 「東京都」 (Tokyo) as the prefecture and leave 「市区町村」 (municipality) and 「地区」 (district) as they are, for all of Tokyo.
2. 価格情報区分 (kind of price information): keep 「不動産取引価格情報」 checked and uncheck 「成約価格情報」, which is checked at first.
3. 種類 (kind of property): choose 「中古マンション等」 (used condominium units and the like).
4. 時期 (period): choose 「2025年第1四半期」 to 「2025年第4四半期」 (the first to the fourth quarter of 2025).
5. The page shows the number of sales found; on 28 November 2026 it was 16,915 (「現在の条件での検索結果：16,915件」). Press 「ダウンロード」 (download).

The browser saves `Tokyo_20251_20254.zip`. The site says the number of sales of each quarter may still change, the latest quarter most of all, so a later download can hold a few more rows than ours. MLIT also offers the same data over an API, which needs an API key you apply for; this guide does not use it.

Put the zip in an empty directory and, there:

```sh
unzip Tokyo_20251_20254.zip
```

The zip (297,625 bytes) holds one file, `Tokyo_20251_20254.csv` (3,097,833 bytes): comma-separated, in Shift_JIS (Windows code page 932), with a header and 16,915 rows of 21 columns. Text values are in double quotes and numbers are not. Read it with that encoding: Python's `cp932` codec reads it, while its stricter `shift_jis` codec stops at the `㎡` of the column `面積（㎡）`. Fione reads the file as it is: **Data analysis** shows the Japanese column names and values.

## The data

According to the site's explanation of the terms (制度と用語), the transaction prices come from MLIT's questionnaire to the parties of real estate sales, processed so that a property cannot be identified, and published every quarter. Each row of this file is the sale of one condominium unit.

| Column | In English | What it holds |
|---|---|---|
| `種類` | Kind | `中古マンション等` in every row |
| `価格情報区分` | Kind of price information | `不動産取引価格情報` in every row |
| `市区町村コード` | Municipality code | Such as `13101`; 50 values |
| `都道府県名` | Prefecture | `東京都` (Tokyo) in every row |
| `市区町村名` | Municipality | Such as `千代田区` (Chiyoda ward) or `八王子市` (Hachioji city); 50 values |
| `地区名` | District | Such as `飯田橋`; 1,090 values |
| `最寄駅：名称` | Nearest station | Such as `飯田橋`; 581 values |
| `最寄駅：距離（分）` | Time to the nearest station (minutes) | `0` to `29` minutes; above that, a range: `30分～60分` (30 to 60 minutes), `1H～1H30`, `1H30～2H` or `2H～` |
| `取引価格（総額）` | Total price | The answer, in yen (see below) |
| `間取り` | Floor plan | Such as `１Ｋ` (one room and a kitchen) or `３ＬＤＫ` (three rooms and a living-dining-kitchen); empty in 8% of the rows |
| `面積（㎡）` | Floor area (m²) | The unit's floor area, `10` to `640` |
| `建築年` | Year built | Such as `2003年` (the year and the character for year); `戦前` (before the war) for 1945 or earlier; empty in 2.4% |
| `建物の構造` | Structure | Such as `ＲＣ` (reinforced concrete) or `ＳＲＣ` (steel-framed reinforced concrete) |
| `用途` | Current use | Such as `住宅` (housing); empty in 17% |
| `今後の利用目的` | Intended use | Such as `住宅` |
| `都市計画` | Zoning | Such as `商業` (commercial) or `１中住専` (a residential zone) |
| `建ぺい率（％）`, `容積率（％）` | Building coverage and floor area ratios (%) | Such as `80` and `500` |
| `取引時期` | Quarter of the sale | Such as `2025年第4四半期` (the fourth quarter of 2025) |
| `改装` | Renovation | `改装済み` (renovated) or `未改装` (not renovated); empty in 19% |
| `取引の事情等` | Circumstances | Filled in 58 rows only, such as `調停・競売等` (court mediation, auction and the like) |

The site's explanation gives the price as the total of the sale in units of 10,000 yen (万円), without fees, rounded to its first two digits, and says that no other correction is made. In the CSV the price is in yen: `24000000` is 24,000,000 yen (2,400万円), and every price in the file has at most two significant digits. The floor area is given in steps of 5 ㎡ under 200 ㎡. The site's note on the circumstances column says it is filled only when the questionnaire found such information.

Three rows: the first two of the file, both in Chiyoda ward, and a three-bedroom unit in Ariake, Koto ward:

```csv
"種類","価格情報区分","市区町村コード","都道府県名","市区町村名","地区名","最寄駅：名称","最寄駅：距離（分）","取引価格（総額）","間取り","面積（㎡）","建築年","建物の構造","用途","今後の利用目的","都市計画","建ぺい率（％）","容積率（％）","取引時期","改装","取引の事情等"
"中古マンション等","不動産取引価格情報","13101","東京都","千代田区","飯田橋","飯田橋",5,24000000,"１Ｋ",20,"2003年","ＲＣ","","住宅","商業",80,500,"2025年第4四半期","改装済み",""
"中古マンション等","不動産取引価格情報","13101","東京都","千代田区","飯田橋","飯田橋",2,7600000,"１Ｋ",15,"1982年","ＳＲＣ","住宅","","商業",80,700,"2025年第4四半期","改装済み",""
"中古マンション等","不動産取引価格情報","13108","東京都","江東区","有明","有明テニスの森",8,120000000,"３ＬＤＫ",70,"2010年","ＲＣ","住宅","住宅","準工業",60,300,"2025年第3四半期","未改装",""
```

Before training, look at four things.

First, columns computed from the price. Whether to keep a column depends on two things: is the value known at the moment you predict, and is it computed from the outcome you are predicting? A download of all kinds of property (「すべて」) also has `坪単価` (price per tsubo) and `取引価格（㎡単価）` (price per ㎡), which the site describes as the total price divided by the land area: they are the answer in another form, and would have to be left out. The file of 中古マンション等 has neither, and none of its 21 columns is computed from the price. Two columns still need the first check, because they describe the sale itself: `今後の利用目的` (the use planned after the sale) and `取引の事情等` (circumstances such as an auction). If you price a unit before it is sold, you may not know them; then uncheck them. In our run they mattered little to the model (0.36% and 0.35% on the **Importance** tab), but a value still moves the estimate: for the Ariake unit, `調停・競売等` gave 110,088,374 yen instead of 133,532,738, and `その他` (other) as the planned use 120,706,335.

Second, one extreme sale. One unit in Jingumae, Shibuya ward, sold in the second quarter for 16,000,000,000 yen: 160 ㎡, so 100,000,000 yen per ㎡, more than four times the next highest (about 23,000,000 yen per ㎡). The site corrects nothing but rounding, so we cannot tell whether it is a real price. This one row holds most of the spread of the prices: the standard deviation of the first three quarters is 158,371,784 yen with it and 72,011,334 yen without it. Fione's rating compares the model's error with that spread, and squares each error, so this row alone would decide it (see [Read the results](#read-the-results)). We leave it out: the command in [Prepare the CSV](#prepare-the-csv) drops sales above 50,000,000 yen per ㎡, which in this file is that one row.

Third, the quarter of the sale. `取引時期` is known when you price a unit, but this guide trains on the first three quarters and predicts the fourth, so every row to predict would carry a value the model has never seen. Uncheck it. The model then gives prices at the level of the quarters it learned from, and in this file the prices per ㎡ rose through the year (the median per ㎡ went from about 1,040,000 yen in the first quarter to 1,100,000 yen in the fourth).

Fourth, text in number columns. `建築年` holds `2003年` and `戦前`, and `最寄駅：距離（分）` mixes minutes with ranges such as `30分～60分`, so Fione reads both as **Category**. We tried turning them into numbers (the year alone, and the first minute of each range) and trained the same way: the cross-validation error was about the same (**MAE** 9,010,004 yen, against 9,128,781 for the file as it is in a run with the same settings). For `建築年` we read the reason in the training job's notices, "derived features: text shape of 建築年, target rates of text values": in Fione's code, the text shape of a column includes the first number in its text, here the year. So the file stays as it is.

## Prepare the CSV

Keep the sales of the fourth quarter of 2025 apart, so that you can later predict sales the model never learned from, and leave out the one extreme sale. This `python3` command keeps every line of the file as it is, in Shift_JIS, and writes `train.csv` (the first three quarters) and `new-sales.csv` (the fourth quarter), both with the header:

```sh
python3 - <<'PY'
import csv
lines = open("Tokyo_20251_20254.csv", "rb").read().splitlines(keepends=True)
header = next(csv.reader([lines[0].decode("cp932")]))
price, area, when = (header.index(n) for n in ("取引価格（総額）", "面積（㎡）", "取引時期"))
with open("train.csv", "wb") as train, open("new-sales.csv", "wb") as new:
    train.write(lines[0])
    new.write(lines[0])
    for line in lines[1:]:
        row = next(csv.reader([line.decode("cp932")]))
        if int(row[price]) > 50_000_000 * int(row[area]):
            continue
        (new if row[when] == "2025年第4四半期" else train).write(line)
PY
wc -l train.csv new-sales.csv
```

```text
   12777 train.csv
    4139 new-sales.csv
   16916 total
```

`train.csv` holds 12,776 sales and `new-sales.csv` 4,138, each with the header line. The fourth quarter is later than every sale the model learns from, as when a model trained on past sales prices the next ones. The command reads this file only: a file with a floor area such as `2,000㎡以上` (2,000 ㎡ or more), possible in other kinds of property, would stop it.

## Train the model

**Learning the target** is on **Training settings**, not on the guided **Data analysis** page.

1. On **Projects**, create a project (we named it `real-estate-price`) and open it.
2. Press **Upload training data**, choose `train.csv` and press **Upload and analyze**. **Data analysis** shows 12,776 rows, 21 columns and 7.4% empty cells, with the Japanese column names. At this point the last column, `取引の事情等`, is the column to predict, so it also says "The column to predict is empty in 12737 rows. Training refuses it: …". You choose the column to predict in step 4 below.
3. Choose **Detailed** under **View** in the account menu (your name, top right), then follow **Advanced settings: every training parameter** on **Data analysis**. **Training settings** opens.
4. Under **Column to predict**, choose `取引価格（総額）`. Fione says "The values to predict are 0 or more and skewed. If your score is a relative error (such as RMSLE), set "Learning the target" to Logarithm."
5. Under **Prediction type**, choose **Regression**.
6. Under **Which columns should the model learn from?**, Fione has unchecked `種類`, `価格情報区分` and `都道府県名` ("Has the same value in every row, so it cannot help predict.") and checked the other 17. Uncheck `取引時期`.
7. Under **Maximum run time (minutes)**, enter `10`. Fione starts at 3, its recommendation for this size of data; a longer run can try more models.
8. Under **Learning the target**, choose **Logarithm (log1p)**. A price is judged by how far off it is relative to the price: 5,000,000 yen off is a lot on a 20,000,000 yen unit and little on a 200,000,000 yen one. With the logarithm, the models learn that relative size of the errors (see the comparison in [Read the results](#read-the-results)).
9. Press **Start training**.

![Training settings for train.csv, with 取引価格（総額） to predict, Regression, 種類, 価格情報区分, 都道府県名 and 取引時期 unchecked, a maximum run time of 10 minutes and Logarithm (log1p) for Learning the target](./img/real-estate-price-settings.png)

Under **Learning the target**: ""Logarithm" learns log(1 + value) of the column to predict and gives predictions in its own units again. It suits values of 0 or more that are skewed and scored by relative error (such as RMSLE); every value must be above -1. For regression only." The predictions, the rating and the **Metrics** tab are all in yen. The training job notes that the models are still ranked by their error in yen: "the models learn the target as log1p, but sort_metric 'rmse' ranks them in the target's own units". In our run, the training job's page (**Training job** on the **Overview** tab of **Open advanced details**, then **See details**) also noted that the rows of one municipality are together in the file:

> '市区町村コード' never decreases down the rows and each of its 50 values covers about 256 rows, so the rows may be sorted by time, or the rows of one value may belong together. The validation shuffles the rows: if the model will predict rows from later times or other groups, the score is probably much better than it will be; name that column as time_column, or as cv_group_column if the rows of one value belong together

The file is in the order of the municipality code, not of time, and every sale in `new-sales.csv` is in a municipality the model learned from, so we left the validation at random. To price units in municipalities the model has not seen, check it on those, or keep the rows of a municipality together (**Keep related rows together by**).

## Read the results

![The Prediction summary of our run: 3 out of 5, typically off by about 33,313,382 against 72,011,334 for always guessing the average, with 面積（㎡） and 建築年 at the top of the most useful inputs](./img/real-estate-price-summary.png)

In our run:

- **Rating**: 3 out of 5. "On rows it did not learn from, the model's predictions were typically off by about 33,313,382. Always guessing the average would be off by about 72,011,334."
- **Guide**: "Not bad! The model is useful. More data or a longer run may make it better still."
- **About this model**: a blend of 7 models, 187 models tried, training time 7:52.
- **Most useful inputs**: `面積（㎡）` (floor area) 35%, `建築年` (year built) 17%, `市区町村名` (municipality) 13%, `市区町村コード` (municipality code) 10%, `地区名` (district) 6%.

The figures are in yen. The simple guess is the average price, about 55,000,000 yen for every unit; its typical error is 72,011,334 yen, the spread of the prices in `train.csv`. The model's typical error on the sales it did not learn from is 33,313,382 yen. The rating is 1 − 33.3 / 72.0 ≈ 0.54, in the band of 3 stars (0.4 to 0.6; **How is the rating calculated?** on the summary gives the formula and the bands). The RMSE squares each error before averaging, so it is much larger than the average error below; we take this to mean that a few large misses, likely on very expensive units, weigh heavily in it.

Press **Open advanced details** and open the **Metrics** tab. Its figures are "Measured on rows the models did not learn from (cross-validation), for the final blend.", here "From the cross-validation predictions of 12,776 training rows." In our run:

- **RMSE** 33,313,382 yen: "Typical size of the error, in the column's own units. Lower is better." The figure the rating uses.
- **MAE** 9,094,841 yen: "Average size of the error, in the column's own units. Lower is better." On average, the estimate was about 9,100,000 yen off.
- **Median absolute error** 3,985,177 yen: for half of the units the estimate was within about 4,000,000 yen.
- **MAPE** 0.173: "Average error as a share of the true value (0.1 is 10%). Needs values other than 0. Lower is better." On average the estimate was 17% off the price.
- **R²** 0.79: "Share of the variation explained: 1 is perfect, 0 is no better than the average."

For pricing, the median error and MAPE are the figures to use: they say how far off the estimate for one unit typically is, in yen and as a share of its price. The **Residuals** part of the tab shows that the estimates were furthest below the price at the top: for the tenth of the units with the highest estimates (171,111,000 yen on average), the actual prices were on average 16,742,500 yen higher.

**Most useful inputs** is captioned "The columns that moved the predictions most, as a share of all the columns' effect." Fione works this out on its own shortly after training (about 33 seconds after it in our run), by explaining the model's predictions on rows of the training data. The floor area comes first: a larger unit costs more. The year built, the municipality and its code, and the district follow: where the unit is and how old it is. Until that explanation is done, the summary shows a different list instead, captioned "The columns the model relied on most, as a share of all it used." and based on the training's own measure; that list stays on the **Importance** tab (in our run `面積（㎡）` 23%, `地区名` 21%, `建築年` 15%, `市区町村名` 11%, `最寄駅：名称` 9%, `市区町村コード` 8%, and smaller shares for the rest).

Two more runs show what the choices above change. Each used the same inputs and run time:

- With the extreme sale: trained on the first three quarters with the 16,000,000,000 yen sale kept, the model got 1 out of 5: "typically off by about 137,729,236. Always guessing the average would be off by about 158,371,784.", with the guide "This model could not beat a simple guess yet. Check that the column to predict is the right one and that the input columns relate to it, then run again." Its other figures barely moved (**MAE** 10,303,513 yen, **Median absolute error** 4,037,262 yen, **MAPE** 0.173), and on the fourth quarter it did as well as the model above (see [Make predictions](#make-predictions)). Its **Residuals** show one row predicted about 15,000,000,000 yen too low, the last bin; by our arithmetic, that one error alone makes an RMSE of about 130,000,000 yen over the 12,777 rows. So the one sale made both the typical error and the spread, and so the rating, while the model itself was about the same.
- With **Learning the target** at **As it is**: without the logarithm, the model also got 3 out of 5 ("typically off by about 33,942,688"), but its typical unit was further off: **MAE** 11,048,665 yen, **Median absolute error** 5,320,185 yen and **MAPE** 0.244, against 9,094,841, 3,985,177 and 0.173 above.

## Make predictions

Predict the 4,138 sales of the fourth quarter of 2025 you set aside:

1. On the **Prediction summary**, press **Make predictions**.
2. Choose `new-sales.csv` and press **Upload**. Fione says that "new-sales" (4,138 rows) has every column the model needs, and marks `種類`, `価格情報区分`, `都道府県名`, `取引価格（総額）` and `取引時期` as **Not used by the model**. Keep `取引価格（総額）` checked under **Columns in the result**, so that you can compare each estimate with the price.
3. Press **Predict**. **Predictions** shows 4,138 rows × 24 columns and **Download predict_new-sales.csv**.

`predict` is the estimated price in yen. `predict_lower` and `predict_upper` are the ends of the [range of the prediction](/guide/automl#prediction-range). The file you download is UTF-8, not Shift_JIS like the file you uploaded. Some of the 4,138 rows in our run, by their place in the file:

| Row | Municipality and district | Floor plan, area | Built | `predict` (yen) | `取引価格（総額）` (yen) |
|---|---|---|---|---|---|
| 1 | Chiyoda ward, 飯田橋 | `１Ｋ`, 20 ㎡ | 2003 | 30,838,422 | 24,000,000 |
| 4 | Chiyoda ward, 一番町 | `１ＬＤＫ`, 30 ㎡ | 1977 | 35,102,501 | 58,000,000 |
| 1035 | Koto ward, 有明 | `３ＬＤＫ`, 70 ㎡ | 2019 | 133,532,738 | 130,000,000 |
| 1879 | Setagaya ward, 池尻 | `１Ｋ`, 15 ㎡ | 1984 | 12,973,357 | 13,000,000 |
| 3011 | Nerima ward, 旭丘 | `３ＬＤＫ`, 75 ㎡ | 2003 | 72,353,659 | 72,000,000 |
| 3581 | Hachioji city, 打越町 | `３ＬＤＫ`, 65 ㎡ | 2005 | 27,603,828 | 44,000,000 |

Over the 4,138 sales, which the model never learned from:

- Half of the estimates were within 11.8% of the price; 43% were within 10% and 73% within 20%; 4% were more than 50% off. In yen, half were within 4,357,268 yen.
- The estimates were 10,299,602 yen off on average (MAE) and 41,313,132 yen typically (RMSE). Always guessing the training average would have been off by 36,609,218 and 81,178,580.
- They were too low more often than too high: 62% of them were below the price, by 5.0% at the median, and they added up to 91% of the prices. Part of this may be the rise in prices through the year described in [The data](#the-data), since the model does not know the quarter.
- They were furthest off for the cheapest and the dearest units. Under 20,000,000 yen, the median error was 20% and the estimates were on average 49% too high; at 100,000,000 yen or more, 16% and 14% too low. Between 20,000,000 and 50,000,000 yen (half of the sales), the median error was 10%.

The model trained with the extreme sale gave almost the same results on these sales (half within 11.9%, MAE 10,303,389 yen), and the one trained on the price **As it is** did worse (half within 13.4%, 67% within 20%, MAE 11,659,668 yen).

The model works from the description in the file only. It does not know the floor, the view or the direction the unit faces, or what a renovation covered, and the file does not give them: row 4 above, a 30 ㎡ unit of 1977 in Ichibancho, sold for about 65% more than the estimate. Use the estimate as a starting point for a price, not as a valuation.

Under the table, **Why these predictions** shows, for the first 5 rows, the columns that moved each estimate most, in yen. For row 1 (a 20 ㎡ unit in Iidabashi) it starts from an average prediction of 39,464,394 yen; the floor area (`面積（㎡）`, value 20) lowers it by 23,694,133, the municipality (`市区町村名`, value `千代田区`) raises it by 6,331,285, its code (`市区町村コード`, value 13101) by 5,389,505, the floor plan (`間取り`, value `１Ｋ`) lowers it by 3,315,492 and the renovation (`改装`, value `改装済み`) raises it by 2,976,178; the other 11 columns together raise it by 3,686,681, ending at 30,838,418 (the downloaded file gives 30,838,422, a slightly different value). The sale price was 24,000,000 yen.

## Serve it as an API

Under **Serve it from your own system**, press **Download the serving bundle**. Unpack it into a directory of its own and run the command shown on the card there, as in the [overview](/guide/practical/#serve-the-model-and-call-the-api). Use the name of your file; for our model:

```sh
unzip fione-serving-model-2026-11-28-12-20-30.zip -d fione-serving-model-2026-11-28-12-20-30
cd fione-serving-model-2026-11-28-12-20-30
docker run --rm -p 8081:8080 -e FIONE_SERVING_API_KEY -v "$PWD/model:/model:ro" ghcr.io/codelibs/fione-serving:snapshot
```

In another terminal, ask which columns the model expects:

```sh
curl -s localhost:8081/model
```

```json
{"names":["市区町村コード","市区町村名","地区名","最寄駅：名称","最寄駅：距離（分）","間取り","面積（㎡）","建築年","建物の構造","用途","今後の利用目的","都市計画","建ぺい率（％）","容積率（％）","改装","取引の事情等","取引価格（総額）"],
 "domains":[null,["あきる野市","三鷹市","世田谷区", ...], ...],
 "responseColumn":"取引価格（総額）","category":"Regression","nclasses":1,"nfeatures":16, ...}
```

The column names are the Japanese ones of the file, and the JSON you send uses them as keys. Send rows 1035 and 3011 of `new-sales.csv`, the units in Ariake and in Asahigaoka:

```sh
curl -s -X POST localhost:8081/invocations -H 'Content-Type: application/json' -d '{"instances":[{"市区町村コード":13108,"市区町村名":"江東区","地区名":"有明","最寄駅：名称":"有明(東京)","最寄駅：距離（分）":"7","間取り":"３ＬＤＫ","面積（㎡）":70,"建築年":"2019年","建物の構造":"ＲＣ","用途":"住宅","今後の利用目的":"住宅","都市計画":"１種住居","建ぺい率（％）":60,"容積率（％）":300,"改装":"未改装","取引の事情等":null},{"市区町村コード":13120,"市区町村名":"練馬区","地区名":"旭丘","最寄駅：名称":"江古田","最寄駅：距離（分）":"8","間取り":"３ＬＤＫ","面積（㎡）":75,"建築年":"2003年","建物の構造":"ＳＲＣ","用途":"住宅","今後の利用目的":"住宅","都市計画":"近隣商業","建ぺい率（％）":80,"容積率（％）":400,"改装":"改装済み","取引の事情等":null}]}'
```

```json
{"predictions":[{"value":133532737.93675104, ...},{"value":72353658.93712375, ...}]}
```

`value` is the estimated price in yen: about 133,530,000 and 72,350,000, the same as `predict` for these rows under **Make predictions**. The `...` stands for `lower` and `upper`, the ends of the range of the prediction. A pricing tool would send the description of each unit it prices, and show the estimate next to the asking price.

Send each value as it is written in the file. In our run:

- Every column in `names` but the answer has to be in the row, even when it is empty: leaving out `取引の事情等` gave an error for the row ("missing columns"). Send an empty value as `null`, which gave the same price as **Make predictions**; an empty string `""` gave 106,860,176 yen for the Ariake unit instead (with an `unseen_value` entry in `warnings`).
- `建築年` as `"2019年"` gave 133,532,738 yen; as the number `2019` or the string `"2019"`, 117,679,391 yen; those two answers carry an `unseen_value` entry in `warnings`.
- Half-width letters where the file has full-width ones also changed the estimate: `"3LDK"` gave 122,971,410 yen and `"RC"` 129,108,398 yen, each with an `unseen_value` entry in `warnings`.
- `最寄駅：距離（分）` as the number `7` or the string `"7"`, and `市区町村コード` as a number or a string, gave the same value. Adding `取引時期` and `種類` to a row changed nothing.

## From an AI tool

AI tools such as Claude and Codex can do the same through Fione's MCP endpoint: upload the CSV, train, read the results and predict. Ask the tool to leave `取引時期` out of the inputs and to learn the target as a logarithm; `propose_training_config` takes it as `target_transform` `log1p`. Called directly over MCP for our `train.csv`, the proposal left out the three columns of one value by itself, but kept `取引時期`, kept `target_transform` at `none` and warned that "the target is not negative and skewed; if the score is a relative error (such as RMSLE), target_transform 'log1p' may help". Check both before you train. For a few units, the `predict` tool takes rows like the two above, with the Japanese column names, and returns `predict` for each. Called directly over MCP for the model trained above, it returned the same values as the API above (133,532,737.9 and 72,353,658.9). How to connect a client and what to ask is in [Run the AutoML loop from an AI tool with MCP](/guide/mcp), the proposal in [Proposals](/docs/mcp#proposals), and the `predict` tool in [Predicting new rows](/guide/mcp#predicting-new-rows).
