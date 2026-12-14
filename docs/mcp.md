---
title: "MCP: the endpoint for AI tools"
description: "Fione's MCP endpoint for AI tools such as Claude Code or Codex: switching it on and off, API tokens, the tools that start jobs, uploads and predictions."
---

# MCP

Fione serves tools to MCP clients (AI tools such as Claude Code or Codex, or an editor that speaks MCP): read-only tools, and tools that create projects, upload datasets, start jobs and predict (see [Starting jobs from an MCP client](#starting-jobs-from-an-mcp-client)). The client's own language model decides what to call. The tools, the proposed training configuration and Join included, are Fione's own computations, so MCP needs no language model in Fione and works with the [assistant](/docs/assistant) off. For the situations this is meant for, see [Run the AutoML loop from an AI tool with MCP](/guide/mcp).

The endpoint is `/mcp` on Fione's own port, for example `http://127.0.0.1:8080/mcp`. It speaks Streamable HTTP (JSON-RPC over POST, protocol versions 2025-03-26, 2025-06-18 and 2025-11-25) and keeps no session: it answers only POST, with JSON (no event stream and no batches), and a request body is at most 1 MiB.

## On and off

MCP is **on by default**, with the tools that change things. Nothing answers without a token: an API token, which each person creates for themselves, or one that a client gets when its user [signs in with OAuth](#connecting-with-oauth). A token never has more rights than its owner in the REST API, and [scopes and expiry](#token-scopes) limit it further.

An administrator switches MCP, or only the tools that change things, off and on again in the **MCP** card of the **System status** page: **Reading projects, datasets and models** and **Creating projects, adding datasets and starting jobs**. The change applies to the next call, outstanding upload URLs included. The server's settings set the limit: `FIONE_MCP_ENABLED=false` keeps MCP off and `FIONE_MCP_WRITE_ENABLED=false` keeps the tools that change things off, whatever the System status page says (in `docker/.env` for Compose; see [Configuration](/docs/configuration)). The card then says which setting keeps it off. With MCP off, `/mcp` answers 404.

## Connecting a client

A client connects with an API token, as here, or lets its user [sign in](#connecting-with-oauth) instead.

1. Create an API token on the **Account** page.
2. Give the client the URL and the header `Authorization: Bearer <your-token>`. Many clients take a configuration like this:

   ```json
   {"mcpServers": {"fione": {"type": "http", "url": "http://127.0.0.1:8080/mcp",
                             "headers": {"Authorization": "Bearer <your-token>"}}}}
   ```

The client acts as the token's owner and sees the projects that person can read. It can list projects, datasets and models and read their descriptions, results and explanations, and it can get a proposed training configuration or Join back, which is not saved. With the tools that change things off, it cannot start or change anything. The read tools never return example values. Session cookies are refused. A token acts as you, so keep it secret.

- Behind a reverse proxy, block `/mcp` unless you want MCP clients outside your network. The Compose stack publishes Fione on `127.0.0.1` only.
- A request from a browser (one with an `Origin` header) is accepted only from `localhost`, `127.0.0.1` or `[::1]` (any port) or from the origin in `FIONE_PUBLIC_URL`; set it when a browser-based client reaches Fione at another address.
- At most two MCP requests run at once (every request counts, `initialize` and the tool list included); another waits up to 15 seconds and is then answered "busy".

Claude Code and Codex take the same URL and token:

```sh
claude mcp add --transport http fione http://127.0.0.1:8080/mcp \
  --header "Authorization: Bearer <your-token>"

# Codex reads the token from an environment variable
export FIONE_TOKEN=<your-token>
codex mcp add fione --url http://127.0.0.1:8080/mcp --bearer-token-env-var FIONE_TOKEN
```

## Connecting with OAuth {#connecting-with-oauth}

With OAuth a client needs only the address: the person who connects it signs in to Fione in a browser and allows it, and no token is copied by hand.

1. Set `FIONE_PUBLIC_URL` to the address people and clients use, and restart Fione. It must be an `https` address, for example `https://fione.example.com`. Plain `http` works only for `localhost` and `127.0.0.1`, for a client on the same machine (with Compose, `FIONE_PUBLIC_URL=http://127.0.0.1:8080` in `docker/.env`). Without this setting, or with another `http` address, OAuth is off.
2. Give the client the URL `<FIONE_PUBLIC_URL>/mcp`, with no header. Use exactly that address (`localhost` and `127.0.0.1` count as different ones). The **Account** page shows it.
3. The client opens the browser. Sign in, check the name the program gives itself and the address it returns to, choose what it may do, and press **Allow access**.

In Claude Code, add the server without a header and sign in:

```sh
claude mcp add --transport http fione https://fione.example.com/mcp
claude mcp login fione
```

For Codex, add the server to `~/.codex/config.toml` without a token, then sign in with `codex mcp login fione`:

```toml
[mcp_servers.fione]
url = "https://fione.example.com/mcp"
```

On a machine without a browser, both `login` commands take `--no-browser`.

**What the program may do** offers **Change data** and **Train**, which you can clear; **Read** is always allowed, and nobody grants more than their role allows. Fione cannot check a program's name, so allow only a connection you have just started yourself. The **Account** page lists the connected clients and disconnects them. Changing or resetting a password disconnects all of the user's clients (API tokens keep working), and so does deleting the user. A connection that is not used for 30 days ends.

The token a client gets this way opens `/mcp` only, never the REST API or the web pages.

For the authors of clients:

| | |
|---|---|
| Protected resource metadata (RFC 9728) | `/.well-known/oauth-protected-resource/mcp` (and without `/mcp`); a 401 of `/mcp` names it in `WWW-Authenticate` |
| Authorization server metadata (RFC 8414) | `/.well-known/oauth-authorization-server` |
| Registration (RFC 7591) | `/oauth/register`, public clients only (`token_endpoint_auth_method` `none`), up to 5 redirect URIs, `https`, or `http` on `localhost`, `127.0.0.1` or `[::1]` |
| Authorization | `/oauth/authorize`: authorization code with PKCE (`S256`); redirect URIs match exactly, except the port of an `http` loopback one |
| Tokens | `/oauth/token`: a code lives 2 minutes and works once; an access token 1 hour; a refresh token 30 days and works once, returning the next one |
| Resource (RFC 8707) | `<FIONE_PUBLIC_URL>/mcp`, also assumed when a client names none |
| Scopes | `read`, `write`, `train`; a request without `scope` asks for all three |

A code or refresh token used a second time ends the whole connection. A client that registers and is never allowed is forgotten after a day, and one address can register 20 clients an hour.

## Token scopes and expiry {#token-scopes}

An API token or a sign-in has a set of [scopes](/guide/users-sharing#token-scopes): `read` (always), `write` (change data) and `train` (start a training; `train_and_predict` needs `write` too). Over MCP a client is listed only the tools its token may call, and calling another one is refused. An API token can also have an expiry date, after which it is refused. A one-time URL that a client got before its token expired or was revoked keeps working for its own time limit.

## Tools for reading {#reading-tools}

Every client gets these 14 tools, also while the tools that change things are off. They need read access to the project and change nothing.

| Tool | What it does |
|---|---|
| `list_projects` | The projects the user can read, with the number of datasets and models in each. |
| `list_datasets` | The datasets of a project: id, name, type and size. |
| `describe_dataset` | A dataset's columns (kind, missing share, statistics), the strongest correlations and, given `target`, the columns that may give it away. |
| `get_column_stats` | The statistics of one column. |
| `find_table_links` | The datasets of a project that can be joined: columns with related names and mostly the same values. Nothing is joined. |
| `propose_join`, `propose_first_join` | A Join of a dataset onto a base dataset, or the first Join for a column to predict (see [Proposals](#proposals)). Nothing is started. |
| `propose_training_config` | A training configuration for a dataset and a column to predict (see [Proposals](#proposals)). Nothing is started. |
| `list_models` | The trained models of a project, newest first. |
| `get_leaderboard` | The leaderboard, metrics and task of a model. |
| `get_feature_importance` | The most important inputs of a model, as the training recorded them (`gain`) or from the explanation job (`contributions`). |
| `get_model_diagnostics` | The diagnostics from a model's cross-validation predictions: confusion matrix and per-class scores, ROC and precision-recall curves and calibration, or residuals. |
| `get_partial_dependence` | How a model's average prediction changes with one input, as the explanation job stored it. |
| `get_training_events` | The latest progress events of a job. |

## Starting jobs from an MCP client

While the tools that change things are on, the client also gets the tools below, as the token's user. `create_project` (and `train_and_predict` without a `project_id`) needs the role of an editor or an administrator; `train_and_predict`, `upload_dataset`, `create_upload_url`, `import_from_database`, `start_training`, `start_batch_predict`, `run_module` and `cancel_job` need write access to the project (an administrator, or an owner or editor of it whose role is not viewer, as for the REST API); `list_modules` is open to every token; the others need only read access. A job that belongs to no project can be read or cancelled only by an administrator.

| Tool | What it does |
|---|---|
| `train_and_predict` | Returns one shell command that sends a training file and a file to predict, trains, and saves the predictions (see [Training and predicting in one command](#train-and-predict)). |
| `create_project` | Creates a project the user owns and returns its `project_id`. |
| `upload_dataset` | Adds a dataset (type `train`, `test` or `predict`) from CSV text, or JSON Lines (one object per line), sent inline in `csv_text`, at most 512 KiB of UTF-8. |
| `create_upload_url` | Returns a one-time URL for a CSV, JSON (an array of objects, or JSON Lines), Excel (`.xlsx`) or Parquet file, as it is or compressed with gzip, or a [ZIP of documents](/guide/zip-uploads) (not of images, which is uploaded in the web app or with the REST API), of any size up to `FIONE_MAX_UPLOAD_BYTES`, counted unpacked (a JSON array up to 200 MiB). |
| `import_from_database` | Queues a job that makes a dataset from one `SELECT` on a database of a [connection](/guide/database-import). Without `connection` it returns the names of the connections the project can use. The finished job's result has the `dataset_id`; the database's message of a failed one is on its job page, as job messages are not sent over MCP. |
| `start_training`, `start_batch_predict`, `run_module` | Queue a job and return its `job_id`. `start_training` takes `project_id`, `dataset_id`, `config` (the training configuration, with `target`), an optional `name` and optional `extra_dataset_ids`, other training datasets of the project whose rows are only learned from (see [Extra training data](/guide/automl#extra-training-data)). |
| `list_modules` | Lists the Python modules with their kind and parameters. |
| `get_job`, `wait_for_job`, `list_jobs` | Show a job's status and, once finished, its result (`model_id` of a training, `dataset_id` of a batch prediction); `list_jobs` returns the newest 50 jobs, optionally of one `project_id` and one `status` (`queued`, `running`, `done`, `failed`, `cancelled`). |
| `cancel_job` | Cancels a queued or running job. |
| `predict` | Predicts 1 to 1000 rows now, given as objects. A predicted number can come with its [range](/guide/automl#prediction-range), `predict_lower` to `predict_upper`. A row unlike the training rows also has `warnings`, a list of `{"column", "problem"}`: `unseen_value` or `outside_range` (see [Warnings](/docs/serving#warnings)). |
| `search_inputs` | Searches for inputs that make a model's prediction high, low or close to a value (see [Searching inputs](#search-inputs)). |
| `get_predictions` | Reads the predictions of a finished batch prediction, in pages (100 rows by default, at most 1000). |

They delete nothing. `predict`, `search_inputs` and `get_predictions` need only read access. `predict` and `get_predictions` return the predicted labels and the class names in `p_<class>`, and `search_inputs` returns the values it found for the columns you let it vary. Fione cannot ask a person to confirm, so the client's own approval step is the only one: `create_project`, `upload_dataset`, `create_upload_url`, `start_training`, `start_batch_predict`, `run_module`, `cancel_job`, `predict`, `search_inputs`, `import_from_database` and `train_and_predict` are marked as changing things so that a client asks; the others are marked read-only. For a client that must not start a training, use a token without the `train` scope; for one that must not change anything, a token with only `read`.

**Waiting for a job.** `wait_for_job` waits up to `timeout_secs` (default 10, at most 15) and returns the job with `done` set to whether it has finished; call it again while `done` is false. A waiting call holds one of the two MCP slots, which is why the wait is short. A job's `message` is not sent over MCP: it is `null`, and `message_hidden` is `true` when the job has one. The status and `get_training_events` tell what happened (over MCP, the events keep their kind, family and exception type but not their message text).

**Uploading a dataset.** `upload_dataset` is for small files. For a larger one, a client that has a shell calls `create_upload_url` and sends the file with the `example` command it returns, `curl -T file.csv '<url>'` (an HTTP PUT of the raw file; no credentials are needed, so keep the URL private). The URL is valid for 15 minutes and for one successful upload: a failed upload (a file that does not parse, a file over the limit) does not use it up. It begins with `FIONE_PUBLIC_URL` when that is set, otherwise with the address of the request; behind a reverse proxy set `FIONE_PUBLIC_URL`, so that the URL is the public one. The URL carries the token: Fione's own logs and its access log hide it, but a proxy's access log records it, so redact paths that start with `/api/v1/uploads/` and `/api/v1/runs/` there.

**What a batch prediction noticed.** For a batch prediction, `get_job` and `wait_for_job` add `notices` when the rows to predict differ from the training rows: `columns_emptier` (columns mostly empty that the training rows had filled in), `inputs_outside` (numbers outside the training range), `categories_unseen` (values never trained on) and `rows_shifted` (a classifier can tell the rows from the training rows, with its `auc`). Each names columns, with shares of the rows where it has them, never a value. The result page shows the same.

**Predicting.** `predict` takes `rows`, each an object with a value for every column the model reads (other keys are ignored), and returns one prediction per row in order: `predict` and, for classification, `p_<class>` for each class (for a number with a range, `predict_lower` and `predict_upper`). The rows are not stored. The result must fit in 32 KiB; a larger request is refused with about how many rows fit, and for more rows you upload a `predict` dataset, run `start_batch_predict` and read the result with `get_predictions`. `start_batch_predict` is also the way for an imported model this install did not sign and for a model too large to load in the web process, which `predict` refuses. `get_predictions` returns `predict` and `p_<class>` only (not the range of a number, and never the input values), `limit` rows at a time from `offset`; when the page is cut to fit 32 KiB, `truncated` is true and the next page starts at `offset` plus the rows returned.

### Searching inputs {#search-inputs}

`search_inputs` takes `vary`, the columns to search, each with a range (`{"min": 0, "max": 10}`, with `"integer": true` for whole numbers) or with `{"choices": [...]}` (at most 50 columns and 100 choices each), and `goal`: `maximize`, `minimize` or `closest` (with `value`). For a classification, `class_name` names the class whose probability counts. Every other column holds its value in `fixed`, else that of row `row` (from 0) of `dataset_id`, else a typical value of the training rows. It tries at most `trials` rows (200 by default, up to 1000) within 10 seconds, and returns up to `candidates` distinct inputs (5 by default, up to 20), the best first; the values the other columns held are not sent over MCP. `warnings` name a range, choice or held value outside the training rows, and a column whose training range the model does not keep (a date, a duration or a time). The REST API takes the same fields at [`POST /models/{model_id}/input-search`](/docs/rest-api#input-search).

### Training and predicting in one command {#train-and-predict}

A client that has a shell and two CSV files, one with the answers and one to predict, needs only `train_and_predict`. It returns a `command` for a POSIX shell with `curl`, which sends both files to a one-time URL, waits, saves the predictions as CSV and prints the validation scores, the columns used and left out, and any warnings. It fails when the run does; running it again waits for the same run. The files and the predictions do not pass through the client's model.

| Parameter | Meaning |
|---|---|
| `target` | The column to predict (required). |
| `train_file`, `predict_file`, `output_file` | File names; `train.csv`, `test.csv` and `predictions.csv` by default. |
| `project_id` | The project to use; without it a new one is made. |
| `sort_metric` | The score to rank the models by. |
| `positive_class` | Of a target of several values, the one the goal asks about: the summary gives its AUC against the others and its `p_` column first. The target is not recoded. |
| `time_column` | A date or time column, when the rows to predict are later. |
| `ignored_columns`, `id_columns` | Columns not to learn from, and columns of the file to predict to copy into the predictions. |
| `max_runtime_secs` | The training time: 120 seconds by default, from 30 to 3600. |

The predictions have `predict`, for classification `p_<class>` of each class (for a number with a range, `predict_lower` and `predict_upper`), and the id columns (every column of the file to predict when there are none). The file to predict is stored as test data, so columns it lacks or holds no value in are left out of the training.

The URL takes the files for 15 minutes and once (a request that starts no training does not use it up), then gives that run's result for the training time and an hour more. Both files together must fit `FIONE_MAX_UPLOAD_BYTES`. The URL needs no token, so keep it private, and redact paths that start with `/api/v1/runs/` in a proxy's access log.

## Proposals

The result of `propose_join` has the keys `proposal` (`true`), `kind` (`join`), `config` (the parameters of the Join module), `warnings` and `rationale`. Given `time` and `other_time` (with `summarize`, and optionally `span`), `config` has them too, and each row is then summarized from the other dataset's earlier rows only (see [Joining](/guide/python-modules#joining)). `propose_first_join` takes the project and `target`, the column to predict, and has the same keys and `dataset_id`, the base dataset it chose; it is the join that the **Propose a join** button proposes (see [Join datasets](/guide/automl#join-datasets)).

`propose_training_config` takes `dataset_id` and `target`, and optionally `notes`, `max_runtime_secs`, `decision` (`argmax`, `balanced`, `tuned` or `cost`), `cost_miss` and `cost_false_alarm` (with `cost`; see [Choosing the predicted class](/guide/automl#choosing-the-predicted-class)), `target_transform`, `base_column` (**Learn the difference from**), `sort_metric`, `group_column` (**Keep related rows together by**), `event_column` and `time_column` (**Order of the rows in time**). Its result has the keys `proposal` (`true`), `config`, `ignored_suggestions`, `warnings` and `rationale`. Each warning is an object `{code, message, params}`: `message` is an English sentence, and `code` with `params` name the warning in a form any language can be built from. Each entry of `ignored_suggestions` is `{column, reason, code}`, with `reason` in English too.

The proposed `config` already lists ID-like columns, with the other columns it leaves out, in `ignored_columns` (200 at most; a warning says when more ID-like columns stay in), so it can go to `start_training` as it is. Training does not leave out ID columns by itself, so with a configuration written by hand, start from the proposal's `config` or list such columns in `ignored_columns` yourself.
