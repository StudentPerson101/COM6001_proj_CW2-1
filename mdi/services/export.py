import csv
import io
import json

from django.core.serializers.json import DjangoJSONEncoder
from django.db import transaction
from django.db.models import F
from django.http import Http404, HttpResponse

from mdi import models as m

RESULTS = dict(
    dimensions=m.DimensionResult,
    relationship=m.OverallRelationshipResult,
    archetypes=m.ProjectArchetypeResult,
    polarity=m.PolarityResult,
    supplementary=m.SupplementaryResult,
)


def encode(obj):
    return json.dumps(obj, cls=DjangoJSONEncoder, ensure_ascii=False)


def records(projects):
    for project in projects.values():
        pk = project["id"]
        answers = {
            r["selected_item_id"]: r
            for r in m.Response.objects.filter(selected_item__project_id=pk).values()
        }
        questions = list(
            m.SelectedItem.objects.filter(project_id=pk)
            .order_by("stage", "sequence_index")
            .values()
        )
        for q in questions:
            answer = answers.get(q["id"], {})
            for key in ["raw_answer", "contribution", "updated_at"]:
                q[key] = answer.get(key)
        results = {}
        for key, model in RESULTS.items():
            query = model.objects.filter(project_id=pk)
            if key == "dimensions":
                query = query.annotate(code=F("category__code"))
            if key == "archetypes":
                query = query.order_by("reference_order")
            results[key] = list(query.values())
        yield dict(project=project, questions=questions, **results)


def safe(value):
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def table(rows):
    stream = io.StringIO(newline="")
    fields = [f.attname for f in m.Project._meta.fields]
    qfields = [f.attname for f in m.SelectedItem._meta.fields] + [
        "raw_answer",
        "contribution",
        "updated_at",
    ]
    w = csv.writer(stream)
    w.writerow(
        ["schema"]
        + ["project_" + k for k in fields]
        + ["item_" + k for k in qfields]
        + list(RESULTS)
    )
    for row in rows:
        prefix = ["mdi-v1"] + [safe(row["project"][k]) for k in fields]
        suffix = [encode(row[k]) for k in RESULTS]
        for q in row["questions"]:
            w.writerow(prefix + [safe(q[k]) for k in qfields] + suffix)
    return stream.getvalue()


@transaction.atomic
def download(request, fmt, pk=None):
    projects = m.Project.objects.order_by("-created_at")
    if pk:
        projects = projects.filter(pk=pk)
        if not projects.exists():
            raise Http404
    rows = records(projects)
    if fmt == "csv":
        response = HttpResponse(table(rows), content_type="text/csv; charset=utf-8")
    elif fmt == "json":
        response = HttpResponse(
            encode(dict(schema="mdi-v1", projects=list(rows))),
            content_type="application/json",
        )
    else:
        raise Http404
    response["Content-Disposition"] = f'attachment; filename="mdi-{pk or "all"}.{fmt}"'
    return response
