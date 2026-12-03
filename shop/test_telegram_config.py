"""The forgot-password page asks whether Telegram recovery is switched on before offering it."""
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

TOKEN = "123456789:" + "A" * 35


class TelegramRecoveryConfigTests(TestCase):
    @override_settings(TELEGRAM_BOT_TOKEN="", TELEGRAM_BOT_USERNAME="")
    def test_off_without_a_bot(self):
        data = APIClient().get("/api/auth/telegram/config/").json()
        self.assertEqual(data, {"configured": False, "bot_username": None})

    @override_settings(TELEGRAM_BOT_TOKEN=TOKEN, TELEGRAM_BOT_USERNAME="sauda_recovery_bot")
    def test_on_with_a_bot_and_never_shows_the_token(self):
        response = APIClient().get("/api/auth/telegram/config/")
        self.assertEqual(response.json(), {"configured": True, "bot_username": "sauda_recovery_bot"})
        self.assertNotIn(TOKEN, response.content.decode())
        self.assertEqual(response["Cache-Control"], "no-store")
