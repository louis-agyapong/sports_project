from django.db import models
from django.utils.translation import gettext_lazy as _

from sports_project.accounts.models import Athlete
from sports_project.accounts.models import Coach


class Team(models.Model):
    """
    Represents a basketball team.
    """

    name = models.CharField(
        max_length=100,
        unique=True,
        verbose_name=_("Team name"),
        help_text=_("The official name of the team"),
    )
    description = models.TextField(
        blank=True,
        default="",
        verbose_name=_("Description"),
        help_text=_("Brief description of the team"),
    )

    class Meta:
        verbose_name = _("Team")
        verbose_name_plural = _("Teams")
        ordering = ["name"]

    def __str__(self):
        return self.name

    def get_current_athletes(self):
        """
        Get all athletes currently assigned to this team.

        Returns:
            QuerySet: Athletes with active team membership
        """
        return Athlete.objects.filter(
            team_history__team=self,
            team_history__end_date__isnull=True,
        )

    def get_current_coaches(self):
        """
        Get all coaches currently assigned to this team.

        Returns:
            QuerySet: Coaches with active team assignments
        """
        return Coach.objects.filter(
            team_assignments__team=self,
            team_assignments__end_date__isnull=True,
        )

    def get_win_loss_record(self):
        """
        Calculate win-loss record for this team.

        Returns:
            dict: Dictionary with 'wins' and 'losses' counts

        Note:
            Requires events.models.Game to exist for calculation
        """
        try:
            from sports_project.events.models import Game  # Avoid circular import
        except ImportError:
            return {"wins": 0, "losses": 0}

        wins = (
            Game.objects.filter(
                home_team=self,
                home_team_score__gt=models.F("away_team_score"),
            ).count()
            + Game.objects.filter(
                away_team=self,
                away_team_score__gt=models.F("home_team_score"),
            ).count()
        )
        losses = (
            Game.objects.filter(
                home_team=self,
                home_team_score__lt=models.F("away_team_score"),
            ).count()
            + Game.objects.filter(
                away_team=self,
                away_team_score__lt=models.F("home_team_score"),
            ).count()
        )
        return {"wins": wins, "losses": losses}


class CoachAssignmentManager(models.Manager):
    """Custom manager for CoachAssignment model."""

    def get_active(self):
        """Get all active coach assignments (without end date)."""
        return self.get_queryset().filter(end_date__isnull=True)

    def get_by_role(self, role):
        """Get assignments by specific role."""
        return self.get_queryset().filter(role=role)


class CoachAssignment(models.Model):
    """
    Tracks the history of coaches assigned to a team.
    """

    class CoachRole(models.TextChoices):
        HEAD_COACH = "head_coach", _("Head Coach")
        ASSISTANT_COACH = "assistant_coach", _("Assistant Coach")
        SPECIALIST = "specialist", _("Specialist")

    team = models.ForeignKey(
        Team,
        on_delete=models.CASCADE,
        related_name="coach_assignments",
        verbose_name=_("Team"),
    )
    coach = models.ForeignKey(
        Coach,
        on_delete=models.CASCADE,
        related_name="team_assignments",
        verbose_name=_("Coach"),
    )
    role = models.CharField(
        max_length=50,
        choices=CoachRole.choices,
        default=CoachRole.HEAD_COACH,
        verbose_name=_("Role"),
        help_text=_("The role of the coach on this team"),
    )
    start_date = models.DateField(
        verbose_name=_("Start date"),
        help_text=_("Date when the coach assignment started"),
    )
    end_date = models.DateField(
        null=True,
        blank=True,
        verbose_name=_("End date"),
        help_text=_(
            "Date when the coach assignment ended (leave blank for active)",
        ),
    )

    objects = CoachAssignmentManager()

    class Meta:
        verbose_name = _("Coach Assignment")
        verbose_name_plural = _("Coach Assignments")
        ordering = ["-start_date"]
        indexes = [
            models.Index(fields=["team", "end_date"]),
            models.Index(fields=["coach", "end_date"]),
        ]

    def __str__(self):
        return _("%(coach)s as %(role)s for %(team)s") % {
            "coach": self.coach,
            "role": self.get_role_display(),
            "team": self.team,
        }

    @property
    def is_active(self):
        """Check if this assignment is currently active."""
        return self.end_date is None


class TeamMembershipManager(models.Manager):
    """Custom manager for TeamMembership model."""

    def get_active(self):
        """Get all active team memberships (without end date)."""
        return self.get_queryset().filter(end_date__isnull=True)

    def get_by_team(self, team):
        """Get all memberships for a specific team."""
        return self.get_queryset().filter(team=team)


class TeamMembership(models.Model):
    """
    Tracks the history of an athlete's membership on teams.
    """

    athlete = models.ForeignKey(
        Athlete,
        on_delete=models.CASCADE,
        related_name="team_history",
        verbose_name=_("Athlete"),
    )
    team = models.ForeignKey(
        Team,
        on_delete=models.CASCADE,
        related_name="members",
        verbose_name=_("Team"),
    )
    start_date = models.DateField(
        verbose_name=_("Start date"),
        help_text=_("Date when the athlete joined the team"),
    )
    end_date = models.DateField(
        null=True,
        blank=True,
        verbose_name=_("End date"),
        help_text=_(
            "Date when the athlete left the team (leave blank for active)",
        ),
    )

    objects = TeamMembershipManager()

    class Meta:
        verbose_name = _("Team Membership")
        verbose_name_plural = _("Team Memberships")
        ordering = ["-start_date"]
        unique_together = ("athlete", "end_date")
        indexes = [
            models.Index(fields=["athlete", "end_date"]),
            models.Index(fields=["team", "end_date"]),
        ]

    def __str__(self):
        return _("%(athlete)s on %(team)s since %(start_date)s") % {
            "athlete": self.athlete,
            "team": self.team,
            "start_date": self.start_date,
        }

    @property
    def is_active(self):
        """Check if this membership is currently active."""
        return self.end_date is None
