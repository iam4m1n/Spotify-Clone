from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="PlayEvent",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("song_id", models.IntegerField()),
                ("user_id", models.IntegerField(blank=True, null=True)),
                ("played_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={"ordering": ["-played_at"]},
        ),
    ]
