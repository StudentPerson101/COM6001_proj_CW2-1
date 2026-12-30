from fractions import Fraction


def ranking(scores, archetypes):
    levels = sorted(set(scores.values()), reverse=True)
    ranks = {c: levels.index(v) + 1 for c, v in scores.items()}
    matches = []
    for a in sorted(archetypes, key=lambda row: row["reference_order"]):
        order = [ranks[c] for c in a["acronym"]]
        if order == sorted(order):
            matches.append(a)
    if not matches:
        raise ValueError("No compatible archetype")
    return ranks, matches


def polarity(scores):
    for scope, codes in [("origin", "IE"), ("focus", "TC"), ("overall", "IETC")]:
        pos = sum(max(scores[c], 0) for c in codes)
        neg = sum(min(scores[c], 0) for c in codes)
        eligible = pos > 0 and neg < 0
        percentage = None
        description = "Unpolarised"
        if eligible:
            exact = 100 * (1 - Fraction(abs(pos + neg), pos - neg))
            labels = (
                "Somewhat polarised",
                "Polarised",
                "Quite polarised",
                "Very polarised",
            )
            description = next(
                label
                for upper, label in zip((25, 50, 75, 100), labels)
                if exact <= upper
            )
            percentage = float(exact)
        yield dict(
            scope=scope,
            positive_total=pos,
            negative_total=neg,
            eligible=eligible,
            percentage=percentage,
            description=description,
        )
