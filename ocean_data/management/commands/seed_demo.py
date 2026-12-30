from django.core.management.base import BaseCommand
from ocean_data.models import SpeciesGrowthCondition


class Command(BaseCommand):
    help = 'Install clearly labelled synthetic reference profiles, without accounts or real measurements.'

    def handle(self, *args, **options):
        source = 'Synthetic software demo; not biological suitability data'
        profiles = [
            ('Demo profile A', 26, 30, 20, 'Moderate salinity example; exact sample match.'),
            ('Demo profile B', 30, 33, 25, 'Boundary example: at 28°C and 20 ppt, both tolerances are inclusive.'),
            ('Demo profile C', 30, 33, 25.1, 'Outside the sample salinity tolerance by 0.1 ppt.'),
            ('Demo profile D', 18, 23, 32, 'Cooler and higher-salinity reference example.'),
        ]
        count = 0
        for name, low, high, salt, description in profiles:
            _, created = SpeciesGrowthCondition.objects.get_or_create(species_name=name, source=source,
                defaults={'description': description, 'min_temp': low, 'max_temp': high,
                          'salinity_ppt': salt, 'ideal_ph': 7.5, 'oxygen_level': 6.0})
            count += created
        self.stdout.write(self.style.SUCCESS(f'{count} new synthetic profiles installed.'))
