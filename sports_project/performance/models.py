from datetime import timedelta

from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from sports_project.accounts.models import Athlete


class HealthRecord(models.Model):
    """
    Stores health and medical information for an athlete.
    """

    class RecordType(models.TextChoices):
        INJURY = "injury", _("Injury")
        MEDICAL_NOTE = "medical_note", _("Medical Note")
        GENERAL_NOTE = "general_note", _("General Note")
        CHECKUP = "checkup", _("Health Checkup")

    athlete = models.ForeignKey(
        Athlete,
        on_delete=models.CASCADE,
        related_name="health_records",
        verbose_name=_("Athlete"),
        help_text=_("The athlete this health record belongs to."),
    )
    record_date = models.DateField(
        auto_now_add=True,
        verbose_name=_("Record Date"),
        help_text=_("Date when this health record was created."),
    )
    record_type = models.CharField(
        max_length=20,
        choices=RecordType.choices,
        default=RecordType.GENERAL_NOTE,
        verbose_name=_("Record Type"),
        help_text=_("Type of health record."),
    )
    description = models.TextField(
        verbose_name=_("Description"),
        help_text=_("Detailed description of the health record."),
    )
    is_resolved = models.BooleanField(
        default=False,
        verbose_name=_("Is Resolved"),
        help_text=_("Whether this health issue has been resolved."),
    )
    resolution_date = models.DateField(
        null=True,
        blank=True,
        verbose_name=_("Resolution Date"),
        help_text=_("Date when this health issue was resolved."),
    )
    severity = models.CharField(
        max_length=10,
        choices=[
            ("low", _("Low")),
            ("medium", _("Medium")),
            ("high", _("High")),
        ],
        default="low",
        verbose_name=_("Severity"),
        help_text=_("Severity level of the health issue."),
    )

    class Meta:
        verbose_name = _("Health Record")
        verbose_name_plural = _("Health Records")
        ordering = ["-record_date", "-id"]
        indexes = [
            models.Index(fields=["athlete", "-record_date"]),
            models.Index(fields=["record_type", "is_resolved"]),
        ]

    def __str__(self):
        return _(
            "%(record_type)s for %(athlete)s on %(date)s",
        ) % {
            "record_type": self.get_record_type_display(),
            "athlete": self.athlete,
            "date": self.record_date,
        }

    @property
    def is_injury(self):
        """Check if this record is about an injury."""
        return self.record_type == self.RecordType.INJURY

    @property
    def is_active_injury(self):
        """Check if this is an active (unresolved) injury."""
        return self.is_injury and not self.is_resolved

    def clean(self):
        """Validate the health record."""
        if self.is_resolved and not self.resolution_date:
            raise ValidationError(
                {
                    "resolution_date": _(
                        "Resolution date is required when marking as resolved.",
                    ),
                },
            )

        if self.resolution_date and self.resolution_date < self.record_date:
            raise ValidationError(
                {
                    "resolution_date": _(
                        "Resolution date cannot be before the record date.",
                    ),
                },
            )


class FitnessTestManager(models.Manager):
    """Custom manager for FitnessTest model."""

    def get_queryset(self):
        """Return queryset with optimized athlete selection."""
        return super().get_queryset().select_related("athlete")

    def recent_tests(self, days=30):
        """Get fitness tests from the last N days."""
        cutoff_date = timezone.now().date() - timedelta(days=days)
        return self.filter(test_date__gte=cutoff_date)

    def for_athlete(self, athlete):
        """Get all fitness tests for a specific athlete."""
        return self.filter(athlete=athlete).order_by("-test_date")


class FitnessTest(models.Model):
    """
    Stores results from a specific fitness assessment.
    """

    athlete = models.ForeignKey(
        Athlete,
        on_delete=models.CASCADE,
        related_name="fitness_tests",
        verbose_name=_("Athlete"),
        help_text=_("The athlete who took this fitness test."),
    )
    test_date = models.DateField(
        verbose_name=_("Test Date"),
        help_text=_("Date when the fitness test was conducted."),
    )
    vertical_leap_cm = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(200)],
        verbose_name=_("Vertical Leap (cm)"),
        help_text=_("Vertical leap measurement in centimeters."),
    )
    sprint_20m_seconds = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(20)],
        verbose_name=_("20m Sprint (seconds)"),
        help_text=_("Time to complete 20-meter sprint in seconds."),
    )
    agility_cone_drill_seconds = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(60)],
        verbose_name=_("Agility Cone Drill (seconds)"),
        help_text=_("Time to complete agility cone drill in seconds."),
    )
    flexibility_score = models.PositiveIntegerField(
        null=True,
        blank=True,
        validators=[MaxValueValidator(100)],
        verbose_name=_("Flexibility Score"),
        help_text=_("Flexibility assessment score (0-100)."),
    )
    endurance_score = models.PositiveIntegerField(
        null=True,
        blank=True,
        validators=[MaxValueValidator(100)],
        verbose_name=_("Endurance Score"),
        help_text=_("Endurance assessment score (0-100)."),
    )
    notes = models.TextField(
        blank=True,
        verbose_name=_("Notes"),
        help_text=_("Additional notes about the fitness test."),
    )

    objects = FitnessTestManager()

    class Meta:
        verbose_name = _("Fitness Test")
        verbose_name_plural = _("Fitness Tests")
        ordering = ["-test_date", "-id"]
        indexes = [
            models.Index(fields=["athlete", "-test_date"]),
            models.Index(fields=["test_date"]),
        ]
        unique_together = [["athlete", "test_date"]]

    def __str__(self):
        return _("Fitness Test for %(athlete)s on %(date)s") % {
            "athlete": self.athlete,
            "date": self.test_date,
        }

    @property
    def overall_score(self):
        """Calculate an overall fitness score based on available metrics."""
        scores = []

        if self.flexibility_score is not None:
            scores.append(self.flexibility_score)
        if self.endurance_score is not None:
            scores.append(self.endurance_score)

        # Convert sprint and agility times to scores (lower is better)
        if self.sprint_20m_seconds is not None:
            # Convert to score where 2.5 seconds = 100, 5 seconds = 50
            sprint_score = max(
                0,
                100 - ((float(self.sprint_20m_seconds) - 2.5) * 20),
            )
            scores.append(min(100, sprint_score))

        if self.agility_cone_drill_seconds is not None:
            # Convert to score where 8 seconds = 100, 16 seconds = 50
            agility_score = max(
                0,
                100 - ((float(self.agility_cone_drill_seconds) - 8) * 6.25),
            )
            scores.append(min(100, agility_score))

        return sum(scores) / len(scores) if scores else None

    def clean(self):
        """Validate the fitness test."""
        if self.test_date > timezone.now().date():
            raise ValidationError(
                {
                    "test_date": _("Test date cannot be in the future."),
                },
            )


class AcademicRecordManager(models.Manager):
    """Custom manager for AcademicRecord model."""

    def get_queryset(self):
        """Return queryset with optimized athlete selection."""
        return super().get_queryset().select_related("athlete")

    def recent_records(self, days=90):
        """Get academic records from the last N days."""
        cutoff_date = timezone.now().date() - timedelta(days=days)
        return self.filter(assessment_date__gte=cutoff_date)

    def for_athlete(self, athlete):
        """Get all academic records for a specific athlete."""
        return self.filter(athlete=athlete).order_by("-assessment_date")

    def by_subject(self, subject):
        """Get all academic records for a specific subject."""
        return self.filter(subject__iexact=subject).order_by(
            "-assessment_date",
        )


class AcademicRecord(models.Model):
    """
    Tracks the academic performance of an athlete.
    """

    class GradeLevel(models.TextChoices):
        A_PLUS = "A+", _("A+")
        A = "A", _("A")
        A_MINUS = "A-", _("A-")
        B_PLUS = "B+", _("B+")
        B = "B", _("B")
        B_MINUS = "B-", _("B-")
        C_PLUS = "C+", _("C+")
        C = "C", _("C")
        C_MINUS = "C-", _("C-")
        D_PLUS = "D+", _("D+")
        D = "D", _("D")
        F = "F", _("F")

    athlete = models.ForeignKey(
        Athlete,
        on_delete=models.CASCADE,
        related_name="academic_records",
        verbose_name=_("Athlete"),
        help_text=_("The athlete this academic record belongs to."),
    )
    subject = models.CharField(
        max_length=100,
        verbose_name=_("Subject"),
        help_text=_("Academic subject or course name."),
    )
    grade = models.CharField(
        max_length=2,
        choices=GradeLevel.choices,
        verbose_name=_("Grade"),
        help_text=_("Academic grade received."),
    )
    assessment_date = models.DateField(
        verbose_name=_("Assessment Date"),
        help_text=_("Date of the academic assessment."),
    )
    assessment_type = models.CharField(
        max_length=50,
        choices=[
            ("exam", _("Exam")),
            ("assignment", _("Assignment")),
            ("project", _("Project")),
            ("quiz", _("Quiz")),
            ("final", _("Final Grade")),
        ],
        default="exam",
        verbose_name=_("Assessment Type"),
        help_text=_("Type of academic assessment."),
    )
    points_earned = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name=_("Points Earned"),
        help_text=_("Points earned on this assessment."),
    )
    points_possible = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name=_("Points Possible"),
        help_text=_("Maximum points possible on this assessment."),
    )
    notes = models.TextField(
        blank=True,
        verbose_name=_("Notes"),
        help_text=_("Additional notes about the academic record."),
    )

    objects = AcademicRecordManager()

    class Meta:
        verbose_name = _("Academic Record")
        verbose_name_plural = _("Academic Records")
        ordering = ["-assessment_date", "-id"]
        indexes = [
            models.Index(fields=["athlete", "-assessment_date"]),
            models.Index(fields=["subject", "-assessment_date"]),
            models.Index(fields=["assessment_type", "-assessment_date"]),
        ]

    def __str__(self):
        return _("%(subject)s - %(grade)s for %(athlete)s") % {
            "subject": self.subject,
            "grade": self.grade,
            "athlete": self.athlete,
        }

    @property
    def percentage_score(self):
        """Calculate percentage score if points are available."""
        if self.points_earned is not None and self.points_possible is not None:
            if self.points_possible > 0:
                return (self.points_earned / self.points_possible) * 100
        return None

    @property
    def is_passing_grade(self):
        """Check if the grade is considered passing (C- or better)."""
        passing_grades = [
            self.GradeLevel.A_PLUS,
            self.GradeLevel.A,
            self.GradeLevel.A_MINUS,
            self.GradeLevel.B_PLUS,
            self.GradeLevel.B,
            self.GradeLevel.B_MINUS,
            self.GradeLevel.C_PLUS,
            self.GradeLevel.C,
            self.GradeLevel.C_MINUS,
        ]
        return self.grade in passing_grades

    def clean(self):
        """Validate the academic record."""
        if self.assessment_date > timezone.now().date():
            raise ValidationError(
                {
                    "assessment_date": _(
                        "Assessment date cannot be in the future.",
                    ),
                },
            )

        if (
            self.points_earned is not None
            and self.points_possible is not None
            and self.points_earned > self.points_possible
        ):
            raise ValidationError(
                {
                    "points_earned": _(
                        "Points earned cannot exceed points possible.",
                    ),
                },
            )


class PerformanceMetricManager(models.Manager):
    """Custom manager for PerformanceMetric model."""

    def get_queryset(self):
        """Return queryset with optimized selections."""
        return super().get_queryset().select_related("athlete", "game")

    def for_athlete(self, athlete):
        """Get all performance metrics for a specific athlete."""
        # Use string references to avoid circular import issues
        return self.filter(athlete=athlete).order_by("-game__game_datetime")

    def for_game(self, game):
        """Get all performance metrics for a specific game."""
        return self.filter(game=game).order_by(
            "athlete__last_name",
            "athlete__first_name",
        )

    def recent_games(self, days=30):
        """Get performance metrics from recent games."""
        cutoff_date = timezone.now().date() - timedelta(days=days)
        # Use string reference to avoid circular import issues
        return self.filter(game__game_datetime__date__gte=cutoff_date)


class PerformanceMetric(models.Model):
    """
    Records an athlete's performance statistics for a specific game.
    """

    athlete = models.ForeignKey(
        Athlete,
        on_delete=models.CASCADE,
        related_name="performance_metrics",
        verbose_name=_("Athlete"),
        help_text=_("The athlete these performance metrics belong to."),
    )
    game = models.ForeignKey(
        "events.Game",
        on_delete=models.CASCADE,
        related_name="player_stats",
        verbose_name=_("Game"),
        help_text=_("The game these performance metrics are from."),
    )
    points = models.PositiveIntegerField(
        default=0,
        validators=[MaxValueValidator(200)],
        verbose_name=_("Points"),
        help_text=_("Points scored by the athlete in this game."),
    )
    assists = models.PositiveIntegerField(
        default=0,
        validators=[MaxValueValidator(50)],
        verbose_name=_("Assists"),
        help_text=_("Assists made by the athlete in this game."),
    )
    rebounds = models.PositiveIntegerField(
        default=0,
        validators=[MaxValueValidator(50)],
        verbose_name=_("Rebounds"),
        help_text=_("Rebounds grabbed by the athlete in this game."),
    )
    steals = models.PositiveIntegerField(
        default=0,
        validators=[MaxValueValidator(20)],
        verbose_name=_("Steals"),
        help_text=_("Steals made by the athlete in this game."),
    )
    blocks = models.PositiveIntegerField(
        default=0,
        validators=[MaxValueValidator(20)],
        verbose_name=_("Blocks"),
        help_text=_("Blocks made by the athlete in this game."),
    )
    turnovers = models.PositiveIntegerField(
        default=0,
        validators=[MaxValueValidator(20)],
        verbose_name=_("Turnovers"),
        help_text=_("Turnovers committed by the athlete in this game."),
    )
    fouls = models.PositiveIntegerField(
        default=0,
        validators=[MaxValueValidator(10)],
        verbose_name=_("Fouls"),
        help_text=_("Personal fouls committed by the athlete in this game."),
    )
    minutes_played = models.PositiveIntegerField(
        default=0,
        null=True,
        blank=True,
        validators=[MaxValueValidator(300)],  # 5 hours max
        verbose_name=_("Minutes Played"),
        help_text=_("Minutes played by the athlete in this game."),
    )
    field_goals_made = models.PositiveIntegerField(
        default=0,
        validators=[MaxValueValidator(50)],
        verbose_name=_("Field Goals Made"),
        help_text=_("Field goals made by the athlete in this game."),
    )
    field_goals_attempted = models.PositiveIntegerField(
        default=0,
        validators=[MaxValueValidator(100)],
        verbose_name=_("Field Goals Attempted"),
        help_text=_("Field goals attempted by the athlete in this game."),
    )
    notes = models.TextField(
        blank=True,
        verbose_name=_("Notes"),
        help_text=_("Additional notes about the athlete's performance."),
    )

    objects = PerformanceMetricManager()

    class Meta:
        verbose_name = _("Performance Metric")
        verbose_name_plural = _("Performance Metrics")
        unique_together = [["athlete", "game"]]
        ordering = ["athlete__last_name", "-id"]
        indexes = [
            models.Index(fields=["athlete", "game"]),
            models.Index(fields=["game", "points"]),
            models.Index(fields=["athlete"]),
        ]

    def __str__(self):
        return _("Stats for %(athlete)s in %(game)s") % {
            "athlete": self.athlete,
            "game": self.game,
        }

    @property
    def field_goal_percentage(self):
        """Calculate field goal percentage."""
        if self.field_goals_attempted > 0:
            return (self.field_goals_made / self.field_goals_attempted) * 100
        return 0

    @property
    def efficiency_rating(self):
        """
        Calculate a basic efficiency rating.
        Formula: (Points + Rebounds + Assists + Steals + Blocks) - Turnovers
        """
        return (
            self.points
            + self.rebounds
            + self.assists
            + self.steals
            + self.blocks
            - self.turnovers
        )

    @property
    def points_per_minute(self):
        """Calculate points per minute played."""
        if self.minutes_played and self.minutes_played > 0:
            return self.points / self.minutes_played
        return 0

    def clean(self):
        """Validate the performance metrics."""
        if self.field_goals_made > self.field_goals_attempted:
            raise ValidationError(
                {
                    "field_goals_made": _(
                        "Field goals made cannot exceed field goals attempted.",
                    ),
                },
            )

        # Ensure athlete is on one of the teams playing in the game
        if hasattr(self, "athlete") and hasattr(self, "game"):
            athlete_teams = self.athlete.team_history.filter(
                end_date__isnull=True,
            ).values_list("team", flat=True)

            game_teams = [self.game.home_team.id, self.game.away_team.id]

            if not any(team_id in game_teams for team_id in athlete_teams):
                raise ValidationError(
                    {
                        "athlete": _(
                            "Athlete must be on one of the teams "
                            "playing in this game.",
                        ),
                    },
                )


class GameStatisticsManager(models.Manager):
    """Custom manager for GameStatistics model."""

    def get_queryset(self):
        """Return queryset with optimized selections."""
        return (
            super()
            .get_queryset()
            .select_related(
                "athlete",
                "game",
                "game__home_team",
                "game__away_team",
            )
        )

    def for_athlete(self, athlete):
        """Get all game statistics for a specific athlete."""
        return self.filter(athlete=athlete).order_by("-game__game_datetime")

    def for_game(self, game):
        """Get all game statistics for a specific game."""
        return self.filter(game=game).order_by(
            "athlete__last_name",
            "athlete__first_name",
        )

    def recent_games(self, days=30):
        """Get game statistics from recent games."""
        cutoff_date = timezone.now().date() - timedelta(days=days)
        return self.filter(game__game_datetime__date__gte=cutoff_date)

    def top_performers(self, stat_field, limit=10):
        """Get top performers for a specific statistic."""
        return self.order_by(f"-{stat_field}")[:limit]

    def season_stats(self, start_date=None, end_date=None):
        """Get statistics for a specific season/date range."""
        queryset = self.get_queryset()
        if start_date:
            queryset = queryset.filter(game__game_datetime__date__gte=start_date)
        if end_date:
            queryset = queryset.filter(game__game_datetime__date__lte=end_date)
        return queryset


class GameStatistics(models.Model):
    """
    Comprehensive individual player statistics for post-game analysis.
    This model extends the basic PerformanceMetric with additional
    detailed stats.
    """

    class PlayStatus(models.TextChoices):
        STARTER = "starter", _("Starter")
        BENCH = "bench", _("Bench Player")
        DNP = "dnp", _("Did Not Play")
        INJURED = "injured", _("Injured")

    athlete = models.ForeignKey(
        Athlete,
        on_delete=models.CASCADE,
        related_name="game_statistics",
        verbose_name=_("Athlete"),
        help_text=_("The athlete these statistics belong to."),
    )
    game = models.ForeignKey(
        "events.Game",
        on_delete=models.CASCADE,
        related_name="detailed_stats",
        verbose_name=_("Game"),
        help_text=_("The game these statistics are from."),
    )

    # Basic Playing Information
    play_status = models.CharField(
        max_length=10,
        choices=PlayStatus.choices,
        default=PlayStatus.BENCH,
        verbose_name=_("Play Status"),
        help_text=_("Whether the player started, came off bench, or didn't play."),
    )
    minutes_played = models.PositiveIntegerField(
        default=0,
        validators=[MaxValueValidator(300)],  # 5 hours max
        verbose_name=_("Minutes Played"),
        help_text=_("Total minutes played in the game."),
    )
    plus_minus = models.IntegerField(
        default=0,
        verbose_name=_("Plus/Minus"),
        help_text=_("Point differential when player was on court."),
    )

    # Shooting Statistics
    field_goals_made = models.PositiveIntegerField(
        default=0,
        validators=[MaxValueValidator(50)],
        verbose_name=_("Field Goals Made"),
        help_text=_("Field goals made by the athlete."),
    )
    field_goals_attempted = models.PositiveIntegerField(
        default=0,
        validators=[MaxValueValidator(100)],
        verbose_name=_("Field Goals Attempted"),
        help_text=_("Field goals attempted by the athlete."),
    )
    three_pointers_made = models.PositiveIntegerField(
        default=0,
        validators=[MaxValueValidator(20)],
        verbose_name=_("3-Pointers Made"),
        help_text=_("Three-point shots made."),
    )
    three_pointers_attempted = models.PositiveIntegerField(
        default=0,
        validators=[MaxValueValidator(30)],
        verbose_name=_("3-Pointers Attempted"),
        help_text=_("Three-point shots attempted."),
    )
    free_throws_made = models.PositiveIntegerField(
        default=0,
        validators=[MaxValueValidator(30)],
        verbose_name=_("Free Throws Made"),
        help_text=_("Free throws made."),
    )
    free_throws_attempted = models.PositiveIntegerField(
        default=0,
        validators=[MaxValueValidator(40)],
        verbose_name=_("Free Throws Attempted"),
        help_text=_("Free throws attempted."),
    )

    # Scoring
    points = models.PositiveIntegerField(
        default=0,
        validators=[MaxValueValidator(200)],
        verbose_name=_("Points"),
        help_text=_("Total points scored."),
    )

    # Rebounding
    offensive_rebounds = models.PositiveIntegerField(
        default=0,
        validators=[MaxValueValidator(25)],
        verbose_name=_("Offensive Rebounds"),
        help_text=_("Offensive rebounds grabbed."),
    )
    defensive_rebounds = models.PositiveIntegerField(
        default=0,
        validators=[MaxValueValidator(25)],
        verbose_name=_("Defensive Rebounds"),
        help_text=_("Defensive rebounds grabbed."),
    )

    # Playmaking & Defense
    assists = models.PositiveIntegerField(
        default=0,
        validators=[MaxValueValidator(50)],
        verbose_name=_("Assists"),
        help_text=_("Assists made."),
    )
    steals = models.PositiveIntegerField(
        default=0,
        validators=[MaxValueValidator(20)],
        verbose_name=_("Steals"),
        help_text=_("Steals made."),
    )
    blocks = models.PositiveIntegerField(
        default=0,
        validators=[MaxValueValidator(20)],
        verbose_name=_("Blocks"),
        help_text=_("Blocks made."),
    )
    turnovers = models.PositiveIntegerField(
        default=0,
        validators=[MaxValueValidator(20)],
        verbose_name=_("Turnovers"),
        help_text=_("Turnovers committed."),
    )

    # Fouls
    personal_fouls = models.PositiveIntegerField(
        default=0,
        validators=[MaxValueValidator(10)],
        verbose_name=_("Personal Fouls"),
        help_text=_("Personal fouls committed."),
    )
    technical_fouls = models.PositiveIntegerField(
        default=0,
        validators=[MaxValueValidator(5)],
        verbose_name=_("Technical Fouls"),
        help_text=_("Technical fouls committed."),
    )
    flagrant_fouls = models.PositiveIntegerField(
        default=0,
        validators=[MaxValueValidator(2)],
        verbose_name=_("Flagrant Fouls"),
        help_text=_("Flagrant fouls committed."),
    )

    # Performance Notes
    performance_rating = models.PositiveIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(10)],
        verbose_name=_("Performance Rating"),
        help_text=_("Subjective performance rating from 1-10 (10 being excellent)."),
    )
    notes = models.TextField(
        blank=True,
        verbose_name=_("Performance Notes"),
        help_text=_("Detailed notes about the player's performance."),
    )

    # Timestamps
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_("Created At"),
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name=_("Updated At"),
    )

    objects = GameStatisticsManager()

    class Meta:
        verbose_name = _("Game Statistics")
        verbose_name_plural = _("Game Statistics")
        unique_together = [["athlete", "game"]]
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["athlete", "game"]),
            models.Index(fields=["game", "-points"]),
            # models.Index(fields=["athlete", "-game__game_datetime"]),
            models.Index(fields=["play_status", "minutes_played"]),
            models.Index(fields=["performance_rating"]),
        ]

    def __str__(self):
        return _("%(athlete)s stats vs %(teams)s") % {
            "athlete": self.athlete,
            "teams": f"{self.game.home_team} vs {self.game.away_team}",
        }

    # Calculated Properties
    @property
    def total_rebounds(self):
        """Calculate total rebounds (offensive + defensive)."""
        return self.offensive_rebounds + self.defensive_rebounds

    @property
    def field_goal_percentage(self):
        """Calculate field goal percentage."""
        if self.field_goals_attempted > 0:
            percentage = self.field_goals_made / self.field_goals_attempted
            return round(percentage * 100, 1)
        return 0.0

    @property
    def three_point_percentage(self):
        """Calculate three-point percentage."""
        if self.three_pointers_attempted > 0:
            percentage = self.three_pointers_made / self.three_pointers_attempted
            return round(percentage * 100, 1)
        return 0.0

    @property
    def free_throw_percentage(self):
        """Calculate free throw percentage."""
        if self.free_throws_attempted > 0:
            percentage = self.free_throws_made / self.free_throws_attempted
            return round(percentage * 100, 1)
        return 0.0

    @property
    def true_shooting_percentage(self):
        """
        Calculate true shooting percentage.
        Formula: Points / (2 * (FGA + 0.44 * FTA)) * 100
        """
        fta_component = 0.44 * self.free_throws_attempted
        denominator = 2 * (self.field_goals_attempted + fta_component)
        if denominator > 0:
            return round((self.points / denominator) * 100, 1)
        return 0.0

    @property
    def effective_field_goal_percentage(self):
        """
        Calculate effective field goal percentage.
        Formula: (FGM + 0.5 * 3PM) / FGA * 100
        """
        if self.field_goals_attempted > 0:
            numerator = self.field_goals_made + 0.5 * self.three_pointers_made
            efg = numerator / self.field_goals_attempted
            return round(efg * 100, 1)
        return 0.0

    @property
    def player_efficiency_rating(self):
        """
        Calculate Player Efficiency Rating (PER).
        Simplified formula: (Points + Rebounds + Assists + Steals + Blocks)
        - (Turnovers + Missed FG + Missed FT)
        """
        made_contributions = (
            self.points + self.total_rebounds + self.assists + self.steals + self.blocks
        )

        missed_shots = (self.field_goals_attempted - self.field_goals_made) + (
            self.free_throws_attempted - self.free_throws_made
        )

        return made_contributions - (self.turnovers + missed_shots)

    @property
    def assist_to_turnover_ratio(self):
        """Calculate assist-to-turnover ratio."""
        if self.turnovers > 0:
            return round(self.assists / self.turnovers, 2)
        return float(self.assists) if self.assists > 0 else 0.0

    @property
    def points_per_minute(self):
        """Calculate points per minute played."""
        if self.minutes_played > 0:
            return round(self.points / self.minutes_played, 2)
        return 0.0

    @property
    def usage_rate(self):
        """
        Estimate usage rate based on field goal attempts and
        free throw attempts. Simplified calculation for individual game.
        """
        fta_component = 0.44 * self.free_throws_attempted
        total_possessions = self.field_goals_attempted + fta_component + self.turnovers
        if self.minutes_played > 0 and total_possessions > 0:
            # This is a simplified version - real usage rate requires
            # team stats
            return round((total_possessions / self.minutes_played) * 100, 1)
        return 0.0

    def clean(self):
        """Validate the game statistics."""
        errors = {}

        # Validate shooting stats
        if self.field_goals_made > self.field_goals_attempted:
            errors["field_goals_made"] = _(
                "Field goals made cannot exceed field goals attempted."
            )

        if self.three_pointers_made > self.three_pointers_attempted:
            errors["three_pointers_made"] = _(
                "Three-pointers made cannot exceed three-pointers attempted."
            )

        if self.free_throws_made > self.free_throws_attempted:
            errors["free_throws_made"] = _(
                "Free throws made cannot exceed free throws attempted."
            )

        # Validate that 3-pointers are included in field goals
        if self.three_pointers_made > self.field_goals_made:
            errors["three_pointers_made"] = _(
                "Three-pointers made cannot exceed total field goals made."
            )

        if self.three_pointers_attempted > self.field_goals_attempted:
            errors["three_pointers_attempted"] = _(
                "Three-pointers attempted cannot exceed total " "field goals attempted."
            )

        # Validate points calculation
        two_point_fgs = self.field_goals_made - self.three_pointers_made
        expected_points = (
            two_point_fgs * 2  # 2-point FGs
            + self.three_pointers_made * 3  # 3-point FGs
            + self.free_throws_made * 1  # Free throws
        )
        # Allow for small rounding differences
        if abs(self.points - expected_points) > 0:
            errors["points"] = _(
                f"Points should equal {expected_points} " "based on shooting stats."
            )

        # Validate play status constraints
        if self.play_status == self.PlayStatus.DNP and self.minutes_played > 0:
            errors["minutes_played"] = _(
                "Player marked as 'Did Not Play' cannot have minutes played."
            )

        if self.play_status == self.PlayStatus.DNP and any(
            [
                self.points,
                self.field_goals_attempted,
                self.assists,
                self.total_rebounds,
                self.steals,
                self.blocks,
            ]
        ):
            errors["play_status"] = _(
                "Player marked as 'Did Not Play' cannot have statistics."
            )

        # Ensure athlete is on one of the teams playing in the game
        if hasattr(self, "athlete") and hasattr(self, "game"):
            athlete_teams = self.athlete.team_history.filter(
                end_date__isnull=True,
            ).values_list("team", flat=True)

            game_teams = [self.game.home_team.id, self.game.away_team.id]

            if not any(team_id in game_teams for team_id in athlete_teams):
                errors["athlete"] = _(
                    "Athlete must be on one of the teams playing in this game."
                )

        if errors:
            raise ValidationError(errors)
