from django.shortcuts import render
from .models import Mission, Operation, Event, Alert, Asset
import requests
import math
from datetime import datetime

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

def maritime_intelligence(request):
    try:
        response = requests.get(
            "http://127.0.0.1:5000/api/maritime-observations",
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