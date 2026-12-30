"""Frozen v1 seed and readiness checks. Append versions for upgrades."""

import json
from pathlib import Path

TABLES = dict(
    question_bank=2,
    model_version=2,
    dimension_category=6,
    question_pair=48,
    question_variant=96,
    archetype=24,
    codex_entry=13,
    display_preferences=1,
)


def require(ok, label):
    if not ok:
        raise ValueError(f"Inconsistent v1 reference data: {label}")


def seed():
    data = {
        t: json.loads(
            Path(__file__)
            .with_name("v1")
            .joinpath(t + ".json")
            .read_text(encoding="utf8")
        )
        for t in TABLES
    }
    validate(data)
    return data


def validate(data):
    for t, count in TABLES.items():
        require(len(data[t]) == count, t)
    for table, field in [
        ("question_pair", "pair_id"),
        ("question_variant", "versioned_id"),
        ("archetype", "acronym"),
        ("archetype", "reference_order"),
    ]:
        require(len({r[field] for r in data[table]}) == TABLES[table], field)
    for stage in ("PRIMARY", "SUPPLEMENTARY"):
        require(
            any(
                b == dict(stage=stage, version_id=stage.lower() + "-bank-v1")
                for b in data["question_bank"]
            ),
            stage,
        )
        require(
            any(
                m["stage"] == stage
                and m["algorithm_key"] == stage.lower() + "-v8"
                and m["version_id"] == stage.lower() + "-model-v1"
                for m in data["model_version"]
            ),
            stage,
        )
    for code in "IETCND":
        stage = "PRIMARY" if code in "IETC" else "SUPPLEMENTARY"
        categories = [
            c
            for c in data["dimension_category"]
            if c["code"] == code and c["bank"] == stage
        ]
        require(len(categories) == 1, code)
        pairs = [
            p for p in data["question_pair"] if p["category_id"] == categories[0]["id"]
        ]
        require(sorted(p["scoring_key"] for p in pairs) == [-1] * 4 + [1] * 4, code)
        for p in pairs:
            require(p["bank_version_id"] == stage.lower() + "-bank-v1", code)
            variants = [
                v for v in data["question_variant"] if v["pair_id"] == p["pair_id"]
            ]
            require(
                sorted(v["variant_code"] for v in variants) == ["A", "B"], p["pair_id"]
            )
            require(all(v["statement"].strip() for v in variants), code)
    for a in data["archetype"]:
        require(
            sorted(a["acronym"]) == sorted("IETC") and a["description"].strip(),
            a["name"],
        )


def model(registry, table):
    return registry.get_model("mdi", table.replace("_", ""))


def check_installed(registry):
    for table, rows in seed().items():
        if table == "display_preferences":
            continue
        cls = model(registry, table)
        key = cls._meta.pk.attname
        installed = {r[key]: r for r in cls.objects.values()}
        require(all(installed.get(r[key]) == r for r in rows), table)
