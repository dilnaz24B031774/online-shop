"""
Draws the ER diagram straight from the Django models, so it always matches the real tables.

    python manage.py db_docs            -> docs/erd.png (needs Mermaid CLI: npm i -g @mermaid-js/mermaid-cli)
    python manage.py db_docs --mermaid  -> prints the Mermaid source instead
"""
import shutil
import subprocess
import tempfile
from pathlib import Path

from django.apps import apps
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import models

TYPES = {
    "AutoField": "int", "BigAutoField": "bigint", "BigIntegerField": "bigint", "IntegerField": "int",
    "PositiveIntegerField": "int", "PositiveSmallIntegerField": "smallint", "SmallIntegerField": "smallint",
    "CharField": "varchar", "EmailField": "varchar", "URLField": "varchar", "SlugField": "varchar",
    "TextField": "text", "BooleanField": "boolean", "DecimalField": "numeric", "DateTimeField": "timestamptz",
    "DateField": "date", "FloatField": "float", "FileField": "varchar", "JSONField": "jsonb",
}


def sql_type(field):
    if field.is_relation:
        return "bigint"
    t = TYPES.get(field.get_internal_type(), field.get_internal_type().lower())
    if t == "varchar" and getattr(field, "max_length", None):
        return f"varchar({field.max_length})"
    if t == "numeric":
        return f"numeric({field.max_digits},{field.decimal_places})"
    return t


def mermaid():
    shop = list(apps.get_app_config("shop").get_models())
    tables = {m: m._meta.db_table.upper() for m in shop}
    lines, rels = ["erDiagram"], []
    for model, table in tables.items():
        lines.append(f"    {table} {{")
        for f in model._meta.fields:
            key = "PK" if f.primary_key else "FK" if f.is_relation else "UK" if f.unique else ""
            lines.append(f"        {sql_type(f)} {f.column}" + (f" {key}" if key else ""))
            if f.is_relation and f.related_model in tables:
                left = "|o" if f.null else "||"
                right = "o|" if isinstance(f, models.OneToOneField) else "o{"
                rels.append(f'    {tables[f.related_model]} {left}--{right} {table} : "{f.name}"')
        lines.append("    }")
    return "\n".join(lines[:1] + rels + lines[1:]) + "\n"


class Command(BaseCommand):
    help = "Draw docs/erd.png from the models"

    def add_arguments(self, parser):
        parser.add_argument("--mermaid", action="store_true", help="print the Mermaid source")

    def handle(self, *args, **opts):
        source = mermaid()
        if opts["mermaid"]:
            self.stdout.write(source)
            return
        mmdc = shutil.which("mmdc")
        if not mmdc:
            raise CommandError("Mermaid CLI (mmdc) not found. Install it or use --mermaid and mermaid.live.")
        out = Path(settings.BASE_DIR).parent / "docs" / "erd.png"
        out.parent.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "erd.mmd"
            src.write_text(source, encoding="utf-8")
            subprocess.run([mmdc, "-i", str(src), "-o", str(out), "-w", "3200", "-s", "2", "-b", "white"], check=True)
        self.stdout.write(self.style.SUCCESS(f"ER diagram saved: {out}"))
