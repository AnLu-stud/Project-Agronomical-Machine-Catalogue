import re

from django.apps import AppConfig
from django.db.backends.signals import connection_created


def horsepower_value(value, unit):
    normalized_unit = "".join(unit.casefold().split()).replace(".", "")
    value = value.strip()
    if normalized_unit == "лс" and re.fullmatch(r"[0-9]+(?:[.,][0-9]+)?", value):
        return float(value.replace(",", "."))
    return None


def register_sqlite_catalog_functions(sender, connection, **kwargs):
    if connection.vendor == "sqlite":
        # SQLite's built-in case conversion covers ASCII only.
        connection.connection.create_function(
            "catalog_casefold", 1, str.casefold, deterministic=True
        )
        connection.connection.create_function(
            "catalog_horsepower", 2, horsepower_value, deterministic=True
        )


class CatalogConfig(AppConfig):
    name = "catalog"

    def ready(self):
        connection_created.connect(register_sqlite_catalog_functions)
