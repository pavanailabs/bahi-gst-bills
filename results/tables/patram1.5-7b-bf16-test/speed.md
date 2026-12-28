### Seconds per document, as recorded when each call was made

| Documents | Reader | Pass | n | Median s | 95th percentile s | Machine that served Patram |
|---|---|---|---|---|---|---|
| test | patram | bill | 120 | 56.0 | 90.1 | Apple M5 Pro, 64 GB |
| test | patram | p1 | 120 | 35.1 | 54.9 | Apple M5 Pro, 64 GB |
| test | patram | p2 | 120 | 17.1 | 20.6 | Apple M5 Pro, 64 GB |
| test | patram | p3 | 60 | 6.1 | 33.3 | Apple M5 Pro, 64 GB |
| test | ocr | bill | 120 | 1.8 | 2.8 | none, it ran beside the evaluation |
| test | ocr | p1 | 120 | 1.8 | 2.8 | none, it ran beside the evaluation |

- Model time only, one request at a time, model already loaded. "bill" is all passes together.
