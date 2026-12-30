from django.db import transaction
from django.utils.timezone import now

from mdi.engine import profile, scoring, supplementary
from mdi.models import (
    DimensionResult,
    OverallRelationshipResult,
    PolarityResult,
    Project,
    ProjectArchetypeResult,
    Response,
    SupplementaryResult,
)
from mdi.reference_data import seed

from .answers import active
from .projects import items, populate, supported


def verify(project, stage, payload):
    supported(project)
    selected = list(items(project, stage))
    answers = dict(
        Response.objects.filter(selected_item__in=selected).values_list(
            "selected_item_id", "raw_answer"
        )
    )
    if set(payload) != {str(q.pk) for q in selected} or len(answers) != len(selected):
        raise ValueError("Answer every question before submitting.")
    rows = []
    for q in selected:
        if payload.getlist(str(q.pk)) != [str(answers[q.pk])]:
            raise ValueError(
                "Answers have changed. Check the saved values before submitting."
            )
        rows.append((q.dimension_code, answers[q.pk], q.scoring_key))
    return rows


def finish(p):
    p.status = "finalised"
    p.completed_at = now()
    p.save(update_fields=["status", "completed_at"])


@transaction.atomic
def submit(pk, payload):
    p = Project.objects.get(pk=pk)
    stage = active(p)
    rows = verify(p, stage, payload)
    if stage == "SUPPLEMENTARY":
        return complete_extra(p, rows)
    scores = scoring.totals(rows)
    data = seed()
    ranks, matches = profile.ranking(scores, data["archetype"])
    for category in data["dimension_category"]:
        c = category["code"]
        if c in scores:
            DimensionResult.objects.create(
                project=p,
                category_id=category["id"],
                total=scores[c],
                metre_percentage=scoring.metre(scores[c]),
                rank_group=ranks[c],
            )
    OverallRelationshipResult.objects.create(
        project=p,
        model_version_id=p.scoring_model_version_id,
        **scoring.relationship(scores),
    )
    for a in matches:
        ProjectArchetypeResult.objects.create(
            project=p,
            archetype_id=a["id"],
            recorded_name=a["name"],
            **{k: a[k] for k in ("reference_order", "reference_version", "acronym")},
        )
    for result in profile.polarity(scores):
        PolarityResult.objects.create(project=p, **result)
    offer = supplementary.eligible(scores)
    SupplementaryResult.objects.create(
        project=p,
        model_version_id=p.supplementary_model_version_id,
        eligible=offer,
        state="offered" if offer else "not_applicable",
    )
    if offer:
        p.status = "awaiting_supplementary"
        p.save(update_fields=["status"])
    else:
        finish(p)


@transaction.atomic
def decide(pk, action):
    p = Project.objects.get(pk=pk)
    if p.status != "awaiting_supplementary":
        raise ValueError("No decision is pending.")
    row = SupplementaryResult.objects.get(project=p)
    if action == "start" and row.state == "offered":
        populate(p, "SUPPLEMENTARY")
        row.state = "incomplete"
    elif action == "skip" and row.state in ("offered", "incomplete"):
        row.state = "skipped"
    else:
        raise ValueError("Invalid decision.")
    row.save(update_fields=["state"])
    if action == "skip":
        finish(p)


def complete_extra(p, rows):
    SupplementaryResult.objects.filter(project=p).update(
        state="completed", **supplementary.classify(rows)
    )
    finish(p)
