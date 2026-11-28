#!/usr/bin/env python3
"""Run a practical-guide use case through the Fione UI and keep what its page is written from.

The stack is Fione started from the published images, as the practical guides overview
(guide/practical/index.md) shows, on a local address. For the use case ``<slug>`` in
``CASES`` the script prepares the training CSV from the files the reader downloads, creates a
project, uploads the CSV, chooses the column to predict, the prediction type, the input
columns and the run time, trains, then:

- takes the screenshots in English and Japanese, ``<slug>-<shot>.png`` in
  ``guide/practical/img/`` and ``ja/guide/practical/img/``;
- writes the text of the same pages (``<shot>-en.txt``, ``<shot>-ja.txt``), the serving
  bundle, its run command and ``serving-info.json`` to the evidence directory.

With Playwright's Chromium installed:

    FIONE_ADMIN_PASSWORD=<password> uv run --no-project --with playwright \
        python scripts/capture-practical.py <slug> --data <directory of the downloaded files> \
        --out <evidence directory> [--base http://127.0.0.1:8080]

The administrator is ``docs-admin``. On a stack that has no administrator yet, also set
``FIONE_SETUP_TOKEN`` (the stack's setup token): the script creates it with that password.
"""

from __future__ import annotations

import argparse
import csv
import os
import re
import subprocess
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote

from playwright.sync_api import Browser, Page, expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
ADMIN = "docs-admin"
VIEWPORT = {"width": 1280, "height": 800}
LOCALES = {"en": "en-US", "ja": "ja-JP"}
IMG = {
    "en": ROOT / "guide" / "practical" / "img",
    "ja": ROOT / "ja" / "guide" / "practical" / "img",
}
# The caption of **Most useful inputs** once the model is explained (summary.top_inputs_hint_contrib).
# Fione explains a new model on its own a few seconds after training; until then the summary
# lists the training's own importance instead.
EXPLAINED = {
    "en": "The columns that moved the predictions most, as a share of all the columns' effect.",
    "ja": "予測を最も動かした列と、全列の効果に対するその割合です。",
}


@dataclass(frozen=True)
class Case:
    """One use case: how to get its training CSV and how to train on it."""

    prepare: Callable[[Path], Path]  # the directory of downloaded files -> the training CSV
    target: str  # the column to predict
    task: str | None = None  # "classification" or "regression"; None keeps Fione's suggestion
    exclude: tuple[str, ...] = ()  # input columns to uncheck
    minutes: int = 3  # Maximum run time
    row_order: str | None = None  # the column for "Order of the rows in time" (Training settings)
    target_transform: str | None = None  # "Learning the target" (Training settings): "log1p"
    # pages to capture: analyze, settings (Training settings), progress, summary
    shots: tuple[str, ...] = ("analyze", "summary")
    # parts of a long analyze page to save instead of the whole page: (name, first input column,
    # last input column); None as the first is the top of the page, as the last the Run button;
    # "css=<selector>" in place of a column is that element
    clips: tuple[tuple[str, str | None, str | None], ...] = ()


def _ecommerce(data: Path) -> Path:
    """As the page's ``head``/``tail`` commands: the last 20 sessions go to
    ``new-sessions.csv`` (with the header), the others to ``train.csv``."""
    lines = (data / "online_shoppers_intention.csv").read_bytes().splitlines(keepends=True)
    (data / "new-sessions.csv").write_bytes(b"".join(lines[:1] + lines[-20:]))
    (data / "train.csv").write_bytes(b"".join(lines[:-20]))
    return data / "train.csv"


def _telecom_churn(data: Path) -> Path:
    """As the page's ``python3`` command: drop the exact copies of earlier rows, then the last
    20 customers go to ``new-customers.csv`` (with the header), the others to ``train.csv``."""
    lines = (data / "Customer Churn.csv").read_bytes().splitlines(keepends=True)
    rows = list(dict.fromkeys(lines[1:]))  # first occurrence of each row, in file order
    (data / "new-customers.csv").write_bytes(b"".join(lines[:1] + rows[-20:]))
    (data / "train.csv").write_bytes(b"".join(lines[:1] + rows[:-20]))
    return data / "train.csv"


# The page's Excel-to-CSV step: run in a throwaway python container, as the reader does.
_XLS_TO_CSV = """\
import csv, sys, xlrd
sheet = xlrd.open_workbook("/data/default of credit card clients.xls").sheet_by_index(0)
out = csv.writer(sys.stdout, lineterminator="\\n")
for r in range(1, sheet.nrows):  # the first row holds X1 to Y; the column names are in the second
    out.writerow([int(v) if isinstance(v, float) else v for v in sheet.row_values(r)])
"""


def _credit_default(data: Path) -> Path:
    """As the page's commands: convert the Excel file to ``credit-card-clients.csv`` with
    ``xlrd`` in a ``python`` container, then the last 20 clients go to ``new-clients.csv``
    (with the header), the others to ``train.csv``."""
    pip = "pip install -q --disable-pip-version-check --root-user-action=ignore xlrd==2.0.2"
    csv = subprocess.run(
        [
            "docker",
            "run",
            "--rm",
            "-i",
            "-v",
            f"{data.resolve()}:/data:ro",
            "python:3.12-slim",
            "sh",
            "-c",
            f"{pip} >&2 && python -",
        ],
        input=_XLS_TO_CSV.encode(),
        capture_output=True,
        check=True,
    ).stdout
    (data / "credit-card-clients.csv").write_bytes(csv)
    lines = csv.splitlines(keepends=True)
    (data / "new-clients.csv").write_bytes(b"".join(lines[:1] + lines[-20:]))
    (data / "train.csv").write_bytes(b"".join(lines[:-20]))
    return data / "train.csv"


def _bank_marketing(data: Path) -> Path:
    """As the page's ``head``/``tail`` commands on ``bank-full.csv`` (unpacked from ``bank.zip``):
    the last 20 rows (clients) go to ``new-clients.csv`` (with the header), the others to ``train.csv``."""
    lines = (data / "bank-full.csv").read_bytes().splitlines(keepends=True)
    (data / "new-clients.csv").write_bytes(b"".join(lines[:1] + lines[-20:]))
    (data / "train.csv").write_bytes(b"".join(lines[:-20]))
    return data / "train.csv"


def _predictive_maintenance(data: Path) -> Path:
    """As the page's ``head``/``tail`` commands on ``ai4i2020.csv``: the last 500 rows (process
    runs) go to ``new-runs.csv`` (with the header), the others to ``train.csv``."""
    lines = (data / "ai4i2020.csv").read_bytes().splitlines(keepends=True)
    (data / "new-runs.csv").write_bytes(b"".join(lines[:1] + lines[-500:]))
    (data / "train.csv").write_bytes(b"".join(lines[:-500]))
    return data / "train.csv"


def _bike_demand(data: Path) -> Path:
    """As the page's ``grep`` commands on ``hour.csv``: the hours of December 2012 go to
    ``new-hours.csv`` (with the header), the others to ``train.csv``."""
    lines = (data / "hour.csv").read_bytes().splitlines(keepends=True)
    december = [line for line in lines if b",2012-12-" in line]
    (data / "new-hours.csv").write_bytes(b"".join(lines[:1] + december))
    (data / "train.csv").write_bytes(b"".join(x for x in lines if b",2012-12-" not in x))
    return data / "train.csv"


def _fraud_detection(data: Path) -> Path:
    """As the page's ``head``/``tail`` commands on ``creditcard.csv``: the last 50,000 rows
    (transactions) go to ``new-transactions.csv`` (with the header), the others to ``train.csv``."""
    lines = (data / "creditcard.csv").read_bytes().splitlines(keepends=True)
    (data / "new-transactions.csv").write_bytes(b"".join(lines[:1] + lines[-50000:]))
    (data / "train.csv").write_bytes(b"".join(lines[:-50000]))
    return data / "train.csv"


def _energy_consumption(data: Path) -> Path:
    """As the page's ``grep`` commands on ``energydata_complete.csv``: the readings from 20 May
    2016 on go to ``new-readings.csv`` (with the header), the others to ``train.csv``."""
    lines = (data / "energydata_complete.csv").read_bytes().splitlines(keepends=True)
    late = [line for line in lines if line.startswith(b'"2016-05-2')]
    (data / "new-readings.csv").write_bytes(b"".join(lines[:1] + late))
    (data / "train.csv").write_bytes(b"".join(x for x in lines if not x.startswith(b'"2016-05-2')))
    return data / "train.csv"


def _real_estate_price(data: Path) -> Path:
    """As the page's ``python3`` command on ``Tokyo_20251_20254.csv`` (Shift_JIS, kept as it
    is): leave out the sales above 50,000,000 yen per square metre, then the sales of the
    fourth quarter of 2025 go to ``new-sales.csv`` (with the header), the others to
    ``train.csv``."""
    lines = (data / "Tokyo_20251_20254.csv").read_bytes().splitlines(keepends=True)
    header = next(csv.reader([lines[0].decode("cp932")]))
    price, area, when = (header.index(n) for n in ("取引価格（総額）", "面積（㎡）", "取引時期"))
    train, new = [lines[0]], [lines[0]]
    for line in lines[1:]:
        row = next(csv.reader([line.decode("cp932")]))
        if int(row[price]) > 50_000_000 * int(row[area]):
            continue
        (new if row[when] == "2025年第4四半期" else train).append(line)
    (data / "new-sales.csv").write_bytes(b"".join(new))
    (data / "train.csv").write_bytes(b"".join(train))
    return data / "train.csv"


def _area_marketing(data: Path) -> Path:
    """As the page's ``python3`` command on ``SSDSE-A-2026.csv`` (Shift_JIS): the third row
    is the header; leave out the municipalities with a population of 0, add the restaurants
    per 10,000 people, then every tenth municipality goes to ``new-areas.csv`` (with the
    header), the others to ``train.csv``, both in Shift_JIS."""
    with open(data / "SSDSE-A-2026.csv", encoding="cp932", newline="") as f:
        rows = list(csv.reader(f))
    header = rows[2] + ["人口1万人当たり飲食店数"]
    pop, shops = header.index("総人口"), header.index("飲食店数")
    rows = [r + [f"{int(r[shops]) * 10000 / int(r[pop]):.2f}"] for r in rows[3:] if int(r[pop]) > 0]
    parts = {
        "train.csv": [r for i, r in enumerate(rows) if i % 10 != 9],
        "new-areas.csv": rows[9::10],
    }
    for name, part in parts.items():
        with open(data / name, "w", encoding="cp932", newline="") as f:
            csv.writer(f).writerows([header] + part)
    return data / "train.csv"


def _inquiry_classification(data: Path) -> Path:
    """As the page's ``python3`` command on ``SMSSpamCollection`` (a label and a message per
    line, TAB-separated, no header): keep the first of each repeated message, in file order,
    then the last 500 go to ``new-messages.csv``, the others to ``train.csv``, both as CSV with
    the header ``label,text``."""
    rows, seen = [], set()
    with open(data / "SMSSpamCollection", encoding="utf-8") as f:
        for line in f:
            label, text = line.rstrip("\n").split("\t", 1)
            if text not in seen:
                seen.add(text)
                rows.append([label, text])
    for name, part in (("train.csv", rows[:-500]), ("new-messages.csv", rows[-500:])):
        with open(data / name, "w", encoding="utf-8", newline="") as f:
            csv.writer(f).writerows([["label", "text"]] + part)
    return data / "train.csv"


# One entry per use-case page, added by the task that writes the page.
CASES: dict[str, Case] = {
    "ecommerce-purchase": Case(
        prepare=_ecommerce, target="Revenue", task="classification", minutes=10
    ),
    "telecom-churn": Case(
        prepare=_telecom_churn, target="Churn", task="classification", minutes=10
    ),
    "credit-default": Case(
        prepare=_credit_default,
        target="default payment next month",
        task="classification",
        exclude=("ID",),
        minutes=10,
    ),
    "bank-marketing": Case(
        prepare=_bank_marketing,
        target="y",
        task="classification",
        exclude=("duration",),
        minutes=10,
    ),
    "predictive-maintenance": Case(
        prepare=_predictive_maintenance,
        target="Machine failure",
        task="classification",
        exclude=("TWF", "HDF", "PWF", "OSF", "RNF"),  # Fione unchecks UDI and Product ID itself
        minutes=10,
    ),
    "fraud-detection": Case(
        prepare=_fraud_detection,
        target="Class",
        task="classification",
        exclude=("Time",),
        minutes=30,  # Fione's own suggestion for this many rows
    ),
    "bike-demand": Case(
        prepare=_bike_demand,
        target="cnt",
        task="regression",
        exclude=("casual", "registered"),  # Fione unchecks instant itself
        minutes=10,
        row_order="dteday",
        shots=("settings", "summary"),
    ),
    "energy-consumption": Case(
        prepare=_energy_consumption,
        target="Appliances",
        task="regression",
        minutes=10,
        row_order="date",
        shots=("settings", "summary"),
    ),
    "real-estate-price": Case(
        prepare=_real_estate_price,
        target="取引価格（総額）",
        task="regression",
        exclude=("取引時期",),  # Fione unchecks the columns of one value itself
        minutes=10,
        target_transform="log1p",
        shots=("settings", "summary"),
    ),
    "area-marketing": Case(
        prepare=_area_marketing,
        target="人口1万人当たり飲食店数",
        task="regression",
        exclude=(  # the numerator, the counts that include the restaurants, the names
            "飲食店数",
            "事業所数（民営）",
            "事業所数（民営）（宿泊業、飲食サービス業）",
            "従業者数（民営）",
            "従業者数（民営）（宿泊業、飲食サービス業）",
            "市区町村",
        ),  # Fione unchecks 地域コード and four finance columns itself
        minutes=10,
        clips=(  # the page lists 129 columns: the target, the unchecked rows, the type and run time
            ("analyze-target", None, "市区町村"),
            ("analyze-counts", "事業所数（民営）", "土木費（市町村財政）"),
            ("analyze-run", "飲食店数", None),
        ),
    ),
    "inquiry-classification": Case(
        prepare=_inquiry_classification,
        target="label",
        task="classification",
        minutes=10,
        # from the target block to Run: the first rows above it show messages with phone numbers
        clips=(("analyze", "css=section[aria-labelledby=target-title]", None),),
    ),
}


def login(page: Page) -> None:
    """Sign in as the administrator, creating it first on a stack that has none."""
    password = os.environ.get("FIONE_ADMIN_PASSWORD")
    if not password:
        raise SystemExit("set FIONE_ADMIN_PASSWORD")
    page.goto("/")
    if page.url.endswith("/first-admin"):
        token = os.environ.get("FIONE_SETUP_TOKEN")
        if not token:
            raise SystemExit("the stack has no administrator yet: set FIONE_SETUP_TOKEN")
        page.fill("#setup-token", token)
        page.fill("#setup-username", ADMIN)
        page.fill("#setup-password", password)
        page.fill("#setup-password2", password)
        page.click("form[data-json-form] button[type=submit]")
    elif "/login" in page.url:
        page.fill("#login-username", ADMIN)
        page.fill("#login-password", password)
        page.click("form[data-json-form] button[type=submit]")
    page.wait_for_url(re.compile(r"^https?://[^/]+/$"))


def new_project(page: Page, name: str) -> str:
    """Create a project under **New project**; return its path (``/projects/<id>``)."""
    page.goto("/")
    links = page.locator(".project-card__link", has_text=re.compile(f"^{re.escape(name)}$"))
    before = set(links.evaluate_all("els => els.map(e => e.getAttribute('href'))"))
    page.fill("#project-name", name)
    page.click("#new-project button[type=submit]")
    expect(links).to_have_count(len(before) + 1)
    (path,) = set(links.evaluate_all("els => els.map(e => e.getAttribute('href'))")) - before
    return path


def upload(page: Page, project: str, csv: Path) -> str:
    """Upload the training CSV (**Upload and analyze**); return the dataset's path."""
    page.goto(project + "/upload")
    page.set_input_files("#upload-file", str(csv))
    page.click("form[data-upload-form] button[type=submit]")
    page.wait_for_url("**/analyze", timeout=600_000)
    return _path(page).removesuffix("/analyze")


def set_target(page: Page, column: str, task: str | None) -> None:
    """Choose the column to predict and, if given, the prediction type, on **Data analysis**
    or on **Training settings**."""
    if page.input_value("#target-select") != column:
        page.select_option("#target-select", column)  # the form below is reloaded for it
        expect(page.locator("form[data-run-form] input[name=target]")).to_have_value(column)
    if task is None:
        return
    if page.locator("#f-task").count():  # Training settings
        page.select_option("#f-task", task)
    else:
        page.check(f"#task-{task}")


def set_inputs(page: Page, exclude: list[str] | tuple[str, ...]) -> list[str]:
    """Uncheck ``exclude`` among the input columns; return the checked ones."""
    boxes = page.locator("form[data-run-form] input[name=inputs]")
    names = boxes.evaluate_all("els => els.map(e => e.value)")
    missing = set(exclude) - set(names)
    if missing:
        raise SystemExit(f"not input columns: {sorted(missing)}")
    for i, name in enumerate(names):
        if name in exclude:
            boxes.nth(i).uncheck()
    return boxes.evaluate_all("els => els.filter(e => e.checked).map(e => e.value)")


def set_runtime(page: Page, minutes: int) -> None:
    """Choose the **Maximum run time** on **Data analysis**: a preset, or **Other**."""
    if page.locator(f"#runtime-{minutes}").count():
        page.check(f"#runtime-{minutes}")
    else:
        page.check("#runtime-custom")
        page.fill("#runtime-custom-minutes", str(minutes))


def train(page: Page, minutes: int, row_order: str | None) -> tuple[str, str]:
    """Set the run time (and on **Training settings** the row order), start training and wait
    for the **Prediction summary**; return the paths of the job and of the summary."""
    if page.locator("#f-max_runtime_minutes").count():  # Training settings
        page.fill("#f-max_runtime_minutes", str(minutes))
        page.select_option("#f-time_column", row_order or "")
    else:
        if row_order:
            raise SystemExit("the row order is set on Training settings (open <dataset>/train)")
        set_runtime(page, minutes)
    page.click("#run-button")
    page.wait_for_url("**/jobs/*")
    job = _path(page)
    job_id = job.rsplit("/", 1)[1]
    # The job page moves on to the summary by itself. Poll more often than the server's
    # keep-alive timeout (5 s), or a reused connection may be reset.
    for _ in range(minutes * 60 // 2 * 4 + 300):  # four times the run time, plus 10 minutes
        if page.url.endswith("/summary"):
            return job, _path(page)
        status = page.request.get(f"/api/v1/jobs/{job_id}").json()["status"]
        if status in ("failed", "cancelled"):
            raise SystemExit(f"training {status}: see {job}")
        page.wait_for_timeout(2000)
    raise SystemExit(f"training did not end in time: see {job}")


def shoot(page: Page, name: str, lang: str) -> Path:
    """Save the whole page as ``<name>.png`` next to the page of ``lang``."""
    page.evaluate("window.scrollTo(0, 0)")  # a sticky header stays where the page was scrolled
    page.wait_for_timeout(400)
    IMG[lang].mkdir(parents=True, exist_ok=True)
    path = IMG[lang] / f"{name}.png"
    page.screenshot(path=str(path), full_page=True)
    return path


def shoot_clip(page: Page, name: str, lang: str, first: str | None, last: str | None) -> Path:
    """Save the part of the analyze page from the row of input column ``first`` to the row of
    ``last`` as ``<name>.png`` next to the page of ``lang``."""
    page.evaluate("window.scrollTo(0, 0)")
    page.wait_for_timeout(400)

    def box(column: str | None, default: str) -> dict:
        if column is None:
            return page.locator(default).bounding_box()
        if column.startswith("css="):
            return page.locator(column).bounding_box()
        row = page.locator("form[data-run-form] li.column-list__item").filter(
            has=page.locator(f'input[name=inputs][value="{column}"]')
        )
        return row.bounding_box()

    top = 0 if first is None else box(first, "")["y"] - 8
    end = box(last, "#run-button")
    bottom = end["y"] + end["height"] + (24 if last is None else 8)
    IMG[lang].mkdir(parents=True, exist_ok=True)
    path = IMG[lang] / f"{name}.png"
    clip = {"x": 0, "y": top, "width": VIEWPORT["width"], "height": bottom - top}
    page.screenshot(path=str(path), full_page=True, clip=clip)
    return path


def wait_explained(page: Page, lang: str, minutes: int = 10) -> None:
    """Reload the **Prediction summary** until its **Most useful inputs** has the caption of an
    explained model, as a reader sees it once the explanation after training has finished."""
    for _ in range(minutes * 60 // 5):
        if EXPLAINED[lang] in page.inner_text("main"):
            return
        page.wait_for_timeout(5000)
        page.reload()
        page.wait_for_load_state("networkidle")
    raise SystemExit(f"the model was not explained in {minutes} min: see {_path(page)}")


def download_bundle(page: Page, out: Path) -> Path:
    """On the **Prediction summary**, press **Download the serving bundle**; save the zip and
    the run command shown under it into ``out``."""
    out.mkdir(parents=True, exist_ok=True)
    with page.expect_download() as info:
        page.click("a[href$='/serving']")
    zip_path = out / info.value.suggested_filename
    info.value.save_as(zip_path)
    (out / "run-command.txt").write_text(page.inner_text("#run-command") + "\n")
    return zip_path


def _path(page: Page) -> str:
    return "/" + page.url.split("://", 1)[1].split("/", 1)[1]


def _context(browser: Browser, base: str, lang: str, state: str | None = None):
    return browser.new_context(
        base_url=base,
        viewport=VIEWPORT,
        locale=LOCALES[lang],
        color_scheme="light",
        accept_downloads=True,
        storage_state=state,
    )


def run_case(slug: str, case: Case, data: Path, out: Path, base: str) -> None:
    out.mkdir(parents=True, exist_ok=True)
    csv = case.prepare(data)
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = _context(browser, base, "en")
        page = ctx.new_page()
        login(page)
        project = new_project(page, slug)
        dataset = upload(page, project, csv)
        if case.row_order or case.target_transform:  # set on Training settings
            page.goto(f"{dataset}/train?target={quote(case.target)}")
        set_target(page, case.target, case.task)
        inputs = set_inputs(page, case.exclude)
        if case.target_transform:
            page.select_option("#f-target_transform", case.target_transform)
        (out / "inputs.txt").write_text("\n".join(inputs) + "\n")
        job, summary = train(page, case.minutes, case.row_order)
        model_id = summary.removesuffix("/summary").rsplit("/", 1)[1]
        download_bundle(page, out)
        info = page.request.get(f"/api/v1/models/{model_id}/serving/info")
        (out / "serving-info.json").write_text(info.text() + "\n")
        state = str(Path(tmp) / "state.json")
        ctx.storage_state(path=state)
        ctx.close()

        pages = {
            "analyze": f"{dataset}/analyze?target={quote(case.target)}",
            "settings": f"{dataset}/train?target={quote(case.target)}",
            "progress": job,
            "summary": summary,
        }
        for lang in LOCALES:
            ctx = _context(browser, base, lang, state)
            page = ctx.new_page()
            for shot in case.shots:
                page.goto(pages[shot])
                page.wait_for_load_state("networkidle")
                if shot == "analyze":  # show the choices the run was made with
                    set_inputs(page, case.exclude)
                    set_runtime(page, case.minutes)
                if shot == "settings":  # Training settings, filled in as for the run
                    set_target(page, case.target, case.task)
                    set_inputs(page, case.exclude)
                    page.fill("#f-max_runtime_minutes", str(case.minutes))
                    page.select_option("#f-time_column", case.row_order or "")
                    page.select_option("#f-target_transform", case.target_transform or "none")
                if shot == "summary":  # the summary as a reader sees it, after the explanation
                    wait_explained(page, lang)
                (out / f"{shot}-{lang}.txt").write_text(page.inner_text("main") + "\n")
                if shot == "analyze" and case.clips:
                    for name, first, last in case.clips:
                        shoot_clip(page, f"{slug}-{name}", lang, first, last)
                else:
                    shoot(page, f"{slug}-{shot}", lang)
            ctx.close()
        browser.close()
    print(f"done: {base}{summary}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("slug", choices=sorted(CASES))
    ap.add_argument("--data", type=Path, required=True, help="the directory of downloaded files")
    ap.add_argument("--out", type=Path, required=True, help="the evidence directory")
    ap.add_argument("--base", default="http://127.0.0.1:8080")
    args = ap.parse_args()
    if not re.fullmatch(r"https?://(127\.0\.0\.1|localhost)(:\d+)?", args.base):
        raise SystemExit("--base must be a local address")
    run_case(args.slug, CASES[args.slug], args.data, args.out, args.base)


if __name__ == "__main__":
    main()
