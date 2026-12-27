### Errors when every system accepts as many printed fields as Bahi

| System | Accepted | Of which wrong | Wrong, % |
|---|---|---|---|
| Bahi (Patram + checks) | 680 of 731 | 0 of 680 | 0.0 |
| Patram, one pass, accept all | 680 of 731 | 19 of 680 | 2.8 |
| Patram, one pass + our checks | 681 of 731 | 8 of 681 | 1.2 |
| Tesseract + rules, accept all | 680 of 731 | 27 of 680 | 4.0 |
| Tesseract + rules + our checks | 680 of 731 | 53 of 680 | 7.8 |

- Bahi as it is. The others by a plain cut-off on their own trust score, which for the accept-all systems is the token probability or the word confidence. Fields with equal trust enter together, so the count can be a little higher.
- This is the fair test of the checks: accepting everything is not the only thing a single read could do.
