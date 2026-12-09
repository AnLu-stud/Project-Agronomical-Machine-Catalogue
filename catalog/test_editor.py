from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import override_settings
from django.urls import reverse
from rest_framework.test import APIClient, APITestCase

from .editor_views import EDITOR_GROUP
from .models import Category, Machine, MachineStatus, Manufacturer


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class EditorTests(APITestCase):
    password = "editor-test-password"

    @classmethod
    def setUpTestData(cls):
        user_model = get_user_model()
        cls.editor = user_model.objects.create_user(username="editor", password=cls.password)
        cls.other_editor = user_model.objects.create_user(username="other", password=cls.password)
        cls.visitor = user_model.objects.create_user(username="visitor", password=cls.password)
        group = Group.objects.create(name=EDITOR_GROUP)
        cls.editor.groups.add(group)
        cls.other_editor.groups.add(group)
        cls.category = Category.objects.create(name="Тракторы")
        cls.manufacturer = Manufacturer.objects.create(name="АгроВектор")
        cls.own_draft = cls.make_machine(cls.editor)
        cls.other_draft = cls.make_machine(cls.other_editor)
        cls.published = cls.make_machine(cls.editor, MachineStatus.PUBLISHED)

    @classmethod
    def make_machine(cls, owner, status=MachineStatus.DRAFT):
        return Machine.objects.create(
            model_name="Заря Т-120",
            category=cls.category,
            manufacturer=cls.manufacturer,
            owner=owner,
            status=status,
        )

    def payload(self):
        return {
            "model_name": "Новая модель",
            "category": self.category.id,
            "manufacturer": self.manufacturer.id,
            "characteristics": [{"name": "Мощность двигателя", "value": "120", "unit": "л. с."}],
        }

    def sign_in(self):
        self.client = APIClient(enforce_csrf_checks=True)
        session_url = reverse("editor-session")
        token = self.client.get(session_url).json()["csrfToken"]
        response = self.client.post(
            session_url,
            {"username": self.editor.username, "password": self.password},
            format="json", HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["username"], self.editor.username)
        self.assertIn("no-store", response.headers["Cache-Control"])
        return {"HTTP_X_CSRFTOKEN": response.json()["csrfToken"]}

    def test_login_and_draft_writes_require_csrf_and_logout_ends_session(self):
        session_url = reverse("editor-session")
        draft_list = reverse("draft-list")
        self.client = APIClient(enforce_csrf_checks=True)
        credentials = {"username": self.editor.username, "password": self.password}
        self.assertEqual(self.client.get(draft_list).status_code, 403)
        self.assertEqual(self.client.post(session_url, credentials, format="json").status_code, 403)
        csrf = self.sign_in()
        self.assertEqual(self.client.get(session_url).json()["username"], self.editor.username)
        self.assertEqual(self.client.post(draft_list, self.payload(), format="json").status_code, 403)
        self.assertEqual(self.client.delete(session_url).status_code, 403)
        self.assertEqual(self.client.delete(session_url, **csrf).status_code, 204)
        self.assertIsNone(self.client.get(session_url).json()["username"])
        self.assertEqual(self.client.get(draft_list).status_code, 403)

    def test_user_without_editor_role_has_no_editor_access(self):
        self.client = APIClient(enforce_csrf_checks=True)
        session_url = reverse("editor-session")
        token = self.client.get(session_url).json()["csrfToken"]
        response = self.client.post(
            session_url,
            {"username": self.visitor.username, "password": self.password},
            format="json", HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(response.status_code, 400)
        self.client.force_login(self.visitor)
        self.assertIsNone(self.client.get(session_url).json()["username"])
        self.assertEqual(self.client.get(reverse("draft-list")).status_code, 403)

    def test_only_own_drafts_can_be_read_updated_or_deleted(self):
        csrf = self.sign_in()
        response = self.client.get(reverse("draft-list"))
        self.assertEqual([draft["id"] for draft in response.json()], [self.own_draft.id])
        self.assertIn("no-store", response.headers["Cache-Control"])
        for machine in (self.other_draft, self.published):
            with self.subTest(machine=machine.id):
                url = reverse("draft-detail", args=[machine.id])
                self.assertEqual(self.client.get(url).status_code, 404)
                self.assertEqual(
                    self.client.put(url, self.payload(), format="json", **csrf).status_code, 404
                )
                self.assertEqual(self.client.delete(url, **csrf).status_code, 404)
                machine.refresh_from_db()
                self.assertEqual(machine.model_name, "Заря Т-120")

    def test_draft_lifecycle_validates_characteristics_and_keeps_card_private(self):
        csrf = self.sign_in()
        payload = self.payload()
        response = self.client.post(
            reverse("draft-list"),
            {**payload, "owner": self.other_editor.id, "status": MachineStatus.PUBLISHED},
            format="json", **csrf,
        )
        self.assertEqual(response.status_code, 201)
        draft = Machine.objects.get(pk=response.json()["id"])
        self.assertEqual(draft.owner, self.editor)
        self.assertEqual(draft.status, MachineStatus.DRAFT)
        self.assertEqual(
            self.client.get(reverse("machine-detail", args=[draft.id])).status_code, 404
        )
        self.assertEqual(
            [machine["id"] for machine in self.client.get(reverse("machine-list")).json()],
            [self.published.id],
        )

        url = reverse("draft-detail", args=[draft.id])
        invalid = {**payload, "model_name": "Ошибка", "characteristics": [{"name": "Мощность"}]}
        self.assertEqual(self.client.put(url, invalid, format="json", **csrf).status_code, 400)
        self.assertEqual(self.client.get(url).json(), {"id": draft.id, **payload})

        updated = {**payload, "model_name": "Новая модель Т-120", "characteristics": []}
        self.assertEqual(self.client.put(url, updated, format="json", **csrf).status_code, 200)
        self.assertEqual(self.client.get(url).json(), {"id": draft.id, **updated})
        self.assertEqual(self.client.delete(url, **csrf).status_code, 204)
        self.assertEqual(self.client.get(url).status_code, 404)
