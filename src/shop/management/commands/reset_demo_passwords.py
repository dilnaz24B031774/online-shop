"""
Give the demo accounts from README the documented password again (Shop2026!).

    python manage.py reset_demo_passwords

Use it when a teammate's local database has other passwords for admin / manager, so everybody
can sign in the same way. Only for development: it refuses to run when DEBUG is off.
"""
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from shop.models import User
from shop.roles import sync_role_access
from .seed_shop import PASSWORD, USERS


class Command(BaseCommand):
    help = "Reset the demo accounts (admin, manager, customers) to the README password"

    def add_arguments(self, parser):
        parser.add_argument("--force", action="store_true", help="Run even with DEBUG off (never on a real shop).")

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEBUG and not options["force"]:
            raise CommandError("DEBUG is off: this looks like a real shop. Demo passwords are not reset.")
        rows = []
        for username, _email, role, *_ in USERS:
            user = User.objects.filter(username=username).first()
            if user is None:
                rows.append((username, role, "not in this database (run seed_shop)"))
                continue
            user.set_password(PASSWORD)
            user.is_active = True
            if role in ("admin", "manager"):
                user.role = role
                user.is_staff = True
                user.is_superuser = role == "admin"
            user.save()
            if role == "manager":
                sync_role_access(user)
            rows.append((username, role, "password reset"))
        for username, role, state in rows:
            self.stdout.write(f"  {username:<10} {role:<9} {state}")
        self.stdout.write(self.style.SUCCESS(f"Demo password: {PASSWORD}  (staff panel: http://127.0.0.1:8000/staff/)"))
