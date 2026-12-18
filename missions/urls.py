from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path(
        'geographic-intelligence/',
        views.geographic_intelligence,
        name='geographic_intelligence'
    ),
    path(
        'environmental-investigation/',
        views.environmental_investigation,
        name='environmental_investigation'
    ),
    path(
        'maritime-intelligence/',
        views.maritime_intelligence,
        name='maritime_intelligence'
    ),
    path(
        "historical-incidents/scan/",
        views.run_historical_incident_scan,
        name="historical_incident_scan"
    ),
    path(
        "historical-incident-analysis/",
        views.historical_incident_analysis,
        name="historical_incident_analysis"
    ),
    path(
        "commodity-research/",
        views.commodity_research,
        name="commodity_research"
    ),
]
