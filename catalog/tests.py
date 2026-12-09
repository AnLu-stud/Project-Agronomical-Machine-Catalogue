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

    def test_power_and_drive_apply_to_published_catalog(self):
        other = Machine.objects.get(model_name="Заря Т-90")
        TechnicalCharacteristic.objects.bulk_create(
            [
                TechnicalCharacteristic(machine=self.published, name="Привод", value=" 4×4 "),
                TechnicalCharacteristic(machine=other, name="Привод", value="4×4"),
                TechnicalCharacteristic(
                    machine=other, name="Мощность двигателя", value="не указана", unit="л. с."
                ),
                TechnicalCharacteristic(
                    machine=other, name="Мощность двигателя", value="150", unit="кВт"
                ),
                TechnicalCharacteristic(machine=self.draft, name="Привод", value="6×6"),
                TechnicalCharacteristic(
                    machine=self.draft, name="Мощность двигателя", value="120", unit="л. с."
                ),
            ]
        )
        response = self.client.get(
            reverse("machine-list"), {"min_power": "100", "max_power": "120", "drive": "4×4"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual([machine["id"] for machine in response.json()], [self.published.pk])
        options = self.client.get(reverse("machine-filters"))
        self.assertEqual(options.json(), {"drives": ["4×4"]})

    def test_power_range_requires_one_numeric_characteristic_inside_both_limits(self):
        TechnicalCharacteristic.objects.create(
            machine=self.published, name="МОЩНОСТЬ ДВИГАТЕЛЯ", value="80,5", unit="Л.С."
        )
        route = reverse("machine-list")
        matching = self.client.get(route, {"max_power": "80.50"})
        self.assertEqual([machine["id"] for machine in matching.json()], [self.published.pk])
        between = self.client.get(route, {"min_power": "90", "max_power": "110"})
        self.assertEqual(between.json(), [])
        reversed_limits = self.client.get(route, {"min_power": "110", "max_power": "90"})
        self.assertEqual(reversed_limits.status_code, 400)
        self.assertIn("max_power", reversed_limits.json())

    def test_list_summary_is_optional_and_supports_cards_without_characteristics(self):
        route = reverse("machine-list")
        existing = self.client.get(route, {"search": "Т-120"}).json()[0]
        self.assertNotIn("primary_characteristic", existing)

        with_summary = self.client.get(route, {"summary": "true"}).json()
        by_name = {machine["model_name"]: machine for machine in with_summary}
        self.assertEqual(
            by_name["Заря Т-120"]["primary_characteristic"],
            {"name": "Мощность двигателя", "value": "120", "unit": "л. с."},
        )
        self.assertIsNone(by_name["Заря Т-90"]["primary_characteristic"])
