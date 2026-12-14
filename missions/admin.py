from django.contrib import admin
from .models import Mission, Operation, Event, Alert, Organization, Location, Asset, Pokemon, CaptureObservation

admin.site.register(Mission)
admin.site.register(Operation)
admin.site.register(Event)
admin.site.register(Alert)
admin.site.register(Organization)
admin.site.register(Location)
@admin.register(Asset)
class AssetAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "asset_type",
        "registry_code",
        "capacity_tons",
        "cruising_speed_knots",
        "status"
    )
    list_filter = ("asset_type", "status", "registration_country")
    search_fields = ("name", "registry_code", "registration_country")
@admin.register(Pokemon)
class PokemonAdmin(admin.ModelAdmin):
    list_display = ("name", "pokedex_number", "created_at")
    search_fields = ("name",)
    ordering = ("pokedex_number",)
    
@admin.register(CaptureObservation)
class CaptureObservationAdmin(admin.ModelAdmin):
    list_display = ("pokemon", "observed_at", "location", "weather")
    list_filter = ("weather", "observed_at")
    search_fields = ("pokemon__name", "source_location")
    ordering = ("-observed_at",)