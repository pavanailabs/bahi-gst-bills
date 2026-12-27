# Does reusing the page image change Patram's answers?

The local server keeps the attention state of a page image, so that the second and later prompts on the same page skip
the image step. This check asked the same 40 prompts on two development bills (dev-002 and dev-012 of commit 514098d),
4-bit weights, once with reuse and once without.

| | With reuse | Without |
|---|---|---|
| Identical answers | 40 of 40 | |
| Largest difference in any token's log probability | 0.028 | |
| Model time, dev-002 | 32.7 s | 82.0 s |
| Model time, dev-012 | 25.9 s | 76.0 s |

Measured on 28 December 2026 on an Apple M5 Pro with 64 GB, other programs running. Turn reuse off with
`--prefix-slots 0`. The official vLLM server has its own prefix cache.
