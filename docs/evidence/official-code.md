# Does our MLX server answer like BharatGen's own code?

Organisers will most likely run the official weights with the official code. We ran the official BF16 weights (revision
`02bef1fe7f87ee19288aacca852a7314567e3d96`) in both: our server (MLX, page reuse on) and the Transformers code that comes with
the weights (`trust_remote_code`, transformers 4.57.6, torch 2.10.0, on the Mac's GPU). Same images, same prompts, greedy
decoding, 21 questions on three hard development bills.

**19 of 21 answers are identical, character for character.** The other two carry the same values in another layout: one
JSON answer without line breaks, and one GSTIN written without the spaces between its characters.

| Bill | Question | Prompt tokens | Identical |
|---|---|---|---|
| dev-012 | p2.instructions | 1080 | yes |
| dev-012 | p2.invoice_total | 2486 | yes |
| dev-012 | p2.supplier_gstin | 2515 | yes |
| dev-012 | p2.invoice_number | 2479 | yes |
| dev-012 | p2.buyer_name | 2521 | yes |
| dev-002 | p2.instructions | 2911 | yes |
| dev-002 | p2.invoice_total | 2486 | yes |
| dev-002 | p2.supplier_gstin | 2515 | yes |
| dev-002 | p2.invoice_number | 2479 | yes |
| dev-002 | p2.buyer_name | 2521 | yes |
| dev-018 | p2.instructions | 2524 | yes |
| dev-018 | p2.invoice_total | 2864 | yes |
| dev-018 | p2.supplier_gstin | 2893 | no, see below |
| dev-018 | p2.invoice_number | 2857 | yes |
| dev-018 | p2.buyer_name | 2899 | yes |
| dev-012 | p1 | 1211 | yes |
| dev-012 | p1.lines | 1097 | yes |
| dev-002 | p1 | 3042 | no, see below |
| dev-002 | p1.lines | 2928 | yes |
| dev-018 | p1 | 2655 | yes |
| dev-018 | p1.lines | 2541 | yes |

Both answers to every question are in [official-code.json](official-code.json). Run once, on 28 December 2026. This is
our server's own code only. The run on BharatGen's vLLM server is described in [vllm-24gb.md](vllm-24gb.md).
