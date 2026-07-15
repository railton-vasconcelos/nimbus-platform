from django.apps import AppConfig


class CoreConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'core'

    def ready(self):
        from django.db.backends.signals import connection_created
        connection_created.connect(self._optimize_sqlite)

    @staticmethod
    def _optimize_sqlite(sender, connection, **kwargs):
        """Aplica PRAGMAs de performance no SQLite em cada nova conexão."""
        if connection.vendor == 'sqlite':
            cursor = connection.cursor()
            cursor.execute("PRAGMA journal_mode=WAL;")
            cursor.execute("PRAGMA synchronous=NORMAL;")
            cursor.execute("PRAGMA busy_timeout=30000;")
            cursor.execute("PRAGMA cache_size=-64000;")  # 64MB
            cursor.execute("PRAGMA temp_store=MEMORY;")
