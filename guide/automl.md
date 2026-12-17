---
title: "AutoML screens: data, settings, models"
description: "Fione's detailed view: column statistics and charts, every training setting, jobs, leaderboards, score history, model export and import, batch predictions."
---

# AutoML screens

The detailed view of Fione is for people who want to see and set everything: the statistics and charts of every column, every training setting, the job list, the models with their leaderboard, and model export and import. If you are new to machine learning, start with the [EasyML wizard](/guide/easyml); everything it does is also available here.

## Switch to the detailed view {#detailed-view}

Open the account menu (your name, top right) and, under **View**, choose **Detailed**. The setting is remembered per browser. It only changes what you see, not what you may do: the same roles and permissions apply in both views.

In the detailed view a project's menu also shows **Models** and **Jobs**, in addition to **Overview**, **Datasets** and, when the [assistant](/guide/assistant) is on, **Assistant**. The owner also sees **Sharing** (see [Users and sharing](/guide/users-sharing)). Datasets get a **Train a model on this dataset** button that opens the full training settings.

## Look at your data {#data-analysis}

Open **Datasets** in the project. Upload a CSV, JSON, Excel or Parquet file (see [Installation](/guide/installation) for the formats) with **Upload a dataset** and choose the **Kind of data** (a [ZIP of documents or images](/guide/zip-uploads) works too):

![A dataset with its column statistics and charts](./img/dataset.png)

- **Training data** has the column to predict.
- **Data to predict** does not.
- **Predictions** are results to keep (batch predictions create them for you).

Open a dataset to see four tabs.

**Summary** shows the number of rows and columns, the share of empty cells, the stored size and how many columns there are of each kind (see [Column kinds](#column-kinds)). The details of every column are worked out from a sample spread over the whole file (runs of neighbouring rows): about two million cells' worth, between 500 and 50,000 rows (fewer rows for wide data); a small file is read whole. When a sample is used, the tab says how many rows it is based on.

**Columns** lists every column (100 per page) with its kind, the share of empty values, the number of distinct values, the minimum, mean and maximum of numbers, the most common value and a note. The note marks the column to predict that Fione would choose by default (the last column that is not ID-like or constant) and the columns that might give the answer away relative to it (see [Leak warnings](/guide/explanations#leak-warnings)). Click a column name to open its page.

**Data** shows the stored values as text, exactly as stored: 50 rows and 50 columns at a time, with buttons to move through the rows and the columns.

**Correlation** shows the 20 most correlated pairs of numeric columns as a chart and a table. The correlation (r) is Pearson's, from -1 to 1: near 1 or -1, two columns rise and fall together; near 0, they do not. A pair needs at least 10 rows where both columns have a value. With fewer than two numeric columns, or more than 1,000, no pairs are listed.

### One column {#column-page}

A column's page has two cards. **Distribution** is a histogram of 20 ranges for numbers (and for categories coded as whole numbers), or a bar chart of the 10 most common values for the other columns (with the rest counted as "other values"); a date column and a column with one value have no chart. **Statistics** lists the number of values, the empty share, the distinct values and, for numbers, the mean, standard deviation, minimum, 25th percentile, median, 75th percentile and maximum. For numbers it also gives the share of outliers: values more than 1.5 times the spread of the middle half of the data away from it. Statistics and charts come from the same sample as the other tabs.

### Column kinds {#column-kinds}

Fione detects what each column holds, which decides how it is shown and which columns are left out of the inputs by default.

| Kind | What it means |
|---|---|
| Number | Numbers, including whole numbers that are not codes or IDs. Dates written as whole numbers (`20240315`, `20240315093000`) and Unix times stay numbers even when every value differs. |
| Category | True/false, small whole-number codes (at most 10 different values, and no more than 5% of the number of rows), and text with few different values (at most 50, or at most half as many as there are rows; when the values average 30 characters or fewer, up to 1,000 different values). |
| Text | Text that is not a Category and averages more than 30 characters or has more than 1,000 different values. |
| Date | Date types, and text where at least 95% of the values read as dates and at least half show a year, a month name or a time. A two-digit year is read as a year of the past. |
| ID-like | A whole-number or short text column in which every value is different (at least 20 values). It cannot help to predict. Running text in which every value differs is Text. |
| One value | The same value in every row. It cannot help to predict. |

A column that holds numbers apart from `?` or a missing marker such as `NA` is read as a number, and those cells are missing, also in the rows to predict.

## Join datasets {#join-datasets}

When the data of one table is spread over several (customers and their purchases, sales and the stores), upload each table as training data. When two or more of the project's 8 oldest datasets are training datasets, the project's dashboard and its **Datasets** page show **Join datasets**, in both views. Choose the **Column to predict** and press **Propose a join**: Fione looks for the columns that link the datasets, by their names and values, and proposes the first join. No language model is used.

![The Join datasets card with a Join proposal](./img/join.png)

The base is the dataset that has the column to predict, and the dataset to add is the one its best link joins to. When the dataset to add has several rows per key, they are summarized to one row per key (the number of rows, the mean, minimum, maximum and sum of each number, and for a text column the number of different values and the rows with each value). The **Join proposal** shows the base dataset, the dataset to add, the key, whether the rows are summarized, the columns added and what to check (a key that repeats, few matching keys, a result over the limit). Anyone who can read the project sees it; a person who can edit the project presses **Create the joined dataset**, which starts a Join job and opens it. Fione checks the proposal again before the job starts. The result is a new dataset, and the base dataset stays as it is. The next **Propose a join** starts from the joined dataset and does not add a dataset joined into it again, so tables are joined one after another; when every link a join can follow is joined already, it says so: train on the joined dataset, or add another table with the Join module, naming its key. Join only what is known when the model predicts: a summary of purchases that include the period to predict leaks the answer.

When the dataset to add holds dated records (orders, visits, readings), a plain summary also counts what happened after the moment each row is predicted, which the model will not know. Where the rows are summarized, the proposal then has **Only records from before each row's time (optional)**: choose **Time of each row (base dataset)**, **Time of each record (dataset to add)** and, if you like, **How far back (optional; days for dates)**. Each row is then summarized from the records that are earlier than its own time (one at the same time is left out). The columns offered hold dates, text written year-month-day, or numbers; both columns must hold dates, or both numbers. A row with no earlier record gets empty values, and the job says how many. Join the rows to predict the same way, so they need their own time column. When nothing is chosen, every record is summarized.

The list of columns comes from the 8 oldest datasets of the project. The search behind the proposal also reads 8 datasets: the training datasets with the column to predict first (the newest first), the test and prediction datasets that have it last, and none already joined into the training data. It stops after 30 seconds; two searches run at once on the server, and another is asked to wait. To join two datasets of your choice, or to set the summary's statistics, run the **Join datasets by key columns** module (see [Python modules](/guide/python-modules#joining)). AI tools get the same proposal over MCP with `propose_first_join` (see [MCP](/docs/mcp#proposals)).

## Training settings {#training-settings}

On a dataset page, press **Train a model on this dataset** (training data only, and you need write access). The page **Training settings** shows every setting. Its defaults are the engine's own; change only what you need. A link, **Back to the guided flow**, returns to the [wizard's](/guide/easyml) data analysis.

![The training settings](./img/train.png)

At the top, **Column to predict** selects the target; changing it reloads the page for that column. Notes appear above the form when something needs your attention: the column to predict cannot be trained on as it is (fewer than 10 rows, empty values, one value only, infinite values, text for a regression, too many classes, a class with a single row), or it looks like an ID; columns might give the answer away; the recommended run time; and tips: a skewed target, a rare class, classes that are ordered whole numbers (for quadratic weighted kappa), or an ID that repeats over rows (for **Keep related rows together by**, or advice not to use it when the test data holds the same IDs). When the column to predict has empty values, the note names the **Slice rows** module's conditions: `<column> is not empty` keeps the rows to learn from, and `<column> is empty` gives the rows with an empty answer, usually the ones to predict, as a dataset to predict on.

### What to learn

- **Also predict**: train models for more columns at the same time; see [Several columns to predict](#several-targets).
- **Prediction type**: **Automatic** decides from the column to predict; the form shows what it detected. Choose **Classification (binary or multiclass)** or **Regression** to override it. Binary or multiclass follows from the number of classes.
- **Which columns should the model learn from?**: the checked columns are the inputs. Columns that would not help are unchecked with the reason: ID-like columns, columns with one value (when the whole file was read), and columns that are a copy of the answer or whose value decides it. A column that only predicts the answer suspiciously well stays checked, with a warning. Each row also shows the column's kind and empty share. **Select all** and **Clear all** change every box.

### Time and size

- **Maximum run time (minutes)**: training stops at this time and keeps the best model found so far. A whole number of minutes, 1 or more. The field starts at the time recommended for the size of the data (3, 10, 30, 60 or 120 minutes); the same recommendation is shown as a note. Training can finish sooner: the search and the final refit may leave part of the time unused, and the other limits below can end it earlier.
- **Maximum time per model (seconds)**: caps the training of each try. Empty means no cap. A cap too small to fit all the folds of a try is raised, and a notice says so.
- **Maximum number of models**: the search stops after this many tries, counted over all the model families. Empty means no limit.

### Validation

- **Cross-validation folds**: each model is checked on this many parts of the data it did not learn from. 2 or more; the default is 5. Fione lowers it, with a notice, when the data is too small: to the size of the smallest class or to a fifth of the rows, whichever is smaller (never below 2), and to the number of groups with **Keep related rows together by**.
- **Repeats of cross-validation**: how many times the folds are drawn again with other seeds; the scores are averaged. Empty decides by the number of rows (3 up to 2,000 rows, 2 up to 5,000, otherwise 1); 1 never repeats; at most 10. More repeats leave less time for other models.
- **Order of the rows in time**: for data where you will predict later rows than you have, choose a date or number column that orders the rows. The rows are cut into parts in that order and each model is checked on later parts than it learned from; the earliest part is only learned from. Derived features are judged on later parts too (those that read the column to predict are not tried), and repeats are not used. When other inputs move with time, the column's own number (or a date's year and seconds) is not used as an input, with a notice. The default, **Not in time (shuffled parts)**, splits at random.
- **Validation window**: with **Order of the rows in time**, the length of each validation part, in the units of that column (days for dates). The models are then checked on the last windows of this length, one for each fold (a window with no row is skipped), each learning from every row before its window. Set it to the length you forecast at once (28 for the next four weeks). A number above 0; empty cuts the rows into parts of about the same size.
- **Keep related rows together by**: rows with the same value in this column (a customer, a patient, a store) stay on the same side of every split. Choose it when you will predict for values the training data does not have; otherwise scores look better than they are. The default is **Split at random**.
- **Random seed**: the same seed gives the same splits and search. 0 to 4294967295. The default is 0.
- **Balance the classes**: gives rare classes more weight while learning. It is ignored for regression.
- **Calibrate the probabilities**: on by default, for classification; see [Calibrated probabilities](#calibrated-probabilities).
- **Choosing the predicted class**: see [Choosing the predicted class](#choosing-the-predicted-class).
- **Learning the target**: see [Learning a skewed target](#skewed-target).
- **Learn the difference from**: see [Learning the difference from a column](#base-column).
- **Add derived features**: on by default; see [Derived features](#derived-features).

### Stopping and ranking

- **Stopping rounds**: a model family stops searching when this many tries in a row do not improve; its first 10 tries (random starting points) are not counted. 0 means never stop early. The default is 10.
- **Stopping metric**: the score that decides whether a try improved. **Automatic** is log loss for classification and RMSE for regression (the pinball loss with a `quantile`, the concordance with an `event_column`; see [Settings for scripts](#settings-for-scripts)).
- **Stopping tolerance**: how much better a try must be to count as an improvement, as a share (the default is 0.001, that is 0.1%).
- **Ranking metric**: the score the leaderboard of a model ranks by. **Automatic** is the same as for stopping. It also changes how the model is built (see below).

The metrics offered:

- **Classification:** Log loss, AUC (two classes), Accuracy, Average precision, Gini, Top-10% lift, Balanced accuracy, Error rate, Mean error per class, F1, Macro F1, Precision, Recall, MCC, Kappa, Quadratic weighted kappa, Brier score, Balanced log loss, Top-3 accuracy (more than 3 classes) and MAP@3 (3 classes or more).
- **Regression:** RMSE, MAE, R², MSE, RMSLE (values of 0 or more), MAPE and RMSPE (no value of 0), SMAPE, Median absolute error, Explained variance, Correlation, Rank correlation, Normalized Gini and Poisson deviance (values of 0 or more), and Quadratic weighted kappa of rounded predictions (whole-number values).

A metric that does not fit the prediction type or the values of the column to predict is refused. Some ranking metrics change the model too:

- The blend of the ensemble is chosen by the ranking metric for MAE, Median absolute error, SMAPE, RMSLE, Poisson deviance, MAPE and RMSPE (and the pinball loss).
- MAE, Median absolute error and SMAPE add boosting models that learn the median (late candidates, see [How the run time is spent](#how-the-run-time-is-spent)).
- MAE on whole-number values (counts, numbers of days) rounds the predictions to the nearest whole number when that lowers the cross-validated error, with a notice. A row's explanation shows the prediction before rounding. A quantile model and one that learns the difference from a column are not rounded.
- MAPE and RMSPE weight each row by its share of the error, with a notice.
- Balanced log loss delivers probabilities shifted to equal class priors; **Adjust for class sizes** is then ignored.
- Quadratic weighted kappa of rounded predictions, on whole-number values with 3 to 50 different values, fits cut points so that the predictions are whole ratings. A training proposal (`propose_training_config`) asked for `sort_metric` `rounded_qwk` proposes a regression for a numeric target with three or more different values, even one it would otherwise read as classes.

### Models and rows

- **Algorithms to leave out**: the checked ones are not searched. At least one must remain; `TextEmbedding` counts only when a language-model backend is set.
- **Row weight column**: a column of numbers of 0 or more that says how much each row counts, in training and in the scores (2: as two rows; 0: not at all). The column is not used as an input. A validation row counts in the scores about as often as its weight over the mean weight, so a row of far less than the mean may count in none and then has no kept prediction. It cannot be used together with extra training data.
- **Prediction never falls as these rise** / **Prediction never rises as these rise**: monotone constraints on number columns, for a regression or two classes (there, on the probability of the class that comes second when the two names are sorted). Only the boosting models that hold to them (LightGBM, XGBoost, CatBoost) are searched and no derived feature is added, so the score can be lower.
- **Each input on its own (additive model)**: no two inputs meet in the model, so it is a sum of one curve per input (in log-odds for classes, in log(1 + value) with a log target), and no input changes how another acts on that sum. The **Explain** tab draws predictions, not the sum: for classes, for a log target, or where a prediction is kept from going below 0 or rounded, the curve of an input can still differ from row to row. Only LightGBM is searched, no derived feature is added, and with classes the one best model is kept in place of an ensemble, so the score can be lower.

Scripts set these with `exclude_algorithms` (or `algorithms`, to name the only ones to search; one of the two at most), `weight_column`, `monotone_constraints`, such as `{"price": -1, "quality": 1}`, and `additive`. The algorithm names are `Linear`, `LightGBM`, `XGBoost`, `CatBoost`, `RandomForest`, `ExtraTrees`, `DeepLearning` and `TextEmbedding`.

### What to keep

Three options, all off by default. **Keep cross-validation predictions** keeps each row's prediction from the model that did not learn from it. **Keep cross-validation models** keeps the models of each fold, which makes the model file much larger. **Keep the fold assignment** keeps which part each row was in.

### Start

Press **Start training**. Anything wrong goes back to the form with a message and nothing is queued. Otherwise the job page opens, which shows the progress (see [Jobs](#jobs)).

### How the run time is spent

The engine spends the maximum run time in phases. First it chooses the derived features (at most 15% of the time; a short run gives it 30 seconds, never more than 30% of the run). Then it searches, with about 65% of the time that is left. The families run one after another (Linear, LightGBM, LightGBM_Levels for data with columns of a few whole numbers, TextLinear for data with running text, CatBoost, XGBoost, RandomForest, ExtraTrees, DeepLearning); each gets a share of the search time that is still left, so time one family leaves unused flows to the next. LightGBM_Levels is LightGBM that also reads each column of 3 to 100 different whole numbers (a code, a month, a count) as a category, beside its number, so that its trees can single out values in any order; it takes half of LightGBM's share, and does not run for a quantile model or on a table with more than 100 such columns. Then come the *late candidates*, in 15% of the search time kept for them plus what the others leave unused: LinearWide (a linear model on every value of the category columns, when the one-hot copy cuts some short), the TextLinear variants (see [Text columns](#text-columns)), LinearBoost (a linear model whose margin small trees then boost), LinearOpen (LinearBoost on numbers that are not clipped, for a regression on a table where a number has outliers), LinearValues (the same, where the linear model also reads each value of the category columns and of the numbers whose values repeat; it runs for a table with a number that has 3 to 20,000 values and on average 20 rows or more for each, not counting a column of up to 30 whole numbers or one read as a code, which are read value by value already, nor a date written as a number, the time column or a column that moves with it), LinearSpline (a linear model with a piecewise linear curve for each number with many values) and, when the ranking metric is MAE, Median absolute error or SMAPE, LightGBM_L1, XGBoost_L1 and CatBoost_L1, which learn the median. For a regression target that is often exactly 0, the Tweedie variants of LightGBM, XGBoost and CatBoost are late candidates too, the first of them (see [Targets that are often zero](#zero-heavy-target)). One that cannot finish a first trial in its share is skipped, and a late candidate stays in the model only when it improves the ensemble. An extra candidate, LightGBM_Extra (LightGBM whose trees cut at random thresholds), runs only if search time is still left after them. While search time is still left after all the families, up to 3 more passes search again the families that have a model (not Linear, and not the text models), each pass with other seeds; the best try of a pass joins the candidates as the next `Family#N` after the ones the family already has, and the blend keeps what helps. There are no such passes for a survival model, or when the folds keep groups apart (a group column). On a table of more than 10 classes, a boosting family is not run after an earlier one whose fits were all cut by their time limit, when it would get no more time; a notice says so. The search is tuned with Optuna and scores each try on the cross-validation folds (and their repeats). The best tries are then blended into an ensemble, the members of the blend are refit on all rows, and time that is still left buys extra refits with other seeds of the best boosting and forest members, whose predictions are averaged. A reserve is kept for packaging the model.

Two size limits apply: a member whose model would be over 40 MiB, and the members together over 90 MiB. A forest member is first cut to its first trees and a boosting member (LightGBM, XGBoost, CatBoost, LinearBoost, LinearOpen, LinearValues) to its first rounds, keeping at least a fifth of them, and its scores and the blend's weights are then worked out again; a member that still does not fit, or that cannot be cut so, is dropped, the least-weighted first. Each cut or drop leaves a notice. Linear, LinearBoost, LinearOpen, LinearValues, DeepLearning and the TextLinear variants read a one-hot encoded copy of the data; when that copy would pass 100 million cells (rows times columns of the copy) they and the other late candidates are left out of the run, and a notice says so. A table with more than 5,000 columns gets no derived features, with a notice.

### Several columns to predict {#several-targets}

Under **Also predict**, choose more columns to train up to 10 columns from one submission. Each column gets its own training job and model, with the same settings (the run time is per job), and the columns to predict are left out of one another's inputs. A prediction type and a score left automatic are decided for each column. A time order, a group column and a row weight column apply to every job and cannot be a column to predict. **Learn the difference from**, the monotone constraints and the logarithm of the target are accepted with one column to predict only.

Every job is checked before any is queued: if one column cannot be trained on, the form says which and why, and nothing is queued. After **Start training** the job list shows the trainings.

The inputs the form leaves unchecked, and its notes and tips, are for the column chosen under **Column to predict**. An input may give away one of the other columns; that column's training warns about it. From a script or an AI tool, queue one job per column and list the other columns to predict in `ignored_columns`.

## Choosing the predicted class {#choosing-the-predicted-class}

A classification model predicts the class with the largest probability. When one class is much rarer than the others and your score treats every class alike (balanced accuracy, macro recall), set **Choosing the predicted class** to **Adjust for class sizes** (`decision: "balanced"` in the API). The predicted label is then the class whose probability is largest relative to its share of the training data, so rare classes are predicted more often. The probabilities do not change; the accuracy and the confusion matrix of the training result, batch predictions, Fione Serving and the explanations follow the same rule.

**Fit to the ranking metric (two classes, or up to 50 with QWK)** (`decision: "tuned"`) chooses the decision from the cross-validation predictions of the final blend: for two classes, the probability threshold that scores best by the **Ranking metric**; with **Quadratic weighted kappa (classification)** and up to 50 ordered classes, cut points on the expected class. A training proposal (`propose_training_config`) asked for `sort_metric` `qwk` over three or more classes that are numbers sets this decision itself, unless a decision is given; classes that are text are left at the most probable class, as the alphabetical order of their names need not be their order. It does the same for `sort_metric` `f1` or `mcc` over two classes, choosing the probability threshold. F1 scores the class listed last, so with `f1` the decision is left as it is when that class holds more than half of the rows. The ranking metric must count right answers (accuracy, error rate, balanced accuracy, mean error per class, F1, macro F1, MCC, kappa or quadratic weighted kappa), or the training is refused (also when it is left on **Automatic**, which is log loss).

**Lowest cost (two classes, with the cost of a miss and of a false alarm)** (`decision: "cost"`) is for a miss and a false alarm that cost different amounts (a fraud let through, a good payment held for a check). It is not on the form: set it through the [Python client](/guide/sdk), the [REST API](/docs/rest-api) or an MCP client (`propose_training_config` proposes it and `start_training` takes the configuration; see [MCP](/docs/mcp#proposals)), or ask the assistant for it. It takes `cost_miss`, the cost of a row of the class listed last (the largest label in sorted order) that is given the other class, and `cost_false_alarm`, the cost of the opposite: numbers above 0 and up to 1e12 in the same unit, refused without this decision. Fione picks the probability threshold with the lowest total cost on the validation predictions instead of 0.5, and a notice gives the cost per row at that threshold and at the most likely class. A cost is one number for every row; a cost that differs by row (the amount of each payment) is not used. Unlike **Fit to the ranking metric**, it works with any **Ranking metric**, which still ranks the models. The threshold is stored with the model and used like the one above, and the probabilities do not change. It is chosen on the same validation predictions the cost is reported on, so that cost is somewhat optimistic, most with few rows of the rare class.

**Adjust for class sizes** cannot be combined with **Balance the classes**, which corrects the same imbalance while learning. Every decision but **Most likely class** is ignored for regression. The training settings page shows a tip when the rarest class is a small share of the rows, and when the classes are ordered whole numbers. The default, **Most likely class**, picks the largest probability.

## Calibrated probabilities {#calibrated-probabilities}

A model's probabilities can be more, or less, certain than the data supports. After the search, a classification tries one temperature on the ensemble's validation predictions: above 1 it pulls every probability towards equal, below 1 towards certainty. The temperature is kept only where it lowers the log loss by at least 1% on rows it was not fitted on, with at least 200 validation rows, and a notice gives its value. It is not tried with **Order of the rows in time** or with **Adjust for class sizes**.

The most probable class of a row does not change (with balanced log loss, whose probabilities are shifted to equal class priors afterwards, it can). The scores, the diagnostics, the decision thresholds, batch predictions, Fione Serving and the explanations use the calibrated probabilities. The temperature is chosen on the same validation predictions the scores are reported on, so they are very slightly optimistic.

To have the probabilities as the models give them, clear **Calibrate the probabilities** on the training settings page, or set `calibrate_probabilities` to `false` through the [Python client](/guide/sdk) or the [REST API](/docs/rest-api).

## Text columns {#text-columns}

A column of running text (for example, the median value has five words or more, or the values are mostly different phrases of several words; Japanese and Chinese are read by their characters, each kana or kanji counting as a word) is read in two ways, and so is a column of [notations](#notations); the text models read the first three such columns. Its topics become derived features (see below). A model family called TextLinear also reads its words: a logistic (or ridge) regression on the TF-IDF weights of words and word pairs, with the other columns beside them, learned again on each training fold. It joins the search and the ensemble only for data with such a column, and its predictions are mixed with the other families' by the same cross-validation scores.

Three variants of it are *late candidates*:

- **TextLinearWide** keeps up to 100,000 words and word pairs per column.
- **TextLinearChar** reads the words and also the character n-grams of 2 to 5 letters. It is left out when the text is very large (about 5 million characters or more) or has no spaces.
- **TextLinearPlain** works without the derived features; it is tried only when derived features were added.

They run after all the other families, in the time kept for the late candidates (see [How the run time is spent](#how-the-run-time-is-spent)); that time is taken from the other families, not from TextLinear. They are not run for data without a text column.

When the running text is the only input the other families could read (every other column, if any, is text with a different value on every row, such as an ID) and no derived feature was added, only the text families are searched, and a notice names the families left out. A family called TextEmbedding reads the vectors of a language model instead of the words; it is set by script (see [Language-model vectors of text](#text-embedding)).

### Notations {#notations}

A column of notations without spaces, such as molecules written as SMILES or DNA and protein sequences, is read as text too: its values are mostly different, 15 characters or longer and of varying length, or of one length when they are an aligned sequence (100 characters or longer, written in at most 30 different characters, nearly all letters, which an ID or a hash of one length is not). TextLinearChar reads such a column although it has no spaces, and the derived features count its characters (see [Derived features](#derived-features)).

A text column with more than 200 different values is otherwise read by the models as how often each value occurs; see [Known limitations](/docs/known-limitations).

## Learning a skewed target {#skewed-target}

For a regression target of 0 or more that is skewed (prices, counts, durations) and is scored by relative error such as RMSLE, set **Learning the target** to **Logarithm (log1p)** (`target_transform: "log1p"` in the API). Fione then learns log(1 + value) and gives predictions in the column's own units again. The model's scores, the diagnostics, the leaderboard, batch predictions, Fione Serving and the explanations are all in those units; the explanation shares the change from the bias to the prediction in proportion to each column's effect on the logarithm, which is an approximation. Only the scores of the search itself (the score history) stay on the logarithm scale. A training proposal (the assistant's, or `propose_training_config` for an AI tool) sets it itself and says so: for a skewed target when the request names `smape` or `rmsle` as the ranking metric, and, when no ranking metric is named, for a very skewed one (skewness above 10). For a more moderately skewed target (above 1), with no ranking metric named or one in the target's own units, it proposes **Choose automatically** instead.

**Choose automatically** (`target_transform: "auto"`) runs the search twice, with the target as it is and as log(1 + value), each with half of the maximum run time, and keeps the logarithm only when its score in the target's own units is better by 3% or more; a notice gives both scores. It applies to a regression ranked by `rmse` (the default), `mse`, `mae` or `medae` with no value of -1 or less, and without **Learn the difference from**, `event_column` or `quantile`. The target stays as it is, with a notice, when the data holds dates and **Order of the rows in time** is not set, when each search would get under 30 seconds, or when the second search fails.

The average of log(1 + value) gives back less than the average value, which a squared error asks for. So when you set the ranking metric to `rmse`, `mse` or `r2` and no value is below 0, Fione fits one factor on the held-out predictions and multiplies every prediction by it. With the ranking metric left at **Automatic**, there is no factor. The factor is used only when factors fitted on the other folds' rows lower the squared error summed over the folds, and a notice of the training names it. It makes the squared error smaller and an absolute or relative error (`mae`, `rmsle`) larger, so it is not used with those.

Every value must be above -1, and the setting is ignored for classification. The training settings page shows a tip when the values are 0 or more and skewed. A regression whose training values are all 0 or more never predicts below 0.

## Targets that are often zero {#zero-heavy-target}

Claim amounts, spend or usage are often exactly 0, with a long tail of large values above. When a regression target of 0 or more is exactly 0 in at least 30% of the rows, and the ranking metric is not MAE, Median absolute error or SMAPE, the search also tries LightGBM_Tweedie, XGBoost_Tweedie and CatBoost_Tweedie: the boosting models with a Tweedie objective, which suits such a target. There is nothing to set, and like every late candidate they stay in the model only when they improve the ensemble.

They are not tried with a `quantile`, an `event_column`, **Learn the difference from**, **Logarithm (log1p)**, monotone constraints or an additive model. Leaving out `LightGBM`, `XGBoost` or `CatBoost` leaves out its Tweedie variant too. Their predictions are never negative. In an explanation, their contributions are shared out in the target's own units in proportion to their log-scale values, which is an approximation; they still add up to the prediction.

## Learning the difference from a column {#base-column}

Some numbers stay near a numeric column: a price near the last price, a reading near the previous one. Set **Learn the difference from** to that column (`base_column` in the API): the models learn the column to predict minus it, and every prediction adds it back.

- The column must be numeric and hold a number on every row, also on the rows to predict. It stays an input, so training refuses a column with one value on every row, and the column of **Order of the rows in time** where other columns carry its trend.
- Models are ranked by RMSE (**Automatic**), MAE, MSE, the median absolute error or, with a `quantile`, the pinball loss.
- Scores and predictions are of the target; R² in the notices, the importance of the columns and the derived features are of the difference.
- Regression only, and not with **Logarithm (log1p)** or an `event_column`.

Use it only when the column is known for the rows to predict, and compare with a model without it.

## Settings for scripts {#settings-for-scripts}

Some settings are not on the form; set them through the [Python client](/guide/sdk#train-wait-predict) or the [REST API](/docs/rest-api). Two are for a regression:

- **`quantile`** (between 0 and 1) learns that quantile of the target instead of its mean, with the pinball loss. Only LightGBM, XGBoost and CatBoost are searched and no derived features are tried, each with a notice.
- **`event_column`** is for a target that is a time which may be cut short (survival): the column holds 1 when the event happened at that time and 0 when the row was only seen up to it. The prediction is then a score from 0 to 1 that grows with the time, not a time; the models are ranked by the concordance, and the rating is based on it. It cannot be combined with `quantile` or with **Logarithm (log1p)**.

The decision `cost`, with `cost_miss` and `cost_false_alarm`, is described in [Choosing the predicted class](#choosing-the-predicted-class).

### Extra training data {#extra-training-data}

More rows of the same kind often help more than any setting: older data, another store's history, a public data set of the same task. Give them as extra data: `extra_dataset_ids` in the REST API, the Python client's `train` and the MCP tool `start_training`, at most 10 other training datasets of the project. The models learn from them in every fold and in the final fit, but they are never validated: every score, the cross-validation predictions and the leaderboard count the rows of the main dataset alone.

- The extra datasets need the column to predict and every column the model reads (columns in `ignored_columns` are not needed). Their values are read as the main dataset's are; a value that cannot be, or a class the main dataset lacks, is refused.
- A row whose inputs equal those of a row of the main dataset is left out, since the validation would find it learned. Near copies are not found: leave them out of the extra data.
- `extra_weight` (above 0, at most 1e6; 1 by default) weights the extra rows against the main rows while learning; lower it for rows that are less alike. Scores are never weighted.
- With **Keep related rows together by**, extra rows that have the column are left out of the folds that validate their group; extra rows without it are learned from in every fold, and a notice says so. The class shares that **Adjust for class sizes** corrects for count the extra rows too.
- Not with **Order of the rows in time** (`time_column`) or `event_column`.
- Every fold fits the extra rows too, so a large extra data set leaves time for fewer tries, and the recommended run time does not count it: give such a run a longer maximum run time, and check on the leaderboard that the family that suits the data had more than its first try. The number of cross-validation repeats is decided by all the rows.
- The derived features are judged on the rows of the main dataset, but the target rates of values (the smoothed rate, or mean, of the target among the rows that share a value) are read from the extra rows too, as in the models. The exact value of a number is then also tried when at least half of all the rows are on values that 5 or more of them share, however many other values occur once.

### Language-model vectors of text {#text-embedding}

With `embedding_backend` set, a family called TextEmbedding joins the search, with the share of the search time TextLinear has: a logistic (or ridge) regression on the vectors of the running-text columns, each the mean over a text's tokens of one hidden layer of a pretrained language model. They carry how a text is written as well as what it is about. It stays in the model only when it improves the ensemble.

| Setting | Meaning |
|---|---|
| `embedding_backend` | The backend that turns texts into vectors: `torch_lm`, a Hugging Face model read with torch and transformers. Unset (the default), TextEmbedding is not tried. |
| `embedding_model` | A label for the model: a plain name of letters, digits, `.`, `_` and `-`, not a path. |
| `embedding_layer` | The layer, as a fraction of the model's depth (above 0, at most 1; 0.667 by default). |
| `embedding_max_length` | The longest text read, in tokens (1 to 8192; 384 by default). |
| `embedding_extra` | Up to three more models, `[{"model": "label", "layer": 0.667}]` (`layer` defaults to `embedding_layer`). Each gets its own family, TextEmbedding2 to TextEmbedding4, with a smaller share of the time, and adds its vectors to the memory a fit needs. |

Every vector is kept in a cache keyed by the backend, the model, the layer, the length and the text, so a text is embedded once. `FIONE_EMBEDDING_CACHE_DIR` is the cache and `FIONE_EMBEDDING_MODEL_DIR` the model's directory for `torch_lm` (see [Configuration](/docs/configuration#embedding)); with several models it holds one subdirectory per model, named by the label. The weights are read from safetensors files. The standard Fione image includes neither torch and transformers nor a model, so there TextEmbedding needs a cache that already holds the vector of every text, filled where the backend runs (a machine with a GPU, with `fione.engine.embedding.extract`). Where a text is neither in the cache nor embeddable, training stops at the start and a prediction for that text fails, saying so. A trained model keeps the fingerprint of what it read, never a path.

## Derived features {#derived-features}

With **Add derived features** (`feature_engineering` in the API, on by default), Fione builds features from your columns and chooses among them by validation. Most never read the target; the few that do are computed for each training row from the other folds, so a row never sees its own answer:

- **Text columns:** the similarity of two text columns; the common words (letter runs, so `C85` gives `c`) as 0/1 flags, plus length, word count, share of digits and capitals and the first number. For running text (a median of five words or more) also 32 *topics*, the main directions of word use found by an SVD of the word weights (TF-IDF).
- **Notations** (see [Notations](#notations); up to six columns): the value's length and the share of each of the 40 characters most frequent in the training rows, with the rarer ones and any character not seen in training in one share, `other`.
- **Categories:** how common each is, and how common each pair is (also pairs of columns that repeat the same entity). Whole-number codes can be read as categories, and for two classes a small model per value of a column can score each class. A text column of 1,000 values or more that the models read as frequencies can also get the target rate of each value.
- **Identifiers:** a text column (two of them at most) with at least 12 distinct values and no spaces, whose values (the first 1,000 non-missing ones are judged) split by `_`, `/`, `-`, `:` or `.` into the same two to four fields on at least 95% of them (`0001_01`, `B/0/P`), gets one feature per field: the number for a numeric field and how common the value is otherwise, plus the number of training rows that share the first field (the size of a group). A value not seen in training gives a missing feature, not zero. Fixed-length codes also give their characters as features.
- **Rows:** the number of missing values and of zeros, statistics of the numbers in a row, the mean of the numbers as they are (for columns of one scale, their total divided by how many there are), and statistics of each set of alike columns (distinct values, repeats, range, order).
- **Dates:** every date column already gives its year, month, day, day of the week, day of the year, week and seconds since 1970 (and the hour) as inputs; this group adds the minute, quarter and weekend, and the seconds between the most useful date columns.
- **Numbers:** sums, differences, products and ratios of the few most useful number columns, their means within each of the three most useful small categories (and the difference from it), how common each repeated value is, k-means clusters with the distance to the cluster centre, and the target rate of each value of a number column (for a target of three to ten classes, the rate of every class but the most frequent; a target of more classes gets none).

Date features need a column of dates. Date strings such as `25-12-2024 09:00` or `Mar 5, 2024` are recognised, and read with the day first when some first field is above 12 and no second field is (`02-10-2012` is then the 2nd of October), otherwise with the month first. Independently of this option, the linear model and the neural network log-transform non-negative numbers that are strongly skewed.

The groups that read the target are built only without a group column and without **Order of the rows in time**, and only for a regression or two classes; for three to ten classes only the target rates of number values are built. With a time column the other groups are judged on later rows than they learned from, those that combine numbers or dates leave out the time column and what moves with it, and with fewer than 20 different times none are chosen. Each group is tried on a small LightGBM over a sample of up to 20,000 rows, and kept only if the loss drops over paired cross-validation folds by more than three standard errors and by 0.1% on average, with at least 70% of the folds improving; the kept groups together then pass a last check on other folds of the same rows. A run can therefore add none. A notice naming the groups that were added (or "none added") is listed under **See details** on the job page once the job has finished (see [Jobs](#jobs)).

## Jobs {#jobs}

Training, batch predictions, explanations, model exports, Python modules, [database imports](/guide/database-import) and the reading of [a ZIP of images](/guide/zip-uploads#images) all run as jobs on the server. You can leave a job's page and come back; the run continues.

![The job list](./img/jobs.png)

A job's page shows its status, a progress bar and the elapsed time; for a training also the time left (at most), the models tried and the best error so far (measured on rows the models did not learn from; lower is better). It updates by itself while the job runs. Its heading names the job in progress (**Training your model**, **Making predictions**, **Running a module**, **Exporting the models**, **Explaining the model**, **Importing from the database**, **Reading the images**) and, once the job has ended, the run (**Model training**, **Prediction run**, **Module run**, **Model export**, **Model explanation**, **Database import**, **Reading of images**). **Stop training** (or the matching button of the other kinds) stops the job after you confirm; a stopped training saves no model. When the job is done, Fione takes you to the result: for a training, the prediction summary of the new model. To open the job page of a trained model later, use the **Training job** link on the **Overview** tab of its model page. A failed job shows its message. Once a job has finished, **See details** lists the notices and errors of the run (the last 20, in English), for example that the folds were lowered, that a family was left out, that the validated score is too good to be true, or that a column may give the answer away. For a regression over a date column or **Order of the rows in time**, a notice also names the values of a column (a store, a product) whose answer is 0 on every row for 14 or more of their times in a row while 0 is otherwise unusual for them: likely periods when they were closed or not recorded, which a model can learn and predict again. If they will not come back, leave those rows out with the **Slice rows** module before training.

**Jobs** in the project menu lists every job of the project: **Training**, **Prediction**, **Module**, **Model export**, **Explanation**, **Database import** and **Reading images**. Filter by **Kind** and **Status** (**Queued**, **Running**, **Done**, **Failed** or **Cancelled**). The list shows when each job was created and started and how long it took, refreshes itself (every few seconds while something runs, every half minute otherwise), and offers **Stop** for an active job and **Delete** for a finished one, with a confirmation. **Delete all finished jobs** removes their logs too; the models and predictions they made are kept, and running and waiting jobs stay. All of this needs write access to the project; readers can look at the list.

Explanation jobs, which are queued after each training (unless the server is set not to, see [Configuration](/docs/configuration)), appear in this list but not in the recent jobs on the project's overview page.

## Try other values {#what-if}

On the summary of a model, **Change one row's values and see the prediction** opens a form that starts with a row of the training data (**Start from row** picks another). Change some values and press **Predict**: the page shows the prediction of the row as it is beside the one of your values, with the class probabilities. An empty field is a gap. It tells what the model does with those values, not what changing them in the world would cause.

## Search for inputs {#search-inputs}

The reverse question (which values would make the prediction high, low or close to a number?) is asked through the [REST API](/docs/rest-api#input-search) or by an [MCP client](/docs/mcp#search-inputs); there is no page for it in the web app. You name the columns to vary, each with a range of numbers or a list of choices, and the goal: as high as possible, as low as possible, or as close as possible to a value (for a classification, the probability of a class you name). The other columns hold the values you give, those of a row of a dataset, or typical values of the training rows.

The answer lists the best distinct inputs with their predictions, and warns where a range or a value goes outside what the training rows had. A result is what the model predicts for those values, not proof that setting them would have that effect.

## See the model as rules {#rules}

On the summary of a model, **See roughly how the model decides** shows a small tree of at most three questions, fitted to what the model predicts for up to 2,000 rows of its training data (fewer where texts are long; where they are very long, the page makes no rules and says so). Each end of the tree gives a prediction, how many rows reach it and, for classification, the share of them the model puts in that class. Above the tree, the page says how often the rules agree with the model (for a number, how much of the difference between predictions they explain), measured on rows the tree was not made from. Read them as a sketch, and more cautiously the lower that figure is. Dates and columns of over 20 different values that are not numbers are left out and named.

## Models, leaderboards and scores {#models}

**Models** lists every model trained or imported in the project: its name, a rating of 1 to 5 stars, the type (classification or regression), the best algorithm, the main score, why training stopped (**The maximum run time was reached**, **Enough models were tried**, **The models stopped getting better**, **Training was stopped** or **An error ended training early**), and when it was trained, with a link to its job. The list is ordered by rating, then newest first, because the scores of different models use different measures. With write access you can delete a model: it can no longer predict, while predictions already made are kept. Below the list, a chart compares the models of each type. See [EasyML](/guide/easyml) for how the rating is calculated.

With two or more models, **Compare two models** shows two of them side by side: their scores, with the better one marked and the change from the first to the second, the training settings that differ, and the input columns that only one of them uses. It warns when the models were trained on different data. Models that make different kinds of prediction, or predict different columns, have no scores side by side.

On a model's page, **Names and description** gives the model a name such as `production`. A name points at one model of the project: setting it on another model moves it, and **Go back to model** returns it to the one it left. A program can predict with the name instead of a model id (`model_alias`), so it need not change when the name moves to another model that reads the same columns. The same card renames the model and describes it. With the REST API, the names are under `/api/v1/projects/{project_id}/model-aliases`.

**Train again**, on the same page, trains on the training data you choose with the settings this model was trained with. The new model shows which model its settings were taken from. No name moves: compare the two models, then move the name when you are ready. With the REST API, this is `POST /api/v1/models/{model_id}/retrain`.

![The model list](./img/models.png)

A model's page has these tabs:

- **Overview**: the rating with the **Guide**'s message (and the assistant's comment when it is on), the best model (often a blend of several), the training data, the number of models tried, the training time and the training settings. Its **Serving** card offers the serving bundle for [Fione Serving](/docs/serving).
- **Leaderboard**: one row per model, up to three per algorithm tried (named like `LightGBM_12`: the algorithm and the number of the try), best first, scored by the **Ranking metric** on rows the models did not learn from (**CV score**), with the **Spread over folds**, the **Weight** in the final blend, the **Training time** and the **Settings of its best try**. The **Ensemble** row is the blend, ranked with the others. Only the algorithms with a weight above 0 are in the final model.
- **Importance**: the inputs the model relied on most, as a share of everything it used. It comes from how the models were built (gain for boosting, impurity for forests, weights for the linear model and the neural network); a derived feature counts for the columns it reads. For importance worked out from the predictions themselves, see [Model explanations](/guide/explanations).
- **Explain**: importance from each column's contributions, partial dependence curves and the means to compute them again. See [Model explanations](/guide/explanations).
- **Score history**: each point is one try, in the order they ran, with a dashed line for the best so far. The score is the loss of the search (log loss or RMSE, or the pinball loss with a quantile); lower is better. It is on the logarithm scale when the target is learned as a logarithm.
- **Metrics**: the cross-validation scores of the final blend, measured on rows the models did not learn from: every metric of the prediction type that the data allows (AUC, average precision, Gini and lift for two classes only), each with a one-line meaning. Below them are the diagnostics charts, described in [Model explanations](/guide/explanations).

The cross-validation scores are slightly optimistic; data held back from training gives the honest number (see [Known limitations](/docs/known-limitations)).

## Where data came from {#lineage}

Each dataset has a fingerprint: the SHA-256 of the file Fione stores for it. The **Lineage** card of a dataset's page shows its first 12 characters and links:

- what made the data: a Python module, a batch prediction or a database connection, and the datasets it read (uploaded data has no such line)
- the datasets made from this data and the models that learned from it, as training data or extra training data
- other datasets of the project with the same data

A model keeps the fingerprint of its training data, so its page still shows it after the dataset is deleted. A deleted dataset or model is named by its number. **Compare two models** treats equal fingerprints as the same data. In the REST API, datasets have `digest` and `source`, and models have `dataset_digest`.

Equal fingerprints mean the same data. Different fingerprints do not prove that the data differs: see [Known limitations](/docs/known-limitations#jobs-and-data).

## Export and import models {#export-import}

**Export** on a model's page downloads that model as a zip; anyone who can read the project can do it. **Export all models** on the **Models** page packs every model of the project into one zip as a job; only the latest such export of a project is kept, and a new one replaces it.

**Import a model** on the **Models** page (administrators only) adds a zip made by **Export** (one model; unpack an **Export all models** zip and import its `model-<id>.zip` files one by one), from this or another Fione installation, to the project. A model file can run code on the server when it is loaded, so Fione loads only models whose signature was made by this installation. For a model from another installation, an administrator who knows where the file comes from can tick **Trust a model from another Fione installation**. The model is then marked **Imported, unverified**, and the web pages do not open it to explain it; only an explanation job can. The mark stays with the model: its export, serving bundle and MLflow export carry it, and importing the export keeps it. An export may be at most 512 MiB.

### Use a model in MLflow {#export-mlflow}

**Export (MLflow)** on a model's page downloads a zip holding an MLflow model directory, with the code that predicts, the model files and the server's Python and library versions. It loads without Fione installed:

```bash
unzip churn-1.zip
pip install -r churn-1/requirements.txt   # with the Python version in churn-1/MLmodel
mlflow models serve -m churn-1 --env-manager local -p 5000
```

`mlflow.pyfunc.load_model("churn-1")` loads it in Python. Give it a table with the model's input columns; it returns `predict` and, for classification, `p_<class>`, or for a number with a [range](#prediction-range), `predict_lower` and `predict_upper`. It has no signature, and LightGBM needs the system's OpenMP library. Loading a model runs code from the directory, so load only exports you made or trust. The directory cannot be imported back into Fione; use **Export** for that. A model trained with a text embedding backend is not offered for this download.

## Batch predictions {#batch-predictions}

On a model's page, press **Make predictions** (you need write access).

1. Upload a CSV and press **Upload**, or choose a dataset of the project that has every column the model needs (one a module made, say) and press **Use this dataset**. The page lists the columns the model needs; other columns are fine. The column to predict is not needed. A missing column is named so you can fix the file.
2. Choose the **Columns in the result**. The prediction is always included; the checked columns of your file are copied next to it.
3. Optionally tick **Explain each prediction** to add each row's contributions (see [Model explanations](/guide/explanations#contributions)). It is slower.
4. Press **Predict**. A job runs, and the result page shows the first rows and offers the CSV for download.

The result page warns when a number column of the rows to predict lies outside the range of the training rows on 5% of the rows or more: there the model extrapolates, which its validation could not test. It also warns when a text column holds, on 5% of the rows or more, values that the training rows never held (checked in columns whose values repeat, not in names or free text).

While the training dataset exists, the result page also says when the rows to predict can be told from the training rows as a whole, and names the columns that tell them apart. This does not mean the predictions are wrong: it is expected, for example, for later periods of a time series. Batches of fewer than 100 rows and imported models are not checked.

The result has a `predict` column (the predicted class or value) and, for classification, one `p_<class>` column per class with its probability. For a regression it may also have `predict_lower` and `predict_upper` (see [The range of a prediction](#prediction-range)). The result is also saved as a dataset of the kind **Predictions**, named `predict_<name>` after the data it came from, so you can find it again under **Datasets**.

When the data to predict holds the column to predict too, the prediction is also scored: the result page shows each metric on these rows next to the one of the cross-validation, with the rows compared and the rows left out for having no usable value. The job's result carries them as `scores`. Use rows the model did not learn from; scores on training rows are far too good. No scores are given for a dataset the model was trained on, extra training data included; the result page says so, and the job's result has `scores_withheld`. A model trained with a weight column weights the scores by that column when the data holds it with a number of 0 or more on every row. A cross-validation value measured in another way (weighted rows and data without the weight column, or a rating given by cut points) is not shown next to them.

### The range of a prediction {#prediction-range}

A regression model gives each predicted number a range: the columns `predict_lower` and `predict_upper` in the predictions. On rows like the training ones, about 9 in 10 true values fall inside it. The width is the same for every row, taken from the errors of the model in cross-validation, and the lower end does not go below 0 when the column to predict never does.

There is no range for classification, for a model with a `quantile` or an `event_column`, for one ranked by quadratic weighted kappa, for one trained with **Order of the rows in time** (how far off it is changes over time), or for fewer than 9 training rows (or groups, with **Keep related rows together by**). It is not a guarantee: see [Known limitations](/docs/known-limitations#prediction-range).

## Next steps

- [Model explanations](/guide/explanations): diagnostics, importance, partial dependence, contributions and leak warnings.
- [Python client](/guide/sdk) and [REST API](/docs/rest-api): drive the same steps from scripts.
- [Fione Serving](/docs/serving): run a trained model as a prediction API.
