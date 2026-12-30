from django.core.management.base import BaseCommand
from ocean_data.models import SpeciesGrowthCondition


class Command(BaseCommand):
    help = 'Optionally preserve six unverified named species references from the original project database.'

    def handle(self, *args, **options):
        source = 'Original student project reference; unverified, do not use for farm decisions'
        profiles = [
            ('Tiger Prawn', 23, 27, 35, 8.2, 6),
            ('Arctic Kelp', 8, 12, 34, 8.1, 6),
            ('Atlantic Salmon', 13, 17, 35, 7.8, 6),
            ('Seabass', 18, 22, 35, 8, 6),
            ('Red Mangrove Snapper', 28, 32, 3, 8.1, 6),
            ('Antarctic Silverfish', 3, 7, 35, 8, 6),
        ]
        count = 0
        for name, low, high, salinity, ph, oxygen in profiles:
            _, created = SpeciesGrowthCondition.objects.get_or_create(species_name=name, source=source,
                defaults={'description': 'Unverified legacy profile retained for comparison only.',
                          'min_temp': low, 'max_temp': high, 'salinity_ppt': salinity,
                          'ideal_ph': ph, 'oxygen_level': oxygen})
            count += created
        self.stdout.write(self.style.SUCCESS(f'{count} unverified legacy profiles installed.'))
