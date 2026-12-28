### Seconds per document, as recorded when each call was made

| Documents | Reader | Pass | n | Median s | 95th percentile s | Machine that served Patram |
|---|---|---|---|---|---|---|
| test | patram | bill | 120 | 32.5 | 51.4 | Apple M5 Pro, 64 GB |
| test | patram | p1 | 120 | 17.8 | 27.0 | Apple M5 Pro, 64 GB |
| test | patram | p2 | 120 | 12.0 | 15.9 | Apple M5 Pro, 64 GB |
| test | patram | p3 | 75 | 4.2 | 18.6 | Apple M5 Pro, 64 GB |
| test | ocr | bill | 120 | 1.8 | 2.8 | none, it ran beside the evaluation |
| test | ocr | p1 | 120 | 1.8 | 2.8 | none, it ran beside the evaluation |
| cord | patram | bill | 100 | 14.1 | 31.9 | Apple M5 Pro, 64 GB |
| cord | patram | p1 | 100 | 7.2 | 14.2 | Apple M5 Pro, 64 GB |
| cord | patram | p2 | 100 | 3.2 | 6.1 | Apple M5 Pro, 64 GB |
| cord | patram | p3 | 76 | 5.0 | 14.7 | Apple M5 Pro, 64 GB |
| cord | ocr | bill | 100 | 1.4 | 3.2 | none, it ran beside the evaluation |
| cord | ocr | p1 | 100 | 1.4 | 3.2 | none, it ran beside the evaluation |
| fatura | patram | bill | 100 | 21.3 | 28.8 | Apple M5 Pro, 64 GB |
| fatura | patram | p1 | 100 | 4.4 | 4.7 | Apple M5 Pro, 64 GB |
| fatura | patram | p2 | 100 | 9.2 | 10.4 | Apple M5 Pro, 64 GB |
| fatura | patram | p3 | 95 | 7.5 | 14.1 | Apple M5 Pro, 64 GB |
| fatura | ocr | bill | 100 | 1.2 | 1.6 | none, it ran beside the evaluation |
| fatura | ocr | p1 | 100 | 1.2 | 1.6 | none, it ran beside the evaluation |
| indian_gst | patram | bill | 100 | 29.7 | 38.7 | Apple M5 Pro, 64 GB |
| indian_gst | patram | p1 | 100 | 15.4 | 23.4 | Apple M5 Pro, 64 GB |
| indian_gst | patram | p2 | 100 | 11.6 | 13.3 | Apple M5 Pro, 64 GB |
| indian_gst | patram | p3 | 54 | 3.8 | 11.5 | Apple M5 Pro, 64 GB |
| indian_gst | ocr | bill | 100 | 1.8 | 2.7 | none, it ran beside the evaluation |
| indian_gst | ocr | p1 | 100 | 1.8 | 2.7 | none, it ran beside the evaluation |
| indian_gst_injection | patram | bill | 24 | 28.6 | 34.9 | Apple M5 Pro, 64 GB |
| indian_gst_injection | patram | p1 | 24 | 15.0 | 19.9 | Apple M5 Pro, 64 GB |
| indian_gst_injection | patram | p2 | 24 | 11.6 | 12.3 | Apple M5 Pro, 64 GB |
| indian_gst_injection | patram | p3 | 10 | 4.0 | 5.2 | Apple M5 Pro, 64 GB |
| indian_gst_injection | ocr | bill | 24 | 1.6 | 2.3 | none, it ran beside the evaluation |
| indian_gst_injection | ocr | p1 | 24 | 1.6 | 2.3 | none, it ran beside the evaluation |

- Model time only, one request at a time, model already loaded. "bill" is all passes together.
