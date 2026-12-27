### Errors when every system accepts as many printed fields as Bahi

| System | Accepted | Of which wrong | Wrong, % |
|---|---|---|---|
| Bahi (Patram + checks) | 681 of 731 | 0 of 681 | 0.0 |
| Patram, one pass, accept all | 681 of 731 | 20 of 681 | 2.9 |
| Patram, one pass + our checks | 681 of 731 | 8 of 681 | 1.2 |
| Tesseract + rules, accept all | 731 of 731 | 69 of 731 | 9.4 |
| Tesseract + rules + our checks | 681 of 731 | 53 of 681 | 7.8 |

- Bahi as it is. The others by a plain cut-off on their own trust score, which for the accept-all systems is the token probability or the word confidence. Fields with equal trust enter together, so the count can be a little higher.
- This is the fair test of the checks: accepting everything is not the only thing a single read could do.
