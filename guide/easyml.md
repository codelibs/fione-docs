---
title: EasyML wizard
description: Train a model from a CSV in the EasyML wizard, read the prediction summary and star rating, make predictions as a CSV and serve the model as an API.
---

# EasyML wizard

The EasyML wizard takes you from a CSV file to a trained model, a prediction file and a running prediction API. It is the default view of Fione, and it needs no machine-learning experience.

The wizard has five steps, shown as a progress bar at the top of each page: **Upload data**, **Data analysis**, **Run**, **Prediction summary** and **Predict**. This page walks through them with the iris sample from [Installation](/guide/installation); any CSV with a header row works the same way.

Creating projects, uploading data, training and predicting need the Administrator or Editor role, and edit access to the project. A Viewer can look at what is shared with them but cannot change anything (see [Users and sharing](/guide/users-sharing)).

## 1. Create a project

A project keeps your data, training runs, models and predictions together.

![The project dashboard](./img/projects.png)

1. Open **Projects**, type a name under **New project** (for example `Iris`) and press **Create project**.
2. Open the project.

**No file at hand?** Under **Try with sample data** on **Projects**, two buttons each create a project with made-up data: one predicts yes or no (will a member leave?), one a number (the drinks a shop sells in a day). Each holds 400 rows of training data and 20 rows to predict, with names in the language of the screen. In the project press **Continue to data analysis** and go on from [Data analysis](#_3-data-analysis).

## 2. Upload data

1. In the project, press **Upload training data**.
2. Choose `iris.csv` (or drag it onto the page) and press **Upload and analyze**.

![Uploading training data](./img/upload.png)

A [ZIP of documents or images](/guide/zip-uploads) can be uploaded too. A table file needs a header row with the column names and one example per row. Include the column you want to predict (the species of a flower, the price of a house) and the columns that may help predict it.

## 3. Data analysis

**Data analysis** shows the number of rows, columns and empty cells, the first rows of your data, and the choices that define the training:

![The data analysis page](./img/analyze.png)

- **What do you want to predict?** Fione suggests the column to predict (`species` for the iris data). Choose another column and press **Update** to change it.
- **Prediction type.** Fione suggests classification (predicting which category each row has) or regression (predicting a number for each row), marked **Suggested**. Change it only when the suggestion is wrong.
- **Which columns should the model learn from?** Checked columns are the inputs. Fione unchecks columns that would not help, with the reason shown: a column that is a copy of the answer, a column whose value decides it, a column that only identifies rows, or a column with one value. A column that predicts the answer suspiciously well on its own stays checked, with a warning: check that its value is known when you make predictions.
- **Maximum run time.** Choose **1 min**, **3 min**, **10 min**, **30 min**, **60 min**, **120 min** or **Other** for a number of minutes of your own. Training stops when this time is up and keeps the best model found; longer runs can find better models. Fione starts from a time that suits the size of your data and tells you when it chose a longer one.

With the [assistant](/guide/assistant) on, it also comments on the data in plain words above these choices and may propose a training run that you can start with one button (**Start training**). The assistant is optional and off by default; the choices above are Fione's own and need no language model.

For the iris data, keep the suggestions, choose **1 min** under **Maximum run time** and press **Run**.

## 4. Run

The progress page, **Training your model**, shows what Fione is doing: the models tried so far, the best error so far, the time elapsed and the time left. The page updates by itself. Training runs on the server, so you can leave the page and come back later; **Stop training** ends it without saving a model. Once the job has ended (done, failed or stopped), the same page is headed **Model training**.

![A run that has ended](./img/progress.png)

When training ends, press **See the prediction summary**.

## 5. Prediction summary

The **Prediction summary** opens with:

![The prediction summary](./img/summary.png)

- the best model, and a **Rating** from 1 to 5 stars;
- what the score means in plain words, measured on rows the model did not learn from, next to a simple guess for comparison;
- a short message from the **Guide** beside the stars, chosen by the rating (with the [assistant](/guide/assistant) on, the page also shows the assistant's comment);
- **About this model**: the best model (or a blend of several models), the prediction type, the models tried, the training time and why training stopped;
- **Most useful inputs**: the columns the model relied on most.

**How is the rating calculated?** explains the rating. Fione tests the model on rows it did not learn from (cross-validation) and compares it with a simple guess: always the most common category for classification, always the average for regression. Fione turns that comparison into a score from 0 to 1: below 0.2 is one star, and each further 0.2 adds a star.

If training hit an error, Fione keeps the best model it had by then and says so on this page; such a model gets at most 2 stars. Running again may help.

**Keep a report.** **Download a report** at the foot of the summary saves one HTML file about the model: the columns of the training data and how each was used, the metrics and how they were measured, the training settings, the leaderboard, the importance of the inputs and the warnings of the training. It opens in a browser without the server, so it can be attached to a review or filed with the project.

## 6. Make predictions

1. On the summary, press **Make predictions**. The page is **New prediction**.
2. Choose a CSV that has the same input columns as the training data (the column to predict is not needed, so `iris.csv` works) and press **Upload**. If columns are missing, Fione lists them so that you can add them and upload again. Other columns are fine; the model ignores them. A dataset already in the project with those columns can be chosen instead: pick it under **Or predict a dataset of this project** and press **Use this dataset**.
3. Under **Columns in the result**, choose which columns of your file to keep next to the prediction. The prediction is always included. Select **Explain each prediction** to add a `contrib_` column per input showing how much it moved each row's prediction; this is slower.
4. Press **Predict**.

![Uploading data to predict](./img/predict.png)

![The prediction result with the reasons for the first rows](./img/result.png)

The **Predictions** page shows the first rows and offers the file for download (for `iris.csv`, **Download predict_iris.csv**). The file has a `predict` column with the predicted class, and one `p_<class>` column per class with its probability. For a regression model, `predict` is the predicted number, usually with its range in `predict_lower` and `predict_upper` (see [The range of a prediction](/guide/automl#prediction-range)). Fione warns when 5% or more of the rows have a value of a number column outside the range seen in training; check those predictions. The result is also stored in the project as a dataset of the kind **Predictions**.

Under **Why these predictions**, Fione shows for the first 5 rows which columns moved each prediction most, starting from the average prediction.

**Search inputs.** **Search inputs** on a model's page (**Open advanced details** on the summary leads there) looks for the inputs that make the prediction as high or as low as possible, or close to a value; for a classification, the probability of the class you pick. For each column choose **Keep**, **Vary in a range**, **Vary among choices** or **Fix to a value**, and optionally give a training row to start from. The page shows up to 5 distinct inputs, the best first, with warnings for values outside the training rows. It tells what the model predicts for those values, not what setting them would cause.

## 7. Serve the model

To use the model from your own systems, run it as a prediction API with Fione Serving. On the summary, the card **Serve it from your own system** offers **Download the serving bundle** (a zip with the model files) and shows a `docker run` command.

Build the serving image once. It must be built with the same tag as Fione, because a model records the tag of the image that trained it and Fione Serving only loads models of its own tag:

```sh
docker compose -f docker/compose.yaml --env-file docker/.env --profile serving build fione-serving
```

Then, in the directory where you downloaded the bundle:

```sh
unzip fione-serving-*.zip
docker run --rm -p 8081:8080 -e FIONE_SERVING_API_KEY -v "$PWD/model:/model:ro" ghcr.io/codelibs/fione-serving:dev
```

In another terminal, send one row with the input columns of the model:

```sh
curl -s -X POST localhost:8081/invocations -H "Authorization: Bearer $FIONE_SERVING_API_KEY" -H 'Content-Type: application/json' -d '{"instances":[{"sepal length (cm)":5.1,"sepal width (cm)":3.5,"petal length (cm)":1.4,"petal width (cm)":0.2}]}'
```

The answer looks like the following; the probabilities differ from model to model:

```json
{"predictions":[{"label":"setosa","index":0,"class_probabilities":[0.9934803442259019,0.003455065889847104,0.0030645898842508773]}]}
```

Press Ctrl+C to stop it. The prediction API asks for no key unless you `export FIONE_SERVING_API_KEY` before the `docker run` (see [API key](/docs/serving#api-key)), and `-p 8081:8080` opens it on every network interface of this machine. To keep it on this machine only, use `-p 127.0.0.1:8081:8080`. The command in the card uses the tag of the image that trained the model, so use that command if you built Fione with a tag other than `dev`. For the API itself, see [Fione Serving](/docs/serving).

## Beyond the wizard

Choose **Detailed** under **View** in the account menu (your name, top right) for the AutoML screens. The view only changes what you see, not what you may do, and it is remembered per browser. The detailed view adds:

- every column's statistics and charts, and the full training settings, which start with the run time recommended for the size of your data and show the same warnings and tips as **Data analysis**: see [AutoML screens](/guide/automl);
- the job list and the models with their leaderboard, variable importance and score history, plus model export and import: see [AutoML screens](/guide/automl);
- diagnostics, explanations and leak warnings: see [Explanations and leak warnings](/guide/explanations);
- project sharing: see [Users and sharing](/guide/users-sharing).

Administrators also manage users, Python modules and the system status from the account menu. To drive Fione from Python, use [Python client (fione-sdk)](/guide/sdk). To let AI tools such as Claude Code or Codex train and predict for you, see [Run the AutoML loop from an AI tool with MCP](/guide/mcp). To ask questions about your data and models in plain language in the browser, an administrator can turn on the optional [assistant](/guide/assistant). To run Fione in production, see [Operations](/docs/operations).
