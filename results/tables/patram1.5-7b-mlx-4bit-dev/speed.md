### Seconds per document, as recorded when each call was made

| Documents | Reader | Pass | n | Median s | 95th percentile s | Machine that served Patram |
|---|---|---|---|---|---|---|
| dev | patram | bill | 60 | 40.7 | 60.0 | Apple M5 Pro, 64 GB |
| dev | patram | p1 | 60 | 20.8 | 30.2 | Apple M5 Pro, 64 GB |
| dev | patram | p2 | 60 | 18.2 | 21.7 | Apple M5 Pro, 64 GB |
| dev | patram | p3 | 38 | 3.9 | 12.9 | Apple M5 Pro, 64 GB |
| dev | ocr | bill | 60 | 1.8 | 2.5 | none, it ran beside the evaluation |
| dev | ocr | p1 | 60 | 1.8 | 2.5 | none, it ran beside the evaluation |

- Model time only, one request at a time, model already loaded. "bill" is all passes together.
