# Evaluation protocol, written before the test run

Written on 28 December 2026, before any system was scored on test data. `results/FREEZE.json` holds the hash of every file
that can change a result: prompts, checks, thresholds, baselines, normalisers, benchmark adapters, scoring, test images.

## Rules

1. Everything is tuned on the 60 development bills. The 120 test bills and the benchmark test splits are read once per model
   build, after the freeze.
2. After the freeze only a crash may be fixed. That needs a new freeze with a reason, which stays in the file and is named under
   the tables. No prompt, check or threshold changes because of what the test shows, even if silent errors appear.
3. Every system with checks gets thresholds fitted on its own development output, with the same rules and the same target.
4. Failures of any kind (a crashed bill, an unanswered question) are scored as misses and never dropped.
5. Benchmark samples are fixed in advance: 100 documents each from CORD, FATURA and Indian GST invoices (seed 20261228), and all
   24 pages of the prompt-injection set.

## What touched evaluation data before the freeze

- **Test bills were made harder once**, before any system had read them, because the first set was too easy on development.
- **Tesseract read 100 CORD and 21 FATURA test images** in a dry run of the evaluation code. No score was computed, nothing was
  changed because of it, and the output was deleted.
- **Benchmark test labels were seen** while the adapters were written. They showed that our Indian number format reads an
  Indonesian "50.000" as 50 and cannot read "694.09 USD". We left the product as it is and report what is lost.
- **Validation pages, not test pages, found four faults**: 3 from CORD, 3 from FATURA and 14 from Indian GST invoices, 10 of
  those with an "&" in a name. Spelled out, "Krishna & Sons" lost its "&"; the example name in a prompt could come back as an answer;
  names that differ only in spacing counted as a disagreement; and the question about hidden instructions stopped at the first
  printed declaration.
- **Hidden instructions.** The test sentences were written by someone who had not read the detector. The detector was then
  reworked by someone who had not read the test sentences or the public injection set. The two sentences planted on
  validation pages came from the public set; whoever reworked the detector was told only that a planted line was missed.
