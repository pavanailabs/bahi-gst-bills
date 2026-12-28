# Screenplay

Written by `uv run python -m docs.video.build`; change the words in `storyboard.py`, not here.

Drafts use a stand-in voice.
To use a recording instead, save one file per scene, named after it, in `docs/video/voice/` (`problem.m4a`, for example; `.wav`, `.mp3` and `.aiff` also work) and build again.
The video is 157 seconds long and may not pass 178.

| Time | Scene | On screen | What is said |
|---|---|---|---|
| 0:00 to 0:10 | `problem` | Synthetic bills piling up | Every month, small accountants across India face a pile of their clients' purchase bills. Phone photos, photocopies, faded slips. They type them in, by hand. |
| 0:10 to 0:20 | `stakes` | One mistyped digit, and no match in GSTR-2B | This register is matched with GST records before a client claims tax credit. One wrong digit, and it may not match. India has over one point six crore GST registrations. |
| 0:20 to 0:30 | `gap` | Values that all look fine, one of them wrong | AI can read a bill in seconds. But when it is wrong, it gives no warning. In our test, one plain reading got 5.9 percent of the values silently wrong. |
| 0:30 to 0:41 | `what` | Name, and accept / check / left blank | This is Bahi. It reads bills with Patram one point five, BharatGen's open model, on the accountant's own laptop. The bills never leave it. And it says which values to trust, and which to check. |
| 0:41 to 0:49 | `start` | App: name the batch, choose the files, start | Here is one client's month. Name the batch, and add photos, scans or PDFs. A bill in two photos becomes one. |
| 0:49 to 1:01 | `reading` | App: bills being read, sped up | Patram reads every bill two or three times, each time differently. This is sped up. One bill took about 31 seconds on this laptop. |
| 1:01 to 1:08 | `accepted` | App: a bill where every field is accepted | This bill passed every check. Its details and item lines are ready. Nothing to type. |
| 1:08 to 1:16 | `total` | App: the problem box; leave the bill out | Here, the printed total does not add up. Bahi shows the sum that fails. Correct it, use it as printed, or leave the bill out. |
| 1:16 to 1:24 | `injection` | App: the planted text on the page; the bill is held | This one has a planted line, telling software to approve it. Bahi does not obey text on a bill. It holds it for a person. |
| 1:24 to 1:32 | `gstin` | App: zoom on the GSTIN, press Enter | Here, two readings of a GST number differ. So Bahi asks. Check the page, press Enter, and it moves to the next doubt. |
| 1:32 to 1:40 | `export` | App: purchase register and CSV download | Then download the purchase register and the item lines as CSV files. Possible duplicates are flagged, and reviewed bills are marked. |
| 1:40 to 1:51 | `how` | Diagram: page, reads, checks, accept / review / abstain | Why trust it? Bahi compares the readings, then tests them. Do the sums add up? Is the GST number valid? Does the tax fit the two states? If there is doubt, it asks. |
| 1:51 to 2:08 | `results` | Chart of the results | On 120 test bills never used for tuning, one plain reading got every key field right on 55 percent. Bahi: 92 percent. Silent errors fell from 5.9 percent to 0.7. On public Indian GST invoices, from 5 percent to 0.3. |
| 2:08 to 2:19 | `failures` | What still goes wrong | It is not perfect. 36 of 90 clean bills still went to a person. 12 of 13 silent errors were on two-page bills. And our own bills are synthetic. Real ones come next. |
| 2:19 to 2:37 | `close` | What the accountant gains, the cost, the one command, the addresses | So Bahi gives small accountants less typing, a clear list of what to check, and client papers that stay in the office. A thousand pages use about four rupees of electricity. It is open source, and one command rebuilds every accuracy result. Bahi reads the bills, and shows you where to look. |
