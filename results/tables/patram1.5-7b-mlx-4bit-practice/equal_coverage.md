### Errors when every system accepts as many printed fields as Bahi

| System | Accepted | Of which wrong | Wrong, % |
|---|---|---|---|
| Bahi (Patram + checks) | 281 of 307 | 0 of 281 | 0.0 |
| Patram, one pass, accept all | 281 of 307 | 13 of 281 | 4.6 |
| Patram, one pass + our checks | 281 of 307 | 11 of 281 | 3.9 |
| Tesseract + rules, accept all | 307 of 307 | 45 of 307 | 14.7 |
| Tesseract + rules + our checks | 281 of 307 | 29 of 281 | 10.3 |

- Bahi as it is. The others by a plain cut-off on their own trust score, which for the accept-all systems is the token probability or the word confidence. Fields with equal trust enter together, so the count can be a little higher.
- This is the fair test of the checks: accepting everything is not the only thing a single read could do.
