from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from sports_project.accounts.models import Athlete


class GameManager(models.Manager):
    """Custom manager for Game model."""

    def upcoming(self):
        """Get all upcoming games."""
        return self.get_queryset().filter(game_datetime__gt=timezone.now())

    def completed(self):
        """Get all completed games with scores."""
        return self.get_queryset().filter(
            home_team_score__isnull=False,
            away_team_score__isnull=False,
        )

    def by_team(self, team):
        """Get all games for a specific team."""
        return self.get_queryset().filter(
            models.Q(home_team=team) | models.Q(away_team=team),
        )


class Game(models.Model):
    """
    Represents a single game event between two teams.
    """

    home_team = models.ForeignKey(
        "teams.Team",
        on_delete=models.CASCADE,
        related_name="home_games",
        verbose_name=_("Home team"),
        help_text=_("The team playing at home"),
    )
    away_team = models.ForeignKey(
        "teams.Team",
        on_delete=models.CASCADE,
        related_name="away_games",
        verbose_name=_("Away team"),
        help_text=_("The visiting team"),
    )
    game_datetime = models.DateTimeField(
        verbose_name=_("Game date and time"),
        help_text=_("When the game is scheduled to start"),
    )
    location = models.CharField(
        max_length=200,
        verbose_name=_("Location"),
        help_text=_("Where the game will be played"),
    )
    home_team_score = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name=_("Home team score"),
        help_text=_(
            "Final score for the home team (leave blank if not played)",
        ),
    )
    away_team_score = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name=_("Away team score"),
        help_text=_(
            "Final score for the away team (leave blank if not played)",
        ),
    )

    objects = GameManager()

    class Meta:
        verbose_name = _("Game")
        verbose_name_plural = _("Games")
        ordering = ["-game_datetime"]
        indexes = [
            models.Index(fields=["game_datetime"]),
            models.Index(fields=["home_team", "game_datetime"]),
            models.Index(fields=["away_team", "game_datetime"]),
        ]

    def __str__(self):
        date_str = self.game_datetime.strftime("%Y-%m-%d")
        return _("%(home_team)s vs %(away_team)s on %(date)s") % {
            "home_team": self.home_team,
            "away_team": self.away_team,
            "date": date_str,
        }

    def clean(self):
        """Validate that home and away teams are different."""
        if self.home_team == self.away_team:
            raise ValidationError(
                _("Home team and away team cannot be the same."),
            )

    @property
    def winner(self):
        """
        Determine the winner of the game.

        Returns:
            Team or str: The winning team, "Tie", or None if not played
        """
        if self.home_team_score is None or self.away_team_score is None:
            return None
        if self.home_team_score > self.away_team_score:
            return self.home_team
        if self.away_team_score > self.home_team_score:
            return self.away_team
        return _("Tie")

    @property
    def is_completed(self):
        """Check if the game has been completed."""
        return self.home_team_score is not None and self.away_team_score is not None

    @property
    def is_upcoming(self):
        """Check if the game is scheduled in the future."""
        return self.game_datetime > timezone.now()

    def get_score_display(self):
        """Get a formatted score display."""
        if not self.is_completed:
            return _("Not played")
        return f"{self.home_team_score} - {self.away_team_score}"


class TrainingSessionManager(models.Manager):
    """Custom manager for TrainingSession model."""

    def upcoming(self):
        """Get all upcoming training sessions."""
        return self.get_queryset().filter(start_time__gt=timezone.now())

    def by_team(self, team):
        """Get all training sessions for a specific team."""
        return self.get_queryset().filter(team=team)

    def on_date(self, date):
        """Get all training sessions on a specific date."""
        return self.get_queryset().filter(start_time__date=date)


class TrainingSession(models.Model):
    """
    Represents a single training session.
    """

    title = models.CharField(
        max_length=200,
        verbose_name=_("Title"),
        help_text=_("Name or description of the training session"),
    )
    team = models.ForeignKey(
        "teams.Team",
        on_delete=models.CASCADE,
        related_name="training_sessions",
        verbose_name=_("Team"),
        help_text=_("The team this training session is for"),
    )
    start_time = models.DateTimeField(
        verbose_name=_("Start time"),
        help_text=_("When the training session begins"),
    )
    end_time = models.DateTimeField(
        verbose_name=_("End time"),
        help_text=_("When the training session ends"),
    )
    location = models.CharField(
        max_length=200,
        verbose_name=_("Location"),
        help_text=_("Where the training session takes place"),
    )
    notes = models.TextField(
        blank=True,
        default="",
        verbose_name=_("Notes"),
        help_text=_("Additional notes about the training session"),
    )
    attendees = models.ManyToManyField(
        Athlete,
        through="AttendanceRecord",
        related_name="attended_sessions",
        verbose_name=_("Attendees"),
    )

    objects = TrainingSessionManager()

    class Meta:
        verbose_name = _("Training Session")
        verbose_name_plural = _("Training Sessions")
        ordering = ["-start_time"]
        indexes = [
            models.Index(fields=["start_time"]),
            models.Index(fields=["team", "start_time"]),
        ]

    def __str__(self):
        date_str = self.start_time.strftime("%Y-%m-%d")
        return _("%(title)s on %(date)s") % {
            "title": self.title,
            "date": date_str,
        }

    def clean(self):
        """Validate that end time is after start time."""
        if self.start_time and self.end_time:
            if self.end_time <= self.start_time:
                raise ValidationError(
                    _("End time must be after start time."),
                )

    @property
    def duration(self):
        """Calculate the duration of the training session."""
        if self.start_time and self.end_time:
            return self.end_time - self.start_time
        return None

    @property
    def is_upcoming(self):
        """Check if the training session is in the future."""
        return self.start_time > timezone.now()

    @property
    def is_in_progress(self):
        """Check if the training session is currently happening."""
        now = timezone.now()
        return self.start_time <= now <= self.end_time


class AttendanceRecordManager(models.Manager):
    """Custom manager for AttendanceRecord model."""

    def present(self):
        """Get all present attendance records."""
        return self.get_queryset().filter(
            status=AttendanceRecord.Status.PRESENT,
        )

    def absent(self):
        """Get all absent attendance records (excused and unexcused)."""
        return self.get_queryset().exclude(
            status=AttendanceRecord.Status.PRESENT,
        )

    def by_athlete(self, athlete):
        """Get all attendance records for a specific athlete."""
        return self.get_queryset().filter(athlete=athlete)


class AttendanceRecord(models.Model):
    """
    Tracks athlete attendance at training sessions.
    """

    class Status(models.TextChoices):
        PRESENT = "present", _("Present")
        EXCUSED = "excused", _("Excused")
        UNEXCUSED = "unexcused", _("Unexcused")

    athlete = models.ForeignKey(
        Athlete,
        on_delete=models.CASCADE,
        verbose_name=_("Athlete"),
        help_text=_("The athlete this attendance record is for"),
    )
    session = models.ForeignKey(
        TrainingSession,
        on_delete=models.CASCADE,
        verbose_name=_("Training Session"),
        help_text=_("The training session this attendance record refers to"),
    )
    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.PRESENT,
        verbose_name=_("Status"),
        help_text=_("Whether the athlete was present or absent"),
    )
    notes = models.CharField(
        max_length=255,
        blank=True,
        default="",
        verbose_name=_("Notes"),
        help_text=_("Additional notes about the attendance"),
    )

    objects = AttendanceRecordManager()

    class Meta:
        verbose_name = _("Attendance Record")
        verbose_name_plural = _("Attendance Records")
        unique_together = ("athlete", "session")
        ordering = ["-session__start_time"]
        indexes = [
            models.Index(fields=["athlete", "status"]),
            models.Index(fields=["session", "status"]),
        ]

    def __str__(self):
        return _("%(athlete)s - %(session)s - %(status)s") % {
            "athlete": self.athlete,
            "session": self.session.title,
            "status": self.get_status_display(),
        }
