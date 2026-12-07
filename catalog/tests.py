from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APITestCase

from .models import Category, Machine, MachineStatus, Manufacturer, TechnicalCharacteristic


class PublicCatalogTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.category = Category.objects.create(name="Тракторы")
        other_category = Category.objects.create(name="Комбайны")
        cls.manufacturer = Manufacturer.objects.create(name="АгроВектор")
        other_manufacturer = Manufacturer.objects.create(name="ПолеМаш")
        owner = get_user_model().objects.create_user(username="catalog_owner")

        cls.published = Machine.objects.create(
            model_name="Заря Т-120",
            category=cls.category,
            manufacturer=cls.manufacturer,
            owner=owner,
            status=MachineStatus.PUBLISHED,
        )
        cls.draft = Machine.objects.create(
            model_name="Заря черновик",
            category=cls.category,
            manufacturer=cls.manufacturer,
            owner=owner,
        )
        TechnicalCharacteristic.objects.create(
            machine=cls.published, name="Мощность двигателя", value="120", unit="л. с."
        )
        Machine.objects.bulk_create(
            Machine(
                model_name=name,
                category=category,
                manufacturer=manufacturer,
                owner=owner,
                status=MachineStatus.PUBLISHED,
            )
            for name, category, manufacturer in (
                ("Заря Т-90", cls.category, other_manufacturer),
                ("Заря К-250", other_category, cls.manufacturer),
                ("Искра Т-80", cls.category, cls.manufacturer),
            )
        )

    def test_search_matches_cyrillic_in_mixed_case(self):
        response = self.client.get(reverse("machine-list"), {"search": "зАрЯ"})

        self.assertEqual(response.status_code, 200)
        self.assertCountEqual(
            [machine["model_name"] for machine in response.json()],
            ["Заря Т-120", "Заря Т-90", "Заря К-250"],
        )

    def test_search_and_both_filters_apply_together(self):
        response = self.client.get(
            reverse("machine-list"),
            {
                "search": "заря",
                "category": self.category.pk,
                "manufacturer": self.manufacturer.pk,
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual([machine["id"] for machine in response.json()], [self.published.pk])

    def test_published_detail_includes_characteristics_and_draft_returns_404(self):
        published = self.client.get(reverse("machine-detail", args=[self.published.pk]))
        draft = self.client.get(reverse("machine-detail", args=[self.draft.pk]))

        self.assertEqual(published.status_code, 200)
        self.assertEqual(
            published.json()["characteristics"],
            [{"name": "Мощность двигателя", "value": "120", "unit": "л. с."}],
        )
        self.assertEqual(draft.status_code, 404)

    def test_invalid_filter_returns_bad_request(self):
        for value in ("", "abc", "-1", str(2**63)):
            with self.subTest(value=value):
                response = self.client.get(reverse("machine-list"), {"category": value})
                self.assertEqual(response.status_code, 400)
                self.assertIn("category", response.json())
