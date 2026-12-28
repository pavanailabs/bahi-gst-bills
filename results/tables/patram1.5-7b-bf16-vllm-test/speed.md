### Seconds per document, as recorded when each call was made

| Documents | Reader | Pass | n | Median s | 95th percentile s | Machine that served Patram |
|---|---|---|---|---|---|---|
| test | patram | bill | 120 | 43.8 | 70.4 | NVIDIA L4, 24 GB |
| test | patram | p1 | 120 | 29.6 | 45.1 | NVIDIA L4, 24 GB |
| test | patram | p2 | 120 | 12.0 | 14.8 | NVIDIA L4, 24 GB |
| test | patram | p3 | 62 | 3.7 | 34.2 | NVIDIA L4, 24 GB |
| test | ocr | bill | 120 | 1.8 | 2.8 | none, it ran beside the evaluation |
| test | ocr | p1 | 120 | 1.8 | 2.8 | none, it ran beside the evaluation |

- Model time only, one request at a time, model already loaded. "bill" is all passes together.
