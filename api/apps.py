from django.apps import AppConfig

class ApiConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'api'

    def ready(self):
        import api.signals
        import sys
        # Avoid running migrations twice in reloader
        if 'runserver' in sys.argv and not any(arg.startswith('--noreload') for arg in sys.argv) and sys.argv.count('runserver') > 1:
            return
        try:
            from django.core.management import call_command
            call_command('makemigrations', 'api', interactive=False)
            call_command('migrate', interactive=False)
            print("=== Programmatic database migrations completed successfully! ===")
        except Exception as e:
            print("Auto-migration skipped or failed:", e)
