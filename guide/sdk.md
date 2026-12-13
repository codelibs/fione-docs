---
title: Python client fione-sdk
description: "Drive Fione from a notebook or script with the fione-sdk Python client: install, set an API token, upload data, train, wait for jobs, predict, run modules."
---

# Python client `fione-sdk`

`fione-sdk` is a small Python client for the Fione API. Use it in a notebook or a script to upload datasets, train models with AutoML, read leaderboards, make predictions and run [Python modules](/guide/python-modules). Data goes in and out as pandas DataFrames, and it needs Python 3.12 or later.

It talks to the [REST API](/docs/rest-api) with an [API token](/guide/users-sharing), so it can do what the person who owns the token can do, and nothing more.

## Install

The client lives in the `sdk/` folder of the Fione repository. Install it from a clone:

```sh
git clone https://github.com/codelibs/fione.git
pip install ./fione/sdk
```

It depends on `httpx` and `pandas`, which pip installs for you.

## Configure

Create an API token on the **Account** page (see [Users, roles and sharing](/guide/users-sharing)), then give the client your server's address and the token. `Client()` reads two environment variables:

| Variable | What it is |
|---|---|
| `FIONE_URL` | The address of your Fione server, for example `http://localhost:8080`. |
| `FIONE_TOKEN` | An API token. |

```sh
export FIONE_URL=http://localhost:8080
export FIONE_TOKEN=<your-token>
```

`Client(url=..., token=...)` takes the same two values as arguments instead. Two more options:

- `timeout=` is the request timeout in seconds (default 60).
- `http=` is an `httpx.Client` to send through instead of the client's own. `url` and `timeout` are then ignored, and the token goes to wherever that client points.

If the token or the address is missing, `Client()` raises `FioneError` with the code `config`. Do not put the token in code you share; read it from the environment or a secret store.

## Example

```python
import pandas as pd
from fione_sdk import Client

fione = Client()
project = fione.create_project("demo")
dataset = fione.upload(project["id"], pd.read_csv("train.csv"), "train")
print(fione.profile(project["id"], dataset["id"]))
frame = fione.read(project["id"], dataset["id"])
```

`create_project` and `upload` return the objects the API returns, as dicts: a project has an `id` (a text id such as `demo-1a2b3c`) and a dataset has a number `id`. `upload` takes a DataFrame, or the path of a file, which is sent as it is (CSV, JSON, Excel or Parquet, compressed with gzip or not, or a [ZIP of documents or images](/guide/zip-uploads), whose answer has `skipped` with the number of files not read, by reason). For a ZIP of images, `upload` waits for the job that reads them and raises `JobFailed` if it fails. It takes the dataset `type` as its fourth argument: `"train"` (the default), `"test"` or `"predict"`.

## Train, wait, predict

`train` queues AutoML training and returns a `Job`. `wait` blocks until the job has ended.

```python
job = fione.train(project["id"], dataset["id"], "species", max_runtime_secs=300)
for event in job.events(follow=True):  # progress, until the job has ended
    print(event["type"], event["data"])
job.wait()
model_id = job.result["model_id"]
print(fione.leaderboard(model_id))  # one row per model AutoML tried
print(fione.models(project["id"]))  # one row per model of the project

new_rows = pd.read_csv("new_rows.csv")  # the same input columns, without "species"
predictions = fione.predict(project["id"], model_id, new_rows)  # a "predict" column
```

`train(project_id, dataset_id, target, *, name=None, extra_dataset_ids=None, **config)` takes the column to predict and the other training options as keyword arguments. The dataset must be a `train` dataset. `extra_dataset_ids` names other `train` datasets of the project whose rows are only learned from, never validated (see [Extra training data](/guide/automl#extra-training-data)). The options are those of a training run:

| Option | Default | Meaning |
|---|---|---|
| `task` | `"auto"` | `"auto"`, `"classification"` or `"regression"`. |
| `max_runtime_secs` | `3600` | Training stops at this time and keeps the best model so far. |
| `max_runtime_secs_per_model` | none | Caps each model's training. |
| `max_models` | none | Stops after this many models. |
| `nfolds` | `5` | Cross-validation folds (2 or more). |
| `cv_repeats` | by rows | How many times the folds are drawn again with other seeds (1 to 10); by default 3 up to 2,000 rows, 2 up to 5,000, else 1. |
| `cv_group_column` | none | Rows that share a value of this column stay in one fold (for example several rows per customer). |
| `time_column` | none | Validates forward in time: the rows ordered by this number or date column are cut into parts, and each fold learns from the parts before the one it predicts. |
| `time_window` | none | With `time_column`: validates on the last `nfolds` windows of this length of the time column (days for dates), each fold learning from every row before its window. A number above 0. |
| `seed` | `0` | The same seed gives the same splits and search. |
| `balance_classes` | `False` | Gives rare classes more weight while learning. |
| `calibrate_probabilities` | `True` | For classification: scales the probabilities by one temperature where that lowers their log loss (see [Calibrated probabilities](/guide/automl#calibrated-probabilities)). |
| `decision` | `"argmax"` | `"argmax"`, `"balanced"` (adjusts for class sizes; not together with `balance_classes`), `"tuned"` (fits the decision threshold to `sort_metric`; two classes, or `qwk` with ordered classes) or `"cost"` (the threshold with the lowest cost; two classes). Ignored for regression. |
| `cost_miss`, `cost_false_alarm` | none | With `decision="cost"` only, and then both required: the cost of a row of the class listed last that is given the other class, and of the opposite (above 0, up to 1e12, in the same unit). |
| `target_transform` | `"none"` | `"none"`, `"log1p"` or `"auto"`, which searches both ways, each with half of the time (regression only; ignored for classification). |
| `base_column` | none | Learns the target minus this numeric column and adds it back to every prediction (regression only; see [Learning the difference from a column](/guide/automl#base-column)). |
| `quantile` | none | Learns this quantile (between 0 and 1) of a regression target instead of its mean, with the pinball loss. |
| `event_column` | none | Survival: the target is a time that may be cut short, and this 0/1 column says whether the event happened. Models are ranked by `concordance`. Not with `quantile` or `target_transform`. |
| `feature_engineering` | `True` | Adds derived features that clearly help. |
| `stopping_rounds`, `stopping_metric`, `stopping_tolerance` | `10`, `"auto"`, `0.001` | Early stopping of a model family. |
| `sort_metric` | `"auto"` | The score the leaderboard is ranked by (see below). |
| `keep_cv_predictions`, `keep_cv_models`, `keep_cv_fold_assignment` | `False` | Keep cross-validation results (the models make the model file much larger). |
| `ignored_columns` | `[]` | Columns that are not used as inputs. |
| `extra_weight` | `1` | The weight of the rows of `extra_dataset_ids` while learning (above 0, at most 1e6). Scores are never weighted. |
| `embedding_backend`, `embedding_model`, `embedding_layer`, `embedding_max_length`, `embedding_extra` | none, `""`, `0.667`, `384`, `[]` | Language-model vectors of the text columns for the TextEmbedding family; see [Language-model vectors of text](/guide/automl#text-embedding). |

Training does not leave out ID columns by itself (it drops only empty columns and columns with one value): with a configuration you write yourself, a row number, for example, is then an input like any other number. List ID-like columns in `ignored_columns`, or take the columns from a configuration that leaves them out: the training settings page unchecks them, and the MCP tool `propose_training_config` (see [MCP](/docs/mcp#proposals)) lists them, up to 200, in its `ignored_columns`.

`sort_metric` and `stopping_metric` take `auto` or one of `logloss`, `auc`, `aucpr`, `accuracy`, `balanced_accuracy`, `f1`, `macro_f1`, `precision`, `recall`, `mcc`, `kappa`, `qwk`, `rounded_qwk`, `brier`, `balanced_logloss`, `top3_accuracy`, `map3`, `gini`, `normalized_gini`, `lift_top_group`, `misclassification`, `mean_per_class_error`, `rmse`, `mse`, `mae`, `medae`, `r2`, `rmsle`, `mape`, `rmspe`, `smape`, `explained_variance`, `pearson`, `spearman`, `poisson`, `pinball` (with `quantile`) and `concordance` (with `event_column`), as far as they fit the task. The settings and metrics are explained in [AutoML screens](/guide/automl#training-settings).

The web app offers the same settings on its training screen (see [AutoML screens](/guide/automl)). A configuration the engine refuses (an unknown option, or a target column with gaps or a single value) raises `FioneError` with HTTP status 422 and nothing is queued.

### Jobs

Everything that takes time is a job on the server: training, batch prediction, modules. A `Job` has:

- `job.id`, `job.data` (the job as last fetched), and `job.status` (`queued`, `running`, `done`, `failed` or `cancelled`) and `job.result`, which read from `job.data`.
- `job.refresh()` and `job.cancel()`, which update `job.data`. Cancelling a job that has already finished raises `FioneError` (409). `fione.job(job_id)` gets a job again later.
- `job.events(after=0, follow=False)`, which yields the job's events, oldest first, as dicts with `id`, `type`, `ts` and `data`. With `follow=True` it waits for new ones until the job has ended.
- `job.wait(timeout=None, poll=1.0, max_poll=10.0)`, which polls and doubles the interval up to `max_poll`. It returns the job when it is `done`. It raises `fione_sdk.JobFailed` (a `FioneError`) when the job failed or was cancelled: `code` is `"failed"` or `"cancelled"`, `message` is the job's message, `job` is the job, and `status` is 0 because no HTTP response is involved. After `timeout` seconds it raises `TimeoutError` and leaves the job running. **Interrupting a wait (Ctrl-C in a notebook) cancels the job.**

### Predict

`predict(project_id, model_id, df, *, include_columns=None, timeout=None)` uploads the frame as a temporary dataset, predicts on the server, reads the result back in the order of the rows and deletes the temporary dataset. The upload is deleted also when the prediction fails or times out. After `timeout` seconds it cancels its batch-prediction job and raises `TimeoutError`; a job that failed raises `JobFailed`. It needs write access to the project. `model_id` may also be a name such as `"production"`.

The result has a `predict` column with the predicted value or class and, for classification, one `p_<class>` column per class with its probability; a predicted number may come with its [range](/guide/automl#prediction-range) in `predict_lower` and `predict_upper`. By default the input columns follow; pass `include_columns=[...]` to copy only those. The result dataset (named `predict_sdk_predict_<8 characters>`) stays in the project, so you can find it again among its datasets; delete the ones you no longer need.

## Datasets and models

| Call | Returns |
|---|---|
| `projects()`, `project(project_id)`, `create_project(name)` | The projects you can see, one project, or a new project (dicts). |
| `datasets(project_id)`, `dataset(project_id, dataset_id)` | The datasets of a project, or one dataset with its column schema. |
| `upload(project_id, data, name, type="train")` | The new dataset. |
| `read(project_id, dataset_id)` | The dataset as a DataFrame. |
| `preview(project_id, dataset_id, rows=50)` | The first rows (at most 200) as `{"columns": ..., "rows": ...}`. |
| `profile(project_id, dataset_id)`, `column_profile(project_id, dataset_id, column)` | Statistics, histograms and correlations of the dataset, or the profile of one column. |
| `delete_dataset(project_id, dataset_id)` | Nothing. |
| `models(project_id)` | A DataFrame with one row per model of the project. |
| `model(model_id)` | One model with its metrics, configuration, leaderboard and variable importance. |
| `leaderboard(model_id)` | A DataFrame, one row per model AutoML tried, best first. |
| `retrain(model_id, dataset_id, name=None)` | A `Job` that trains on another `train` dataset with the settings of the model. |
| `update_model(model_id, name=None, description=None)` | The renamed or described model. |
| `set_model_alias(project_id, name, model_id)`, `model_aliases(project_id)` | A name such as `production` pointed at a model (with the `previous_model_id`), or all the project's names. |
| `revert_model_alias(project_id, name)`, `delete_model_alias(project_id, name)` | The name back at the model it left, or nothing. |
| `tokens()` | Your API tokens, with their `scopes`, `expires_at` and `last_used_at`, never the token itself. |
| `create_token(name, *, scopes=None, expires_at=None)` | A new token, with `token` shown only here. `scopes` names `write` and `train` (`read` is always given); `expires_at` is a `datetime` with a time zone. |

## Modules

`modules()` lists what the server can run. `run_module` queues one over a dataset and returns a `Job`; the module runs on the server, not in your notebook, so it needs no packages here.

```python
job = fione.run_module(project["id"], "sort", dataset["id"], {"column": "age"})
job.wait()
sorted_frame = fione.read(project["id"], job.result["dataset_id"])
```

`run_module(project_id, module_id, dataset_id, params=None, *, name=None)` takes the module's parameters as a dict and, optionally, a name for the new dataset. See [Python modules](/guide/python-modules) for the built-in modules and for writing your own.

## Errors and limits

- A response that is not a 2xx raises `fione_sdk.FioneError`, with the HTTP `status`, the API's error `code` and a `message`. For example, a project you cannot see raises `FioneError: project not found (not_found, HTTP 404)`.
- A redirect is an error too. It usually means `FIONE_URL` should be the `https` address. The client never follows redirects, so the token is never sent to another address.
- Transport errors (`httpx.ConnectError`, timeouts) are not wrapped and propagate as they are.
- Frames travel as CSV, so data types do not round-trip exactly: `read` infers them again (dates come back as text, for example).

```python
from fione_sdk import Client, FioneError, JobFailed

fione = Client()
try:
    fione.train(project_id, dataset_id, "species", max_runtime_secs=120).wait()
except JobFailed as e:
    print(e.code, e.message)  # "failed" or "cancelled", and the job's message
except FioneError as e:
    print(e.status, e.code, e.message)
```

For the endpoints behind these calls, and to call the API without Python, see the [REST API](/docs/rest-api).
