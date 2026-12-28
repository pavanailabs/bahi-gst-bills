### Seconds per document, as recorded when each call was made

| Documents | Reader | Pass | n | Median s | 95th percentile s | Machine that served Patram |
|---|---|---|---|---|---|---|
| photo | patram | bill | 30 | 31.5 | 58.9 | Apple M5 Pro, 64 GB |
| photo | patram | p1 | 30 | 18.0 | 33.1 | Apple M5 Pro, 64 GB |
| photo | patram | p2 | 30 | 12.7 | 25.5 | Apple M5 Pro, 64 GB |
| photo | patram | p3 | 16 | 3.6 | 10.3 | Apple M5 Pro, 64 GB |
| photo | ocr | bill | 30 | 2.5 | 4.8 | none, it ran beside the evaluation |
| photo | ocr | p1 | 30 | 2.5 | 4.8 | none, it ran beside the evaluation |

- Model time only, one request at a time, model already loaded. "bill" is all passes together.
