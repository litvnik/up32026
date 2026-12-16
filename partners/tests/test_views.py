"""Тесты представлений: список, поиск, карточка, история, экспорт, калькулятор."""

from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from partners.models import Partner, Sale
from partners.tests.utils import add_sales, create_partner, create_reference_data


class PartnerViewsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.refs = create_reference_data()
        cls.dealer = cls.refs["dealer"]
        cls.distributor = cls.refs["distributor"]
        cls.product = cls.refs["product"]

        cls.big = create_partner(
            name="ООО «Световой дом»",
            partner_type=cls.dealer,
            director="Смирнов Алексей Викторович",
            rating=87,
            inn="7701234567",
        )
        add_sales(cls.big, cls.product, [200_000, 212_000])

        cls.small = create_partner(
            name="ООО «Мастер Света»",
            partner_type=cls.distributor,
            director="Соколова Анна Игоревна",
            rating=68,
            email="hello@mastersveta.ru",
        )
        add_sales(cls.small, cls.product, [9_870])

        cls.empty = create_partner(
            name="ООО «Новый Горизонт»",
            partner_type=cls.dealer,
            director="Ершов Кирилл Максимович",
            rating=30,
            email="new@gorizont.ru",
        )

    # ------------------------------------------------------------------
    # Список и поиск
    # ------------------------------------------------------------------
    def test_list_shows_partners_and_discount(self):
        response = self.client.get(reverse("partners:list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "ООО «Световой дом»")
        self.assertContains(response, "ООО «Мастер Света»")
        self.assertContains(response, "15%")
        self.assertContains(response, "0%")

    def test_search_by_name(self):
        response = self.client.get(reverse("partners:list"), {"q": "Световой"})
        self.assertContains(response, "ООО «Световой дом»")
        self.assertNotContains(response, "ООО «Мастер Света»")

    def test_search_by_director(self):
        response = self.client.get(reverse("partners:list"), {"q": "Соколова"})
        self.assertContains(response, "ООО «Мастер Света»")
        self.assertNotContains(response, "ООО «Световой дом»")

    def test_filter_by_type(self):
        response = self.client.get(
            reverse("partners:list"), {"type": self.distributor.pk}
        )
        self.assertContains(response, "ООО «Мастер Света»")
        self.assertNotContains(response, "ООО «Световой дом»")

    def test_empty_search_message(self):
        response = self.client.get(reverse("partners:list"), {"q": "несуществующий"})
        self.assertContains(response, "Партнёры по заданным критериям не найдены")

    def test_ajax_returns_partial(self):
        response = self.client.get(
            reverse("partners:list"),
            {"q": "Световой"},
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(response.status_code, 200)
        body = response.content.decode()
        self.assertNotIn("<html", body)
        self.assertIn("partner-card", body)
        self.assertIn("ООО «Световой дом»", body)

    # ------------------------------------------------------------------
    # Добавление и редактирование
    # ------------------------------------------------------------------
    def _valid_payload(self, **overrides):
        payload = {
            "name": "ООО «Тестовый свет»",
            "partner_type": self.dealer.pk,
            "rating": "42",
            "legal_address": "г. Томск, ул. Мира, д. 5",
            "director_full_name": "Петров Пётр Петрович",
            "phone": "+7 (382) 222-33-44",
            "email": "test@svet.ru",
            "inn": "7012345678",
        }
        payload.update(overrides)
        return payload

    def test_create_partner(self):
        response = self.client.post(
            reverse("partners:create"), self._valid_payload(), follow=True
        )
        self.assertRedirects(response, reverse("partners:list"))
        self.assertTrue(Partner.objects.filter(name="ООО «Тестовый свет»").exists())
        self.assertContains(response, "успешно добавлен")

    def test_create_invalid_rating(self):
        response = self.client.post(
            reverse("partners:create"), self._valid_payload(rating="-5")
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Рейтинг не может быть отрицательным")
        self.assertFalse(Partner.objects.filter(name="ООО «Тестовый свет»").exists())

    def test_create_invalid_phone(self):
        response = self.client.post(
            reverse("partners:create"), self._valid_payload(phone="позвонить")
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Телефон может содержать только цифры")

    def test_create_invalid_email(self):
        response = self.client.post(
            reverse("partners:create"), self._valid_payload(email="bad-email")
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Email должен быть в формате")

    def test_create_empty_name(self):
        response = self.client.post(
            reverse("partners:create"), self._valid_payload(name="")
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Укажите наименование партнёра")

    def test_edit_form_is_prefilled(self):
        response = self.client.get(reverse("partners:edit", args=[self.big.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "ООО «Световой дом»")
        self.assertContains(response, "Смирнов Алексей Викторович")
        self.assertContains(response, "7701234567")

    def test_edit_partner(self):
        response = self.client.post(
            reverse("partners:edit", args=[self.small.pk]),
            self._valid_payload(name="ООО «Мастер Света»", rating="75"),
            follow=True,
        )
        self.assertRedirects(response, reverse("partners:list"))
        self.small.refresh_from_db()
        self.assertEqual(self.small.rating, 75)
        self.assertContains(response, "успешно обновлены")

    def test_edit_unknown_partner_returns_404(self):
        response = self.client.get(reverse("partners:edit", args=[9999]))
        self.assertEqual(response.status_code, 404)

    # ------------------------------------------------------------------
    # История продаж
    # ------------------------------------------------------------------
    def test_sales_history(self):
        response = self.client.get(reverse("partners:sales", args=[self.big.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Орион 36")
        self.assertContains(response, "200")  # количество
        self.assertContains(response, "412")  # 412 000 ед. в сводке (с пробелом)
        self.assertContains(response, "Назад к списку")

    def test_sales_history_empty(self):
        response = self.client.get(reverse("partners:sales", args=[self.empty.pk]))
        self.assertContains(response, "Продаж пока нет")

    # ------------------------------------------------------------------
    # Экспорт
    # ------------------------------------------------------------------
    def test_export_partners_csv(self):
        response = self.client.get(reverse("partners:export"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("text/csv", response["Content-Type"])
        self.assertIn("attachment", response["Content-Disposition"])
        body = response.content.decode("utf-8")
        self.assertTrue(body.startswith("\ufeff"))
        self.assertIn("Тип партнёра", body)
        self.assertIn("ООО «Световой дом»", body)
        self.assertIn("15", body)

    def test_export_respects_filter(self):
        response = self.client.get(
            reverse("partners:export"), {"type": self.distributor.pk}
        )
        body = response.content.decode("utf-8")
        self.assertIn("ООО «Мастер Света»", body)
        self.assertNotIn("ООО «Световой дом»", body)

    def test_export_sales_csv(self):
        response = self.client.get(
            reverse("partners:sales_export", args=[self.big.pk])
        )
        self.assertEqual(response.status_code, 200)
        body = response.content.decode("utf-8")
        self.assertIn("Продукция", body)
        self.assertIn("Орион 36", body)


class CalculatorViewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.refs = create_reference_data()

    def test_get_page(self):
        response = self.client.get(reverse("partners:calculator"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Потребность в материале")
        self.assertContains(response, "Типы продукции")

    def test_valid_calculation(self):
        response = self.client.post(
            reverse("partners:calculator"),
            {
                "product_type": self.refs["product_type"].pk,
                "material_type": self.refs["material_type"].pk,
                "quantity": 100,
                "first_param": "1.5",
                "second_param": "0.8",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "143")
        self.assertContains(response, "с учетом 3% брака")

    def test_invalid_form_data(self):
        response = self.client.post(
            reverse("partners:calculator"),
            {
                "product_type": self.refs["product_type"].pk,
                "material_type": self.refs["material_type"].pk,
                "quantity": 0,
                "first_param": "-1",
                "second_param": "0",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Проверьте параметры расчёта")
        self.assertNotContains(response, "Результат расчёта")

    def test_unknown_type_is_rejected(self):
        response = self.client.post(
            reverse("partners:calculator"),
            {
                "product_type": 999,
                "material_type": self.refs["material_type"].pk,
                "quantity": 10,
                "first_param": "1",
                "second_param": "1",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Проверьте параметры расчёта")
