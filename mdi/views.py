import json
import re

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import DatabaseError, transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from mdi.models import (
    Archetype,
    CodexEntry,
    DimensionCategory,
    DimensionResult,
    DisplayPreferences,
    OverallRelationshipResult,
    PolarityResult,
    Project,
    ProjectArchetypeResult,
    SupplementaryResult,
)
from mdi.reading import NAMES, explain
from mdi.reference_data import seed
from mdi.services import submission
from mdi.services.answers import draft, save
from mdi.services.projects import create, duplicate, name_for


@require_POST
def autosave(request, pk, item_id):
    try:
        data = json.loads(request.body)
        if type(data) != dict or set(data) != {"raw", "revision"}:
            raise ValueError("Invalid answer request.")
        revision = save(pk, item_id, data["raw"], data["revision"])
        return JsonResponse(dict(revision=revision))
    except (ValueError, ValidationError, Project.DoesNotExist):
        return JsonResponse(
            dict(error="Check your answer or reload if another tab changed it."),
            status=409,
        )
    except DatabaseError:
        return JsonResponse(
            dict(error="Storage unavailable. Retry saving."), status=503
        )


def entry(request):
    error = ""
    if request.method == "POST":
        try:
            return redirect("attempt", create(request.POST.get("name", "")).pk)
        except (DatabaseError, OSError):
            error = "We couldn’t start your quiz. Check that you have space on this device and that you extracted the full application."
        except ValueError as e:
            error = str(e)
    return render(
        request, "entry.html", dict(error=error, name=request.POST.get("name", ""))
    )


def attempt(request, pk):
    p = get_object_or_404(Project, pk=pk)
    error = ""
    if request.method == "POST":
        data = request.POST.copy()
        data.pop("csrfmiddlewaretoken", None)
        try:
            submission.submit(pk, data)
            return redirect("attempt", pk)
        except (ValueError, DatabaseError):
            error = "We couldn’t submit your quiz. Check the answers shown below and try again."
            p.refresh_from_db()
    if p.status == "finalised":
        return results(request, p)
    if (
        p.status == "awaiting_supplementary"
        and SupplementaryResult.objects.filter(project=p, state="offered").exists()
    ):
        return render(request, "offer.html", dict(p=p))
    stage = "PRIMARY" if p.status == "primary_draft" else "SUPPLEMENTARY"
    return render(
        request,
        "quiz.html",
        dict(p=p, stage=stage, rows=list(draft(p, stage)), error=error),
    )


@require_POST
def decide(request, pk):
    get_object_or_404(Project, pk=pk)
    try:
        submission.decide(pk, request.POST.get("action"))
    except ValueError as e:
        return render(request, "base.html", dict(error=str(e)), status=409)
    return redirect("attempt", pk)


def reference(p=None):
    version = p.scoring_model_version.reference_version if p else "mdi-reference-v1"
    models = (
        [p.scoring_model_version_id, p.supplementary_model_version_id]
        if p
        else ["primary-model-v1", "supplementary-model-v1"]
    )
    entries = CodexEntry.objects.filter(model_version_id__in=models).order_by(
        "model_version_id", "display_order"
    )
    categories = DimensionCategory.objects.filter(reference_version=version).order_by(
        "pk"
    )
    return dict(
        sections=[explain(entry) for entry in entries],
        types=Archetype.objects.filter(reference_version=version).order_by(
            "reference_order"
        ),
        categories=[(NAMES[d.code], d) for d in categories],
    )


def codex(request):
    return render(request, "codex.html", reference())


def results(request, p):
    dimensions = list(
        DimensionResult.objects.filter(project=p)
        .select_related("category")
        .order_by("rank_group", "category_id")
    )
    for d in dimensions:
        d.name = NAMES[d.category.code]
        d.width = abs(d.total)
    return render(
        request,
        "results.html",
        dict(
            p=p,
            dims=dimensions,
            net=OverallRelationshipResult.objects.get(project=p),
            matches=ProjectArchetypeResult.objects.filter(project=p)
            .select_related("archetype")
            .order_by("reference_order"),
            polarities=PolarityResult.objects.filter(project=p).order_by("pk"),
            extra=SupplementaryResult.objects.get(project=p),
            **reference(p),
        ),
    )


def data_page(request):
    error = ""
    if request.method == "POST":
        try:
            action = request.POST.get("action")
            pk = request.POST.get("project")
            if action == "copy":
                return redirect("attempt", duplicate(pk).pk)
            if action == "rename":
                Project.objects.filter(pk=pk).update(
                    name=name_for(request.POST.get("name", ""))
                )
            elif action == "delete" and request.POST.get("confirm") == "yes":
                Project.objects.filter(pk=pk).delete()
            elif action == "clear" and request.POST.get("confirm") == "yes":
                Project.objects.all().delete()
            else:
                raise ValueError("Confirm the action first.")
            return redirect("/data/")
        except (ValueError, ValidationError, Project.DoesNotExist):
            error = "Check that your project still exists and has a name. You can only copy completed projects that this version supports."
    return render(
        request,
        "data.html",
        dict(projects=Project.objects.order_by("-created_at"), error=error),
    )


def review(request, pk):
    p = get_object_or_404(Project, pk=pk)
    groups = []
    for stage in ["PRIMARY", "SUPPLEMENTARY"]:
        rows = list(draft(p, stage))
        if rows:
            groups.append((stage, rows, sum(r["raw"] is not None for r in rows)))
    return render(request, "review.html", dict(p=p, groups=groups))


COLOUR_OVERRIDES = (
    "pageInk", "panelInk", "secondary", "line", "inputInk", "inputBorder",
    "primaryInk", "primaryFill", "primaryBorder", "warning", "focus",
)


@transaction.atomic
def palette(request):
    pref = DisplayPreferences.objects.get(pk=1)
    marker = settings.DATA / "theme-chosen"
    if request.method == "POST":
        mode = request.POST.get("mode")
        if mode not in ("light", "dark"):
            return JsonResponse({"error": "Invalid mode"}, status=400)
        action = request.POST.get("action")
        if action in ("save", "reset"):
            if action == "reset":
                pref.overrides.pop(mode, None)
            else:
                colours = pref.overrides.setdefault(mode, {})
                for name in COLOUR_OVERRIDES:
                    if name not in request.POST:
                        continue
                    value = request.POST[name]
                    if not re.fullmatch("#[0-9A-Fa-f]{6}", value):
                        return JsonResponse({"error": "Use six hexadecimal digits."}, status=400)
                    colours[name] = value
            defaults = seed()["display_preferences"][0]
            for field in ["text", "fill", "border", "page", "paper"]:
                key = mode + "_" + field
                if field in ("page", "paper"):
                    defaults[key] = DisplayPreferences._meta.get_field(key).default
                    if action == "save" and field not in request.POST:
                        continue
                value = (
                    defaults[key] if action == "reset" else request.POST.get(field, "")
                )
                if not re.fullmatch("#[0-9A-Fa-f]{6}", value):
                    return JsonResponse(
                        {"error": "Use six hexadecimal digits."}, status=400
                    )
                setattr(pref, key, value)
        if action != "initial" or not marker.exists():
            pref.mode = mode
            pref.save()
            transaction.on_commit(marker.touch)
    return JsonResponse(
        dict(**DisplayPreferences.objects.values().get(pk=1), chosen=marker.exists())
    )
