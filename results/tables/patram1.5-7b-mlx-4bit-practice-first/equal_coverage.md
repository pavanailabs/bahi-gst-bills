### Errors when every system accepts as many printed fields as Bahi

| System | Accepted | Of which wrong | Wrong, % |
|---|---|---|---|
| Bahi (Patram + checks) | 279 of 307 | 5 of 279 | 1.8 |
| Patram, one pass, accept all | 279 of 307 | 13 of 279 | 4.7 |
| Patram, one pass + our checks | 279 of 307 | 10 of 279 | 3.6 |
| Tesseract + rules, accept all | 307 of 307 | 45 of 307 | 14.7 |
| Tesseract + rules + our checks | 280 of 307 | 29 of 280 | 10.4 |

- Bahi as it is. The others by a plain cut-off on their own trust score, which for the accept-all systems is the token probability or the word confidence. Fields with equal trust enter together, so the count can be a little higher.
- This is the fair test of the checks: accepting everything is not the only thing a single read could do.
