from django.contrib import admin
from django.utils.translation import gettext_lazy as _

from .models import CoachAssignment
from .models import Team
from .models import TeamMembership


class CoachAssignmentInline(admin.TabularInline):
    """
    Inline admin for CoachAssignment to manage coaches from Team admin.
    """

    model = CoachAssignment
    extra = 1
    verbose_name = _("Coach Assignment")
    verbose_name_plural = _("Coach Assignments")
    autocomplete_fields = ["coach"]
    fields = ("coach", "role", "start_date", "end_date")

    def get_queryset(self, request):
        """Order by start date, active assignments first."""
        return super().get_queryset(request).order_by("end_date", "-start_date")


class TeamMembershipInline(admin.TabularInline):
    """
    Inline admin for TeamMembership to manage athletes from Team admin.
    """

    model = TeamMembership
    extra = 1
    verbose_name = _("Team Membership")
    verbose_name_plural = _("Team Memberships")
    autocomplete_fields = ["athlete"]
    fields = ("athlete", "start_date", "end_date")

    def get_queryset(self, request):
        """Order by start date, active memberships first."""
        return super().get_queryset(request).order_by("end_date", "-start_date")


@admin.register(Team)
class TeamAdmin(admin.ModelAdmin):
    """
    Admin configuration for Team model.
    """

    list_display = [
        "name",
        "get_active_athletes_count",
        "get_active_coaches_count",
        "get_win_loss_display",
    ]
    list_filter = []
    search_fields = [
        "name",
        "description",
    ]

    fieldsets = (
        (
            _("Team Information"),
            {
                "fields": (
                    "name",
                    "description",
                ),
                "description": _(
                    "Basic information about the team.",
                ),
            },
        ),
    )

    inlines = [CoachAssignmentInline, TeamMembershipInline]

    def get_active_athletes_count(self, obj):
        """Display number of active athletes on the team."""
        return obj.get_current_athletes().count()

    get_active_athletes_count.short_description = _("Active Athletes")

    def get_active_coaches_count(self, obj):
        """Display number of active coaches on the team."""
        return obj.get_current_coaches().count()

    get_active_coaches_count.short_description = _("Active Coaches")

    def get_win_loss_display(self, obj):
        """Display win-loss record for the team."""
        record = obj.get_win_loss_record()
        return f"{record['wins']}-{record['losses']}"

    get_win_loss_display.short_description = _("W-L Record")


@admin.register(CoachAssignment)
class CoachAssignmentAdmin(admin.ModelAdmin):
    """
    Admin configuration for CoachAssignment model.
    """

    list_display = [
        "coach",
        "team",
        "role",
        "start_date",
        "end_date",
        "is_active",
    ]
    list_filter = [
        "role",
        "start_date",
        "end_date",
        ("end_date", admin.DateFieldListFilter),
    ]
    search_fields = [
        "coach__first_name",
        "coach__last_name",
        "team__name",
        "role",
    ]
    autocomplete_fields = ["coach", "team"]
    date_hierarchy = "start_date"

    fieldsets = (
        (
            _("Assignment Details"),
            {
                "fields": (
                    ("coach", "team"),
                    "role",
                ),
                "description": _(
                    "Specify which coach is assigned to which team " "and their role.",
                ),
            },
        ),
        (
            _("Timeline"),
            {
                "fields": (("start_date", "end_date"),),
                "description": _(
                    "Define the period of this coaching assignment. "
                    "Leave end date blank for active assignments.",
                ),
            },
        ),
    )

    def is_active(self, obj):
        """Display whether the assignment is currently active."""
        return obj.is_active

    is_active.boolean = True
    is_active.short_description = _("Active")

    def get_queryset(self, request):
        """Default ordering: active assignments first, then by start date."""
        return (
            super()
            .get_queryset(request)
            .order_by(
                "end_date",
                "-start_date",
            )
        )


@admin.register(TeamMembership)
class TeamMembershipAdmin(admin.ModelAdmin):
    """
    Admin configuration for TeamMembership model.
    """

    list_display = [
        "athlete",
        "team",
        "start_date",
        "end_date",
        "is_active",
    ]
    list_filter = [
        "start_date",
        "end_date",
        ("end_date", admin.DateFieldListFilter),
        "team",
    ]
    search_fields = [
        "athlete__first_name",
        "athlete__last_name",
        "team__name",
    ]
    autocomplete_fields = ["athlete", "team"]
    date_hierarchy = "start_date"

    fieldsets = (
        (
            _("Membership Details"),
            {
                "fields": (("athlete", "team"),),
                "description": _(
                    "Specify which athlete is a member of which team.",
                ),
            },
        ),
        (
            _("Timeline"),
            {
                "fields": (("start_date", "end_date"),),
                "description": _(
                    "Define the period of this team membership. "
                    "Leave end date blank for active memberships.",
                ),
            },
        ),
    )

    def is_active(self, obj):
        """Display whether the membership is currently active."""
        return obj.is_active

    is_active.boolean = True
    is_active.short_description = _("Active")

    def get_queryset(self, request):
        """Default ordering: active memberships first, then by start date."""
        return super().get_queryset(request).order_by("end_date", "-start_date")


# Customize admin site headers for teams section
admin.site.site_header = _("Sports Academy Administration")
admin.site.site_title = _("Sports Academy Admin")
admin.site.index_title = _("Welcome to Sports Academy Administration")
