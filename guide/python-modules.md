---
title: Python modules for data operations
description: Run Fione's built-in Python modules (joins, calculated columns, forecast rows, text mining, k-means) on a dataset, or upload your own as an administrator.
---

# Python modules for data operations

A **Python module** is a data operation that runs as a job on the server: it takes a dataset and a few parameters and produces a new dataset. Fione comes with built-in modules for common table operations (joins, reshaping, calculated columns, values from earlier times, rolling statistics, ranks, the rows of a forecast several periods ahead), k-means and Gaussian mixture clustering, low-rank factorization and text mining (Japanese included), and administrators can upload their own.

A module never changes its input. Its result is saved as a new dataset in the same project, so you can inspect it, train on it or feed it to another module.

## Where to find them

Open the account menu and choose **Python modules**. Administrators always see this entry; other users see it when the view is set to **Detailed** (the **View** switch in the same menu). The page lists every module with its id, name, kind, parameters, source (**Built in** or **Uploaded**) and, for uploaded ones, its size and when it was uploaded.

![The Python modules page](./img/modules.png)

Everyone who can sign in can see the list. Running a module needs write access to the project, and uploading or deleting one needs the administrator role.

Modules run as jobs, started [from the web app](#run-from-the-web-app) or through the [Python client](/guide/sdk), the [REST API](/docs/rest-api) or an [MCP client](/guide/mcp). The **Join datasets** card of a project proposes a join for you to confirm, with no language model (see [Join datasets](/guide/automl#join-datasets)); so can the optional [assistant](/guide/assistant).

## Run a module from the web app {#run-from-the-web-app}

With write access to the project, open a dataset, press **Run a module** and choose one; or press **Run** next to a module on the **Python modules** page and then pick the dataset.

The form has one field for each of the module's parameters, named as on this page and in the API. It offers the dataset's columns where a parameter names columns, the project's datasets for a second dataset, and the trained module models for a `predict` module. A list takes one value per line, and a field left empty takes the module's default. Press **Run the module** to start the job. When it is done, **See the result** opens the new dataset. If it fails, **Back to the module settings** shows the form as you filled it in, with the job's message.

## Kinds of modules

| Kind | Label on the page | What it does |
|---|---|---|
| `frame` | Data operation | Turns a dataset into another dataset. |
| `train` | Trains a model | Turns a dataset into a new dataset **and** saves a small trained state, which Fione calls a module model. |
| `predict` | Predicts | Applies the state of a module model to a dataset. It takes the id of that state in `module_model_id`. |

The result of a `predict` module is saved as a dataset of type `predict`; the result of the others is saved as a `train` dataset. Unless you give a `name`, the new dataset is called `<module id>_<input dataset name>`.

## Built-in modules

### Data operations

| Id | Name | What it does |
|---|---|---|
| `cbind` | Combine columns | Puts the columns of a second dataset (`other_dataset_id`) beside the columns of the first. Both need the same number of rows. |
| `rbind` | Combine rows | Stacks the rows of a second dataset (`other_dataset_id`) under the first. Both need the same set of columns, in any order. |
| `concat` | Concatenate datasets | Combines two datasets side by side (`axis` 1, the default) or one under the other (`axis` 0; a column only one of them has is left empty in the other's rows, and the job names such columns). |
| `join` | Join datasets by key columns | Adds the columns of the other dataset to the rows with the same key. Every row of the first dataset stays. See [Joining](#joining). |
| `group` | Summarize rows by key | Reduces the rows that share a key to one row. See [Summarizing rows by key](#grouping). |
| `cslice` | Slice columns | Keeps the listed `columns`. |
| `rslice` | Slice rows | Keeps the rows that match `row_conditions`. |
| `replace` | Replace values | Sets `column` to `value` in the rows that match `row_conditions` (all rows if empty). |
| `rename` | Rename columns | Gives the listed `columns` the new `names`, in the same order, for example before stacking files whose column names differ. |
| `sort` | Sort | Sorts by `column` (`ascending`, `true` by default). Empty values go last. |
| `fillna` | Fill missing values | Fills gaps from the previous value (`method` `forward`, the default) or the next one (`backward`), down the columns (`axis` 0) or across a row (`axis` 1), filling at most `maxlen` missing cells in a row (default 1). |
| `floor` | Apply floor | Returns only the numeric `columns`, rounded down. |
| `cor` | Compute correlation | The correlation matrix of the numeric `columns` (`method` `pearson` or `spearman`). |
| `pivot` | Pivot table | One row per value of `index`, one column per value of `column`, filled from `value`. See [Reshaping](#reshaping). |
| `unpivot` | Unpivot columns into rows | Turns columns into rows: one row per input row and column. See [Reshaping](#reshaping). |
| `calc` | Add a calculated column | Adds the column `name`, computed by `expression` from other columns. See [Calculated columns](#calculated-columns). |
| `lag` | Add values from earlier times | Adds the values of `columns` at earlier times of `time`. See [Time and order](#time-and-order). |
| `rolling` | Add statistics of nearby values | Adds statistics of `columns` over the rows before, around or after each row in `order`. See [Time and order](#time-and-order). |
| `rank` | Add the rank within a group | Adds the rank of `column` within each group of `by`. See [Time and order](#time-and-order). |
| `forecast_rows` | Rows to forecast several periods ahead | Makes the rows that one model learns from, and predicts, to forecast a number for several periods. See [Forecasting several periods ahead](#forecasting). |
| `split` | Split into train, valid and test | Returns one `part` (`train`, `valid` or `test`) of a random split by `train_ratio`, `valid_ratio`, `test_ratio` (relative weights, 70, 15 and 15 by default) and `seed`. Rows keep their order. |
| `tokenize` | Tokenize text | Splits a text column (`target_column`) into one word per row, with an empty row after each text. `mode` decides how to split, as for [text mining](#text-mining). |

`row_conditions` is a text such as `age >= 30 & country == JP`: terms of the form `column operator value` (operators `==`, `!=`, `<`, `<=`, `>`, `>=`, with a space on each side) or `column is empty` / `column is not empty`, joined by `&` (and) and `|` (or); `&` binds tighter. Parentheses are not supported. A value with spaces, `&` or `|` is written in quotes (`country == "Trinidad & Tobago"`; quotes are optional otherwise), and the job notes a text value that no row of the column holds. An empty cell never matches a comparison, not even `!=`. An empty text matches every row. A date column is compared with a date written year-month-day: `ordered >= 2015-07-01`, or `ordered < 2015-07-01 08:30` with a time of day (without one it is midnight, in the time zone of the column if it has one). `replace` writes such a date into a date column the same way.

The modules that compute with columns (`calc`, `lag`, `rolling`, `rank`, `floor`, `cor` and the clustering modules below) need integer or float columns (booleans count as 1 and 0 in `calc`, and a date column is read there through `days`); the job fails and names a text or date column. Column names and types are checked when the job runs.

#### Joining

`join` matches the key in the first dataset with the key in the other one. Name one key column in `key`, or several that identify a row together in `keys`; in the other dataset, `other_key` or `other_keys` (the same names if both are empty). A row whose key is empty matches nothing, and a number key matches the same text (`7` matches `"7"`).

Each key may appear only once in the other dataset. If it appears more than once, set `summarize` to `true`: the other dataset is then reduced to one row per key, with the number of rows (`rows`), for each numeric column the statistics in `stats` (from `mean`, `min`, `max`, `sum`, `std`, `last` and `counts`; `mean,min,max,sum,counts` by default; `last` is the last value in row order), and for other columns the number of different values. `counts` adds, for a text column, the number of rows with each value (such as `kind_refund`): of every value when it has at most 500, else of the 500 found with the most keys, of those found with at least two. A whole number named like an id (`product_id`) is summarized as a text column is, and a text column with one value for almost every key also gives that value under its own name. The counts are left out, with a note, when they would take the result over the cell limit. With `columns`, only those columns of the other dataset are added or summarized. The job reports how many rows found no match.

With `summarize`, `time` (the column of the first dataset that says when each row is predicted) and `other_time` (the column of the other dataset that dates its records) make each row summarize only the records of its key that are **earlier** than its own `time`; with `span`, not more than that far back (days between dates, else the columns' own units). Both columns hold dates, or both numbers. A row with no earlier record, or no `time`, gets empty values, and the job says how many. The records are summarized in the order of their time, so `last` is the latest one.

#### Summarizing rows by key {#grouping}

`group` turns a table with several rows for each thing to predict (the readings of each sensor, the events of each incident) into one row per thing. Name the `key` column, or `keys` that identify a thing together. The columns in `keep`, such as the column to predict when it repeats on the rows of a key, keep their value under their own name. Every other column is summarized as in a summarizing join: the number of rows, the mean, minimum, maximum and sum of each number, and the number of different values of a text column. Name `stats` (also `std`, `last` and `counts`, the rows with each value of a text column of at most 500 values) to take others, and `columns` to summarize only those. Rows with an empty key are left out. Summarize the rows to predict with the same settings, without the column to predict in `keep`; with `counts`, the columns follow the values each dataset holds.

#### Reshaping

`pivot` takes `index`, `column` and `value`. When a cell gets more than one row, `agg` decides what it holds: `first` (the default; the job reports how many cells had more), `sum`, `mean`, `min`, `max` or `count`. Rows with an empty `index` or `column` are left out.

`unpivot` keeps the `keep` columns on every row and turns the other columns (or only those in `columns`) into two columns: `name` (default `variable`) with the column name and `value` (default `value`) with its value.

#### Calculated columns

`calc` adds the float column `name` (which must not exist yet) from `expression`, for example `price * quantity` or `where(age >= 65, 1, 0)`:

- Column names are written as they are; a name with spaces or symbols, or one that is not a plain word, is written `col("unit price")`.
- Arithmetic `+ - * / **`; comparisons `== != < <= > >=` and logic `&`, `|`, `~` give 1 or 0. Put each comparison in parentheses before joining it with `&` or `|`. A text column is compared with quoted text by `==` or `!=`, such as `team == "home"`.
- Functions: `abs`, `sqrt`, `log`, `log1p`, `exp`, `floor`, `sin`, `cos`, `radians`, `min2(a, b)`, `max2(a, b)`, `mod2(a, b)`, `atan2(y, x)`, `clip(x, lo, hi)`, `isnull(x)`, `where(cond, x, y)` and the constant `nan`.
- `days(column)` gives the days since 1970-01-01 of a column of dates, of text written year-month-day (`2015-07-01`, with a time of day if you like), or of whole numbers that training reads as dates (`20150701`, Unix seconds or milliseconds), with the time of day as a fraction and empty for a missing date. The difference of two such columns is the days between them, for example `days(shipped) - days(ordered)`. Text in another order (`7/1/2015`) is refused, since it could be read as two different days.
- Row functions `rowsum`, `rowmean`, `rowcount`, `rowmax` and `rowmin` take values and quoted name patterns, such as `rowsum("score_*")` or `rowmax("p_*")`, and skip empty values.
- `rownumber()` is the position of the row, 1 for the first.
- `number(column)` is the first number in each text value (`-3.5 kg` gives -3.5). A comma ends it, so `1,200` gives 1.
- `listmean`, `listmin`, `listmax`, `liststd` and `listquantile(column, q)` (q from 0 to 1) summarize a column whose values are JSON lists of numbers, such as `[1.5, 2, 3]`.

A result that comes out infinite (division by zero, `log(0)`) is left empty, and the job reports how many rows that happened in.

#### Time and order

`lag` adds `<column>_lag<k>`: the value of each of `columns` `k` steps of `time` earlier, for each `k` in `lags` (comma-separated, `1` by default), within each group of `by`. `time` holds whole numbers, numbers `step` apart, or dates (one step is a day, so weekly data uses `step` 7). Rows of a group with the same time are first reduced to their `mean` or `sum` (`how`). The value is empty when no row has that earlier time, and the job reports a lag column that is empty on nearly every row.

`rolling` adds `<column>_<side><window>_<stat>` (or `<column>_<side>_span<span>_<stat>`) for each of `columns`, ordered by `order` (numbers or dates) within each group of `by`:

- `window` counts rows, or `span` counts the distance in `order` (days for dates); give exactly one of them.
- `side` is `before` (the earlier rows, not the row itself; the default), `after` (the later rows) or `around` (an odd `window` centred on the row, which is included). `after` and `around` read later rows, so they do not suit forecasting.
- `stats` is a comma-separated list from `mean`, `std`, `min`, `max`, `sum` and `count` (`mean` by default).

`rank` adds `<column>_rank`, a percentile from 1/n to 1 (`how` `percent`, the default), or `<column>_dense_rank`, 1, 2, 3 with ties sharing a rank (`how` `dense`), within each group of `by`. With `among`, each group of `among` is first reduced to its mean and ranked as one.

### Mining a text column {#text-mining}

These modules read the words of a text column (`target_column`). They describe the text; [training reads text columns](/guide/automl#text-columns) on its own.

| Id | Name | What it makes |
|---|---|---|
| `term_frequency` | Term frequency and TF-IDF | A table of `term`, `count`, `documents` (the rows that hold it) and `tfidf` (the count times a weight that is larger for a word found in few rows), over the whole column or for each value of `group_column`. It keeps the `max_terms` (1000) most frequent words. |
| `cooccurrence` | Word co-occurrence | Pairs of words found in the same rows: `term_1`, `term_2`, the number of rows (`documents`) and the Jaccard similarity (`jaccard`). Only the `max_terms` (500, at most 2000) words in the most rows are paired; a pair needs `min_documents` (2) rows, and at most `max_pairs` (1000) are kept. |
| `topics_train` | Topics (train) | Finds `n_topics` (5, at most 100) groups of words that go together. Each row gets its main `topic`, that topic's `topic_words` and a weight for each topic (`topic_1`, `topic_2` and so on), and the finished job lists the top words of each topic. It keeps a module model. |
| `topics_predict` | Topics (assign) | Applies that model (`module_model_id`) to other rows. |

With the topic modules, name the input columns to keep in `output_columns`.

The `mode` parameter says how a text is split into words. `term_frequency`, `cooccurrence`, `topics_train` and `tokenize` take it; `topics_predict` splits text as its model did.

- `auto`, the default, reads a column as Japanese when at least one text in ten holds hiragana or katakana, and as `word` otherwise.
- `japanese` splits Japanese text into words, with verbs and adjectives in their dictionary form, and leaves out spaces and punctuation. Full-width letters and half-width kana become the usual ones.
- `word` takes runs of letters, digits and `_`, and `whitespace` splits at spaces, for languages written with spaces. `delimiter` splits at the text in `delimiter`.

Other parameters: `lower_case`, `min_word_len`, `stop_words` (words to leave out), `use_stop_words` (leaves out common English words) and, in `japanese` mode, `content_words` (keeps only nouns other than numbers, verbs, adjectives and adverbs, without common words such as する and こと). `tokenize` starts with `lower_case`, `use_stop_words` and `content_words` off; `term_frequency`, `cooccurrence` and `topics_train` start with them on, and `topics_predict` uses the settings of its model.

### Forecasting several periods ahead {#forecasting}

To forecast a number for several periods at once (the sales of every shop over the next 12 months, say), use `forecast_rows`. It reads a table with one row per date of each series.

| Parameter | |
|---|---|
| `time` | the column of dates: a date column, or text such as `2015-07-01` |
| `target` | the number to forecast |
| `by` | the columns that identify a series, such as the shop; empty for a single series |
| `horizon` | how many periods ahead to forecast (1 to 1000) |
| `mode` | `train` (the default): the rows to learn from; `forecast`: the rows to predict |
| `lags` | how many of the latest values each row holds (7 by default, at most 100) |
| `season` | periods in one cycle. 0, the default, takes 7 for daily dates, 52 for weekly, 12 for monthly, 6 for two-monthly and 4 for quarterly ones; 1 means none |
| `known` | columns whose value for a date is settled before that date, such as a price, a planned promotion or a holiday (at most 50); each row holds the value at the date forecast |

An attribute of a series that never changes (the region of a shop) can be named in `by` with the series columns, and is then on every row. Other columns of the table are left out.

1. Run it with `mode` `train`. Each row of the result is what was known of a series at one date, the number of periods ahead (`steps_ahead`), the date so reached (under the name of the date column) and the value of that date (under the name of the target). What was known is the latest values (`sales_last1` to `sales_last7`) and their mean. With a cycle it also holds the mean of the last cycle and the latest value a whole number of cycles before the date (such as `sales_season12` for monthly dates).
2. Train a model on that dataset: switch to the [detailed view](/guide/automl#detailed-view), open the dataset, press **Train a model on this dataset**, choose the target as the column to predict and the date column in **Order of the rows in time** (`time_column`). Do not leave that out: the value of one date is in several rows, so validation on shuffled rows scores far too well. Do not set **Keep related rows together by**. Keep every input checked: the season column can repeat the value to forecast, but it holds only earlier values.
3. Run the module on the same history again with `mode` `forecast` and every other setting as before. The result has one row for each period to forecast of each series, without the target. With `known` columns, first add to the history one row for each period to forecast of each series, with those values and an empty target; a period without such a row is forecast with the values empty, and the job says how many.
4. On the model, press **Make predictions**, choose that dataset (**Use this dataset**), keep the series and date columns in the result, and press **Predict**.

The dates must be whole days, evenly spaced in the same way in every series: daily, weekly, monthly by calendar month (on one day of the month, or at month ends), or another fixed number of days or months. The smallest step between two dates is the period. A period with no row, or with an empty target, stays empty: it is not filled or skipped over. Each series is forecast from its own last value, so rows at the end with an empty target are among the periods forecast. To see how good the forecast is, leave the latest periods out of the history, forecast them and compare. [Known limitations](/docs/known-limitations#forecasting) says which series are refused.

### Clustering and low-rank factorization

These come as pairs: a `train` module learns from a dataset, and a `predict` module applies what it learned to any dataset with the same columns.

| Id | Name | Main parameters |
|---|---|---|
| `kmeans_train` | K-means (train) | `columns` (if empty, the number columns, without those left out as below), `k` (default 3), `init`, `max_iterations`, `standardize` (default `true`), `seed`, `output_columns` |
| `kmeans_predict` | K-means (assign clusters) | `module_model_id` (a state from `kmeans_train`), `output_columns` |
| `gmm_train` | Gaussian mixture (train) | `columns`, `n_components` (default 3), `covariance` (`full`, the default, or `diag`), `bayesian` (default `false`), `n_init` (default 1), `max_iterations`, `power_transform` (default `false`), `standardize` (default `true`), `probability` (default `false`), `seed`, `output_columns` |
| `gmm_predict` | Gaussian mixture (assign clusters) | `module_model_id` (a state from `gmm_train`), `probability`, `output_columns` |
| `lowrank_train` | Low-rank projection (train) | `columns`, `method` (`svd` or `nmf`), `n_components` (default 2), `error` (default `false`), `seed`, `output_columns` |
| `lowrank_predict` | Low-rank projection (project) | `module_model_id` (a state from `lowrank_train`), `error`, `output_columns` |
| `isolation_train` | Isolation forest (train) | `columns`, `n_estimators` (default 100), `sample_size` (default 256), `seed`, `output_columns` |
| `isolation_predict` | Isolation forest (score) | `module_model_id` (a state from `isolation_train`), `output_columns` |
| `uplift_train` | Uplift (train) | `target`, `treatment`, `columns` (if empty, all the others that can be read), `seed`, `output_columns` |
| `uplift_predict` | Uplift (predict) | `module_model_id` (a state from `uplift_train`), `output_columns` |
| `uplift_curve` | Uplift curve | `score`, `treatment`, `target` |

K-means and the Gaussian mixture add a `cluster` column (numbered from 0); with `probability`, the Gaussian mixture also adds `cluster_probability`, the probability of that cluster. The low-rank modules add `component_1`, `component_2` and so on; with `error`, also `reconstruction_error`, the sum of the squared differences between the row and what the components rebuild. The result holds only those columns, plus the input columns named in `output_columns`. With `columns` empty, a `train` module reads only the number columns, without those that look like an ID or hold one value, and a notice names what it left out; name them in `columns` to use them. Missing values are replaced by the column mean seen in training. Every chosen column must be an integer or float column (not text, a date or a boolean), or the job fails and names the offending columns, so list the numeric ones in `columns`. `nmf` needs values of 0 or more. `gmm_train` fits on at most 200,000 rows (a sample; every row is then assigned), can first make each column more normal with `power_transform` (Yeo-Johnson), and leaves a notice with the rows in each cluster and the BIC of the fit (lower is better when comparing runs with another `n_components` on the same columns). A `full` mixture is refused when `n_components` times the square of the number of columns passes 250,000; use `diag` or fewer columns. A `predict` module accepts only a state of its own `train` module from the same project.

Each module's full parameter list, with types, defaults and limits, is what `GET /api/v1/modules` returns.

### Filling missing numbers {#fill-missing}

Training reads missing values as they are, so a dataset needs no filling before it. These two modules fill them for other uses, such as an export, a calculated column, or a clustering or projection that would otherwise take the column's mean.

| Id | Name | Main parameters |
|---|---|---|
| `impute_train` | Fill missing numbers (train) | `columns`, `method` (`iterative`, the default, `mean` or `median`), `max_iterations` (default 10, at most 100), `seed` |
| `impute_predict` | Fill missing numbers (apply) | `module_model_id` (a state from `impute_train`) |

With `iterative`, each number column is learned from the other chosen columns (a penalized linear regression, repeated for up to `max_iterations` rounds), so a gap in a related column gets a value that fits the row; `mean` and `median` fill with the column's statistic. A filled value stays within the range seen in training, and the other columns and values are kept as they are. A filled column of whole numbers can hold fractions. `impute_predict` fills other rows with the same rule, so the rows a model will predict are filled as its training data was.

`columns` names the number columns to fill and learn from; by default every number column except those that look like an ID or hold one value. Name them when the dataset holds the value you want to predict, and leave it out, or its value shapes the fills. `iterative` takes at most 200 columns and is fitted on at most 50,000 rows. To fill gaps from the rows next to them, as in a time series, use **Fill missing values** (`fillna`).

## Recipes {#recipes}

Some questions have no task of their own and are answered with these modules and ordinary training.

### Finding unusual rows {#unusual-rows}

To rank rows by how unusual they are (frauds, faults) when no column says which ones are: train `lowrank_train` on the number columns with `n_components` well below their number and `error` on, run `lowrank_predict` with `error` on the rows to check, and sort by `reconstruction_error`, largest first. Replace a column of amounts that spans several orders of magnitude by its logarithm first (`log1p(amount)` in `calc`). When some rows are labelled as unusual, a classification learned from them is usually far better.

`isolation_train` is another way, which does not assume that most rows follow a few directions: it splits the number columns at random and adds `anomaly_score`, from 0 to 1, higher for a row that fewer splits single out. Sort by it, largest first; `isolation_predict` scores other rows with the same trees. What score is unusual enough is yours to choose.

### Predicting the effect of an action (uplift) {#uplift}

You need rows where the action was given to some and not to others (at random, ideally), with the outcome of each.

With number and text columns, three built-in modules do it:

- `uplift_train` takes the outcome (`target`: 1 and 0, or a number) and the column saying who got the action (`treatment`: 1 and 0). It learns one model from the rows with the action and one from the others, and gives each row `uplift`, `outcome_if_treated` and `outcome_if_not`; a training row is scored by models that did not learn from it. Leave identifiers and every column recorded after the action out of `columns`. Inputs are numbers, or text with at most 1,000 values; when `columns` is empty, other columns, such as dates, are left out and the job names them. Each group needs 20 rows or more.
- `uplift_predict` scores other rows with those models.
- `uplift_curve` measures a ranking on rows of the test: `score` is the column to rank by, with `treatment` and `target`. For each 1 % of the rows ranked first it gives `uplift`, `qini` (the outcomes gained over the untreated rate) and `qini_random`, and the job's notice gives the AUUC and the Qini coefficient: 0 for random order, higher for a better ranking. Each group needs 20 rows or more here too, and `uplift` and `qini` are 0 while the rows ranked first hold none of one group. To measure the training rows, keep `treatment` and `target` in the result of `uplift_train` with `output_columns`.

Without the modules, one training and two predictions do it, with any kind of input column:

1. Make a 0/1 column with `calc`, such as `treated` as `group == "email"`.
2. Train on the outcome with `treated` as one of the inputs. Leave out the column the flag came from and every column recorded after the action.
3. Predict the rows to target twice, with `treated` set to 1 and to 0, keeping an id column.
4. Join the two results by the id and subtract the probabilities (or values): target the rows with the largest difference.

The validation scores say how well the outcome is predicted, not the effect: check the effect on rows held out of the test.

### Comparing predictions between groups {#fairness}

To see whether predictions differ between groups (by sex, age band or region, say), run **Fairness by group** (`fairness`) on a file of predictions. A batch prediction keeps the input columns, so the column to compare by can be one the model was never given. To compare errors too, keep the column of true answers in the rows you predict, and use rows the model did not learn from.

| Parameter | |
|---|---|
| `group` | the column to compare by |
| `prediction` | the column of predictions (`predict`) |
| `target` | the true answers (optional) |
| `positive` | the class to look at; without it the columns are read as numbers |

Each group gets one row, with its `rows` and their `share` of all rows, and:

- For a class: `selection_rate`, the share predicted `positive`, and `ratio_to_highest`, that rate divided by the highest group's. With `target`, also `actual_rate`, `true_positive_rate`, `false_positive_rate` and `accuracy`.
- For a number: `mean_prediction`, and with `target` also `mean_actual`, `mean_error` (prediction less truth) and `rmse`.

Rows without a group form a group of their own, and a group of fewer than 30 rows is marked `few_rows`, since its figures may well be chance. A column of more than 100 groups (an age, say) has to be put into fewer classes first. A difference between groups is a reason to look closer, not proof of unfair treatment, and similar figures do not prove fair treatment either.

### Predicting a distribution {#distribution}

Predict whole-number bins as classes: add the bin with `calc` (such as `clip(floor(days), 0, 30)`; each bin needs two training rows or more), set **Prediction type** to classification, and leave the original column out of the inputs. Adding up the `p_` columns from the lowest bin gives the probability that the outcome is at most each bin.

### Rows of a kind the training rows don't have {#unknown-kinds}

A classification knows only the classes of its training rows, and a new kind gets one of them. Such rows usually have a lower largest probability: add it with `calc` as `rowmax("p_*")` and mark the rows below a threshold. Choose the threshold on the training data, never on the rows you will check, by training without one known class and seeing where its rows fall. A new kind that closely resembles a known class is mostly missed.

### Quantities that multiply {#multiply}

When the target is a product, a ratio or a power of the inputs, models do well within the range of the training rows and miss beyond it, which the validation cannot show. Add `log(x)` for each input and `log(y)` for the target with `calc` (all above 0), train on `log(y)` with the logarithms as inputs, and turn each prediction back with `exp(predict)`. Do not do this for a sum or a difference.

## Run a module from a script

Running a module is a job. With the [Python client](/guide/sdk):

```python
from fione_sdk import Client

fione = Client()
job = fione.run_module(
    "<project-id>", "sort", dataset_id, {"column": "age"}, name="sorted by age"
)
job.wait()
sorted_frame = fione.read("<project-id>", job.result["dataset_id"])
```

With the [REST API](/docs/rest-api), `POST /api/v1/projects/<project-id>/jobs/module` takes the module, the dataset and its parameters:

```sh
curl -X POST http://localhost:8080/api/v1/projects/<project-id>/jobs/module \
  -H "Authorization: Bearer <your-token>" \
  -H "Content-Type: application/json" \
  -d '{"module_id": "sort", "dataset_id": 1, "params": {"column": "age"}}'
```

When the job is done, `result.dataset_id` is the new dataset. A `train` module also returns `result.module_model_id`, which you pass as `module_model_id` to the matching `predict` module:

```python
train = fione.run_module(
    project_id, "kmeans_train", train_id, {"k": 3, "columns": ["sepal_length", "sepal_width"]}
).wait()
clusters = fione.run_module(
    project_id, "kmeans_predict", new_rows_id, {"module_model_id": train.result["module_model_id"]}
).wait()
```

Parameters are checked before the job is queued: an unknown parameter name, a missing required one, a value of the wrong type or out of range, or a dataset or module model of another project is refused right away. Column names and types are checked when the job runs. Some modules add notices to the finished job, such as how many rows found no match in a join. Jobs run in the short-job queue (`FIONE_MAX_CONCURRENT_SHORT_JOBS` at once) and read the whole dataset into memory.

## Upload your own module (administrators)

A module is one Python file of up to 256 KB, in UTF-8. It defines two things: `MODULE`, a dict that describes it, and `run(df, params, ctx)`, the function that does the work.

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

`MODULE` needs all three keys.

| Key | Meaning |
|---|---|
| `name` | The name shown on the page (a longer one is shortened to 100 characters). |
| `kind` | `"frame"`, `"train"` or `"predict"`. |
| `params` | The parameters, as `{"properties": {...}, "required": [...]}`. Each property has a `type`, and can have `default`, `description`, `enum`, `minimum`, `maximum`, `maxLength`, `maxItems` and `items`. |

A parameter `type` is `string`, `integer`, `number`, `boolean` or `array` (an array of strings). Nothing else is accepted, so a module cannot take nested objects. Fione validates the parameters of every job against this description and fills in defaults before `run` is called.

To have the [form in the web app](#run-from-the-web-app) offer columns for a `string` or `array` parameter, give the parameter `"column_of": "dataset"`, or `"other_dataset"` for the columns of the dataset that `other_dataset_id` names.

Two parameter names have a meaning, and must be integers:

- `other_dataset_id`: `ctx.other` is then that dataset, as a second frame.
- `module_model_id`: `ctx.state` is then the state saved by a `train` module. A `predict` module must declare it.

### `run(df, params, ctx)`

- `df` is the input dataset as a pandas DataFrame.
- `params` is the validated parameters, with defaults filled in.
- `ctx` has `other` (the second dataset, or `None`) and `state` (the saved state, or `None`).
- A `frame` or `predict` module returns a DataFrame. A `train` module returns a pair `(DataFrame, state)`, where `state` is a JSON object (a dict of text, numbers, booleans, lists and dicts) of at most 8 MB. There is no pickling: a state is plain JSON, so loading one cannot run code.

The returned DataFrame needs at least one column, with unique text column names, and at most 150 million cells (rows times columns), or as many as the input dataset has when that is more. The same limit applies to built-in modules. If `run` raises an exception, the job fails and its message names the exception; file paths are removed from the message.

A train and predict pair looks like this:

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

### Upload it

In the web app, open **Python modules**, choose **Upload a module**, enter a **Module id**, pick the **Python file (.py)**, tick the confirmation that you understand the code runs unsandboxed, and choose **Upload the module**. The id has 1 to 40 characters: lower-case letters, digits and `_`, starting with a letter. It cannot be the id of a built-in module or of a module that already exists.

Through the API, upload the file as a multipart form with the fields `id` and `file`:

```sh
curl -X POST http://localhost:8080/api/v1/modules \
  -H "Authorization: Bearer <your-token>" \
  -F id=sepal_area \
  -F file=@sepal_area.py
```

Fione reads `MODULE` by importing the file once in a short-lived separate process (it must load within 10 seconds, so keep top-level code quick), then checks the description. A file with a syntax error, a missing `MODULE` or `run`, an unknown `kind`, or a `predict` module without an integer `module_model_id` is refused with a message.

To replace a module, delete it first and upload it again. Deleting a module (**Delete** next to it on the page, or `DELETE /api/v1/modules/<module-id>`) also deletes the states it trained; datasets and finished jobs keep their results. Built-in modules cannot be deleted.

::: warning Uploaded modules are not sandboxed
An uploaded module runs in the job worker with the same privileges as Fione itself. It can read the install's secret key, its environment and every project's data. Upload only code you have read and trust. This is why only administrators can upload modules, after confirming a warning. Built-in modules are not affected.
:::

A job that is still waiting when you replace a module runs the new source, not the one that was current when the job was queued. See [Known limitations](/docs/known-limitations) for this and the other notes on modules.
