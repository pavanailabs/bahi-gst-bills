# Narration script

Written by `uv run python -m docs.video.build`; change the words in `storyboard.py`, not here.

**DRAFT numbers (the batch was rebuilt from recorded development reads). Do not record yet.**

## Using your own voice

1. Record one file per scene, named after it, in `docs/video/voice/`: for example `problem.m4a` (`.wav`, `.mp3` and `.aiff` also work).
2. Build again. Each file replaces the computer voice for its scene, and the scene stretches to fit it. Scenes without a file keep the computer voice.
3. The build stops if the video would pass 178 seconds. It is 168 seconds now, so speak at about the same speed.

Read the numbers exactly as written: they match what is on screen.

| Time | Scene (file name) | On screen | What to say |
|---|---|---|---|
| 0:00 to 0:14 | `problem` | Synthetic bills piling up | At the end of every month, a small accountant sits with a pile of clients' purchase bills. Photos, photocopies, faded thermal slips. Typed into a register by hand, one wrong GSTIN or amount can mean that the tax credit does not match. |
| 0:14 to 0:24 | `what` | Name, and accept / check / left blank | Bahi reads these bills with Patram one point five, on the accountant's own laptop. The bills never leave it. And it says which values you can trust, and which you should check. |
| 0:24 to 0:32 | `start` | App: name the batch, choose the files, start | Here is one real task: a client's purchase bills for one month. The accountant names the batch, chooses the files, and starts. |
| 0:32 to 0:44 | `reading` | App: bills being read, sped up | Patram reads them one after another, and each bill is read more than once. This part is sped up. On this laptop, one bill took about 39 seconds. Nobody has to sit and watch. |
| 0:44 to 0:52 | `accepted` | App: a bill where every field is accepted | This bill passed every check. Its fields and its item lines are filled in and accepted. Nobody has to type anything. |
| 0:52 to 1:06 | `total` | App: the problem box; leave the bill out | Here the printed total does not add up. Bahi shows the sum that fails, and does not quietly fix it. The person decides: correct it, use it as printed, or leave it out. This one is left out, to ask the supplier for a correct bill. |
| 1:06 to 1:17 | `injection` | App: the planted text on the page; the bill is held | Someone has planted a line in the small print, telling software to approve this bill. Bahi does not obey text on a bill. It holds the bill, so that a person compares it with the page. |
| 1:17 to 1:31 | `gstin` | App: zoom on the GSTIN, press Enter | Here the readings of one GSTIN did not agree. So Bahi asks, instead of guessing. The person looks closely at the page, checks all fifteen characters, and presses Enter. Bahi moves straight on to the next doubtful item. |
| 1:31 to 1:41 | `export` | App: purchase register and CSV download | When the checks are done, open the purchase register. It counts what was accepted, what a person reviewed, and what was left out. Then download it as a CSV file. |
| 1:41 to 1:58 | `how` | Diagram: page, reads, checks, accept / review / abstain | How does it work? Patram reads each bill two or three ways: the whole page, then one question per field on a zoomed part. GST rules and arithmetic check the answers. Names and GSTINs are spelled out letter by letter, because read in one go, rare names become likely ones. |
| 1:58 to 2:25 | `results` | Chart of the results | On 120 test bills never used for tuning, Bahi accepted 92 percent of the fields, and 0.7 percent of all fields were wrong without a flag. One plain Patram pass, accepting everything: 5.9 percent. Tesseract with rules: 16 percent. Our checks on a single pass let less through, 0.3 percent, but they accept only 63 percent of the fields. Bahi cleared 54 bills with nobody looking: 1 had an error. |
| 2:25 to 2:40 | `failures` | What still goes wrong | What still goes wrong? 36 of 90 bills with nothing wrong still went to a person. Names are sometimes misread. 13 wrong values slipped through, 12 of them on two-page bills, where Bahi missed the totals on page two. Accepted does not mean certain. |
| 2:40 to 2:47 | `close` | The one command and the repository address | Every accuracy figure can be rebuilt with one command, from the recorded model outputs, without a GPU. |
