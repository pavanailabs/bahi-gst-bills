### Seconds per document, as recorded when each call was made

| Documents | Reader | Pass | n | Median s | 95th percentile s | Machine that served Patram |
|---|---|---|---|---|---|---|
| practice-first | patram | bill | 24 | 56.1 | 80.8 | Apple M5 Pro, 64 GB |
| practice-first | patram | p1 | 24 | 31.3 | 34.9 | Apple M5 Pro, 64 GB |
| practice-first | patram | p2 | 24 | 20.7 | 24.8 | Apple M5 Pro, 64 GB |
| practice-first | patram | p3 | 21 | 6.6 | 29.5 | Apple M5 Pro, 64 GB |
| practice-first | ocr | bill | 24 | 3.0 | 4.0 | none, it ran beside the evaluation |
| practice-first | ocr | p1 | 24 | 3.0 | 4.0 | none, it ran beside the evaluation |

- Model time only, one request at a time, model already loaded. "bill" is all passes together.
