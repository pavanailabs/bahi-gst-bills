### Seconds per document, as recorded when each call was made

| Documents | Reader | Pass | n | Median s | 95th percentile s | Machine that served Patram |
|---|---|---|---|---|---|---|
| test2 | patram | bill | 120 | 36.5 | 81.9 | Apple M5 Pro, 64 GB |
| test2 | patram | p1 | 120 | 19.0 | 33.7 | Apple M5 Pro, 64 GB |
| test2 | patram | p2 | 120 | 12.6 | 27.2 | Apple M5 Pro, 64 GB |
| test2 | patram | p3 | 87 | 4.8 | 27.0 | Apple M5 Pro, 64 GB |
| test2 | ocr | bill | 120 | 2.0 | 3.8 | none, it ran beside the evaluation |
| test2 | ocr | p1 | 120 | 2.0 | 3.8 | none, it ran beside the evaluation |

- Model time only, one request at a time, model already loaded. "bill" is all passes together.
