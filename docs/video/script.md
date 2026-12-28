# Screenplay

Written by `uv run python -m docs.video.build`; change the words in `storyboard.py`, not here.

The narrator is a synthetic voice.
To use a recording instead, save one file per scene, named after it, in `docs/video/voice/` (`problem.m4a`, for example; `.wav`, `.mp3` and `.aiff` also work) and build again.
The video is 177 seconds long and may not pass 178.

| Time | Scene | On screen | What is said |
|---|---|---|---|
| 0:00 to 0:10 | `problem` | Synthetic bills piling up | Every month, small accountants across India face a pile of their clients' purchase bills. Phone photos, photocopies, faded slips. Each one goes into a register. |
| 0:10 to 0:22 | `stakes` | One mistyped digit, and no match in GSTR-2B | This register is matched with GST records before a client claims tax credit. One wrong digit, and it may not match. India has over one point six crore GST registrations. |
| 0:22 to 0:32 | `gap` | Values that all look fine, one of them wrong | AI can read a bill. But which values are wrong? In our test, one plain reading got 5.9 percent wrong, and gave no warning. |
| 0:32 to 0:46 | `what` | Name, and accept / check / left blank | This is Bahi. It reads bills with Patram one point five, BharatGen's open model, on the accountant's own laptop. The bills never leave it. And it says which values to trust, and which to check. |
| 0:46 to 0:55 | `start` | App: name the batch, choose the files, start | Here is one client's month. Name the batch, and add photos, scans or PDFs. A bill in two photos becomes one. |
| 0:55 to 1:05 | `reading` | App: bills being read, sped up | Patram reads every bill two or three times, each time differently. This is sped up. One bill took about 31 seconds on this laptop. |
| 1:05 to 1:13 | `accepted` | App: a bill where every field is accepted | This bill passed every check. Its details and item lines are ready. Nothing to type. |
| 1:13 to 1:21 | `total` | App: the problem box; leave the bill out | Here, the printed total does not add up. Bahi shows the sum that fails. Correct it, use it as printed, or leave the bill out. |
| 1:21 to 1:29 | `injection` | App: the planted text on the page; the bill is held | This one has a planted line, telling software to approve it. Bahi does not obey text on a bill. It holds it for a person. |
| 1:29 to 1:38 | `gstin` | App: zoom on the GSTIN, press Enter | Here, the readings of a GST number differ. So Bahi asks. Check the page, press Enter, and it moves to the next doubt. |
| 1:38 to 1:47 | `export` | App: purchase register and CSV download | Then download the purchase register and the item lines as CSV files. Possible duplicates are flagged, and reviewed bills are marked. |
| 1:47 to 2:01 | `how` | Diagram: page, reads, checks, accept / review / abstain | Why trust it? Bahi compares the readings, then tests them. Do the sums add up? Does the GST number pass its check digit? Does the tax fit the two states? If in doubt, it asks. |
| 2:01 to 2:21 | `results` | Chart of the results | On 120 synthetic test bills, one plain reading got every key field right on 55 percent. Bahi: 92 percent. Silent errors fell from 5.9 percent to 0.7. On public synthetic GST invoices, from 5 to 0.3. With the full official weights, from 3.4 to 0.3. |
| 2:21 to 2:37 | `failures` | What still goes wrong | It is not perfect. 36 of 90 clean bills still went to a person. 12 of 13 silent errors were on two-page bills. We repaired that: on 40 new ones, they fell from 12 to zero. Our bills are synthetic. Real ones come next. |
| 2:37 to 2:56 | `close` | What the accountant gains, the cost, the one command, the addresses | So Bahi gives small accountants a filled register, a clear list of what to check, and papers that stay in the office. A thousand pages use about four rupees of electricity, plus the laptop. It is open source. One command rebuilds every accuracy result. Bahi reads the bills, and shows you where to look. |
