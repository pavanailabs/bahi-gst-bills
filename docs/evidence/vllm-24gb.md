# BharatGen's vLLM launcher on a 24 GB card

Run on 28 December 2026 on a rented NVIDIA L4 (23,034 MiB), with `vllm_patch/launch_vllm.sh` from the official weights
(revision `02bef1fe`) and its image `vllm/vllm-openai:v0.30.0`. The launcher is made for 32,768 tokens of context.

| Settings changed | What happened |
|---|---|
| none, as shipped | stopped after 50 s: `Chunked MM input disabled but max_tokens_per_mm_item (3680) is larger than max_num_batched_tokens (2048). Please increase max_num_batched_tokens.` |
| `--max-num-batched-tokens 4096` | stopped after 104 s: `To serve at least one request with the model's max seq len (32768), (16.0 GiB KV cache is needed, which is larger than the available KV cache memory (3.35 GiB).` |
| the same and `--max-model-len 8192` | stopped after 111 s: `… (8192), (4.0 GiB KV cache is needed, which is larger than the available KV cache memory (3.35 GiB). … the estimated maximum model length is 6848.` |
| the same and `--gpu-memory-utilization 0.93` | started; `GPU KV cache size: 8,224 tokens`, model weights 14.5 GiB |

With the last line we read the 120 bills of the first test. No call failed. 8,192 tokens were enough for them, but a call with several
pages or a long answer can need more.

The first message does not depend on the length of the context. We have seen it on this card only. If the launcher stops with it on another
card, `--max-num-batched-tokens 4096` is the setting to add.

BharatGen's own `examples/vllm_examples.py` gave its expected answers on this server, after we lowered the length it allows for an
answer from 8,192 to 1,500 tokens, because the page and the answer have to fit in the context together.
