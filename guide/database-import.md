---
title: "Import data from a database"
description: "Make a Fione dataset from a query on PostgreSQL, MySQL or MariaDB: add database connections, import from the browser, API or MCP, and the limits."
---

# Import data from a database

A dataset can be made from the result of a query on a PostgreSQL, MySQL or MariaDB database, without writing a file first. An administrator adds the **connections** (which database, and as which account). People with write access to a project then pick a connection, write a query and name the dataset.

::: warning The database account is the real boundary
Give each connection an account that can only read, and only what its users may see. A query is one statement and runs in a read-only transaction, but that does not stop functions with side effects (such as ending other sessions or calling another server), or file access by a privileged account.
:::

## Add a connection (administrators) {#add-a-connection}

Open the account menu and choose **Database connections**. Only administrators see this entry. Under **Add a connection**, fill in:

| Field | What to enter |
|---|---|
| **Name** | The name people pick when they import, up to 64 characters. It cannot be changed later. |
| **Database type** | **PostgreSQL**, or **MySQL or MariaDB**. |
| **Host**, **Port** | Where the database is. An empty port means 5432 for PostgreSQL and 3306 for MySQL and MariaDB. |
| **Database name**, **User**, **Password** | The database and the account to connect as. |
| **TLS mode** | `verify` (the default): encrypted, and the server's certificate and host name are checked. `require`: encrypted without that check. `off`: not encrypted. With `require` or `off`, the password is not protected from an active man-in-the-middle, who can pose as the server and obtain it. |
| **Query time limit (seconds)** | The most one query may take, reading its rows included: 1 to 3600, 300 by default. |
| **Projects that may use it** | With none selected, every project can use the connection, so everyone who can create a project can use it. |

Press **Add connection**, then **Test the connection**. The test connects as an import does and runs a query that reads nothing. It tests the saved settings, so save a change before you test it. The reason why Fione cannot connect is in the server's log.

About saved connections:

- The password is stored encrypted, with a key derived from the server's [secret key](/docs/configuration#the-secret-key), and is never shown again. When you edit a connection, leave the field empty to keep it. A change of the database type, host, port or user, or to a weaker TLS mode, needs the password typed again.
- To rename a connection, or to remove its password, delete it and add it again. Datasets already imported stay when a connection is deleted.
- A connection limited to projects stays limited when those projects are deleted: once all of them are gone, no project can use it.

### Connections in the server's configuration {#configured-connections}

A connection can also be set in the server's configuration, with `FIONE_DATABASE_CONNECTIONS`: a JSON object of connections by name (see [Configuration](/docs/configuration#database-connections)). This is also the only way to give a CA file to verify a server with. The **Database connections** page lists these connections read-only, and one of them is used in place of a connection of the same name that was added on the page.

## Import a dataset {#import}

1. In the project, open **Datasets**, then **Import from a database**. It is offered when you can edit the project and there is a connection the project may use. The page for uploading training data links to it too.
2. Choose the **Connection** and write the **SQL query**: one `SELECT` statement (it may start with `WITH`, `VALUES` or `TABLE`), of up to 100,000 characters.
3. Give the **Dataset name** and choose the **Kind of data**: **Training data**, **Data to predict** or **Predictions**.
4. Press **Import**. A job runs the query; when it is done, **See the data** opens the new dataset.

A failed import shows the database's message on the job's page, without the connection's host or user. When Fione cannot connect at all, the reason is in the job's log on the server (`<data dir>/jobs/<job id>.log`). A query that returns no rows fails.

From a script, `GET /api/v1/projects/<project-id>/database-connections` lists the names of the connections the project may use, and `POST /api/v1/projects/<project-id>/jobs/database-import` queues the import:

```sh
curl -X POST http://localhost:8080/api/v1/projects/<project-id>/jobs/database-import \
  -H "Authorization: Bearer <your-token>" \
  -H "Content-Type: application/json" \
  -d '{"connection": "sales", "query": "SELECT * FROM orders", "name": "orders", "type": "train"}'
```

An [MCP client](/docs/mcp) has the `import_from_database` tool. Neither the API nor MCP can create or change a connection, and both show only the connections' names.

## What the dataset holds {#types}

The result is stored like an uploaded Parquet file with the same columns:

- Numbers, booleans, dates and times keep their types; decimals become floating-point numbers. A text column stays text, and an empty text is a missing value.
- JSON and array values become their JSON text, and other types their text.
- A time with a time zone (PostgreSQL) is stored in UTC.
- Bytes that are not UTF-8 text are refused: convert them in the query, for example with `encode(column, 'hex')` or `HEX(column)`. So is a date that is no date (`infinity`, `0000-00-00`): cast it to text.
- The values are limited to `FIONE_MAX_UPLOAD_BYTES` (1 GiB by default), as an upload is.

The query's text, and the database's message about it, can be seen by everyone who can read the project, so do not put secrets in a query. See [Known limitations](/docs/known-limitations#database-imports) for the rest.
