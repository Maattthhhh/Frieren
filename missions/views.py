from django.shortcuts import render
from django.http import JsonResponse
from django.utils import timezone
from .models import Mission, Operation, Event, Alert, Asset, HistoricalIncident
import requests
import math
import time
from datetime import datetime, timedelta, timezone as dt_timezone
from django.core.paginator import Paginator

def dashboard(request):
    try:
        response = requests.get(
            "http://127.0.0.1:5002/api/collatz/pokemon-auctions",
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
            "http://127.0.0.1:5002/api/iss",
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
            "http://127.0.0.1:5002/api/environmental-analysis",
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

def haversine_distance(lat1, lon1, lat2, lon2):
    # Earth radius in nautical miles
    earth_radius = 3440.065

    lat1 = math.radians(float(lat1))
    lon1 = math.radians(float(lon1))
    lat2 = math.radians(float(lat2))
    lon2 = math.radians(float(lon2))

    lat_difference = lat2 - lat1
    lon_difference = lon2 - lon1

    a = (
        math.sin(lat_difference / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(lon_difference / 2) ** 2
    )

    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return earth_radius * c

def minimum_vessel_count(observations, speed_knots):
    # Sort observations chronologically
    observations = sorted(
        observations,
        key=lambda item: item["observed_datetime"]
    )

    count = len(observations)

    # Each observation can connect to a later reachable observation
    connections = [[] for _ in range(count)]

    for i in range(count):
        for j in range(i + 1, count):

            first = observations[i]
            second = observations[j]

            elapsed_hours = (
                second["observed_datetime"]
                - first["observed_datetime"]
            ).total_seconds() / 3600

            if elapsed_hours <= 0:
                continue

            distance = haversine_distance(
                first["latitude"],
                first["longitude"],
                second["latitude"],
                second["longitude"]
            )

            required_speed = distance / elapsed_hours

            if required_speed <= speed_knots:
                connections[i].append(j)

    # Maximum bipartite matching
    matched_observations = [-1] * count

    def find_match(observation_index, visited):
        for next_index in connections[observation_index]:

            if visited[next_index]:
                continue

            visited[next_index] = True

            if (
                matched_observations[next_index] == -1
                or find_match(
                    matched_observations[next_index],
                    visited
                )
            ):
                matched_observations[next_index] = observation_index
                return True

        return False

    matches = 0

    for i in range(count):
        visited = [False] * count

        if find_match(i, visited):
            matches += 1

    return count - matches

def assign_pokemon_to_vessels(observations, vessels):
    vessel_assignments = []

    # Only use vessels with known speed AND cargo capacity
    for vessel in vessels:
        if vessel.capacity_tons is None:
            continue

        vessel_assignments.append({
            "name": vessel.name,
            "registry_code": vessel.registry_code,
            "asset_type": vessel.asset_type,
            "speed": float(vessel.cruising_speed_knots),
            "capacity_kg": float(vessel.capacity_tons) * 1000,
            "total_weight": 0,
            "remaining_capacity": float(vessel.capacity_tons) * 1000,
            "pokemon": [],
            "last_observation": None
        })

    unassigned = []

    # Process observations chronologically
    for observation in observations:

        try:
            weight = float(observation["weight_kg"])
        except (TypeError, ValueError, KeyError):
            observation["assignment_status"] = "Missing weight"
            unassigned.append(observation)
            continue

        if weight <= 0:
            observation["assignment_status"] = "Invalid weight"
            unassigned.append(observation)
            continue

        possible_vessels = []

        for vessel in vessel_assignments:

            # Check remaining cargo capacity
            if vessel["remaining_capacity"] < weight:
                continue

            previous = vessel["last_observation"]

            required_speed = 0
            distance = 0

            if previous is not None:

                elapsed_hours = (
                    observation["observed_datetime"]
                    - previous["observed_datetime"]
                ).total_seconds() / 3600

                distance = haversine_distance(
                    previous["latitude"],
                    previous["longitude"],
                    observation["latitude"],
                    observation["longitude"]
                )

                # A vessel cannot travel backwards in time
                if elapsed_hours < 0:
                    continue

                # Simultaneous observations are only possible
                # at the same coordinates
                if elapsed_hours == 0:
                    if distance > 0.01:
                        continue
                else:
                    required_speed = distance / elapsed_hours

                    if required_speed > vessel["speed"]:
                        continue

            # Prefer continuing an existing route.
            # If none is possible, use an unused vessel.
            route_started = previous is not None

            possible_vessels.append((
                0 if route_started else 1,
                required_speed,
                vessel["remaining_capacity"] - weight,
                vessel,
                distance
            ))

        if not possible_vessels:
            observation["assignment_status"] = "Unassigned"
            unassigned.append(observation)
            continue

        # Select the best eligible vessel
        possible_vessels.sort(
            key=lambda item: (item[0], item[1], item[2])
        )

        selected = possible_vessels[0]
        vessel = selected[3]
        distance = selected[4]

        # Record the assignment
        vessel["pokemon"].append({
            "name": observation["pokemon_name"],
            "pokemon_id": observation["pokemon_id"],
            "weight_kg": weight,
            "location": observation["location"],
            "latitude": observation["latitude"],
            "longitude": observation["longitude"],
            "observed_at": observation["observed_at"],
            "distance_from_previous_nm": round(distance, 2),
            "required_speed_knots": round(selected[1], 2)
        })

        vessel["total_weight"] += weight
        vessel["remaining_capacity"] -= weight
        vessel["last_observation"] = observation

        observation["assignment_status"] = vessel["name"]

    # Remove unused vessels from the assignment display
    vessel_assignments = [
        vessel for vessel in vessel_assignments
        if vessel["pokemon"]
    ]

    for vessel in vessel_assignments:
        vessel["pokemon_count"] = len(vessel["pokemon"])
        vessel["total_weight"] = round(vessel["total_weight"], 2)
        vessel["remaining_capacity"] = round(
            vessel["remaining_capacity"], 2
        )

    return vessel_assignments, unassigned

def classify_incident(title):
    title = (title or "").lower()

    incident_keywords = {
        "Fire": ["fire", "wildfire", "blaze"],
        "Flood": ["flood", "flooding"],
        "Storm": ["storm", "hurricane", "typhoon", "tornado"],
        "Earthquake": ["earthquake", "seismic"],
        "Explosion": ["explosion", "blast"],
        "Accident": ["accident", "collision", "crash"],
        "Violence": ["attack", "shooting", "bombing"],
        "Pollution": ["oil spill", "chemical spill", "pollution"],
        "Disease": ["outbreak", "epidemic", "pandemic"],
        "Protest": ["protest", "demonstration", "riot"]
    }

    for category, keywords in incident_keywords.items():
        if any(keyword in title for keyword in keywords):
            return category

    return "Other"


def build_match_notes(incident_category, pokemon):
    pokemon_types = pokemon.get("types", [])
    abilities = pokemon.get("abilities", [])

    category_type_matches = {
        "Fire": ["fire"],
        "Flood": ["water"],
        "Storm": ["electric", "water"],
        "Earthquake": ["ground", "rock"],
        "Explosion": ["fire"],
        "Pollution": ["poison"]
    }

    possible_types = category_type_matches.get(
        incident_category,
        []
    )

    matched_types = [
        pokemon_type
        for pokemon_type in pokemon_types
        if pokemon_type in possible_types
    ]

    notes = []

    if matched_types:
        notes.append(
            "Possible thematic type association: "
            + ", ".join(matched_types) + ". "
        )

    if abilities:
        notes.append(
            "Pokémon abilities for manual review: "
            + ", ".join(abilities) + ". "
        )

    if not notes:
        notes.append(
            "No direct type association identified. Manual review required."
        )

    notes.append(
        ". Investigative lead only. This does not establish a connection "
        "between the Pokémon and the reported incident."
    )

    return ". ".join(notes)

def run_historical_incident_scan(request):

    # Retrieve the existing maritime observations
    try:
        response = requests.get(
            "http://127.0.0.1:5002/api/maritime-observations",
            timeout=15
        )
        response.raise_for_status()
        observations = response.json()

    except requests.RequestException as error:
        return JsonResponse({
            "error": "Could not retrieve maritime observations.",
            "details": str(error)
        }, status=502)

    # Retrieve Pokémon types and abilities, once
    try:
        response = requests.get(
            "http://127.0.0.1:5002/api/environmental-analysis",
            timeout=15
        )
        response.raise_for_status()
        environmental_records = response.json()

    except requests.RequestException as error:
        return JsonResponse({
            "error": "Could not retrieve environmental analysis.",
            "details": str(error)
        }, status=502)

    # Organize Pokémon information by ISS record ID
    pokemon_by_iss = {}

    for record in environmental_records:
        pokemon_by_iss[record["id"]] = record.get(
            "associated_pokemon",
            []
        )

    saved_count = 0
    duplicate_count = 0
    skipped_count = 0
    failed_count = 0

    gdelt_url = "https://api.gdeltproject.org/api/v2/doc/doc"

    # GDELT DOC article search covers approximately the latest 3 months
    oldest_search_date = (
        datetime.now(dt_timezone.utc) - timedelta(days=90)
    )

    for observation in observations:

        location = (
            observation.get("location") or ""
        ).replace(
            "The International Space Station is currently near ",
            ""
        ).rstrip(" ,")

        observed_at = observation.get("observed_at")
        iss_record_id = observation.get("iss_record_id")

        if not location or not observed_at or not iss_record_id:
            skipped_count += 1
            continue

        try:
            observed_datetime = datetime.fromisoformat(
                observed_at
            )

            # Assume timestamps without timezone information are UTC
            if timezone.is_naive(observed_datetime):
                observed_datetime = observed_datetime.replace(
                    tzinfo=dt_timezone.utc
                )
            else:
                observed_datetime = observed_datetime.astimezone(
                    dt_timezone.utc
                )

        except (ValueError, TypeError):
            skipped_count += 1
            continue

        # GDELT DOC cannot search article coverage older than 3 months
        if observed_datetime < oldest_search_date:
            skipped_count += 1
            continue

        # Each observation gets its own three-day lookback window
        search_end = observed_datetime
        search_start = search_end - timedelta(days=3)

        # Find the Pokémon associated with this ISS observation
        associated_pokemon = pokemon_by_iss.get(
            iss_record_id,
            []
        )

        pokemon = next(
            (
                item for item in associated_pokemon
                if item.get("pokemon_id") == observation.get("pokemon_id")
            ),
            {}
        )

        # Search the existing location description directly
        query = (
            f'"{location}" '
            '(fire OR flood OR storm OR earthquake OR explosion '
            'OR accident OR attack OR pollution OR outbreak OR protest)'
        )

        params = {
            "query": query,
            "mode": "ArtList",
            "format": "json",
            "startdatetime": search_start.strftime("%Y%m%d%H%M%S"),
            "enddatetime": search_end.strftime("%Y%m%d%H%M%S"),
            "maxrecords": 50,
            "sort": "DateDesc"
        }

        try:
            response = requests.get(
                gdelt_url,
                params=params,
                timeout=30
            )
            response.raise_for_status()

            articles = response.json().get("articles", [])

        except (requests.RequestException, ValueError):
            failed_count += 1
            continue

        for article in articles:

            article_url = article.get("url")
            article_title = article.get("title")

            if not article_url or not article_title:
                continue

            # Prevent duplicate articles for the same observation
            if HistoricalIncident.objects.filter(
                observation_id=iss_record_id,
                article_url=article_url
            ).exists():
                duplicate_count += 1
                continue

            incident_category = classify_incident(
                article_title
            )

            match_notes = build_match_notes(
                incident_category,
                pokemon
            )

            HistoricalIncident.objects.create(
                observation_id=iss_record_id,
                pokemon_id=observation["pokemon_id"],
                pokemon_name=observation["pokemon_name"],
                location=location,
                observed_at=observed_datetime,
                article_title=article_title,
                article_url=article_url,
                source_domain=article.get("domain", ""),
                gdelt_seen_at=article.get("seendate", ""),
                search_start=search_start,
                search_end=search_end,
                incident_category=incident_category,
                match_notes=match_notes
            )

            saved_count += 1

        # Avoid sending requests too quickly to GDELT
        time.sleep(5)

    return JsonResponse({
        "message": "Historical incident scan completed.",
        "observations_received": len(observations),
        "articles_saved": saved_count,
        "duplicates_skipped": duplicate_count,
        "observations_skipped": skipped_count,
        "search_failures": failed_count
    })

def maritime_intelligence(request):
    try:
        response = requests.get(
            "http://127.0.0.1:5002/api/maritime-observations",
            timeout=15
        )
        response.raise_for_status()
        raw_observations = response.json()

    except requests.RequestException:
        raw_observations = []

    observations = []

    for record in raw_observations:
        try:
            if (
                record.get("latitude") is None
                or record.get("longitude") is None
                or record.get("observed_at") is None
            ):
                continue

            # Parse timestamp first
            record["observed_datetime"] = datetime.fromisoformat(
                record["observed_at"]
            )

            # Clean location description
            record["location"] = (
                (record.get("location") or "")
                .replace(
                    "The International Space Station is currently near ",
                    ""
                )
                .rstrip(" ,")
            )

            # Append only after all required fields are processed
            observations.append(record)

        except (KeyError, ValueError, TypeError):
            continue

    observations.sort(
        key=lambda item: item["observed_datetime"]
    )

    total_weight = sum(
        float(record["weight_kg"] or 0)
        for record in observations
    )

    vessels = Asset.objects.filter(
        asset_type__in=["Cargo", "Fishing", "Research"]
    ).exclude(
        cruising_speed_knots__isnull=True
    )
    # New Pokémon-to-vessel assignment calculation
    vessel_assignments, unassigned_observations = (
        assign_pokemon_to_vessels(observations, vessels)
    )

    vessel_results = []

    for vessel in vessels:

        speed = float(vessel.cruising_speed_knots)

        minimum_count = minimum_vessel_count(
            observations,
            speed
        )

        capacity_kg = (
            float(vessel.capacity_tons) * 1000
            if vessel.capacity_tons is not None
            else None
        )

        capacity_lower_bound = (
            math.ceil(total_weight / capacity_kg)
            if capacity_kg and total_weight > 0
            else None
        )

        vessel_results.append({
            "name": vessel.name,
            "registry_code": vessel.registry_code,
            "asset_type": vessel.asset_type,
            "speed": speed,
            "capacity_tons": vessel.capacity_tons,
            "minimum_vessels_for_routes": minimum_count,
            "capacity_lower_bound": capacity_lower_bound
        })

    context = {
        "observations": observations,
        "observation_count": len(observations),
        "total_weight": total_weight,
        "vessel_results": vessel_results,

        # New assignment results
        "vessel_assignments": vessel_assignments,
        "unassigned_observations": unassigned_observations,
        "assigned_count": sum(
            vessel["pokemon_count"]
            for vessel in vessel_assignments
        )
    }

    return render(
        request,
        "missions/maritime_intelligence.html",
        context
    )

def commodity_research(request):
    try:
        response = requests.get(
            "http://127.0.0.1:5001/commodity_research",
            timeout=30
        )
        response.raise_for_status()

        data = response.json()

        context = {
            "commodity_research": data.get(
                "commodity_research", []
            ),
            "total_pokemon": data.get("total_pokemon", 0),
            "api_error": None
        }

    except requests.RequestException as error:
        context = {
            "commodity_research": [],
            "total_pokemon": 0,
            "api_error": str(error)
        }

    return render(
        request,
        "missions/commodity_research.html",
        context
    )

def historical_incident_analysis(request):
    observations_by_id = {}
    pokemon_by_iss = {}
    api_errors = []

    # Retrieve ISS coordinates and assigned Pokémon.
    try:
        response = requests.get(
            "http://127.0.0.1:5002/api/maritime-observations",
            timeout=15
        )
        response.raise_for_status()

        for item in response.json():
            observation_id = item.get("iss_record_id")

            if observation_id is not None:
                observations_by_id[str(observation_id)] = item

    except (requests.RequestException, ValueError) as error:
        api_errors.append(
            f"Could not retrieve ISS coordinates: {error}"
        )

    # Retrieve Pokémon types and abilities.
    try:
        response = requests.get(
            "http://127.0.0.1:5002/api/environmental-analysis",
            timeout=15
        )
        response.raise_for_status()

        for record in response.json():
            observation_id = record.get("id")

            if observation_id is not None:
                pokemon_by_iss[str(observation_id)] = (
                    record.get("associated_pokemon", [])
                )

    except (requests.RequestException, ValueError) as error:
        api_errors.append(
            f"Could not retrieve Pokémon types and abilities: {error}"
        )

    # Retrieve existing historical incident records.
    incidents = HistoricalIncident.objects.all().order_by(
        "observed_at",
        "pokemon_name",
        "article_title"
    )

    groups = {}
    category_counts = {}

    for incident in incidents:
        observation_id = str(incident.observation_id)

        category = incident.incident_category or "Unclassified"
        category_counts[category] = (
            category_counts.get(category, 0) + 1
        )

        observation = observations_by_id.get(observation_id, {})

        # Create one group for each ISS observation.
        if observation_id not in groups:
            groups[observation_id] = {
                "observation_id": incident.observation_id,
                "pokemon_id": incident.pokemon_id,
                "pokemon_name": incident.pokemon_name,
                "location": observation.get(
                    "location", incident.location
                ),
                "latitude": observation.get("latitude"),
                "longitude": observation.get("longitude"),
                "observed_at": incident.observed_at,
                "types": [],
                "abilities": [],
                "articles": []
            }

            # Find the Pokémon assigned to this ISS observation.
            associated_pokemon = pokemon_by_iss.get(
                observation_id, []
            )

            pokemon = next(
                (
                    item for item in associated_pokemon
                    if str(item.get("pokemon_id")) == str(incident.pokemon_id)
                ),
                {}
            )

            groups[observation_id]["types"] = pokemon.get(
                "types", []
            )

            groups[observation_id]["abilities"] = pokemon.get(
                "abilities", []
            )

        # Add each saved article to its observation group.
        groups[observation_id]["articles"].append({
            "title": incident.article_title,
            "url": incident.article_url,
            "source_domain": incident.source_domain,
            "gdelt_seen_at": incident.gdelt_seen_at,
            "incident_category": category,
            "match_notes": incident.match_notes,
            "status": incident.status
        })

    observation_groups = list(groups.values())

    # Paginate articles independently for each observation.
    for group in observation_groups:

        paginator = Paginator(group["articles"], 10)

        page_number = request.GET.get(
            f"page_{group['observation_id']}", 1
        )

        group["article_page"] = paginator.get_page(page_number)
    
    # Handle AJAX requests for article pagination.
    if request.headers.get("x-requested-with") == "XMLHttpRequest":

        observation_id = request.GET.get("open_observation")

        selected_group = next(
            (
                group for group in observation_groups
                if str(group["observation_id"]) == str(observation_id)
            ),
            None
        )

        if selected_group:

            article_page = selected_group["article_page"]

            return JsonResponse({
                "observation_id": selected_group["observation_id"],
                "articles": [
                    {
                        "title": article["title"],
                        "url": article["url"],
                        "incident_category": article["incident_category"],
                        "source_domain": article["source_domain"],
                        "status": article["status"],
                        "gdelt_seen_at": str(article["gdelt_seen_at"])
                            if article["gdelt_seen_at"] else "",
                        "match_notes": article["match_notes"]
                    }
                    for article in article_page
                ],
                "current_page": article_page.number,
                "num_pages": article_page.paginator.num_pages,
                "page_range": list(article_page.paginator.page_range),
                "has_previous": article_page.has_previous(),
                "has_next": article_page.has_next()
            })

    context = {
        "observation_groups": observation_groups,
        "total_articles": incidents.count(),
        "total_observations": len(observation_groups),
        "category_counts": sorted(
            category_counts.items(),
            key=lambda item: item[1],
            reverse=True
        ),
        "api_errors": api_errors
    }

    return render(
        request,
        "missions/historical_incident_analysis.html",
        context
    )