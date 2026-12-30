from django.apps import apps
from django.db import transaction

from mdi.engine.selection import select
from mdi.models import Project, SelectedItem
from mdi.reference_data import check_installed, seed

VERSIONS = dict(
    primary_bank_version_id="primary-bank-v1",
    supplementary_bank_version_id="supplementary-bank-v1",
    scoring_model_version_id="primary-model-v1",
    supplementary_model_version_id="supplementary-model-v1",
)


def name_for(value):
    if not value.strip() or "\x00" in value:
        raise ValueError("Enter a project name.")
    return value.strip()


def supported(project):
    if any(getattr(project, key) != value for key, value in VERSIONS.items()):
        raise ValueError("This version can only be reviewed.")
    check_installed(apps)


def items(project, stage):
    return SelectedItem.objects.filter(project=project, stage=stage).order_by(
        "sequence_index"
    )


def populate(project, stage):
    supported(project)
    if not items(project, stage).exists():
        SelectedItem.objects.bulk_create(
            [SelectedItem(project=project, **row) for row in select(seed(), stage)]
        )
    if items(project, stage).count() != {"PRIMARY": 32, "SUPPLEMENTARY": 16}[stage]:
        raise ValueError("Incomplete selection. Restore a backup.")


@transaction.atomic
def create(name):
    project = Project.objects.create(name=name_for(name), **VERSIONS)
    populate(project, "PRIMARY")
    return project


@transaction.atomic
def duplicate(pk):
    from mdi.models import Response, SupplementaryResult

    source = Project.objects.get(pk=pk)
    if source.status != "finalised":
        raise ValueError("Only completed projects can be copied.")
    supported(source)
    copy = Project.objects.create(
        name=source.name + " (copy)", source_project=source, **VERSIONS
    )
    stages = ["PRIMARY"]
    if SupplementaryResult.objects.get(project=source).state == "completed":
        stages.append("SUPPLEMENTARY")
    for stage in stages:
        for question in items(source, stage):
            answer = Response.objects.get(pk=question.pk)
            question.pk = None
            question.project = copy
            question.save(force_insert=True)
            Response.objects.create(
                selected_item=question,
                raw_answer=answer.raw_answer,
                contribution=answer.contribution,
            )
    return copy
