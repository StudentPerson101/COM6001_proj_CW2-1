from .scoring import totals


def eligible(scores):
    return all(abs(scores[c]) <= 100 for c in "IETC")


def classify(rows):
    scores = totals(rows, "ND")
    n, d = scores["N"], scores["D"]
    if max(n, d) <= 0:
        label = "Inconclusive (neither category positively endorsed)"
    elif n == d:
        label = "Mixed (equally endorsed)"
    elif n > d:
        label = "Neutrality-dominant"
    else:
        label = "Disinterest-dominant"
    return dict(neutrality_score=n, disinterest_score=d, classification=label)
