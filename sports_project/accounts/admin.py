from django.contrib import admin
from django.utils.translation import gettext_lazy as _

from sports_project.accounts.models import Athlete
from sports_project.accounts.models import Coach
from sports_project.accounts.models import Parent
from sports_project.accounts.models import ParentGuardianRelationship


class PersonAdminMixin:
    """
    Mixin class for common Person model admin functionality.
    """

    def full_name(self, obj):
        """Display full name in admin list."""
        return obj.full_name

    full_name.short_description = _("Full name")
    full_name.admin_order_field = "first_name"

    def get_age(self, obj):
        """Display age in admin list."""
        return obj.age

    get_age.short_description = _("Age")
    get_age.admin_order_field = "date_of_birth"


class ParentGuardianRelationshipInline(admin.TabularInline):
    """
    Inline admin for ParentGuardianRelationship.
    """

    model = ParentGuardianRelationship
    extra = 1
    verbose_name = _("Guardian relationship")
    verbose_name_plural = _("Guardian relationships")
    autocomplete_fields = ["parent", "athlete"]


@admin.register(Athlete)
class AthleteAdmin(PersonAdminMixin, admin.ModelAdmin):
    """
    Admin configuration for Athlete model.
    """

    list_display = [
        "full_name",
        "email",
        "position",
        "height",
        "weight",
        "get_age",
        "get_current_team",
    ]
    list_filter = [
        "position",
        "date_of_birth",
    ]
    search_fields = [
        "first_name",
        "last_name",
        "email",
        "position",
    ]
    autocomplete_fields = []

    fieldsets = (
        (
            _("Personal Information"),
            {
                "fields": (
                    ("first_name", "last_name"),
                    "email",
                    "phone_number",
                    "date_of_birth",
                ),
            },
        ),
        (
            _("Athletic Profile"),
            {
                "fields": (
                    "position",
                    ("height", "weight"),
                ),
                "description": _(
                    "Physical and positional information for the athlete.",
                ),
            },
        ),
    )

    readonly_fields = ["get_age"]
    inlines = [ParentGuardianRelationshipInline]

    def get_current_team(self, obj):
        """Display current team in admin list."""
        team = obj.get_current_team()
        return team.name if team else _("No team")

    get_current_team.short_description = _("Current team")


@admin.register(Coach)
class CoachAdmin(PersonAdminMixin, admin.ModelAdmin):
    """
    Admin configuration for Coach model.
    """

    list_display = [
        "full_name",
        "email",
        "specialization",
        "certification_level",
        "years_of_experience",
        "get_age",
    ]
    list_filter = [
        "specialization",
        "certification_level",
        "years_of_experience",
        "date_of_birth",
    ]
    search_fields = [
        "first_name",
        "last_name",
        "email",
        "specialization",
        "certification_level",
    ]
    autocomplete_fields = []

    fieldsets = (
        (
            _("Personal Information"),
            {
                "fields": (
                    ("first_name", "last_name"),
                    "email",
                    "phone_number",
                    "date_of_birth",
                ),
            },
        ),
        (
            _("Professional Information"),
            {
                "fields": (
                    "specialization",
                    "certification_level",
                    "years_of_experience",
                ),
                "description": _(
                    "Professional qualifications and experience details.",
                ),
            },
        ),
    )

    readonly_fields = ["get_age"]


@admin.register(Parent)
class ParentAdmin(PersonAdminMixin, admin.ModelAdmin):
    """
    Admin configuration for Parent model.
    """

    list_display = [
        "full_name",
        "email",
        "phone_number",
        "get_athlete_count",
        "get_age",
    ]
    list_filter = [
        "date_of_birth",
    ]
    search_fields = [
        "first_name",
        "last_name",
        "email",
        "phone_number",
    ]
    autocomplete_fields = []

    fieldsets = (
        (
            _("Personal Information"),
            {
                "fields": (
                    ("first_name", "last_name"),
                    "email",
                    "phone_number",
                    "date_of_birth",
                ),
                "description": _(
                    "Guardian relationships are managed through the "
                    "Guardian Relationships section below.",
                ),
            },
        ),
    )

    readonly_fields = ["get_age"]
    inlines = [ParentGuardianRelationshipInline]

    def get_athlete_count(self, obj):
        """Display number of athletes this parent is guardian for."""
        return obj.athletes.count()

    get_athlete_count.short_description = _("Number of athletes")


@admin.register(ParentGuardianRelationship)
class ParentGuardianRelationshipAdmin(admin.ModelAdmin):
    """
    Admin configuration for ParentGuardianRelationship model.
    """

    list_display = [
        "parent",
        "athlete",
        "relationship_type",
    ]
    list_filter = [
        "relationship_type",
    ]
    search_fields = [
        "parent__first_name",
        "parent__last_name",
        "athlete__first_name",
        "athlete__last_name",
        "relationship_type",
    ]
    autocomplete_fields = ["parent", "athlete"]

    fieldsets = (
        (
            _("Relationship Details"),
            {
                "fields": (
                    ("parent", "athlete"),
                    "relationship_type",
                ),
                "description": _(
                    "Define the specific relationship between a parent/"
                    "guardian and an athlete.",
                ),
            },
        ),
    )


# Customize admin site headers
admin.site.site_header = _("Sports Academy Administration")
admin.site.site_title = _("Sports Academy Admin")
admin.site.index_title = _("Welcome to Sports Academy Administration")
