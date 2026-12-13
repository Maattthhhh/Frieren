from django.shortcuts import render
from .models import Mission, Operation, Event, Alert
import requests

def dashboard(request):
    try:
        response = requests.get(
            "http://127.0.0.1:5000/api/collatz/pokemon-auctions",
            timeout=5
        )
        response.raise_for_status()
        pokemon_auctions = response.json()
    except requests.RequestException:
        pokemon_auctions = []
    context = {
        "mission_count": Mission.objects.count(),
        "operation_count": Operation.objects.count(),
        "event_count": Event.objects.count(),
        "open_alerts": Alert.objects.filter(status="Open").count(),
        "pokemon_auctions": pokemon_auctions,
        "recent_missions": Mission.objects.order_by("-created_at")[:5],
        "recent_events": Event.objects.order_by("-occurred_at")[:5],
        "recent_alerts": Alert.objects.order_by("-created_at")[:5],
        "recent_operations": Operation.objects.select_related("mission").order_by("-created_at")[:5],
    }
    return render(request, "missions/dashboard.html", context)

def geographic_intelligence(request):
    try:
        response = requests.get(
            "http://127.0.0.1:5000/api/iss",
            timeout=10
        )
        response.raise_for_status()
        iss_records = response.json()
    except requests.RequestException:
        iss_records = []

    context = {
        "iss_records": iss_records,
    }

    return render(
        request,
        "missions/geographic_intelligence.html",
        context
    )

def environmental_investigation(request):
    try:
        response = requests.get(
            "http://127.0.0.1:5000/api/environmental-analysis",
            timeout=10
        )
        response.raise_for_status()
        iss_records = response.json()

    except requests.RequestException:
        iss_records = []

    context = {
        "iss_records": iss_records,
    }

    return render(
        request,
        "missions/environmental_investigation.html",
        context
    )