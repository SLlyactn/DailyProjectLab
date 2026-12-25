from django.db import models


class Carrier(models.Model):
    name = models.CharField(max_length=40)


class Order(models.Model):
    number = models.CharField(max_length=16, unique=True)
    carrier = models.ForeignKey(Carrier, on_delete=models.PROTECT)
