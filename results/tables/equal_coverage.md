### Errors when every system accepts as many printed fields as Bahi

| System | Accepted | Of which wrong | Wrong, % |
|---|---|---|---|
| Bahi (Patram + checks) | 1357 of 1479 | 13 of 1357 | 1.0 |
| Patram, one pass, accept all | 1357 of 1479 | 30 of 1357 | 2.2 |
| Patram, one pass + our checks | 1357 of 1479 | 16 of 1357 | 1.2 |
| Tesseract + rules, accept all | 1357 of 1479 | 169 of 1357 | 12.5 |
| Tesseract + rules + our checks | 1357 of 1479 | 186 of 1357 | 13.7 |

- Bahi as it is. The others by a plain cut-off on their own trust score, which for the accept-all systems is the token probability or the word confidence. Fields with equal trust enter together, so the count can be a little higher.
- This is the fair test of the checks: accepting everything is not the only thing a single read could do.
- Prompts, thresholds, test data and scoring are as frozen at commit 210a55b88c3b. Frozen again 1 times since the first freeze: "The reader searches every page of a longer bill before it takes an amount as not printed; photos in HEIC format can be opened; a table compares the two versions; the replay check ignores rounding in the last digits and timings. Second test and photographed bills added. Made after the first test, which cannot measure this change." (after test data had been read).
