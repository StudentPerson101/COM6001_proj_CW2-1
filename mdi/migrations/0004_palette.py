from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("mdi", "0003_backgrounds")]
    # ALTER preserves SQLite's existing palette constraints and stored colours.
    operations = [
        migrations.RunSQL(
            "ALTER TABLE display_preferences ADD COLUMN overrides TEXT NOT NULL "
            "DEFAULT '{}' CHECK(json_valid(overrides))",
            state_operations=[
                migrations.AddField("displaypreferences", "overrides", models.JSONField(default=dict))
            ],
        )
    ]
