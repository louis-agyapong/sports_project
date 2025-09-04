from django.contrib import admin
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _

from .models import AttendanceRecord
from .models import Game
from .models import TrainingSession


class AttendanceRecordInline(admin.TabularInline):
    """
    Inline admin for AttendanceRecord to manage attendance from
    TrainingSession admin.
    """

    model = AttendanceRecord
    extra = 0
    verbose_name = _("Attendance Record")
    verbose_name_plural = _("Attendance Records")
    autocomplete_fields = ["athlete"]
    fields = ("athlete", "status", "notes")

    def get_queryset(self, request):
        """Order by athlete name."""
        return (
            super()
            .get_queryset(request)
            .select_related("athlete")
            .order_by("athlete__first_name", "athlete__last_name")
        )


@admin.register(Game)
class GameAdmin(admin.ModelAdmin):
    """
    Admin configuration for Game model.
    """

    list_display = [
        "get_game_title",
        "game_datetime",
        "location",
        "get_score_display",
        "get_status_display",
        "get_winner_display",
    ]
    list_filter = [
        "game_datetime",
        ("game_datetime", admin.DateFieldListFilter),
        "home_team",
        "away_team",
        "location",
    ]
    search_fields = [
        "home_team__name",
        "away_team__name",
        "location",
    ]
    autocomplete_fields = ["home_team", "away_team"]
    date_hierarchy = "game_datetime"

    fieldsets = (
        (
            _("Game Details"),
            {
                "fields": (
                    ("home_team", "away_team"),
                    ("game_datetime", "location"),
                ),
                "description": _(
                    "Basic information about the game including teams, "
                    "date/time, and location.",
                ),
            },
        ),
        (
            _("Score Information"),
            {
                "fields": (("home_team_score", "away_team_score"),),
                "description": _(
                    "Final scores for the game. Leave blank if the game "
                    "has not been played yet.",
                ),
            },
        ),
    )

    readonly_fields = ["get_winner_display"]

    def get_game_title(self, obj):
        """Display game title with team names."""
        return f"{obj.home_team} vs {obj.away_team}"

    get_game_title.short_description = _("Game")
    get_game_title.admin_order_field = "home_team__name"

    def get_status_display(self, obj):
        """Display game status with colored indicators."""
        if obj.is_completed:
            return format_html(
                '<span style="color: green;">✓ {}</span>',
                _("Completed"),
            )
        if obj.is_upcoming:
            return format_html(
                '<span style="color: blue;">⏰ {}</span>',
                _("Upcoming"),
            )
        return format_html(
            '<span style="color: orange;">⚠ {}</span>',
            _("In Progress"),
        )

    get_status_display.short_description = _("Status")

    def get_winner_display(self, obj):
        """Display the winner of the game."""
        winner = obj.winner
        if winner is None:
            return _("Not played")
        if winner == _("Tie"):
            return _("Tie")
        return str(winner)

    get_winner_display.short_description = _("Winner")

    def get_queryset(self, request):
        """Optimize queries with select_related."""
        return super().get_queryset(request).select_related("home_team", "away_team")


@admin.register(TrainingSession)
class TrainingSessionAdmin(admin.ModelAdmin):
    """
    Admin configuration for TrainingSession model.
    """

    list_display = [
        "title",
        "team",
        "start_time",
        "end_time",
        "location",
        "get_duration_display",
        "get_status_display",
        "get_attendance_count",
    ]
    list_filter = [
        "team",
        "start_time",
        ("start_time", admin.DateFieldListFilter),
        "location",
    ]
    search_fields = [
        "title",
        "team__name",
        "location",
        "notes",
    ]
    autocomplete_fields = ["team"]
    date_hierarchy = "start_time"

    fieldsets = (
        (
            _("Session Information"),
            {
                "fields": (
                    "title",
                    "team",
                ),
                "description": _(
                    "Basic information about the training session.",
                ),
            },
        ),
        (
            _("Schedule"),
            {
                "fields": (
                    ("start_time", "end_time"),
                    "location",
                ),
                "description": _(
                    "When and where the training session takes place.",
                ),
            },
        ),
        (
            _("Additional Details"),
            {
                "fields": ("notes",),
                "description": _(
                    "Optional notes and additional information about the session.",
                ),
                "classes": ("collapse",),
            },
        ),
    )

    inlines = [AttendanceRecordInline]

    def get_duration_display(self, obj):
        """Display session duration."""
        duration = obj.duration
        if duration:
            total_seconds = int(duration.total_seconds())
            hours, remainder = divmod(total_seconds, 3600)
            minutes, _ = divmod(remainder, 60)
            return f"{hours}h {minutes}m"
        return _("Unknown")

    get_duration_display.short_description = _("Duration")

    def get_status_display(self, obj):
        """Display session status with colored indicators."""
        if obj.is_in_progress:
            return format_html(
                '<span style="color: orange;">▶ {}</span>',
                _("In Progress"),
            )
        if obj.is_upcoming:
            return format_html(
                '<span style="color: blue;">⏰ {}</span>',
                _("Upcoming"),
            )
        return format_html(
            '<span style="color: gray;">✓ {}</span>',
            _("Completed"),
        )

    get_status_display.short_description = _("Status")

    def get_attendance_count(self, obj):
        """Display attendance count."""
        total = obj.attendancerecord_set.count()
        present = obj.attendancerecord_set.filter(
            status=AttendanceRecord.Status.PRESENT,
        ).count()
        if total > 0:
            return f"{present}/{total}"
        return _("No records")

    get_attendance_count.short_description = _("Attendance")

    def get_queryset(self, request):
        """Optimize queries with select_related and prefetch_related."""
        return (
            super()
            .get_queryset(request)
            .select_related("team")
            .prefetch_related("attendancerecord_set")
        )


@admin.register(AttendanceRecord)
class AttendanceRecordAdmin(admin.ModelAdmin):
    """
    Admin configuration for AttendanceRecord model.
    """

    list_display = [
        "athlete",
        "get_session_title",
        "get_session_date",
        "get_status_display",
        "notes",
    ]
    list_filter = [
        "status",
        "session__team",
        ("session__start_time", admin.DateFieldListFilter),
    ]
    search_fields = [
        "athlete__first_name",
        "athlete__last_name",
        "session__title",
        "session__team__name",
        "notes",
    ]
    autocomplete_fields = ["athlete", "session"]
    date_hierarchy = "session__start_time"

    fieldsets = (
        (
            _("Attendance Details"),
            {
                "fields": (
                    ("athlete", "session"),
                    "status",
                ),
                "description": _(
                    "Record which athlete attended which training session "
                    "and their attendance status.",
                ),
            },
        ),
        (
            _("Additional Information"),
            {
                "fields": ("notes",),
                "description": _(
                    "Optional notes about the attendance record.",
                ),
                "classes": ("collapse",),
            },
        ),
    )

    def get_session_title(self, obj):
        """Display session title."""
        return obj.session.title

    get_session_title.short_description = _("Session")
    get_session_title.admin_order_field = "session__title"

    def get_session_date(self, obj):
        """Display session date."""
        return obj.session.start_time.date()

    get_session_date.short_description = _("Date")
    get_session_date.admin_order_field = "session__start_time"

    def get_status_display(self, obj):
        """Display status with colored indicators."""
        if obj.status == AttendanceRecord.Status.PRESENT:
            return format_html(
                '<span style="color: green;">✓ {}</span>',
                obj.get_status_display(),
            )
        if obj.status == AttendanceRecord.Status.EXCUSED:
            return format_html(
                '<span style="color: orange;">⚠ {}</span>',
                obj.get_status_display(),
            )
        # UNEXCUSED
        return format_html(
            '<span style="color: red;">✗ {}</span>',
            obj.get_status_display(),
        )

    get_status_display.short_description = _("Status")

    def get_queryset(self, request):
        """Optimize queries with select_related."""
        return (
            super()
            .get_queryset(request)
            .select_related("athlete", "session", "session__team")
        )


# Customize admin site headers
admin.site.site_header = _("Sports Academy Administration")
admin.site.site_title = _("Sports Academy Admin")
admin.site.index_title = _("Welcome to Sports Academy Administration")
