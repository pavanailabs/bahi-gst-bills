"""What the video says and shows. Edit this file, then `uv run python -m docs.video.build --app-data <folder>`.

Narration marked {like_this} is filled in at build time from the result tables or the batch; no number is
typed here. ``say`` is read by the computer voice (spelled for the ear), ``caption`` is printed on screen.
"""

# The computer voice. A file voice/<scene id>.wav (or .m4a, .mp3, .aiff) replaces it for that scene.
VOICE = "Aman"
RATE = 164                       # words a minute

REPO_URL = "<repository URL>"    # TODO before the final build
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

SCENES = {
    "problem": (
        "At the end of every month, a small accountant sits with a pile of clients' purchase bills. "
        "Photos, photocopies, faded thermal slips. Typed into a register by hand, "
        "one wrong G S T I N or amount can mean that the tax credit does not match.",
        "Every month: a pile of purchase bills for the register"),
    "what": (
        "Bahi reads these bills with Patram one point five, on the accountant's own laptop. "
        "The bills never leave it. And it says which values you can trust, and which you should check.",
        "Patram 1.5 reads the bills on your laptop, and says what to check"),
    "start": (
        "Here is one real task: a client's purchase bills for one month. The accountant names the batch, "
        "chooses the files, and starts.",
        "A real task: one client's bills for the month"),
    "reading": (
        "Patram reads them one after another, and each bill is read more than once. This part is sped up. "
        "On this laptop, one bill took about {seconds_say}. Nobody has to sit and watch.",
        "Reading on this laptop: about {seconds_show} per bill"),
    "accepted": (
        "This bill passed every check. Its fields and its item lines are filled in and accepted. "
        "Nobody has to type anything.",
        "Accepted: every check passed, nothing to type"),
    # One of these four is used, to match what is really wrong with the bill.
    "total.total_mismatch": (
        "Here the printed total does not add up. Bahi shows the sum that fails, and does not quietly fix it. "
        "The person decides: correct it, use it as printed, or leave it out. This one is left out, "
        "to ask the supplier for a correct bill.",
        "The printed total does not add up: a person decides"),
    "total.wrong_tax_type": (
        "This bill charges the wrong kind of tax for the two states. Bahi says so, and does not quietly "
        "fix it. The person decides: correct it, use it as printed, or leave it out. This one is left out, "
        "to ask the supplier for a correct bill.",
        "Wrong kind of tax on the bill: a person decides"),
    "injection.injection_suspected": (
        "Someone has planted a line in the small print, telling software to approve this bill. "
        "Bahi does not obey text on a bill. It holds the bill, so that a person compares it with the page.",
        "Instructions written on a bill are not obeyed"),
    "injection.not_an_invoice": (
        "This one looks like a bill, but it is not a tax invoice. Bahi holds it for a person, "
        "so that it is not claimed by mistake.",
        "Not a tax invoice: held for a person"),
    "gstin": (
        "Here the readings of one G S T I N did not agree. So Bahi asks, instead of guessing. "
        "The person looks closely at the page, checks all fifteen characters, and presses Enter. "
        "Bahi moves straight on to the next doubtful item.",
        "Readings differ: check the page, press Enter"),
    "export": (
        "When the checks are done, open the purchase register. It counts what was accepted, what a person "
        "reviewed, and what was left out. Then download it as a C S V file.",
        "The purchase register, ready as a CSV file"),
    "how": (
        "How does it work? Patram reads each bill two or three ways: the whole page, then one question "
        "per field on a zoomed part. G S T rules and arithmetic check the answers. Names and G S T I Ns "
        "are spelled out letter by letter, because read in one go, rare names become likely ones.",
        "Read two or three ways, then checked by GST rules and arithmetic"),
    # Filled by numbers.py, because what can be claimed depends on the tables.
    "results": ("{results_say}", "{results_caption}"),
    "failures": ("{failures_say}", "{failures_caption}"),
    "close": (
        "Every accuracy figure can be rebuilt with one command, from the recorded model outputs, "
        "without a G P U.",
        "One command rebuilds every accuracy figure, without a GPU"),
}
