"""Sign in with Google: token checks, linking, new accounts, staff kept on passwords."""
from unittest import mock

from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from .models import GoogleAccount, User

CLIENT = "123-test.apps.googleusercontent.com"
VERIFY = "google.oauth2.id_token.verify_oauth2_token"


def claims(**changes):
    base = {"iss": "https://accounts.google.com", "aud": CLIENT, "sub": "google-sub-1",
            "email": "Aigerim@Gmail.com", "email_verified": True, "given_name": "Aigerim", "family_name": "K"}
    base.update(changes)
    return base


@override_settings(GOOGLE_CLIENT_ID=CLIENT)
class GoogleLoginTests(TestCase):
    def setUp(self):
        self.api = APIClient()

    def login(self, token_claims=None, credential="x" * 200, error=None):
        with mock.patch(VERIFY, side_effect=error, return_value=token_claims or claims()) as verify:
            response = self.api.post("/api/auth/google/", {"credential": credential}, format="json")
        return response, verify

    def test_config_shows_the_client_id(self):
        self.assertEqual(self.api.get("/api/auth/google/config/").json(), {"client_id": CLIENT})
        with override_settings(GOOGLE_CLIENT_ID=""):
            self.assertEqual(self.api.get("/api/auth/google/config/").json(), {"client_id": None})

    def test_first_sign_in_creates_a_customer(self):
        response, verify = self.login()
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data["created"])
        self.assertTrue(data["access"] and data["refresh"])
        user = User.objects.get(email="aigerim@gmail.com")
        self.assertEqual((user.username, user.first_name, user.role), ("aigerim", "Aigerim", "customer"))
        self.assertFalse(user.has_usable_password())
        self.assertEqual(verify.call_args.kwargs["audience"], [CLIENT])        # checked for OUR app
        me = APIClient()
        me.credentials(HTTP_AUTHORIZATION=f"Bearer {data['access']}")
        self.assertEqual(me.get("/api/me/").json()["username"], "aigerim")

    def test_second_sign_in_uses_the_same_account_even_if_the_email_changed(self):
        self.login()
        response, _ = self.login(claims(email="new@gmail.com"))
        self.assertFalse(response.json()["created"])
        self.assertEqual(User.objects.count(), 1)
        self.assertEqual(GoogleAccount.objects.get().email, "new@gmail.com")

    def test_existing_customer_with_that_email_is_linked(self):
        old = User.objects.create_user("aika", "aigerim@gmail.com", "Shop2026!")
        response, _ = self.login()
        self.assertEqual(response.json()["user"]["username"], "aika")
        self.assertEqual(GoogleAccount.objects.get().user, old)
        self.assertTrue(User.objects.get(pk=old.pk).check_password("Shop2026!"))   # password still works

    def test_username_clash_gets_a_number(self):
        User.objects.create_user("aigerim", "other@example.com", "Shop2026!")
        response, _ = self.login()
        self.assertEqual(response.json()["user"]["username"], "aigerim2")

    def test_rejected_tokens(self):
        for bad in (claims(email_verified=False), claims(aud="someone-else"), claims(iss="evil.example"),
                    claims(email="")):
            with self.subTest(bad=bad):
                self.assertEqual(self.login(bad)[0].status_code, 401)
        self.assertEqual(self.login(error=ValueError("bad signature"))[0].status_code, 401)
        self.assertEqual(self.login(credential="short")[0].status_code, 401)
        self.assertFalse(User.objects.exists())

    def test_staff_must_use_the_password(self):
        User.objects.create_user("manager", "aigerim@gmail.com", "Shop2026!", role="manager", is_staff=True)
        response, _ = self.login()
        self.assertEqual((response.status_code, response.json()["code"]), (403, "staff_password_only"))
        self.assertFalse(GoogleAccount.objects.exists())

    def test_disabled_account(self):
        User.objects.create_user("aika", "aigerim@gmail.com", "Shop2026!", is_active=False)
        self.assertEqual(self.login()[0].status_code, 403)

    @override_settings(GOOGLE_CLIENT_ID="")
    def test_not_configured(self):
        self.assertEqual(self.login()[0].status_code, 503)
