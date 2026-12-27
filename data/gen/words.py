"""Indian number grouping and amounts in words."""

_ONES = ("Zero One Two Three Four Five Six Seven Eight Nine Ten Eleven Twelve Thirteen Fourteen Fifteen "
         "Sixteen Seventeen Eighteen Nineteen").split()
_TENS = "Twenty Thirty Forty Fifty Sixty Seventy Eighty Ninety".split()


def grouped(paise: int, group: bool = True) -> str:
    """12345650 -> '1,23,456.50'."""
    rupees, rest = divmod(abs(paise), 100)
    digits = str(rupees)
    if group and len(digits) > 3:
        head, tail = digits[:-3], digits[-3:]
        parts = []
        while head:
            parts.insert(0, head[-2:])
            head = head[:-2]
        digits = ",".join(parts + [tail])
    return f"{'-' if paise < 0 else ''}{digits}.{rest:02d}"


def _below_100(n: int) -> str:
    if n < 20:
        return _ONES[n]
    return _TENS[n // 10 - 2] + (f" {_ONES[n % 10]}" if n % 10 else "")


def number(n: int) -> str:
    out = []
    for size, word in ((10_000_000, "Crore"), (100_000, "Lakh"), (1000, "Thousand"), (100, "Hundred")):
        if n >= size:
            out.append(f"{number(n // size)} {word}")
            n %= size
    if n or not out:
        out.append(_below_100(n))
    return " ".join(out)


def amount_words(paise: int, prefix: str) -> str:
    rupees, rest = divmod(paise, 100)
    tail = f" and {_below_100(rest)} Paise" if rest else ""
    return f"{prefix} {number(rupees)}{tail} Only"
