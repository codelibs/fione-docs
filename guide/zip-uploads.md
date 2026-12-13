---
title: "Upload a ZIP of documents"
description: "Upload a ZIP of text, Markdown, PDF and Word files to Fione as a dataset with one row per document, and learn which folder a document belongs to."
---

# Upload a ZIP of documents

A ZIP file of documents becomes a dataset with one row per document, so you can learn from documents without first building a table from them.

| Column | What it holds |
|---|---|
| `path` | where the file is in the archive |
| `folder` | the top folder of the file; empty for a file at the root |
| `text` | the text of the document |

Upload the ZIP wherever you upload a data file: in the [wizard](/guide/easyml), on the **Datasets** page, to choose a file to predict, through the [REST API](/docs/rest-api), with `upload` of the [Python client](/guide/sdk), or to a one-time URL of an [MCP client](/docs/mcp) (`create_upload_url`, `train_and_predict`). The `upload_dataset` tool takes text only.

## What is read {#what-is-read}

- Plain text and Markdown (`.txt`, `.md`, `.markdown`), in the encodings of a CSV file: UTF-8, Shift_JIS, EUC-JP or Windows-1252.
- PDF: the text layer only. There is no OCR, so a scanned page gives nothing.
- Word (`.docx`): the body.

Other files, images and archives inside the ZIP among them, and files that cannot be read (damaged, encrypted, without text, or too large) are left out. The upload says how many for each reason, not their names. A ZIP with nothing to read is refused. Files that the system or an editor adds (such as `__MACOSX`, names starting with `.`, or `Thumbs.db`) are left out without being counted.

## Learn which folder a document belongs to {#classify-by-folder}

1. Sort the documents into one folder per answer, for example `invoices`, `contracts` and `reports`, and compress the folders (or the folder that holds them: a folder that holds every file is not part of the paths).
2. Upload the ZIP as training data and choose `folder` as the column to predict.
3. To predict, upload a ZIP of the documents whose folder you want to know.

`path` starts with the answer, so Fione leaves it unchecked when `folder` is the column to predict. With the REST API or the Python client, put `path` in `ignored_columns`. A file at the root has no `folder`, and training needs a value on every row: the training screen says how to set those rows aside and predict them.

## Limits {#limits}

| What | Limit |
|---|---|
| Files in one ZIP | 10,000 |
| One PDF or Word file | 100 MiB (20 MiB for the XML of a Word body) |
| Text of one document | 10 MiB |
| One PDF | 2,000 pages and 60 seconds |
| Reading the whole ZIP | 4 minutes |
| Unpacked documents, and their text | Each within `FIONE_MAX_UPLOAD_BYTES` (1 GiB by default) |

See [Known limitations](/docs/known-limitations#documents) for how PDF and Word files are read.
