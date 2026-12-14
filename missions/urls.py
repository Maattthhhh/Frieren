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
]
