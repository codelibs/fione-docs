---
title: "Upload a ZIP of documents or images"
description: "Upload a ZIP of documents or of JPEG and PNG images to Fione as a dataset with one row per file, and learn which folder a file belongs to."
---

# Upload a ZIP of documents or images

A ZIP file of documents or of images becomes a dataset with one row per file, so you can learn from them without first building a table. This page starts with documents; [images](#images) follow.

| Column | What it holds |
|---|---|
| `path` | where the file is in the archive |
| `folder` | the top folder of the file; empty for a file at the root |
| `text` | the text of the document |

Upload the ZIP wherever you upload a data file: in the [wizard](/guide/easyml), on the **Datasets** page, to choose a file to predict, through the [REST API](/docs/rest-api), with `upload` of the [Python client](/guide/sdk), or to a one-time URL of an [MCP client](/docs/mcp) (`create_upload_url`, `train_and_predict`). The `upload_dataset` tool takes text only, and a one-time URL does not take images.

## What is read {#what-is-read}

- Plain text and Markdown (`.txt`, `.md`, `.markdown`), in the encodings of a CSV file: UTF-8, Shift_JIS, EUC-JP or Windows-1252.
- PDF: the text layer only. There is no OCR, so a scanned page gives nothing.
- Word (`.docx`): the body.

Other files, among them archives inside the ZIP and images that lie beside documents, and files that cannot be read (damaged, encrypted, without text, or too large) are left out. The upload says how many for each reason, not their names. A ZIP with nothing to read is refused. Files that the system or an editor adds (such as `__MACOSX`, names starting with `.`, or `Thumbs.db`) are left out without being counted.

## Learn which folder a document belongs to {#classify-by-folder}

1. Sort the documents into one folder per answer, for example `invoices`, `contracts` and `reports`, and compress the folders (or the folder that holds them: a folder that holds every file is not part of the paths).
2. Upload the ZIP as training data and choose `folder` as the column to predict.
3. To predict, upload a ZIP of the documents whose folder you want to know.

`path` starts with the answer, so Fione leaves it unchecked when `folder` is the column to predict. With the REST API or the Python client, put `path` in `ignored_columns`. A file at the root has no `folder`, and training needs a value on every row: the training screen says how to set those rows aside and predict them.

## A ZIP of images {#images}

A ZIP of JPEG and PNG images (`.jpg`, `.jpeg`, `.png`) with no document beside them gives one row per image:

| Column | What it holds |
|---|---|
| `path` | where the file is in the archive |
| `folder` | the top folder of the file; empty for a file at the root |
| `image_000` to `image_383` | 384 numbers that a pretrained network reads from the picture |

To teach image classes, put each class in a folder of its own, compress the folders, upload the ZIP as training data and predict `folder` (the wizard suggests it). To predict, upload a second ZIP of images.

Images are read by a job. In the web app, the screen shows its progress and goes on to the dataset when it ends. The REST API answers `202` with a `job_id`, and the finished job's result has `dataset_id`. The Python client's `upload` waits for the job.

Only the numbers are learned from: there are no captions, file dates or text in the picture. The network looks at the centre square of a picture only, so what is near the ends of a wide or tall one is not seen. [Fione Serving](/docs/serving) does not read pictures: it takes the `image_` columns.

## Limits {#limits}

| What | Limit |
|---|---|
| Files in one ZIP | 10,000 |
| One image | 30 MiB and 50 megapixels |
| One PDF or Word file | 100 MiB (20 MiB for the XML of a Word body) |
| Text of one document | 10 MiB |
| One PDF | 2,000 pages and 60 seconds |
| Reading a whole ZIP of documents | 4 minutes |
| Unpacked files, and the text of documents | Each within `FIONE_MAX_UPLOAD_BYTES` (1 GiB by default) |

See [Known limitations](/docs/known-limitations#documents) for how PDF, Word and image files are read.
