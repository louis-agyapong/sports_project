import contextlib

from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class UsersConfig(AppConfig):
    name = "sports_project.users"
    verbose_name = _("Users")

    def ready(self):
        with contextlib.suppress(ImportError):
            import sports_project.users.signals  # noqa: F401, PLC0415

        # Hide unwanted models from admin
        self._unregister_admin_models()

    def _unregister_admin_models(self):
        """Unregister third-party models from Django admin."""
        from django.contrib import admin  # noqa: PLC0415

        # Unregister allauth account models
        with contextlib.suppress(ImportError, admin.sites.NotRegistered):
            from allauth.account.models import EmailAddress  # noqa: PLC0415
            from allauth.account.models import EmailConfirmation  # noqa: PLC0415

            admin.site.unregister(EmailAddress)
            admin.site.unregister(EmailConfirmation)

        # Unregister allauth socialaccount models
        with contextlib.suppress(ImportError, admin.sites.NotRegistered):
            from allauth.socialaccount.models import SocialAccount  # noqa: PLC0415
            from allauth.socialaccount.models import SocialApp  # noqa: PLC0415
            from allauth.socialaccount.models import SocialToken  # noqa: PLC0415

            admin.site.unregister(SocialAccount)
            admin.site.unregister(SocialApp)
            admin.site.unregister(SocialToken)

        # Unregister django-celery-beat models
        with contextlib.suppress(ImportError, admin.sites.NotRegistered):
            from django_celery_beat.models import ClockedSchedule  # noqa: PLC0415
            from django_celery_beat.models import CrontabSchedule  # noqa: PLC0415
            from django_celery_beat.models import IntervalSchedule  # noqa: PLC0415
            from django_celery_beat.models import PeriodicTask  # noqa: PLC0415
            from django_celery_beat.models import SolarSchedule  # noqa: PLC0415

            admin.site.unregister(PeriodicTask)
            admin.site.unregister(IntervalSchedule)
            admin.site.unregister(CrontabSchedule)
            admin.site.unregister(SolarSchedule)
            admin.site.unregister(ClockedSchedule)
