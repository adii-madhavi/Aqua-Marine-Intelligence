import csv
import json

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.decorators import login_required
from django.core.exceptions import RequestDataTooBig
from django.http import HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_GET, require_POST, require_http_methods
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.cache import never_cache
from .forms import RecordForm, ScreeningForm
from .models import MarineRecord, SpeciesGrowthCondition
from .screening import screen_species


@require_GET
@ensure_csrf_cookie
def landing(request):
    return render(request, 'landing.html')


@never_cache
@require_http_methods(["GET", "POST"])
@ensure_csrf_cookie
def home(request):
    screening = ScreeningForm(request.GET or None)
    matches = None
    if screening.is_bound and screening.is_valid():
        matches = screen_species(**screening.cleaned_data)
    record_form = RecordForm()
    if request.method == 'POST':
        if not request.user.is_authenticated:
            return redirect('login')
        record_form = RecordForm(request.POST)
        if record_form.is_valid():
            record = record_form.save(commit=False)
            record.owner = request.user
            record.save()
            messages.success(request, 'Observation saved to your workspace.')
            return redirect('home')
    records = (list(MarineRecord.objects.filter(owner=request.user).order_by('-date_added')[:100])
               if request.user.is_authenticated else [])
    return render(request, 'home.html', {
        'coordinate_plot': coordinate_plot(records),
        'screening': screening, 'matches': matches, 'record_form': record_form, 'records': records,
        'species': SpeciesGrowthCondition.objects.order_by('species_name')[:500],
    })



def coordinate_plot(records):
    """Plot user-entered coordinates locally; no geocoding or tile requests."""
    plotted = [r for r in records if r.latitude is not None and r.longitude is not None]
    if not plotted:
        return None
    lo_lat, hi_lat = min(r.latitude for r in plotted), max(r.latitude for r in plotted)
    lo_lng, hi_lng = min(r.longitude for r in plotted), max(r.longitude for r in plotted)
    lat_pad, lng_pad = max((hi_lat-lo_lat)*0.1, .02), max((hi_lng-lo_lng)*0.1, .02)
    lo_lat, hi_lat = max(-90, lo_lat-lat_pad), min(90, hi_lat+lat_pad)
    lo_lng, hi_lng = max(-180, lo_lng-lng_pad), min(180, hi_lng+lng_pad)
    return {'lo_lat': lo_lat, 'hi_lat': hi_lat, 'lo_lng': lo_lng, 'hi_lng': hi_lng,
            'points': [{'name': r.location, 'sample': r.is_sample,
                        'x': round(30 + 540*(r.longitude-lo_lng)/(hi_lng-lo_lng), 2),
                        'y': round(30 + 220*(hi_lat-r.latitude)/(hi_lat-lo_lat), 2)}
                       for r in plotted]}

@require_http_methods(["GET", "POST"])
def signup(request):
    form = UserCreationForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        login(request, form.save())
        return redirect('home')
    return render(request, 'registration/signup.html', {'form': form})


def json_body(request):
    try:
        data = json.loads(request.body)
    except (ValueError, UnicodeDecodeError, RequestDataTooBig):
        return None
    return data if isinstance(data, dict) else None


@require_POST
def signup_api(request):
    data = json_body(request)
    if not data or not all(isinstance(data.get(key), str) for key in ('username', 'password')):
        return JsonResponse({'message': 'Username and password are required.'}, status=400)
    form = UserCreationForm({'username': data['username'], 'password1': data['password'],
                             'password2': data['password']})
    if not form.is_valid():
        return JsonResponse({'message': 'Account could not be created.', 'errors': form.errors}, status=400)
    login(request, form.save())
    return JsonResponse({'message': 'Account created.'}, status=201)


@require_POST
def login_api(request):
    data = json_body(request)
    if not data or not all(isinstance(data.get(key), str) for key in ('username', 'password')):
        return JsonResponse({'message': 'Username and password are required.'}, status=400)
    user = authenticate(request, username=data['username'], password=data['password'])
    if user is None:
        return JsonResponse({'message': 'Invalid credentials.'}, status=401)
    login(request, user)
    return JsonResponse({'message': 'Login successful.'})


@require_POST
def logout_api(request):
    logout(request)
    return JsonResponse({'message': 'Logged out.'})


@require_GET
def species_api(request):
    return JsonResponse([{
        'name': s.species_name, 'description': s.description, 'min_temp': s.min_temp,
        'max_temp': s.max_temp, 'salinity': s.salinity_ppt, 'ph': s.ideal_ph,
        'source': s.source,
    } for s in SpeciesGrowthCondition.objects.order_by('species_name')[:500]], safe=False)


@require_GET
def recommend_species_api(request):
    form = ScreeningForm({'temperature': request.GET.get('temp'), 'salinity': request.GET.get('salinity')})
    if not form.is_valid():
        return JsonResponse({'message': 'Provide valid temperature and salinity.', 'errors': form.errors}, status=400)
    return JsonResponse(screen_species(**form.cleaned_data), safe=False)


@require_GET
def search_water_body(request):
    query = request.GET.get('name', '')[:100]
    return JsonResponse([{'name': s.species_name, 'desc': s.description} for s in
        SpeciesGrowthCondition.objects.filter(species_name__icontains=query).order_by('species_name')[:100]], safe=False)


@require_POST
def add_record_api(request):
    if not request.user.is_authenticated:
        return JsonResponse({'message': 'Sign in first.'}, status=401)
    data = json_body(request)
    if data is None:
        return JsonResponse({'message': 'Invalid JSON.'}, status=400)
    data = {**data, 'latitude': data.get('lat', data.get('latitude')),
            'longitude': data.get('lng', data.get('longitude'))}
    form = RecordForm(data)
    if not form.is_valid():
        return JsonResponse({'message': 'Check the observation values.', 'errors': form.errors}, status=400)
    record = form.save(commit=False)
    record.owner = request.user
    record.save()
    return JsonResponse({'message': 'Record saved.', 'id': record.pk}, status=201)


@never_cache
@require_GET
def get_all_records(request):
    if not request.user.is_authenticated:
        return JsonResponse({'message': 'Sign in first.'}, status=401)
    records = MarineRecord.objects.filter(owner=request.user).order_by('-date_added').values(
        'id', 'location', 'temperature', 'salinity', 'latitude', 'longitude', 'status', 'is_sample', 'date_added')[:500]
    return JsonResponse(list(records), safe=False)


@login_required
@require_POST
def load_samples(request):
    samples = [
        ('Example coast A', 28, 20, 19.07, 72.88),
        ('Example coast B', 33, 35, 18.93, 72.81),
        ('Example coast C', 25, 42, None, None),
    ]
    for location, temp, salt, lat, lng in samples:
        MarineRecord.objects.get_or_create(owner=request.user, location=location, is_sample=True,
            defaults={'temperature': temp, 'salinity': salt, 'latitude': lat, 'longitude': lng})
    messages.success(request, 'Three synthetic examples loaded (no real sensor observations).')
    return redirect('home')


@never_cache
@login_required
@require_GET
def export_records(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="aqua-observations.csv"'
    writer = csv.writer(response)
    writer.writerow(['location', 'temperature_c', 'salinity_ppt', 'latitude', 'longitude', 'status', 'sample', 'recorded_at'])
    for r in MarineRecord.objects.filter(owner=request.user).order_by('-date_added').iterator():
        # Prevent spreadsheet formula execution for user-controlled location names.
        name = r.location
        if name.lstrip().startswith(('=', '+', '-', '@')) or name.startswith(('\t', '\r', '\n')):
            name = "'" + name
        writer.writerow([name, r.temperature, r.salinity, r.latitude, r.longitude, r.status, r.is_sample, r.date_added.isoformat()])
    return response
