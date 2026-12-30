from django.contrib import admin
from .models import MarineRecord, SpeciesGrowthCondition


@admin.register(MarineRecord)
class MarineRecordAdmin(admin.ModelAdmin):
    list_display = ('location', 'owner', 'temperature', 'salinity', 'status', 'is_sample', 'date_added')
    list_filter = ('status', 'is_sample')
    search_fields = ('location', 'owner__username')
    readonly_fields = ('status', 'date_added')


@admin.register(SpeciesGrowthCondition)
class SpeciesAdmin(admin.ModelAdmin):
    list_display = ('species_name', 'min_temp', 'max_temp', 'salinity_ppt', 'source')
    search_fields = ('species_name', 'source')
