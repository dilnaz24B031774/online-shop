"""Sign in / sign up with a Google account.

The browser shows Google's own button (Google Identity Services). After the customer chooses an
account, Google gives the page a signed ID token ("credential"). We check that token here with
Google's public keys and only then sign the customer in:

* the token must be signed by Google, not expired, issued for OUR client id, with a verified e-mail;
* a Google account already linked to a user signs that user in;
* otherwise a customer with the same e-mail is linked (Google has just proved the e-mail is theirs);
* otherwise a new customer account is created.
Staff accounts never sign in with Google: they keep using the password and the login protection.

Settings: GOOGLE_CLIENT_ID in .env (from Google Cloud Console). Without it the button is hidden.
"""
import re
from collections.abc import Mapping

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .models import GoogleAccount, User
from .serializers import UserSerializer

GOOGLE_ISSUERS = ("accounts.google.com", "https://accounts.google.com")


def client_ids():
    raw = getattr(settings, "GOOGLE_CLIENT_ID", "") or ""
    return [c.strip() for c in raw.split(",") if c.strip()]


def _answer(body, status=200):
    response = Response(body, status=status)
    response["Cache-Control"] = "no-store"
    return response


class GoogleTokenInvalid(Exception):
    pass


def verify_credential(credential):
    """Return the verified claims of a Google ID token or raise GoogleTokenInvalid."""
    ids = client_ids()
    if not ids or not isinstance(credential, str) or not 20 < len(credential) < 4096:
        raise GoogleTokenInvalid()
    from google.auth.transport import requests as google_requests
    from google.oauth2 import id_token
    try:
        claims = id_token.verify_oauth2_token(credential, google_requests.Request(), audience=ids,
                                              clock_skew_in_seconds=10)
    except Exception as exc:                       # bad signature, expired, wrong audience, network...
        raise GoogleTokenInvalid() from exc
    if claims.get("iss") not in GOOGLE_ISSUERS or claims.get("aud") not in ids:
        raise GoogleTokenInvalid()
    if not claims.get("sub") or not claims.get("email") or claims.get("email_verified") is not True:
        raise GoogleTokenInvalid()
    return claims


def _username_from(email):
    base = re.sub(r"[^\w.@+-]", "", email.split("@")[0])[:30] or "google"
    name, n = base, 1
    while User.objects.filter(username__iexact=name).exists():
        n += 1
        name = f"{base}{n}"
    return name


class StaffNotAllowed(Exception):
    pass


def _is_staff(user):
    return user.is_staff or user.is_superuser or user.role != "customer"


@transaction.atomic
def user_for_google(claims):
    """Find, link or create the shop user for verified Google claims. Returns (user, created)."""
    sub, email = claims["sub"], claims["email"].strip().lower()
    link = GoogleAccount.objects.select_for_update().select_related("user").filter(sub=sub).first()
    created = False
    if link:
        user = link.user
    else:
        user = User.objects.filter(email__iexact=email).order_by("id").first()
        if user is None:
            user = User(username=_username_from(email), email=email, role="customer",
                        first_name=(claims.get("given_name") or "")[:150],
                        last_name=(claims.get("family_name") or "")[:150])
            user.set_unusable_password()          # signs in with Google; "Forgot password" can add one later
            user.save()
            created = True
        if _is_staff(user):
            raise StaffNotAllowed()
        link = GoogleAccount.objects.create(user=user, sub=sub, email=email)
    if _is_staff(user):
        raise StaffNotAllowed()
    link.email, link.last_login_at = email, timezone.now()
    link.save(update_fields=("email", "last_login_at"))
    return user, created


@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
def google_config(request):
    ids = client_ids()
    return _answer({"client_id": ids[0] if ids else None})


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def google_login(request):
    from .api import _tokens
    payload = request.data if isinstance(request.data, Mapping) else {}
    if not client_ids():
        return _answer({"code": "google_disabled", "detail": "Google sign-in is not configured."}, status=503)
    try:
        claims = verify_credential(payload.get("credential"))
        user, created = user_for_google(claims)
    except GoogleTokenInvalid:
        return _answer({"code": "google_invalid", "detail": "Google sign-in failed. Please try again."}, status=401)
    except StaffNotAllowed:
        return _answer({"code": "staff_password_only",
                        "detail": "Staff accounts sign in with their password."}, status=403)
    except IntegrityError:
        return _answer({"code": "google_retry", "detail": "Please try again."}, status=409)
    if not user.is_active:
        return _answer({"code": "account_disabled", "detail": "This account is disabled."}, status=403)
    return _answer({"user": UserSerializer(user).data, "created": created, **_tokens(user)})
