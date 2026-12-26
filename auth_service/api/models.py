from django.db import models


class User(models.Model):
    id_user = models.AutoField(primary_key=True, db_column="IdUser")
    user_name = models.CharField(max_length=255, unique=True, db_column="UserName")
    password = models.CharField(max_length=255, db_column="Password")
    token = models.CharField(max_length=255, blank=True, db_column="Token")

    class Meta:
        db_table = "User"
