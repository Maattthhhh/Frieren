from django.db import models

class Organization(models.Model):
    name = models.CharField(max_length=200)
    organization_type = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

class Location(models.Model):
    name = models.CharField(max_length=200)
    location_type = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    latitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True
    )
    longitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self):
        return self.name

class Asset(models.Model):
    name = models.CharField(max_length=200)
    asset_type = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    owner = models.ForeignKey(
        Organization,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="owned_assets"
    )
    operator = models.ForeignKey(
        Organization,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="operated_assets"
    )
    current_location = models.ForeignKey(
        Location,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assets"
    )
    status = models.CharField(max_length=100, default="Unknown")
    registry_code = models.CharField(
        max_length=30,
        unique=True,
        null=True,
        blank=True
    )
    registration_country = models.CharField(max_length=100, blank=True)
    capacity_tons = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True
    )
    cruising_speed_knots = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self):
        return self.name

class Pokemon(models.Model):
    name = models.CharField(max_length=100, unique=True)
    pokedex_number = models.PositiveIntegerField(unique=True)
    abilities = models.TextField(blank=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self):
        return self.name

class CaptureObservation(models.Model):
    pokemon = models.ForeignKey(
        Pokemon,
        on_delete=models.CASCADE,
        related_name="observations"
    )
    event = models.ForeignKey(
        "Event",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="capture_observations"
    )
    location = models.ForeignKey(
        "Location",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="capture_observations"
    )
    latitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True
    )
    longitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True
    )
    weather = models.CharField(max_length=100, blank=True)
    temperature = models.CharField(max_length=50, blank=True)
    source_location = models.CharField(max_length=200, blank=True)
    observed_at = models.DateTimeField()
    recorded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.pokemon.name} - {self.observed_at}"

class Mission(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=50, default="Planning")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

class Operation(models.Model):
    mission = models.ForeignKey(
        Mission,
        on_delete=models.CASCADE,
        related_name="operations"
    )
    organizations = models.ManyToManyField(
        Organization,
        blank=True,
        related_name="operations"
    )
    locations = models.ManyToManyField(
        Location,
        blank=True,
        related_name="operations"
    )
    assets = models.ManyToManyField(
        Asset,
        blank=True,
        related_name="operations"
    )
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=50, default="Planning")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

class Event(models.Model):
    operation = models.ForeignKey(
        Operation,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="events"
    )
    location = models.ForeignKey(
        Location,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="events"
    )
    asset = models.ForeignKey(
        Asset,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="events"
    )
    organization = models.ForeignKey(
        Organization,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="events"
    )
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    event_type = models.CharField(max_length=50)
    occurred_at = models.DateTimeField()
    recorded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

class Alert(models.Model):
    event = models.ForeignKey(
        Event,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="alerts"
    )
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    severity = models.CharField(max_length=50, default="Medium")
    status = models.CharField(max_length=50, default="Open")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

class HistoricalIncident(models.Model):
    observation_id = models.PositiveIntegerField(db_index=True)
    pokemon_id = models.PositiveIntegerField()
    pokemon_name = models.CharField(max_length=100)

    location = models.CharField(max_length=200)
    observed_at = models.DateTimeField()

    article_title = models.TextField()
    article_url = models.URLField(max_length=1000)
    source_domain = models.CharField(max_length=255, blank=True)
    gdelt_seen_at = models.CharField(max_length=30, blank=True)

    search_start = models.DateTimeField()
    search_end = models.DateTimeField()

    incident_category = models.CharField(max_length=100, blank=True)
    match_notes = models.TextField(blank=True)

    status = models.CharField(
        max_length=50,
        default="Unreviewed"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["observation_id", "article_url"],
                name="unique_incident_per_observation"
            )
        ]

    def __str__(self):
        return f"{self.pokemon_name} - {self.article_title}"