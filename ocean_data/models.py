from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models


# Retained because the historical migration imports this function.
def validate_coastal_only(value):
    coastal_terms = ['coast', 'beach', 'bay', 'sea', 'ocean', 'creek', 'harbor', 'port']
    if not any(term in value.lower() for term in coastal_terms):
        raise ValidationError("Please enter a valid coastal area name.")


def limits(low, high):
    return [MinValueValidator(low), MaxValueValidator(high)]


class MarineRecord(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                              on_delete=models.CASCADE, related_name='marine_records')
    location = models.CharField(max_length=100)
    latitude = models.FloatField(null=True, blank=True, validators=limits(-90, 90))
    longitude = models.FloatField(null=True, blank=True, validators=limits(-180, 180))
    temperature = models.FloatField(validators=limits(-5, 60))
    salinity = models.FloatField(validators=limits(0, 100))
    status = models.CharField(max_length=50)
    is_sample = models.BooleanField(default=False)
    date_added = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["owner", "location"], condition=models.Q(is_sample=True), name="unique_sample_per_owner")]

    def clean(self):
        if (self.latitude is None) != (self.longitude is None):
            raise ValidationError("Enter both coordinates or leave both blank.")

    def save(self, *args, **kwargs):
        # These educational screening flags are not a water-safety assessment.
        self.status = 'REVIEW' if self.temperature > 30 or self.salinity > 40 else 'WITHIN LIMITS'
        super().save(*args, **kwargs)

    def __str__(self):
        return self.location


class SpeciesGrowthCondition(models.Model):
    species_name = models.CharField(max_length=100)
    description = models.TextField()
    min_temp = models.FloatField(validators=limits(-5, 60))
    max_temp = models.FloatField(validators=limits(-5, 60))
    ideal_ph = models.FloatField(validators=limits(0, 14))
    salinity_ppt = models.FloatField(default=35.0, validators=limits(0, 100))
    oxygen_level = models.FloatField(default=6.0, validators=limits(0, 30))
    source = models.CharField(max_length=250, default='Unverified legacy reference')

    def clean(self):
        if self.min_temp is not None and self.max_temp is not None and self.min_temp > self.max_temp:
            raise ValidationError({'max_temp': 'Maximum cannot be less than minimum.'})

    def __str__(self):
        return self.species_name
