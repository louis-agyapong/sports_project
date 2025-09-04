from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class Person(models.Model):
    """
    An abstract base class for all people in the system.
    """

    first_name = models.CharField(
        max_length=100,
        verbose_name=_("First name"),
    )
    last_name = models.CharField(
        max_length=100,
        verbose_name=_("Last name"),
    )
    email = models.EmailField(
        unique=True,
        help_text=_("Email address for this person"),
        verbose_name=_("Email"),
        blank=True,
        null=True,
        default=None,
    )
    phone_number = models.CharField(
        max_length=20,
        blank=True,
        default="",
        verbose_name=_("Phone number"),
    )
    date_of_birth = models.DateField(
        blank=True,
        null=True,
        help_text=_("Date of birth"),
        verbose_name=_("Date of birth"),
    )

    class Meta:
        abstract = True

    def __str__(self):
        return self.full_name

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"

    @property
    def age(self):
        if not self.date_of_birth:
            return None
        if self.date_of_birth > timezone.now().date():
            return None
        # Calculate age based on date of birth
        today = timezone.now().date()
        return (
            today.year
            - self.date_of_birth.year
            - (
                (today.month, today.day)
                < (self.date_of_birth.month, self.date_of_birth.day)
            )
        )


class Athlete(Person):
    """
    Represents a student-athlete in the academy.
    """

    height = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        blank=True,
        null=True,
        help_text=_("Height in cm"),
        verbose_name=_("Height"),
    )
    weight = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        blank=True,
        null=True,
        help_text=_("Weight in kg"),
        verbose_name=_("Weight"),
    )
    position = models.CharField(
        max_length=50,
        blank=True,
        default="",
        verbose_name=_("Position"),
    )

    class Meta:
        verbose_name = _("Athlete")
        verbose_name_plural = _("Athletes")

    def get_current_team(self):
        active_membership = self.team_history.filter(end_date__isnull=True).first()
        return active_membership.team if active_membership else None

    def get_career_stats(self):
        return self.performance_metrics.aggregate(
            total_games=models.Count("game"),
            avg_points=models.Avg("points"),
            avg_assists=models.Avg("assists"),
            avg_rebounds=models.Avg("rebounds"),
        )


class Coach(Person):
    """
    Represents a coach in the academy.
    """

    specialization = models.CharField(
        max_length=100,
        blank=True,
        default="",
        verbose_name=_("Specialization"),
    )
    certification_level = models.CharField(
        max_length=100,
        blank=True,
        default="",
        verbose_name=_("Certification level"),
    )
    years_of_experience = models.PositiveIntegerField(
        default=0,
        verbose_name=_("Years of experience"),
    )

    class Meta:
        verbose_name = _("Coach")
        verbose_name_plural = _("Coaches")


class Parent(Person):
    """
    Represents a parent or guardian of an athlete.
    """

    athletes = models.ManyToManyField(
        Athlete,
        through="ParentGuardianRelationship",
        related_name="guardians",
        verbose_name=_("Athletes"),
    )

    class Meta:
        verbose_name = _("Parent")
        verbose_name_plural = _("Parents")


class ParentGuardianRelationship(models.Model):
    """
    Defines the specific relationship between a parent and an athlete.
    """

    parent = models.ForeignKey(
        Parent,
        on_delete=models.CASCADE,
        verbose_name=_("Parent"),
    )
    athlete = models.ForeignKey(
        Athlete,
        on_delete=models.CASCADE,
        verbose_name=_("Athlete"),
    )
    relationship_type = models.CharField(
        max_length=50,
        help_text=_("e.g., Father, Mother, Guardian"),
        verbose_name=_("Relationship type"),
    )

    def __str__(self):
        return _(
            "%(parent)s is the %(relationship_type)s of %(athlete)s",
        ) % {
            "parent": self.parent,
            "relationship_type": self.relationship_type,
            "athlete": self.athlete,
        }
