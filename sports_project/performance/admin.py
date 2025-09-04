from django.contrib import admin
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _

from .models import AcademicRecord
from .models import FitnessTest
from .models import GameStatistics
from .models import HealthRecord
from .models import PerformanceMetric

# Performance score thresholds
FITNESS_SCORE_EXCELLENT = 80
FITNESS_SCORE_GOOD = 60

# Efficiency rating thresholds
EFFICIENCY_EXCELLENT = 20
EFFICIENCY_GOOD = 10
EFFICIENCY_MINIMUM = 0

# Field goal percentage thresholds
FG_PERCENTAGE_EXCELLENT = 50
FG_PERCENTAGE_GOOD = 40
FG_PERCENTAGE_FAIR = 30


@admin.register(HealthRecord)
class HealthRecordAdmin(admin.ModelAdmin):
    """
    Admin configuration for HealthRecord model.
    """

    list_display = [
        "athlete",
        "record_type",
        "record_date",
        "get_severity_display",
        "get_status_display",
        "resolution_date",
    ]
    list_filter = [
        "record_type",
        "severity",
        "is_resolved",
        ("record_date", admin.DateFieldListFilter),
        ("resolution_date", admin.DateFieldListFilter),
    ]
    search_fields = [
        "athlete__first_name",
        "athlete__last_name",
        "description",
    ]
    autocomplete_fields = ["athlete"]
    date_hierarchy = "record_date"

    fieldsets = (
        (
            _("Athlete Information"),
            {
                "fields": ("athlete",),
                "description": _(
                    "Select the athlete this health record belongs to.",
                ),
            },
        ),
        (
            _("Health Record Details"),
            {
                "fields": (
                    ("record_type", "severity"),
                    "description",
                ),
                "description": _(
                    "Provide details about the health record including type, "
                    "severity, and description.",
                ),
            },
        ),
        (
            _("Resolution Status"),
            {
                "fields": (("is_resolved", "resolution_date"),),
                "description": _(
                    "Mark whether this health issue has been resolved and "
                    "when it was resolved.",
                ),
            },
        ),
    )

    readonly_fields = ["record_date"]

    def get_severity_display(self, obj):
        """Display severity with colored indicators."""
        colors = {
            "low": "green",
            "medium": "orange",
            "high": "red",
        }
        color = colors.get(obj.severity, "gray")
        return format_html(
            '<span style="color: {};">● {}</span>',
            color,
            obj.get_severity_display(),
        )

    get_severity_display.short_description = _("Severity")
    get_severity_display.admin_order_field = "severity"

    def get_status_display(self, obj):
        """Display resolution status with colored indicators."""
        if obj.is_resolved:
            return format_html(
                '<span style="color: green;">✓ {}</span>',
                _("Resolved"),
            )
        return format_html(
            '<span style="color: red;">⚠ {}</span>',
            _("Active"),
        )

    get_status_display.short_description = _("Status")
    get_status_display.admin_order_field = "is_resolved"

    def get_queryset(self, request):
        """Optimize queries with select_related."""
        return super().get_queryset(request).select_related("athlete")


@admin.register(FitnessTest)
class FitnessTestAdmin(admin.ModelAdmin):
    """
    Admin configuration for FitnessTest model.
    """

    list_display = [
        "athlete",
        "test_date",
        "get_overall_score_display",
        "vertical_leap_cm",
        "sprint_20m_seconds",
        "agility_cone_drill_seconds",
    ]
    list_filter = [
        ("test_date", admin.DateFieldListFilter),
        "athlete__team_history__team",
    ]
    search_fields = [
        "athlete__first_name",
        "athlete__last_name",
        "notes",
    ]
    autocomplete_fields = ["athlete"]
    date_hierarchy = "test_date"

    fieldsets = (
        (
            _("Test Information"),
            {
                "fields": (("athlete", "test_date"),),
                "description": _(
                    "Basic information about the fitness test.",
                ),
            },
        ),
        (
            _("Physical Performance"),
            {
                "fields": (
                    ("vertical_leap_cm", "sprint_20m_seconds"),
                    "agility_cone_drill_seconds",
                ),
                "description": _(
                    "Physical performance measurements from the fitness test.",
                ),
            },
        ),
        (
            _("Assessment Scores"),
            {
                "fields": (("flexibility_score", "endurance_score"),),
                "description": _(
                    "Scored assessments on a scale of 0-100.",
                ),
            },
        ),
        (
            _("Additional Notes"),
            {
                "fields": ("notes",),
                "description": _(
                    "Optional notes and observations about the fitness test.",
                ),
                "classes": ("collapse",),
            },
        ),
    )

    def get_overall_score_display(self, obj):
        """Display overall fitness score."""
        score = obj.overall_score
        if score is None:
            return _("No data")

        # Color code based on score
        if score >= FITNESS_SCORE_EXCELLENT:
            color = "green"
        elif score >= FITNESS_SCORE_GOOD:
            color = "orange"
        else:
            color = "red"

        return format_html(
            '<span style="color: {};">{}</span>',
            color,
            score,
        )

    get_overall_score_display.short_description = _("Overall Score")

    def get_queryset(self, request):
        """Optimize queries with select_related."""
        return (
            super()
            .get_queryset(request)
            .select_related("athlete")
            .prefetch_related("athlete__team_history__team")
        )


@admin.register(AcademicRecord)
class AcademicRecordAdmin(admin.ModelAdmin):
    """
    Admin configuration for AcademicRecord model.
    """

    list_display = [
        "athlete",
        "subject",
        "get_grade_display",
        "assessment_type",
        "assessment_date",
        "get_percentage_display",
        "get_passing_status",
    ]
    list_filter = [
        "grade",
        "assessment_type",
        ("assessment_date", admin.DateFieldListFilter),
        "subject",
    ]
    search_fields = [
        "athlete__first_name",
        "athlete__last_name",
        "subject",
        "notes",
    ]
    autocomplete_fields = ["athlete"]
    date_hierarchy = "assessment_date"

    fieldsets = (
        (
            _("Student Information"),
            {
                "fields": ("athlete",),
                "description": _(
                    "Select the athlete this academic record belongs to.",
                ),
            },
        ),
        (
            _("Academic Details"),
            {
                "fields": (
                    ("subject", "assessment_type"),
                    ("grade", "assessment_date"),
                ),
                "description": _(
                    "Academic subject, assessment type, grade, and date.",
                ),
            },
        ),
        (
            _("Score Details"),
            {
                "fields": (("points_earned", "points_possible"),),
                "description": _(
                    "Optional point-based scoring information.",
                ),
                "classes": ("collapse",),
            },
        ),
        (
            _("Additional Notes"),
            {
                "fields": ("notes",),
                "description": _(
                    "Optional notes about the academic record.",
                ),
                "classes": ("collapse",),
            },
        ),
    )

    def get_grade_display(self, obj):
        """Display grade with color coding."""
        grade_colors = {
            "A+": "green",
            "A": "green",
            "A-": "green",
            "B+": "blue",
            "B": "blue",
            "B-": "blue",
            "C+": "orange",
            "C": "orange",
            "C-": "orange",
            "D+": "red",
            "D": "red",
            "F": "darkred",
        }
        color = grade_colors.get(obj.grade, "gray")
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            color,
            obj.grade,
        )

    get_grade_display.short_description = _("Grade")
    get_grade_display.admin_order_field = "grade"

    def get_percentage_display(self, obj):
        """Display percentage score if available."""
        percentage = obj.percentage_score
        if percentage is None:
            return "-"
        return f"{percentage:.1f}%"

    get_percentage_display.short_description = _("Percentage")

    def get_passing_status(self, obj):
        """Display passing status."""
        if obj.is_passing_grade:
            return format_html(
                '<span style="color: green;">✓ {}</span>',
                _("Passing"),
            )
        return format_html(
            '<span style="color: red;">✗ {}</span>',
            _("Failing"),
        )

    get_passing_status.short_description = _("Status")

    def get_queryset(self, request):
        """Optimize queries with select_related."""
        return super().get_queryset(request).select_related("athlete")


@admin.register(PerformanceMetric)
class PerformanceMetricAdmin(admin.ModelAdmin):
    """
    Admin configuration for PerformanceMetric model.
    """

    list_display = [
        "athlete",
        "get_game_display",
        "points",
        "assists",
        "rebounds",
        "get_efficiency_display",
        "minutes_played",
        "get_field_goal_percentage_display",
    ]
    list_filter = [
        ("game__game_datetime", admin.DateFieldListFilter),
        "game__home_team",
        "game__away_team",
    ]
    search_fields = [
        "athlete__first_name",
        "athlete__last_name",
        "game__home_team__name",
        "game__away_team__name",
        "notes",
    ]
    autocomplete_fields = ["athlete", "game"]
    date_hierarchy = "game__game_datetime"

    fieldsets = (
        (
            _("Game Information"),
            {
                "fields": (("athlete", "game"),),
                "description": _(
                    "Select the athlete and game for these performance metrics.",
                ),
            },
        ),
        (
            _("Scoring Statistics"),
            {
                "fields": (
                    ("points", "assists"),
                    ("field_goals_made", "field_goals_attempted"),
                ),
                "description": _(
                    "Scoring-related statistics for the game.",
                ),
            },
        ),
        (
            _("Defensive & Other Stats"),
            {
                "fields": (
                    ("rebounds", "steals"),
                    ("blocks", "turnovers"),
                    "fouls",
                ),
                "description": _(
                    "Defensive statistics and other game metrics.",
                ),
            },
        ),
        (
            _("Game Time"),
            {
                "fields": ("minutes_played",),
                "description": _(
                    "Time played during the game in minutes.",
                ),
            },
        ),
        (
            _("Additional Notes"),
            {
                "fields": ("notes",),
                "description": _(
                    "Optional notes about the athlete's performance.",
                ),
                "classes": ("collapse",),
            },
        ),
    )

    def get_game_display(self, obj):
        """Display game information."""
        return f"{obj.game.home_team} vs {obj.game.away_team}"

    get_game_display.short_description = _("Game")
    get_game_display.admin_order_field = "game__game_datetime"

    def get_efficiency_display(self, obj):
        """Display efficiency rating with color coding."""
        efficiency = obj.efficiency_rating

        if efficiency >= EFFICIENCY_EXCELLENT:
            color = "green"
        elif efficiency >= EFFICIENCY_GOOD:
            color = "blue"
        elif efficiency >= EFFICIENCY_MINIMUM:
            color = "orange"
        else:
            color = "red"

        return format_html(
            '<span style="color: {};">{}</span>',
            color,
            efficiency,
        )

    get_efficiency_display.short_description = _("Efficiency")

    def get_field_goal_percentage_display(self, obj):
        """Display field goal percentage."""
        percentage = obj.field_goal_percentage
        if percentage == 0 and obj.field_goals_attempted == 0:
            return "-"

        # Color code based on percentage
        if percentage >= FG_PERCENTAGE_EXCELLENT:
            color = "green"
        elif percentage >= FG_PERCENTAGE_GOOD:
            color = "blue"
        elif percentage >= FG_PERCENTAGE_FAIR:
            color = "orange"
        else:
            color = "red"

        return format_html(
            '<span style="color: {};">{:.1f}%</span>',
            color,
            percentage,
        )

    get_field_goal_percentage_display.short_description = _("FG%")

    def get_queryset(self, request):
        """Optimize queries with select_related."""
        return (
            super()
            .get_queryset(request)
            .select_related(
                "athlete",
                "game",
                "game__home_team",
                "game__away_team",
            )
        )


@admin.register(GameStatistics)
class GameStatisticsAdmin(admin.ModelAdmin):
    """
    Admin configuration for GameStatistics model.
    Enhanced interface for detailed post-game player statistics.
    """

    list_display = [
        "athlete",
        "get_game_display",
        "play_status",
        "minutes_played",
        "points",
        "get_shooting_display",
        "total_rebounds",
        "assists",
        "get_efficiency_display",
        "performance_rating",
    ]
    list_filter = [
        "play_status",
        ("game__game_datetime", admin.DateFieldListFilter),
        "performance_rating",
        "game__home_team",
        "game__away_team",
    ]
    search_fields = [
        "athlete__first_name",
        "athlete__last_name",
        "game__home_team__name",
        "game__away_team__name",
        "notes",
    ]
    autocomplete_fields = ["athlete", "game"]
    date_hierarchy = "game__game_datetime"

    readonly_fields = [
        "get_calculated_stats",
        "created_at",
        "updated_at",
    ]

    fieldsets = (
        (
            _("Game Information"),
            {
                "fields": (
                    ("athlete", "game"),
                    ("play_status", "minutes_played"),
                    "plus_minus",
                ),
                "description": _("Basic information about the player and game."),
            },
        ),
        (
            _("Shooting Statistics"),
            {
                "fields": (
                    ("field_goals_made", "field_goals_attempted"),
                    ("three_pointers_made", "three_pointers_attempted"),
                    ("free_throws_made", "free_throws_attempted"),
                    "points",
                ),
                "description": _("Detailed shooting statistics and scoring."),
            },
        ),
        (
            _("Rebounding & Playmaking"),
            {
                "fields": (
                    ("offensive_rebounds", "defensive_rebounds"),
                    ("assists", "steals"),
                    ("blocks", "turnovers"),
                ),
                "description": _("Rebounding, assists, and defensive statistics."),
            },
        ),
        (
            _("Fouls"),
            {
                "fields": (
                    ("personal_fouls", "technical_fouls"),
                    "flagrant_fouls",
                ),
                "description": _("Foul statistics for the game."),
            },
        ),
        (
            _("Performance Assessment"),
            {
                "fields": (
                    "performance_rating",
                    "notes",
                ),
                "description": _("Subjective performance assessment and notes."),
            },
        ),
        (
            _("Calculated Statistics"),
            {
                "fields": ("get_calculated_stats",),
                "description": _("Automatically calculated performance metrics."),
                "classes": ("collapse",),
            },
        ),
        (
            _("Timestamps"),
            {
                "fields": (("created_at", "updated_at"),),
                "classes": ("collapse",),
            },
        ),
    )

    def get_game_display(self, obj):
        """Display game information with date."""
        game_date = obj.game.game_datetime.strftime("%m/%d")
        return f"{obj.game.home_team} vs {obj.game.away_team} ({game_date})"

    get_game_display.short_description = _("Game")
    get_game_display.admin_order_field = "game__game_datetime"

    def get_shooting_display(self, obj):
        """Display shooting percentages."""
        fg_pct = obj.field_goal_percentage
        ft_pct = obj.free_throw_percentage
        three_pct = obj.three_point_percentage

        # Color code based on shooting performance
        if fg_pct >= FG_PERCENTAGE_EXCELLENT:
            color = "green"
        elif fg_pct >= FG_PERCENTAGE_GOOD:
            color = "blue"
        elif fg_pct >= FG_PERCENTAGE_FAIR:
            color = "orange"
        else:
            color = "red"

        return format_html(
            '<span style="color: {};">FG: {}% | FT: {}% | 3P: {}%</span>',
            color,
            fg_pct,
            ft_pct,
            three_pct,
        )

    get_shooting_display.short_description = _("Shooting %")

    def get_efficiency_display(self, obj):
        """Display player efficiency rating with color coding."""
        per = obj.player_efficiency_rating

        if per >= EFFICIENCY_EXCELLENT:
            color = "green"
        elif per >= EFFICIENCY_GOOD:
            color = "blue"
        elif per >= EFFICIENCY_MINIMUM:
            color = "orange"
        else:
            color = "red"

        return format_html(
            '<span style="color: {};">{}</span>',
            color,
            per,
        )

    get_efficiency_display.short_description = _("PER")

    def get_calculated_stats(self, obj):
        """Display calculated statistics in a formatted way."""
        if obj.pk:  # Only show for saved objects
            stats_html = f"""
            <div style="font-family: monospace; line-height: 1.6;">
                <strong>Shooting Percentages:</strong><br>
                • Field Goal: {obj.field_goal_percentage}%<br>
                • Three-Point: {obj.three_point_percentage}%<br>
                • Free Throw: {obj.free_throw_percentage}%<br>
                • True Shooting: {obj.true_shooting_percentage}%<br>
                • Effective FG: {obj.effective_field_goal_percentage}%<br><br>

                <strong>Advanced Metrics:</strong><br>
                • Player Efficiency Rating: {obj.player_efficiency_rating}<br>
                • Assist/Turnover Ratio: {obj.assist_to_turnover_ratio}<br>
                • Points per Minute: {obj.points_per_minute}<br>
                • Usage Rate: {obj.usage_rate}%<br>
                • Plus/Minus: {obj.plus_minus:+d}<br><br>

                <strong>Totals:</strong><br>
                • Total Rebounds: {obj.total_rebounds}<br>
                • Total Fouls: {obj.personal_fouls + obj.technical_fouls + obj.flagrant_fouls}
            </div>
            """
            return format_html(stats_html)
        return _("Save the record to see calculated statistics.")

    get_calculated_stats.short_description = _("Calculated Statistics")

    def get_queryset(self, request):
        """Optimize queries with select_related."""
        return (
            super()
            .get_queryset(request)
            .select_related(
                "athlete",
                "game",
                "game__home_team",
                "game__away_team",
            )
        )


# Customize admin site headers
admin.site.site_header = _("Sports Academy Administration")
admin.site.site_title = _("Sports Academy Admin")
admin.site.index_title = _("Welcome to Sports Academy Administration")
