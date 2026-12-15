---
title: "Configuration reference"
description: "Every Fione setting: FIONE_* environment variables, Docker Compose variables, Fione Serving and fione-sdk settings, reverse proxy, secret key and storage."
---

# Configuration reference

Fione is configured with environment variables. In the Docker Compose setup (`docker/compose.yaml`) most of them are already set; you only fill in `docker/.env` (see [Quick start](/guide/installation)).

In the Compose setup, `docker/.env` has an effect only for the variables listed under [Compose variables](#compose-variables). Any other Fione setting (for example `FIONE_TRUST_PROXY` or `FIONE_LLM_MAX_TOKENS`) goes in the `environment` section of the `fione` service in `docker/compose.yaml`. Without Compose, the settings are environment variables of the Fione process.

## Fione settings

Read by the `fione` container at start. Booleans accept `true` / `false`.

### Data and storage

| Variable | Default | What it does | When to change it |
|---|---|---|---|
| `FIONE_DATA_DIR` | `/data` | The data directory: the SQLite database, the secret key, job logs, temporary files, and the objects when the storage is local. | Only outside the container image. |
| `FIONE_STORAGE_URL` | `file://<data dir>/objects` | Where datasets and models are stored: `file:///absolute/path` or `s3://bucket[/prefix]`. Compose sets `s3://fione` (SeaweedFS). | To use another S3-compatible storage. The bucket must exist, or be creatable by the S3 identity (the container creates it at start). |
| `FIONE_SECRET_KEY_PATH` | `<data dir>/secret.key` | The install's secret key (32 random bytes, created on first start, mode 0600). It signs sessions and model files, and the passwords of the database connections added on the web page are encrypted with a key derived from it. | Rarely. See [The secret key](#the-secret-key). |
| `FIONE_S3_ENDPOINT` | unset | The S3 endpoint URL (path-style addressing). Compose: `http://seaweedfs:8333`. | With another S3 server. |
| `FIONE_S3_ACCESS_KEY` | unset | The S3 access key. Compose takes it from `docker/.env`. | Always set your own. |
| `FIONE_S3_SECRET_KEY` | unset | The S3 secret key. Compose takes it from `docker/.env`. | Always set your own. |
| `FIONE_S3_REGION` | `us-east-1` | The S3 region name. | For AWS S3 outside `us-east-1`. |
| `FIONE_MAX_UPLOAD_BYTES` | `1073741824` (1 GiB) | The largest file to upload: a dataset (a gzip-compressed one also once unpacked; a [ZIP of documents](/guide/zip-uploads) also by what is unpacked from it and by its text, a ZIP of images by what is unpacked from it), a model to import (also at most 512 MiB) or a Python module (also at most 256 KB). | To allow bigger or smaller uploads (mind the [temporary space](#temporary-space)). |

### Jobs and models

| Variable | Default | What it does | When to change it |
|---|---|---|---|
| `FIONE_MAX_CONCURRENT_TRAIN_JOBS` | `1` | How many training jobs run at once; others wait in the queue. Each training uses all CPU cores. | Only on large machines. |
| `FIONE_MAX_CONCURRENT_SHORT_JOBS` | `4` | How many other jobs (predictions, explanations, exports, Python modules, database imports, reading images) run at once. | Rarely. |
| `FIONE_EXPLAIN_AFTER_TRAINING` | `true` | Queues an explain job after each training: the importance of the inputs and the partial dependence curves of the 10 most important, computed on a sample of the training data. | Set `false` to explain models only when someone asks (saves CPU on busy installs). |
| `FIONE_IMAGE_TAG` | `dev` (baked into the image) | The image's version tag. Every trained model records it, and Fione Serving only loads models of its own tag. | Set at build time (`--build-arg FIONE_IMAGE_TAG=…`), not at run time. |
| `FIONE_SERVING_IMAGE` | `ghcr.io/codelibs/fione-serving` | The serving image named in the `docker run` command the UI shows. | If you publish the serving image elsewhere. |
| `FIONE_RUNNER_ENABLED` | `true` | Runs the job queue in the app. With `false`, jobs are queued but never run. | Not in normal use (tests). |

### Sign-in and network

| Variable | Default | What it does | When to change it |
|---|---|---|---|
| `FIONE_COOKIE_SECURE` | `false` | Marks the session and preference cookies `Secure` (HTTPS only). | Set `true` when users reach Fione over HTTPS. |
| `FIONE_SESSION_MAX_AGE_SECS` | `604800` (7 days) | How long a sign-in lasts. | To sign users out sooner. |
| `FIONE_LOGIN_MAX_FAILURES` | `5` | Failed password checks per client address and username in the window before sign-in is refused for a while. An IPv6 address is counted by its /64 network, here and in the other sign-in limits. | Rarely. |
| `FIONE_LOGIN_WINDOW_SECS` | `900` (15 minutes) | The window of this limit and of the next one. | Rarely. |
| `FIONE_LOGIN_MAX_FAILURES_PER_IP` | `50` | Failed password checks per client address in the window, whatever the usernames. | See [Behind a reverse proxy](#behind-a-reverse-proxy). |
| `FIONE_TRUST_PROXY` | `false` | Takes the client address and host from `X-Forwarded-For` / `X-Forwarded-Host` (the last value, the one your proxy added). | Set `true` only behind a reverse proxy that sets these headers. |
| `FIONE_IMAGE_MODEL_PATH` | unset (set in the Docker image) | The model file (ONNX) that reads a [ZIP of images](/guide/zip-uploads#images). Only the file whose SHA-256 is named in `docker/image-model-NOTICE` of the repository is run. Without it a ZIP of images is refused. | When Fione runs outside its image: download the file named there and give its path. |
| `FIONE_SETUP_TOKEN` | unset | The token that creates the first administrator, at least 16 characters. When unset, Fione generates one and writes it to the log at every start until an administrator exists. | To choose it yourself (`docker/.env`). |
| `FIONE_PUBLIC_URL` | unset | Fione's own origin as browsers reach it (`scheme://host[:port]`, no path), for example `https://fione.example.com`. Set to an `https` address, or to `http://localhost` or `http://127.0.0.1` with its port, it also lets MCP clients [sign in with OAuth](/docs/mcp#connecting-with-oauth). The MCP endpoint accepts browser requests (`Origin`) only from this origin and from `localhost`, `127.0.0.1` or `[::1]`. | To let MCP clients sign in, or when a browser-based MCP client reaches Fione at another address. Behind a TLS proxy, give the `https` origin: Fione cannot tell it. Also the address in the one-time URLs that MCP clients get (`create_upload_url`, `train_and_predict`); without it they use the `Host` of the request (`FIONE_TRUST_PROXY` does not change this), which a reverse proxy often rewrites to an internal name. |
| `FIONE_HISTORY_RETENTION_DAYS` | `365` | How many days the [operation history](/guide/users-sharing#operation-history) is kept. At least 1; older rows are deleted when the next one is written. | To keep it longer or shorter. |

### Assistant (language model) and MCP

These settings are explained in [Assistant setup and privacy](/docs/assistant) and [MCP](/docs/mcp).

| Variable | Default | What it does | When to change it |
|---|---|---|---|
| `FIONE_LLM_PROVIDER` | `none` | `none` leaves the assistant off: no page shows its chat, comments or links, and `FIONE_LLM_BASE_URL`, `FIONE_LLM_MODEL`, `FIONE_LLM_API_KEY`, `FIONE_LLM_EXTRA_BODY` and `FIONE_LLM_AUTO_PULL=true` are refused at start. MCP and the rest of Fione do not need it. `ollama` for an Ollama server (thinking output is turned off unless `FIONE_LLM_EXTRA_BODY` says otherwise), or `claude` for Claude through the Anthropic API, which needs `FIONE_LLM_API_KEY` and is written for the Claude 5 family of models. | To use the assistant: `ollama` or `claude`. |
| `FIONE_LLM_BASE_URL` | the provider's default | The language model server: `http(s)://host[:port][/path]`, with no credentials, query or fragment. With `ollama` or `claude` never empty: unset or empty is `http://host.docker.internal:11434/v1` for `ollama` (the Ollama app on the host) and `https://api.anthropic.com` for `claude`. With `ollama` it must end in `/v1` (Fione calls `<base URL>/chat/completions`); with `claude` Fione calls `<base URL>/v1/messages`. Fione's own `HTTP_PROXY`, `HTTPS_PROXY`, `ALL_PROXY` and `NO_PROXY` variables apply to these calls. When Fione runs outside Docker, replace the default `host.docker.internal` with `http://localhost:11434/v1`. | To use an Ollama elsewhere, or a proxy or gateway in front of the Anthropic API. |
| `FIONE_LLM_API_KEY` | unset | The key for the server, visible ASCII characters. Required with `claude` (Fione does not start without it) and sent as `x-api-key`; with `ollama` it is optional and sent as `Authorization: Bearer <key>`. It is never logged or shown, and goes only to the configured host. | With `claude`, or an Ollama behind a proxy that needs one. |
| `FIONE_LLM_MODEL` | `gemma4:12b-mlx` with `ollama`, `claude-opus-5-5` with `claude` | The model name sent with each request, 1 to 200 visible ASCII characters. MLX models run only on an Ollama installed on the host of an Apple Silicon Mac, which Fione reaches over its API. Elsewhere (Linux, or Ollama in a container), use a non-MLX tag such as `gemma4:12b`. | To use another model, or on a machine that cannot run MLX. |
| `FIONE_LLM_EXTRA_BODY` | unset | `ollama` only (refused with `claude`): a JSON object merged into every request, for example `{"reasoning_effort": "none"}`. The keys `model`, `messages`, `tools`, `stream`, `stream_options` and `max_tokens` are refused. Unset means `{"reasoning_effort": "none"}`. | To turn thinking on or set sampling options on an Ollama server. |
| `FIONE_LLM_AUTO_PULL` | `false` | With `ollama`: downloads the model when the server does not have it, and shows the progress on the **System status** page. With `false`, the server's models are left to you: when the model is missing, the page offers a button that downloads it. Ignored for `claude`. | Set `true` to download the model without asking, for example on an Ollama server that only Fione uses. |
| `FIONE_LLM_MAX_TOKENS` | `1024` (`16000` with `claude`) | The most tokens one completion may have, thinking included. From 64 to 64000, and at least 5560 less than `FIONE_LLM_CONTEXT_TOKENS`. | For longer answers, or to cap slow models. |
| `FIONE_LLM_CONTEXT_TOKENS` | `16384` (`200000` with `claude`) | The token budget of one request: the longest prompt Fione sends, the reply included. Up to 262144. `FIONE_LLM_CONTEXT_TOKENS` less `FIONE_LLM_MAX_TOKENS` must be at least 5560: the assistant's tools and instructions take about 5,500 tokens, so less leaves no room for a question. Set it no higher than the model's context window. With Ollama, Fione also keeps to the context the server loaded the model with. Even 4096, Ollama's default, is too small for the tools; set `OLLAMA_CONTEXT_LENGTH=16384` on the Ollama server (Compose's `ollama` profile does; set it yourself for an Ollama on the host). | To match the model's context window. |
| `FIONE_LLM_MAX_TOOL_ROUNDS` | `6` | How many times one answer may call tools before it is stopped as "too many steps". From 1 to 20. | For questions that need more lookups. |
| `FIONE_LLM_TURN_TIMEOUT_SECS` | `180` | How long one answer may take, all its tool rounds included, before it ends as timed out. From 10 to 1800. | For slow models or hardware. |
| `FIONE_LLM_MAX_CONCURRENT_TURNS` | `2` | How many answers are written at once, across all users; more wait in a queue. From 1 to 16. | For a server that handles parallel requests. |
| `FIONE_MCP_ENABLED` | `true` | Serves read-only tools over [MCP](/docs/mcp) at `/mcp` on Fione's own port (Streamable HTTP, JSON-RPC over POST, stateless). A client needs an API token, or an [OAuth](/docs/mcp#connecting-with-oauth) access token, as `Authorization: Bearer`; session cookies are refused. It can list and call the read-only tools its token's scopes allow, for the projects the token's user can read, and never receives example values from a dataset. On its own it cannot start, change or delete anything. It needs no language model in Fione (the assistant may be off). An administrator can also switch it off, and on again, on the **System status** page; `false` keeps it off whatever that page says. | Set `false` to keep MCP off. |
| `FIONE_MCP_WRITE_ENABLED` | `true` | With `FIONE_MCP_ENABLED`, also gives MCP clients the tool that trains and predicts from two files with one command (`train_and_predict`), the tools that create a project (`create_project`), add a dataset (`upload_dataset`, `create_upload_url`, `import_from_database`), queue a training (`start_training`), a prediction (`start_batch_predict`) and a module run (`run_module`), predict rows at once (`predict`), search a model's inputs (`search_inputs`) and cancel a job (`cancel_job`), and the tools that follow them: `list_modules`, `get_job`, `wait_for_job`, `list_jobs` and `get_predictions`. They run as the token's user. Creating a project (also by `train_and_predict` without a `project_id`) needs the role of an editor or an administrator; uploading, queueing and cancelling need write access to the project, as the REST API does; `list_modules`, `get_job`, `wait_for_job`, `list_jobs`, `predict`, `search_inputs` and `get_predictions` need only read access. They delete nothing. The **System status** page can switch them off and on again; `false` keeps them off whatever that page says. | Set `false` to let MCP clients only read. See [Run the AutoML loop from an AI tool with MCP](/guide/mcp). |

### Language-model vectors of text {#embedding}

Read by the engine where the TextEmbedding family trains and predicts (see [Language-model vectors of text](/guide/automl#text-embedding)). The standard image has no embedding backend, so there they matter only for a cache filled elsewhere.

| Variable | Default | What it does | When to change it |
|---|---|---|---|
| `FIONE_EMBEDDING_CACHE_DIR` | unset | The directory of the vector cache. Unset, the vectors are kept in memory for the process only. | To reuse vectors over runs, or to read vectors computed on another machine. |
| `FIONE_EMBEDDING_MODEL_DIR` | unset | The model's directory for the `torch_lm` backend (a Hugging Face model read with torch and transformers). | Where that backend runs. |

Fixed limits that are not settings: a model import file can be up to 512 MiB, and an uploaded Python module up to 256 KiB.

## Database connections {#database-connections}

`FIONE_DATABASE_CONNECTIONS` sets connections for [importing data from a database](/guide/database-import) in the server's configuration, beside those administrators add on the **Database connections** page. It is unset by default. It holds passwords, so keep it as secret as `FIONE_S3_SECRET_KEY`. It is a JSON object of connections by name (up to 64 characters):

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

| Key | Default | Meaning |
|---|---|---|
| `kind` | required | `postgresql`, or `mysql` (also for MariaDB). |
| `host`, `database`, `user` | required | Where to connect and as whom. |
| `port` | 5432 or 3306 | The server's port. |
| `password` | empty | The account's password. |
| `tls` | `verify` | `verify`: encrypted, and the server's certificate and host name are checked. `require`: encrypted without that check. `off`: not encrypted. |
| `ca_file` | the system's | A file inside the container with the certificates to verify the server with. |
| `projects` | every project | The ids of the projects that may use the connection (the id is in the project's address). |
| `timeout_secs` | `300` | The most one query may take, reading its rows included, from 1 to 3600. |

**`tls: require` does not protect the password from an active man-in-the-middle.** The server's certificate is not checked, so whoever sits between Fione and the database can pose as the server and obtain the password; the same holds for `off`. Use `verify` (with `ca_file` for a private CA) on any network you do not fully trust.

With Compose, put the JSON on one line in single quotes in `docker/.env`.

## Compose variables

Used by `docker/compose.yaml`. Copy `docker/.env.example` to `docker/.env` and fill it in.

| Variable | Required | What it does |
|---|---|---|
| `FIONE_S3_ACCESS_KEY` | yes | The S3 identity shared by Fione and SeaweedFS. Generate it, for example with `openssl rand -hex 16`. |
| `FIONE_S3_SECRET_KEY` | yes | Its secret, for example `openssl rand -hex 32`. |
| `FIONE_SETUP_TOKEN` | no | A fixed first-administrator token (see above). |
| `FIONE_IMAGE_TAG` | no | The tag every image is built with (default `dev`). |
| `FIONE_PORT` | no | The host port of the web UI (default `8080`, on 127.0.0.1). |
| `FIONE_PUBLIC_URL` | no | Fione's origin as browsers reach it, passed to Fione (see above). |
| `FIONE_DATABASE_CONNECTIONS` | no | Passed to Fione (see [Database connections](#database-connections)). |
| `FIONE_SERVING_PORT` | no | The host port of the optional `fione-serving` service (default `8081`, on 127.0.0.1). |
| `FIONE_SERVING_API_KEY` | no | The [API key](/docs/serving#api-key) of the optional `fione-serving` service (default: none, so requests need no key). |
| `FIONE_MODEL_DIR` | no | The model directory the `fione-serving` service mounts (default `docker/model` in the repository). |
| `FIONE_LLM_BASE_URL` | no | Passed to Fione (see above). Empty: the provider's default, with `ollama` the Ollama on the host, `http://host.docker.internal:11434/v1`. Set it to `http://ollama:11434/v1` when you use the `ollama` profile. |
| `FIONE_LLM_PROVIDER` | no | Passed to Fione (default `none`, the assistant off; `ollama`, or `claude` with the key below). |
| `FIONE_LLM_MODEL` | no | Passed to Fione. Empty: the provider's default (`gemma4:12b-mlx` with `ollama`, `claude-opus-5-5` with `claude`); use `gemma4:12b` with the `ollama` profile. |
| `FIONE_LLM_API_KEY` | with `claude` | Passed to Fione (see above). |
| `FIONE_LLM_AUTO_PULL` | no | Passed to Fione (default `false`; set `true` with the `ollama` profile, which has no one to click the button). |
| `FIONE_MCP_ENABLED` | no | Passed to Fione (default `true`, see above). |
| `FIONE_MCP_WRITE_ENABLED` | no | Passed to Fione (default `true`, see above). |
| `COMPOSE_PROFILES` | no | Docker Compose's own variable. `ollama` starts an Ollama server in Compose, for the assistant with `FIONE_LLM_PROVIDER=ollama` (see [Assistant setup and privacy](/docs/assistant)). |

Compose refuses to start while `FIONE_S3_ACCESS_KEY` or `FIONE_S3_SECRET_KEY` is empty. The two S3 values may only use `A-Z a-z 0-9 / + = . _ -`; SeaweedFS refuses to start otherwise.

## Fione Serving settings

The serving image reads these (see [Fione Serving](/docs/serving)):

| Variable | Default | What it does |
|---|---|---|
| `FIONE_MODEL_DIR` | `/model` | The model directory (`manifest.json` and `model.joblib`). |
| `FIONE_IMAGE_TAG` | the image's tag | Must equal the tag recorded in the model. |
| `FIONE_SERVING_API_KEY` | unset | The key that `/invocations` and `/model` require as `Authorization: Bearer <key>`; unset or empty, none. See [API key](/docs/serving#api-key). |
| `FIONE_SERVING_MAX_BODY` | `10485760` (10 MiB) | The largest `/invocations` request body, in bytes. |
| `FIONE_SERVING_MAX_INSTANCES` | `10000` | The most instances in one request. |
| `FIONE_SERVING_MAX_REQUESTS` | `16` | How many `/invocations` requests may run or wait for the model at once; another one gets 503 at once. |
| `FIONE_SERVING_MAX_CONTRIBUTION_INSTANCES` | `100` | The most instances in one request that asks for contributions (`"contributions": true`). Plain predictions wait while such a request computes; a lower value shortens the wait. |
| `FIONE_SERVING_MAX_CONTRIBUTION_REQUESTS` | `2` | How many requests for contributions run at once; another one gets 503 at once. |
| `PORT` | `8080` | The port inside the container. |

A `FIONE_SERVING_MAX_*` value must be a whole number of at least 1, and `FIONE_SERVING_API_KEY` must be printable ASCII with no spaces around it; otherwise the container prints one line and exits with status 1.

## fione-sdk variables

The Python client [fione-sdk](/guide/sdk) reads these when you create a `Client` without arguments:

| Variable | What it does |
|---|---|
| `FIONE_URL` | The address of the Fione server, for example `http://localhost:8080`. |
| `FIONE_TOKEN` | An API token (create one on the **Account** page). Sent as `Authorization: Bearer`. |

## Internal variables

`FIONE_JOB_DB` and `FIONE_JOB_HANDLER_MODULES` are set by Fione for its own job worker processes. Do not set them.

## Deployment notes

### One worker process

Fione must run as **one** process with **one** uvicorn worker (the image does this). The sign-in throttle, the upload and password-hashing limits, the one-time display of new API tokens and the job runner all live in that process's memory. Several workers would each keep their own limits and would run the job queue twice. Do not scale the `fione` service.

### Behind a reverse proxy

The ports are published on `127.0.0.1` only. To serve other machines, put a reverse proxy with HTTPS in front of `127.0.0.1:8080`, and set in the `fione` service's `environment`:

```yaml
FIONE_TRUST_PROXY: "true"     # the client address from X-Forwarded-For
FIONE_COOKIE_SECURE: "true"   # cookies over HTTPS only
```

Without `FIONE_TRUST_PROXY`, every client seems to come from the proxy's address, so all users share one budget of 50 failed sign-ins per 15 minutes (`FIONE_LOGIN_MAX_FAILURES_PER_IP`): one person's mistakes can block sign-in for everyone. With it, Fione takes the **last** `X-Forwarded-For` value: the address your proxy saw. Behind a chain of proxies that is the address the nearest one saw. Never set it when clients can reach Fione directly, or they could choose their own address.

An nginx example:

```nginx
server {
    listen 443 ssl;
    server_name fione.example.com;
    # ssl_certificate ...; ssl_certificate_key ...;

    client_max_body_size 1100m;          # the 1 GiB upload limit plus form overhead

    location / {
        proxy_pass http://127.0.0.1:8080;
        proxy_set_header Host $http_host;  # required: forms check that Origin matches Host
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Host $http_host;  # with FIONE_TRUST_PROXY: replaces a value the client sent
        proxy_request_buffering off;       # stream large uploads
        proxy_read_timeout 300s;
    }
}
```

Keep the `Host` line: sign-in and every form post compare the browser's `Origin` with the `Host` Fione sees, and without it they are refused (403).

The MCP endpoint (`/mcp`) is on the same port. Block it in the proxy unless you want MCP clients outside your network (see [MCP](/docs/mcp)). Where you want them to [sign in with OAuth](/docs/mcp#connecting-with-oauth), pass `/.well-known/` and `/oauth/` through too.

### The setup token

While no administrator exists, the first-administrator page asks for a setup token. Unless `FIONE_SETUP_TOKEN` is set, Fione generates one, stores it in `<data dir>/setup-token` and writes it to the log at every start until an administrator exists:

```sh
docker compose -f docker/compose.yaml --env-file docker/.env logs fione | grep "Setup token"
```

Anyone who can read the log can create the administrator until you do, so create it soon after the first start (or set `FIONE_SETUP_TOKEN`). The token stops working once an administrator exists.

### The secret key

`/data/secret.key` (on the `fione-data` volume) signs sessions and the manifests of trained models. Back it up with the volume. If it is lost or replaced, everyone has to sign in again and the models already trained can no longer be loaded by Fione (their signature no longer verifies); serving bundles you already downloaded keep working, because Fione Serving checks file hashes, not the signature. The passwords of the database connections added on the web page cannot be read any more either: type them again there.

### Temporary space

Uploads and imports are spooled to `TMPDIR`, which the image sets to `/data/tmp` on the data volume. An upload needs about twice its size while it is converted (the CSV and its Parquet copy; for a gzip upload the unpacked size, besides the compressed file), so keep at least 3 GiB free for the default 1 GiB limit. A ZIP of documents can need up to about five times the limit (the ZIP, the unpacked PDFs, their text and the Parquet copy).

### Storage

SeaweedFS stores the datasets, trained models, model exports and uploaded Python modules (volume `seaweed-data`; Docker names the volumes `fione_seaweed-data` and `fione_fione-data` after the Compose project `fione`). Its S3 port is not published on the host; only `fione` reaches it, on the Compose network `backend`. Its other ports (master, filer, volume) need no credentials on that network, which only `fione` and SeaweedFS join. The optional `fione-serving` service runs on a network of its own (`serving`) and cannot reach them.

### The language model server

An answer ends by `FIONE_LLM_TURN_TIMEOUT_SECS`, counted from the moment it was asked, and soon after the user stops it, even when the language model server stalls. Fione then stops waiting for that request but cannot always close it: a server that keeps sending a byte at a time holds the request's connection until the server's own timeouts (or a restart of Fione) end it. Each such request keeps one connection of a shared pool, so a misbehaving server can make later answers end as timed out. Point Fione only at a language model server you run or trust.

Ollama reports the context of a model only while it is loaded, so the **System status** page's warning about a server context below `FIONE_LLM_CONTEXT_TOKENS` shows only while the model is loaded.
