from django.db import migrations, models


def add_colour(name, default):
    # SQLite table rebuilds can drop the original palette constraints.
    pattern = "#" + "[0-9A-Fa-f]" * 6
    return migrations.RunSQL(
        f"ALTER TABLE display_preferences ADD COLUMN {name} TEXT NOT NULL "
        f"DEFAULT '{default}' CHECK ({name} GLOB '{pattern}')",
        state_operations=[
            migrations.AddField("displaypreferences", name, models.TextField(default=default))
        ],
    )


class Migration(migrations.Migration):
    dependencies = [("mdi", "0002_reference")]
    operations = [
        add_colour("light_page", "#F5F8FA"),
        add_colour("light_paper", "#FFFFFF"),
        add_colour("dark_page", "#121C2C"),
        add_colour("dark_paper", "#1E293B"),
    ]
