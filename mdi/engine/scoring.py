def contribution(raw, key):
    if type(raw) is not int or not -100 <= raw <= 100:
        raise ValueError("Enter a whole number from −100 to 100.")
    if type(key) is not int or key not in (-1, 1):
        raise ValueError("Invalid scoring key")
    return raw * key


def totals(rows, codes="IETC"):
    """Rows are (dimension, raw answer, scoring key) from one attempt."""
    parts = {c: [] for c in codes}
    for code, raw, key in rows:
        if code not in parts:
            raise ValueError("Unknown category")
        parts[code].append(contribution(raw, key))
    if any(len(values) != 8 for values in parts.values()):
        raise ValueError("Answer every question before submitting.")
    return {code: sum(values) for code, values in parts.items()}


def relationship(scores):
    net = sum(scores.values())
    verdict = (
        "Overall positive relationship"
        if net > 0
        else "Overall negative relationship"
        if net < 0
        else "Net-zero relationship"
    )
    return dict(net_total=net, verdict=verdict)


def metre(total):
    return total / 8
