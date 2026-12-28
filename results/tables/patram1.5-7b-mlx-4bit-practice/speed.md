### Seconds per document, as recorded when each call was made

| Documents | Reader | Pass | n | Median s | 95th percentile s | Machine that served Patram |
|---|---|---|---|---|---|---|
| practice | patram | bill | 24 | 60.7 | 85.5 | Apple M5 Pro, 64 GB |
| practice | patram | p1 | 24 | 31.3 | 34.9 | Apple M5 Pro, 64 GB |
| practice | patram | p2 | 24 | 25.0 | 28.3 | Apple M5 Pro, 64 GB |
| practice | patram | p3 | 21 | 6.7 | 29.5 | Apple M5 Pro, 64 GB |
| practice | ocr | bill | 24 | 3.0 | 4.0 | none, it ran beside the evaluation |
| practice | ocr | p1 | 24 | 3.0 | 4.0 | none, it ran beside the evaluation |

- Model time only, one request at a time, model already loaded. "bill" is all passes together.
