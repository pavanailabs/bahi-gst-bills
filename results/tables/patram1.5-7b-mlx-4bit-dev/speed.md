### Seconds per document, as recorded when each call was made

| Documents | Reader | Pass | n | Median s | 95th percentile s | Machine that served Patram |
|---|---|---|---|---|---|---|
| dev | patram | bill | 60 | 32.2 | 49.2 | Apple M5 Pro, 64 GB |
| dev | patram | p1 | 60 | 17.9 | 26.7 | Apple M5 Pro, 64 GB |
| dev | patram | p2 | 60 | 12.7 | 17.7 | Apple M5 Pro, 64 GB |
| dev | patram | p3 | 38 | 4.0 | 12.7 | Apple M5 Pro, 64 GB |
| dev | ocr | bill | 60 | 1.8 | 2.5 | none, it ran beside the evaluation |
| dev | ocr | p1 | 60 | 1.8 | 2.5 | none, it ran beside the evaluation |

- Model time only, one request at a time, model already loaded. "bill" is all passes together.
