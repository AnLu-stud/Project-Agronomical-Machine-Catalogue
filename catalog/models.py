from django.conf import settings
from django.db import models


class Manufacturer(models.Model):
    name = models.CharField(max_length=150, unique=True)

    def __str__(self):
        return self.name


class Category(models.Model):
    name = models.CharField(max_length=150, unique=True)

    def __str__(self):
        return self.name


class MachineStatus(models.TextChoices):
    DRAFT = "draft", "Черновик"
    PUBLISHED = "published", "Опубликована"


class Machine(models.Model):
    manufacturer = models.ForeignKey(
        Manufacturer, on_delete=models.PROTECT, related_name="machines"
    )
    category = models.ForeignKey(
        Category, on_delete=models.PROTECT, related_name="machines"
    )
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="owned_machines",
    )
    model_name = models.CharField(max_length=150)
    status = models.CharField(
        max_length=20, choices=MachineStatus, default=MachineStatus.DRAFT
    )

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(status__in=MachineStatus.values),
                name="catalog_machine_status_valid",
            )
        ]

    def __str__(self):
        return self.model_name


class TechnicalCharacteristic(models.Model):
    machine = models.ForeignKey(
        Machine, on_delete=models.CASCADE, related_name="characteristics"
    )
    name = models.CharField(max_length=150)
    value = models.CharField(max_length=255)
    unit = models.CharField(max_length=50, blank=True)

    def __str__(self):
        return f"{self.name}: {self.value} {self.unit}".rstrip()
