"""The screenplay: what the video says and shows. Edit this file, then `uv run python -m docs.video.build --app-data <folder>`.

Narration marked {like_this} is filled in at build time from the result tables or the batch; no number is
typed here. ``say`` is read aloud (worded for the ear), ``caption`` is printed on screen.
"""

# The stand-in voice (macOS), for drafts. ``--eleven`` uses the narrator's voice instead, and a file
# voice/<scene id>.wav (or .m4a, .mp3, .aiff) replaces either for that scene.
VOICE = "Aman"
RATE = 172                       # words a minute, set to take as long as the narrator

REPO_URL = "github.com/pavanailabs/bahi-gst-bills"
DEMO_URL = "pavanailabs.github.io/bahi-gst-bills/demo"
REGISTRATIONS = "1.67 crore"      # GSTN, 30 June 2026: 1,67,14,646 active taxpayers (docs/sources.md)
BATCH_NAME = "Client A, October"
REVIEWER = "Reviewer 1"

# Which bill plays which part, by uploaded file name; the first one that is in the batch and fits is used.
# If none fits, the build picks any bill that does, and says which.
BILLS = {
    "accepted": ["dev-025.png"],
    "total": ["dev-014.jpg"],          # printed total does not add up
    "injection": ["dev-005.jpg"],      # text on the page that gives instructions
    "gstin": ["dev-016.jpg"],          # two readings of a GSTIN differ
}

# Where to zoom on a page, if the automatic search (Tesseract) misses: file name -> (x, y) as fractions of the page.
SPOTS: dict[str, tuple[float, float]] = {}

COLLAGE = ["dev-016.jpg", "dev-012.jpg", "dev-032.jpg", "dev-017.jpg", "dev-018.jpg", "dev-002.jpg"]

# --- Scenes, in order: id -> (what is said, caption). ------------------------------------------------------------
# Act 1, the problem: problem, stakes, gap. Act 2, the product and what it does: what to how.
# Act 3, the proof and the conclusion: results, failures, close.

SCENES = {
    "problem": (
        "Every month, small accountants across India face a pile of their clients' purchase bills. "
        "Phone photos, photocopies, faded slips. Every one has to go into the purchase register.",
        "Every month: a pile of purchase bills for the register"),
    "stakes": (
        "This register is matched with GST records before a client claims tax credit. One wrong digit, "
        "and it may not match. India has over one point six crore GST registrations.",
        "One wrong digit puts a client's tax credit in doubt"),
    "gap": (
        "AI can read a bill. But which values are wrong? In our test, one plain reading got {gap_say} of the values wrong, "
        "and gave no warning.",
        "Reading is not enough: which values are wrong?"),
    "what": (
        "This is Bahi. It reads bills with Patram one point five, BharatGen's open model, on the accountant's "
        "own laptop. The bills never leave it. And it says which values to trust, and which to check.",
        "Bahi: read offline by Patram 1.5, with every value marked"),
    "start": (
        "Here is one client's month. Name the batch, and add photos, scans or PDFs. "
        "A bill in two photos becomes one.",
        "A whole month at once: photos, scans and PDFs"),
    "reading": (
        "Patram reads every bill two or three times, each time differently. This is sped up. "
        "One bill took about {seconds_say} on this laptop.",
        "Reading on this laptop: about {seconds_show} per bill"),
    "accepted": (
        "This bill passed every check. Its details and item lines are ready. Nothing to type.",
        "Accepted: details and item lines, nothing to type"),
    # One of these four is used, to match what is really wrong with the bill.
    "total.total_mismatch": (
        "Here, the printed total does not add up. Bahi shows the sum that fails. "
        "Correct it, use it as printed, or leave the bill out.",
        "Wrong sums are caught, and a person decides"),
    "total.wrong_tax_type": (
        "This bill charges the wrong kind of tax for the two states. Bahi says so. "
        "Correct it, use it as printed, or leave the bill out.",
        "The wrong kind of tax is caught, and a person decides"),
    "injection.injection_suspected": (
        "This one has a planted line, telling software to approve it. Bahi does not obey text on a bill. "
        "It holds it for a person.",
        "Hidden instructions on a bill are not obeyed"),
    "injection.not_an_invoice": (
        "This one looks like a bill, but it is not a tax invoice. Bahi holds it for a person, "
        "so that it is not claimed by mistake.",
        "Not a tax invoice: held for a person"),
    "gstin": (
        "Here, the readings of a GST number differ. So Bahi asks. Check the page, press Enter, "
        "and it moves to the next doubt.",
        "Doubtful values: check the page, press Enter"),
    "export": (
        "Then download the purchase register and the item lines as CSV files. "
        "Possible duplicates are flagged, and reviewed bills are marked.",
        "The purchase register and item lines, as CSV files"),
    "how": (
        "Why trust it? Bahi compares the readings, then tests them. Do the sums add up? Does the GST number pass its check digit? "
        "Does the tax fit the two states? If there is doubt, it asks.",
        "Accepted only after the readings are compared and checked"),
    # Filled by numbers.py, because what can be claimed depends on the tables.
    "results": ("{results_say}", "{results_caption}"),
    "failures": ("{failures_say}", "{failures_caption}"),
    "close": (
        "So Bahi gives small accountants a filled register, a clear list of what to check, and client papers that stay "
        "in the office. A thousand pages use about {rupees_say} of electricity, plus the laptop. It is open source, and one command "
        "rebuilds every accuracy result. Bahi reads the bills, and shows you where to look.",
        "A filled register. A clear list to check. Papers that stay in the office."),
}
