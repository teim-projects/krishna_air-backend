
from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator


class CustomerIntelligenceSettings(models.Model):
    """
    Global configuration for the Customer Intelligence module.
    Only one settings record is maintained.
    """

    gross_margin_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        default=None,
        validators=[
            MinValueValidator(0),
            MaxValueValidator(100),
        ],
        help_text="Configured global gross margin percentage (0-100)."
    )
    expected_relationship_duration = models.DecimalField(
    max_digits=5,
    decimal_places=2,
    null=True,
    blank=True,
    default=None,
    validators=[
        MinValueValidator(0.1),
        MaxValueValidator(100)
    ],
    help_text="Expected customer relationship duration in years."
)

    updated_at = models.DateTimeField(auto_now=True)

    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="customer_intelligence_settings_updates"
    )

    class Meta:
        verbose_name = "Customer Intelligence Setting"
        verbose_name_plural = "Customer Intelligence Settings"

    def save(self, *args, **kwargs):
        # Maintain a single global settings record.
        self.pk = 1
        self.full_clean()
        super().save(*args, **kwargs)

    @classmethod
    def get_settings(cls):
        """
        Retrieve the global settings record.
        """
        instance, created = cls.objects.get_or_create(pk=1)
        return instance

    def __str__(self):
        if self.gross_margin_percentage is None:
            return "Customer Intelligence Settings (Margin not configured)"

        return (
            f"Customer Intelligence Settings "
            f"({self.gross_margin_percentage}% margin)"
        )
