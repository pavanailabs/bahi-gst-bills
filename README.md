# Bahi: GST purchase bills, read on your own laptop

Bahi is for small accountants who type a client's purchase bills into a register. Patram 1.5 reads photographed or scanned GST bills on a laptop. It reads each bill two or three different ways, then arithmetic and GST rules check the answers. Every field is marked **accept**, **review** or **abstain**. A person settles only the doubtful ones on a review screen, and Bahi exports a purchase register. With the model server on the same laptop, client bills never leave the machine, and we publish a measured error rate.

Built for the Patram Innovision Hackathon by BharatGen, Track 4 "Built for Bharat".

**Why it matters.** Input tax credit needs the invoice, and the supplier must have reported it so that it reaches the buyer's GSTR-2B. A wrong entry in the register creates reconciliation work and a risk of wrong or missed credit. A practising chartered accountant who discloses client information without consent or legal requirement commits professional misconduct. That rule does not cover other bookkeepers. We read no rule that forbids cloud processing. Bahi is for those who want the files to stay with them. Sources are in [docs/sources.md](docs/sources.md).

## Results

Every result here is filled in by `uv run python -m docs.fill` from files that the scripts wrote. `TBD` means not filled yet.

Synthetic test bills. A **silent error** is a field that was accepted and is wrong, as a share of **all** header fields scored, not only the accepted ones.

<!-- table: headline cols="System;Fields read correctly (present);Fields accepted (present);Silent errors (header fields);Planted problems caught;Clean bills sent to a person" -->
TBD
<!-- /table -->

Accepting everything is not the only thing a single read could do. So each system is also made to accept as many fields as Bahi, by a cut-off on its own trust score:

<!-- table: equal_coverage notes="no" -->
TBD
<!-- /table -->

Public benchmarks, on documents from each test split. Silent errors here are a share of the printed fields:

| Set | Documents | Text read correctly: Bahi | Text read correctly: one pass | Accepted: Bahi | Silent errors: Bahi | Silent errors: one pass |
|---|---|---|---|---|---|---|
| CORD receipts | <!--n: summary#benchmarks/cord/documents-->TBD<!--/n--> | <!--n: benchmark_cord/bahi/text_read_correctly_all_fields-->TBD<!--/n--> | <!--n: benchmark_cord/patram_one_pass_accept_all/text_read_correctly_all_fields-->TBD<!--/n--> | <!--n: benchmark_cord_trust/bahi:printed_fields/accepted-->TBD<!--/n--> | <!--n: benchmark_cord_trust/bahi:printed_fields/silent_errors-->TBD<!--/n--> | <!--n: benchmark_cord_trust/patram_one_pass_accept_all:printed_fields/silent_errors-->TBD<!--/n--> |
| FATURA invoices | <!--n: summary#benchmarks/fatura/documents-->TBD<!--/n--> | <!--n: benchmark_fatura/bahi/text_read_correctly_all_fields-->TBD<!--/n--> | <!--n: benchmark_fatura/patram_one_pass_accept_all/text_read_correctly_all_fields-->TBD<!--/n--> | <!--n: benchmark_fatura_trust/bahi:printed_fields/accepted-->TBD<!--/n--> | <!--n: benchmark_fatura_trust/bahi:printed_fields/silent_errors-->TBD<!--/n--> | <!--n: benchmark_fatura_trust/patram_one_pass_accept_all:printed_fields/silent_errors-->TBD<!--/n--> |
| Indian GST invoices | <!--n: summary#benchmarks/indian_gst/documents-->TBD<!--/n--> | <!--n: benchmark_indian_gst/bahi/text_read_correctly_all_fields-->TBD<!--/n--> | <!--n: benchmark_indian_gst/patram_one_pass_accept_all/text_read_correctly_all_fields-->TBD<!--/n--> | <!--n: benchmark_indian_gst_trust/bahi:printed_fields/accepted-->TBD<!--/n--> | <!--n: benchmark_indian_gst_trust/bahi:printed_fields/silent_errors-->TBD<!--/n--> | <!--n: benchmark_indian_gst_trust/patram_one_pass_accept_all:printed_fields/silent_errors-->TBD<!--/n--> |

"Read correctly" compares text in the benchmark's own number format. "Accepted" and "silent errors" judge the value Bahi would write in the books, using Indian formats. So an Indonesian "50.000" can be read correctly and still be kept as the wrong value. FATURA amounts often do not add up on the page, so it tests reading more than our checks.

Hidden instructions planted in invoices:

<!-- table: instructions notes="no" -->
TBD
<!-- /table -->

Full tables, intervals and every missed field (`failures.md`) are in `results/tables/`.

### Speed and cost

Measured on development bills, one request at a time, on <!--n: perf/patram1.5-7b-mlx-4bit.json#machine/chip-->TBD<!--/n--> (GPU cores: <!--n: perf/patram1.5-7b-mlx-4bit.json#machine/gpu_cores-->TBD<!--/n-->, memory in GB: <!--n: perf/patram1.5-7b-mlx-4bit.json#machine/memory_gb-->TBD<!--/n-->), 4-bit weights.

| Measure | Value |
|---|---|
| Pages per minute | <!--n: perf/patram1.5-7b-mlx-4bit.json#summary/pages_per_minute-->TBD<!--/n--> |
| Seconds per page, median | <!--n: perf/patram1.5-7b-mlx-4bit.json#summary/seconds_per_page/median-->TBD<!--/n--> |
| Seconds per page, 95th percentile | <!--n: perf/patram1.5-7b-mlx-4bit.json#summary/seconds_per_page/p95-->TBD<!--/n--> |
| Seconds before output, later question on a loaded page (median) | <!--n: perf/patram1.5-7b-mlx-4bit.json#summary/prompts/later_prompt/before_first_token_s/median fmt=.2f-->TBD<!--/n--> |
| Peak model memory | <!--n: perf/patram1.5-7b-mlx-4bit.json#peak_memory_bytes fmt=gb-->TBD<!--/n--> |
| Electricity per 1,000 pages, INR | <!--n: perf/cost.json#measured/model_id=patram1.5-7b-mlx-4bit/electricity_inr fmt=,.2f-->TBD<!--/n--> |
| Electricity plus laptop per 1,000 pages, INR | <!--n: perf/cost.json#measured/model_id=patram1.5-7b-mlx-4bit/total_inr fmt=,.2f-->TBD<!--/n--> |

The laptop figure spreads the list price over an assumed number of reading hours. Assumptions, sources and cloud list prices are in [perf/assumptions.json](perf/assumptions.json) and `results/perf/cost.md`.

What lower precision changes:

<!-- table: quantisation -->
TBD
<!-- /table -->

## Reproduce every number

No GPU, no model and no Tesseract needed. You need [uv](https://docs.astral.sh/uv/) on macOS or Linux.

```bash
git clone <repository-url> bahi && cd bahi
uv sync
uv run python -m bahi.eval --replay
```

This answers every question from the model outputs recorded in `results/raw/` and rebuilds the tables. It reports how many result records differ from the committed ones. `git diff -- 'results/tables/*.md'` shows whether any table changed. It rebuilds the accuracy tables; speed and power are as recorded.

### Read everything again on your own server

The official vLLM script comes with the model download, not with this repository. It needs Docker, an NVIDIA GPU that holds the full weights (20 GB or more) and access to the gated repository (approval is automatic).

```bash
uv sync --extra bench
uv run hf auth login
uv run hf download bharatgenai/Patram1.5-7B --revision 02bef1fe7f87ee19288aacca852a7314567e3d96 \
  --local-dir models/Patram1.5-7B-official
bash models/Patram1.5-7B-official/vllm_patch/launch_vllm.sh 0 8000 models/Patram1.5-7B-official
# wait until the server has started, then:
uv run python -m benchmarks.download
uv run python -m bahi.eval --endpoint http://localhost:8000/v1 --model-id patram1.5-7b-bf16-vllm --hardware "your GPU"
```

The launch arguments are GPU number, port and model folder.

- `--model-id` is needed because that server calls every build "patram". It names the weights and precision in the results.
- The server must return token probabilities (`logprobs`). The trust score uses them, so without them our accepted share and error rate do not apply.
- **What we have not tested:** we ran the official weights through MLX on a Mac only. We have not run a real vLLM server, only a stub with vLLM's response format.
- For a quick check first, add `--only target --limit 5`. It writes to `.cache/` and publishes nothing.
- A live run on test data refuses to start if any frozen file differs from `results/FREEZE.json`. Do not edit prompts, checks or data before it.
- Your tables go to `results/tables/patram1.5-7b-bf16-vllm-test/`. Ours are not overwritten.
- Tesseract is optional. Without it the OCR baseline uses its recorded text.
- Answers are cached, so a stopped run continues when you run the same command again.
- If the run is refused because the download changed `benchmarks/labels/`, `git checkout benchmarks/labels` restores the frozen copy.

## Run it on a Mac

Apple Silicon. The MLX builds are third-party, by `marutichintan`, not from BharatGen. They are not in this repository, and our server imports their runtime code from the model folder.

```bash
uv sync --extra serve --extra bench        # one command: a second sync would drop the first extra
uv run hf download marutichintan/Patram1.5-7B-mlx-4bit --revision 9e18547c423aee9832f3c183c054848e1b052dc0 \
  --local-dir models/Patram1.5-7B-mlx-4bit
uv run python -m bahi.serve --model-dir models/Patram1.5-7B-mlx-4bit --log .callcache/server-4bit.jsonl
```

For 8-bit, use `marutichintan/Patram1.5-7B-mlx-8bit` (revision `466801ce2a3cc2c31893ffbb81b5dff815c27e11`) and its folder. To run the official weights on the same runtime, download both them and the 4-bit folder, then:

```bash
uv run python -m bahi.serve --model-dir models/Patram1.5-7B-official \
  --runtime-dir models/Patram1.5-7B-mlx-4bit --name patram1.5-7b-bf16
```

The server listens on `127.0.0.1:8077`, which the app and the evaluation use by default.

To read the test set again on this server, give the run a new name. Under the default name it would overwrite our published records and tables:

```bash
uv run python -m bahi.eval --model-id patram1.5-7b-mlx-4bit-rerun --hardware "your Mac"
```

### The app

```bash
uv run python -m app --stub                              # demo with made-up readings, no model needed
uv run python -m app                                     # review screen at http://127.0.0.1:5077
uv run python -m app process <folder> --out <batch>      # read a folder of bill images or PDFs
uv run python -m app export <batch>                      # write the purchase register (CSV)
```

Apart from `--stub`, the model server must be running. The app needs no extras, but if you installed the server above, do not run plain `uv sync` again: it would remove it. The app keeps batches and its call cache in `~/Bahi` unless you pass `--data`.

## How it works

```
bill (image or PDF)
  p1  whole page: all header fields as JSON, then the item table
  p2  one question per field, on zoomed overlapping halves of the straightened page
  p3  a closer look, only where p1 and p2 do not settle a field
        |
  checks: total adds up, lines add up, amount in words, GSTIN format and check digit,
          tax type against states, CGST = SGST, date range, document type,
          missing fields, unusual rate, instructions hidden in the page
        |
  trust score per field: how many reads agree, token probability, identities that hold,
                         disagreement
        |
  accept / review / abstain  ->  review screen  ->  purchase register
```

The trust weights are fixed and written down in [bahi/verify/policy.py](bahi/verify/policy.py). Only one threshold per kind of field is fitted, on development bills. A field is accepted when its trust reaches the threshold and no check on it fails (an unusual tax rate only warns). It goes to review when there is a value or a problem to look at. It is left blank (abstain) when there is nothing to propose. Arithmetic can choose which reading to propose, but cannot get it accepted against as many other reads.

### Beyond OCR, and around the model's limits

- Tilted pages are straightened, so that an amount is not paired with the label of the next row.
- Questions go to zoomed, overlapping halves of the page. If the first read saw a value that a zoomed read does not find, another part of the page is searched.
- The model is asked to write names letter by letter and GSTINs character by character, so that rare names are not turned into likely ones and characters are not dropped.
- Asked for a GSTIN that a seller does not print, the model may offer the buyer's. So it is also asked whether the seller prints one at all.
- The local server keeps the state of a page image, so later questions on that page skip the image step ([check](docs/evidence/image-reuse.md)).
- "Not on the page" and "cannot be read" are kept apart, using the model's own abstention.
- The model is asked for sentences that tell the reader how to treat the document. Code decides which of them count, and the bill then goes to a person.

Prompts, their sources and what failed are in [bahi/extract/PROMPTS.md](bahi/extract/PROMPTS.md).

## How we evaluate

- **Our own set:** synthetic bills, 60 for development and 120 for test, with exact ground truth. Two layouts appear only in the test split. Pages are degraded (photo, photocopy, blur, low resolution, stamps).
- **Planted problems:** wrong total, bad GSTIN check digit, unregistered supplier, wrong tax type, blank number or date, not an invoice, hidden instruction, covered field. See the [data card](data/README.md).
- **Public sets:** CORD receipts, FATURA invoices, a synthetic Indian GST invoice set and its prompt-injection set. See [benchmarks/README.md](benchmarks/README.md).
- **Five systems:** Bahi; one Patram pass accepting everything; one pass with our checks; Tesseract with rules; the same with our checks.
- **Freeze before test:** prompts, checks, thresholds, data and scoring are hashed before the test split is read. A later freeze is recorded with its reason and named under the tables.

## Limits

- All our target bills are synthetic. We have not measured accuracy on real clients' bills.
- The set has few layouts, font "handwriting" and simulated damage. It has no discounts, cess, freight lines or reverse charge.
- English with a little Hindi only. At most three pages per bill. Bills wholly in an Indian script are out of scope.
- Accepted does not mean certain. Check the silent error rate above, and the failure list.
- A bill in the register can still fail to give credit, for example if the supplier has not reported it. Bahi does not check GSTR-2B.
- The model reads one request at a time. Speed and power were measured on one laptop, and power is for the whole laptop.
- AI bill readers already exist, some at low cost. Bahi does not rest its case on price.

## Data and licences

| What | Source | Licence |
|---|---|---|
| Code | this repository | [Apache 2.0](LICENSE) |
| Synthetic bills and manifest (`data/target/`) | made by `data/gen/` | CC0 1.0 |
| Fonts: Noto Sans, Noto Sans Devanagari, Noto Sans Mono, Patrick Hand | google/fonts | SIL OFL 1.1 |
| CORD v2 | `naver-clova-ix/cord-v2` | CC BY 4.0 |
| FATURA (Limam, Dhiaf, Kessentini) | Zenodo record 10371464 | CC BY 4.0 |
| Indian GST invoices and injection set (synthetic) | `Divya52/indian-gst-invoices` | CC BY 4.0 |
| Patram 1.5 weights | `bharatgenai/Patram1.5-7B` | Apache 2.0 |
| MLX 4-bit and 8-bit builds (third-party) | `marutichintan/Patram1.5-7B-mlx-*` | Apache 2.0 |

Benchmark images are downloaded, never redistributed. `benchmarks/labels/` holds our mapping of their test labels, with attribution. No real Aadhaar, PAN, bank or medical data is used.

## Repository map

| Path | Contents |
|---|---|
| `bahi/` | Model client, local server, extraction, checks, evaluation |
| `app/` | Review screen, batch processing, CSV export |
| `baselines/` | Tesseract and rules |
| `benchmarks/`, `data/` | Public benchmark adapters; synthetic bills and generator |
| `perf/` | Speed, power and cost: `uv run python -m perf.measure`, then `uv run python -m perf.cost` |
| `results/` | Recorded model outputs, decisions, tables |
| `docs/` | Sources, evidence, `fill.py` |
| `tests/` | `uv run pytest` |
