from .models import SpeciesGrowthCondition

TEMP_TOLERANCE = 2
SALINITY_TOLERANCE = 5


def screen_species(temperature, salinity):
    """Return transparent inclusive rule matches, not ML predictions."""
    matches = SpeciesGrowthCondition.objects.filter(
        min_temp__lte=temperature + TEMP_TOLERANCE,
        max_temp__gte=temperature - TEMP_TOLERANCE,
        salinity_ppt__gte=salinity - SALINITY_TOLERANCE,
        salinity_ppt__lte=salinity + SALINITY_TOLERANCE,
    ).order_by('species_name')
    return [{
        'name': s.species_name, 'desc': s.description, 'ph': s.ideal_ph,
        'min_temp': s.min_temp, 'max_temp': s.max_temp,
        'salinity': s.salinity_ppt, 'source': s.source,
        'temperature_gap': round(max(s.min_temp-temperature, temperature-s.max_temp, 0), 2),
        'salinity_gap': round(abs(s.salinity_ppt-salinity), 2),
    } for s in matches]
