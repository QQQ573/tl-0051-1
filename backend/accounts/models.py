from django.contrib.auth.models import AbstractUser
from django.db import models


class Role(models.TextChoices):
    CENTRAL_KITCHEN = 'central_kitchen', '央厨计划'
    BRAND_PURCHASER = 'brand_purchaser', '品牌采购'
    LOGISTICS = 'logistics', '冷链物流'
    FINANCE = 'finance', '财务'


class Brand(models.Model):
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=50, unique=True)

    def __str__(self):
        return self.name


class User(AbstractUser):
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.CENTRAL_KITCHEN,
    )
    phone = models.CharField(max_length=20, blank=True)
    brand = models.ForeignKey(
        Brand,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )

    def __str__(self):
        return self.username
