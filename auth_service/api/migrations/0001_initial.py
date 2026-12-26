from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="User",
            fields=[
                (
                    "id_user",
                    models.AutoField(
                        db_column="IdUser", primary_key=True, serialize=False
                    ),
                ),
                (
                    "user_name",
                    models.CharField(db_column="UserName", max_length=255, unique=True),
                ),
                ("password", models.CharField(db_column="Password", max_length=255)),
                (
                    "token",
                    models.CharField(blank=True, db_column="Token", max_length=255),
                ),
            ],
            options={
                "db_table": "User",
            },
        ),
    ]
