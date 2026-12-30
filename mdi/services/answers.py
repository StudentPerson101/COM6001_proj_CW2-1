from django.db import transaction
from django.utils.timezone import now

from mdi.engine.scoring import contribution
from mdi.models import Project, Response, SupplementaryResult

from .projects import items


def active(project):
    if project.status == "primary_draft":
        return "PRIMARY"
    if (
        project.status == "awaiting_supplementary"
        and SupplementaryResult.objects.filter(
            project=project, state="incomplete"
        ).exists()
    ):
        return "SUPPLEMENTARY"
    raise ValueError("This questionnaire is locked.")


def draft(project, stage):
    answers = {
        r.selected_item_id: r
        for r in Response.objects.filter(selected_item__project=project)
    }
    for item in items(project, stage):
        r = answers.get(item.pk)
        yield dict(
            id=str(item.pk),
            statement=item.statement_snapshot,
            index=item.sequence_index,
            raw=r.raw_answer if r else None,
            revision=r.updated_at.isoformat() if r else "",
        )


@transaction.atomic
def save(pk, item_id, raw, revision):
    project = Project.objects.get(pk=pk)
    item = items(project, active(project)).filter(pk=item_id).first()
    if not item:
        raise ValueError("Question does not belong to this attempt.")
    score = contribution(raw, item.scoring_key)
    old = Response.objects.filter(pk=item_id).first()
    if revision != (old.updated_at.isoformat() if old else ""):
        if old and old.raw_answer == raw:
            return old.updated_at.isoformat()
        raise ValueError("This answer changed elsewhere. Reload before editing.")
    record, _ = Response.objects.update_or_create(
        selected_item=item,
        defaults=dict(raw_answer=raw, contribution=score, updated_at=now()),
    )
    return record.updated_at.isoformat()
