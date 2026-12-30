from django import forms
from .models import MarineRecord


class ScreeningForm(forms.Form):
    temperature = forms.FloatField(min_value=-5, max_value=60, label='Temperature (°C)')
    salinity = forms.FloatField(min_value=0, max_value=100, label='Salinity (ppt)')


class RecordForm(forms.ModelForm):
    class Meta:
        model = MarineRecord
        fields = ('location', 'temperature', 'salinity', 'latitude', 'longitude')
        labels = {'temperature': 'Temperature (°C)', 'salinity': 'Salinity (ppt)',
                  'latitude': 'Latitude (optional)', 'longitude': 'Longitude (optional)'}

    def clean_location(self):
        return self.cleaned_data['location'].strip()
