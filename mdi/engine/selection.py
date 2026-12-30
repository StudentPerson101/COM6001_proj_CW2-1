from random import SystemRandom


def select(data, stage, rng=None):
    """Choose one member per pair, then shuffle across the whole stage."""
    rng = rng or SystemRandom()
    codes = {"PRIMARY": "IETC", "SUPPLEMENTARY": "ND"}[stage]
    categories = {
        c["id"]: c["code"] for c in data["dimension_category"] if c["bank"] == stage
    }
    variants = {}
    for v in data["question_variant"]:
        variants.setdefault(v["pair_id"], []).append(v)
    items = []
    for pair in data["question_pair"]:
        if pair["category_id"] not in categories:
            continue
        options = variants[pair["pair_id"]]
        if sorted(v["variant_code"] for v in options) != ["A", "B"]:
            raise ValueError("Incomplete pair")
        v = rng.choice(options)
        items.append(
            dict(
                variant_id=v["versioned_id"],
                stage=stage,
                statement_snapshot=v["statement"],
                pair_id_snapshot=pair["pair_id"],
                scoring_key=pair["scoring_key"],
                dimension_code=categories[pair["category_id"]],
            )
        )
    rng.shuffle(items)
    for index, item in enumerate(items, 1):
        item["sequence_index"] = index
    for field in ["variant_id", "pair_id_snapshot", "sequence_index"]:
        if len({i[field] for i in items}) != len(codes) * 8:
            raise ValueError("Invalid selection")
    for code in codes:
        if (
            sorted(i["scoring_key"] for i in items if i["dimension_code"] == code)
            != [-1] * 4 + [1] * 4
        ):
            raise ValueError("Unbalanced selection")
    return items
