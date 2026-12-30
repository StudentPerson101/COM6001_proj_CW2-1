"""SQLite-specific checks and cascade actions live in migration 0001."""

import uuid

from django.db import models
from django.utils import timezone


class QuestionBank(models.Model):
    version_id = models.TextField(primary_key=True)
    stage = models.TextField()

    class Meta:
        db_table = "question_bank"


class DimensionCategory(models.Model):
    id = models.AutoField(primary_key=True)
    code = models.TextField()
    bank = models.TextField()
    group_code = models.TextField(null=True)
    short_definition = models.TextField()
    full_definition = models.TextField()
    reference_version = models.TextField()

    class Meta:
        db_table = "dimension_category"
        unique_together = (("reference_version", "bank", "code"),)


class QuestionPair(models.Model):
    pair_id = models.TextField(primary_key=True)
    bank_version = models.ForeignKey(
        "QuestionBank", on_delete=models.PROTECT, related_name="+"
    )
    category = models.ForeignKey(
        "DimensionCategory", on_delete=models.PROTECT, related_name="+"
    )
    pair_index = models.IntegerField()
    scoring_key = models.IntegerField()

    class Meta:
        db_table = "question_pair"
        unique_together = (("bank_version", "category", "pair_index"),)


class QuestionVariant(models.Model):
    versioned_id = models.TextField(primary_key=True)
    pair = models.ForeignKey("QuestionPair", on_delete=models.PROTECT, related_name="+")
    variant_code = models.TextField()
    statement = models.TextField()

    class Meta:
        db_table = "question_variant"
        unique_together = (("pair", "variant_code"),)


class ModelVersion(models.Model):
    version_id = models.TextField(primary_key=True)
    stage = models.TextField()
    algorithm_key = models.TextField()
    reference_version = models.TextField()
    codex_version = models.TextField()

    class Meta:
        db_table = "model_version"


class Archetype(models.Model):
    id = models.AutoField(primary_key=True)
    acronym = models.TextField()
    name = models.TextField()
    description = models.TextField()
    reference_order = models.IntegerField()
    reference_version = models.TextField()

    class Meta:
        db_table = "archetype"
        unique_together = (
            ("reference_version", "reference_order"),
            ("reference_version", "acronym"),
        )


class CodexEntry(models.Model):
    id = models.AutoField(primary_key=True)
    model_version = models.ForeignKey(
        "ModelVersion", on_delete=models.PROTECT, related_name="+"
    )
    section_key = models.TextField()
    title = models.TextField()
    body = models.TextField()
    display_order = models.IntegerField()

    class Meta:
        db_table = "codex_entry"
        unique_together = (
            ("model_version", "display_order"),
            ("model_version", "section_key"),
        )


class Project(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.TextField()
    created_at = models.DateTimeField(default=timezone.now)
    completed_at = models.DateTimeField(null=True)
    status = models.TextField(default="primary_draft")
    source_project = models.ForeignKey(
        "Project", on_delete=models.DO_NOTHING, related_name="+", null=True
    )
    primary_bank_version = models.ForeignKey(
        "QuestionBank", on_delete=models.PROTECT, related_name="+"
    )
    supplementary_bank_version = models.ForeignKey(
        "QuestionBank", on_delete=models.PROTECT, related_name="+"
    )
    scoring_model_version = models.ForeignKey(
        "ModelVersion", on_delete=models.PROTECT, related_name="+"
    )
    supplementary_model_version = models.ForeignKey(
        "ModelVersion", on_delete=models.PROTECT, related_name="+"
    )

    class Meta:
        db_table = "project"


class SelectedItem(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey(
        "Project", on_delete=models.DO_NOTHING, related_name="+"
    )
    variant = models.ForeignKey(
        "QuestionVariant", on_delete=models.PROTECT, related_name="+"
    )
    stage = models.TextField()
    sequence_index = models.IntegerField()
    statement_snapshot = models.TextField()
    dimension_code = models.TextField()
    pair_id_snapshot = models.TextField()
    scoring_key = models.IntegerField()

    class Meta:
        db_table = "selected_item"
        unique_together = (
            ("project", "variant"),
            ("project", "stage", "pair_id_snapshot"),
            ("project", "stage", "sequence_index"),
        )


class Response(models.Model):
    selected_item = models.OneToOneField(
        "SelectedItem", on_delete=models.DO_NOTHING, related_name="+", primary_key=True
    )
    raw_answer = models.IntegerField()
    contribution = models.IntegerField()
    updated_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "response"


class DimensionResult(models.Model):
    id = models.AutoField(primary_key=True)
    project = models.ForeignKey(
        "Project", on_delete=models.DO_NOTHING, related_name="+"
    )
    category = models.ForeignKey(
        "DimensionCategory", on_delete=models.PROTECT, related_name="+"
    )
    total = models.IntegerField()
    metre_percentage = models.FloatField()
    rank_group = models.IntegerField()

    class Meta:
        db_table = "dimension_result"
        unique_together = (("project", "category"),)


class OverallRelationshipResult(models.Model):
    project = models.OneToOneField(
        "Project", on_delete=models.DO_NOTHING, related_name="+", primary_key=True
    )
    model_version = models.ForeignKey(
        "ModelVersion", on_delete=models.PROTECT, related_name="+"
    )
    net_total = models.IntegerField()
    verdict = models.TextField()

    class Meta:
        db_table = "overall_relationship_result"


class ProjectArchetypeResult(models.Model):
    id = models.AutoField(primary_key=True)
    project = models.ForeignKey(
        "Project", on_delete=models.DO_NOTHING, related_name="+"
    )
    archetype = models.ForeignKey(
        "Archetype", on_delete=models.PROTECT, related_name="+"
    )
    acronym = models.TextField()
    recorded_name = models.TextField()
    reference_version = models.TextField()
    reference_order = models.IntegerField()

    class Meta:
        db_table = "project_archetype_result"
        unique_together = (("project", "archetype"),)


class PolarityResult(models.Model):
    id = models.AutoField(primary_key=True)
    project = models.ForeignKey(
        "Project", on_delete=models.DO_NOTHING, related_name="+"
    )
    scope = models.TextField()
    positive_total = models.IntegerField()
    negative_total = models.IntegerField()
    eligible = models.BooleanField()
    percentage = models.FloatField(null=True)
    description = models.TextField()

    class Meta:
        db_table = "polarity_result"
        unique_together = (("project", "scope"),)


class SupplementaryResult(models.Model):
    project = models.OneToOneField(
        "Project", on_delete=models.DO_NOTHING, related_name="+", primary_key=True
    )
    model_version = models.ForeignKey(
        "ModelVersion", on_delete=models.PROTECT, related_name="+"
    )
    eligible = models.BooleanField()
    state = models.TextField()
    neutrality_score = models.IntegerField(null=True)
    disinterest_score = models.IntegerField(null=True)
    classification = models.TextField(null=True)

    class Meta:
        db_table = "supplementary_result"


class DisplayPreferences(models.Model):
    overrides = models.JSONField(default=dict)
    id = models.AutoField(primary_key=True)
    mode = models.TextField()
    light_text = models.TextField()
    light_fill = models.TextField()
    light_border = models.TextField()
    dark_text = models.TextField()
    dark_fill = models.TextField()
    dark_border = models.TextField()
    light_page = models.TextField(default="#F5F8FA")
    light_paper = models.TextField(default="#FFFFFF")
    dark_page = models.TextField(default="#121C2C")
    dark_paper = models.TextField(default="#1E293B")

    class Meta:
        db_table = "display_preferences"
