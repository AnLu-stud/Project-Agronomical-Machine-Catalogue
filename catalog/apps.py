from django.apps import AppConfig
from django.db.backends.signals import connection_created


def register_sqlite_casefold(sender, connection, **kwargs):
    if connection.vendor == "sqlite":
        # SQLite's built-in case conversion covers ASCII only.
        connection.connection.create_function(
            "catalog_casefold", 1, str.casefold, deterministic=True
        )


class CatalogConfig(AppConfig):
    name = "catalog"

    def ready(self):
        connection_created.connect(register_sqlite_casefold)
