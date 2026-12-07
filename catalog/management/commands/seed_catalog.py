from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from catalog.models import (
    Category,
    Machine,
    MachineStatus,
    Manufacturer,
    TechnicalCharacteristic,
)


DEMO_USERNAME = "catalog_demo_owner"
DEMO_MACHINES = (
    (
        "Заря Т-120",
        "АгроВектор",
        "Тракторы",
        MachineStatus.PUBLISHED,
        (
            ("Мощность двигателя", "120", "л. с."),
            ("Привод", "4×4", ""),
        ),
    ),
    (
        "Заря Т-90",
        "АгроВектор",
        "Тракторы",
        MachineStatus.PUBLISHED,
        (("Мощность двигателя", "90", "л. с."),),
    ),
    (
        "Нива К-250",
        "ПолеМаш",
        "Комбайны",
        MachineStatus.PUBLISHED,
        (("Объём бункера", "6500", "л"),),
    ),
    (
        "Искра К-180",
        "ПолеМаш",
        "Комбайны",
        MachineStatus.DRAFT,
        (("Объём бункера", "4800", "л"),),
    ),
)


class Command(BaseCommand):
    help = "Загружает синтетические карточки и справочники каталога."

    def handle(self, *args, **options):
        created_machines = 0
        with transaction.atomic():
            owner, _ = get_user_model().objects.get_or_create(
                username=DEMO_USERNAME,
                defaults={"is_active": False, "password": make_password(None)},
            )
            if owner.is_active or owner.has_usable_password():
                raise CommandError(
                    f"Имя {DEMO_USERNAME} уже занято учётной записью для входа."
                )

            for (
                model_name,
                manufacturer_name,
                category_name,
                status,
                characteristics,
            ) in DEMO_MACHINES:
                manufacturer, _ = Manufacturer.objects.get_or_create(
                    name=manufacturer_name
                )
                category, _ = Category.objects.get_or_create(name=category_name)
                machine, created = Machine.objects.get_or_create(
                    owner=owner,
                    model_name=model_name,
                    defaults={
                        "manufacturer": manufacturer,
                        "category": category,
                        "status": status,
                    },
                )
                created_machines += created
                for name, value, unit in characteristics:
                    TechnicalCharacteristic.objects.get_or_create(
                        machine=machine, name=name, defaults={"value": value, "unit": unit}
                    )

        self.stdout.write(self.style.SUCCESS(f"Добавлено карточек: {created_machines}."))
