"""The one place where every part is created and connected (the composition root).

Swapping a part, such as Firestore for SQLite or Google Maps for OpenStreetMap,
only changes this file.
"""

from dataclasses import dataclass

from .ai.assistant import Assistant
from .ai.citizen import CitizenHelper
from .ai.drafter import WarningDrafter
from .ai.gemini import Gemini
from .ai.listener import Listener
from .config import Settings
from .hazards import FLOOD, HazardProfile
from .models import AuditEntry, Gauge, Outlook, PublicWarning, ReadingDay, Report, SavedMetWarning, WarningBoard
from .services.collector import Collector
from .services.flood_risk import FloodRiskService
from .services.met_archive import MetArchive
from .services.official import OfficialWarnings
from .services.outlook import OutlookService
from .services.places import PlaceService
from .services.readings import ReadingLog
from .services.records import AuditLog, ReportInbox, WarningDesk
from .services.rivers import RiverService
from .sources.dmc import DmcReports
from .sources.flood_maps import FloodMaps
from .sources.flood_model import FloodModel
from .sources.gauges import IrrigationGauges
from .sources.geocode import Geocoder
from .sources.ds_divisions import DsDivisions
from .sources.help import GooglePlaces, OpenStreetMap
from .sources.met_warnings import MetWarnings
from .sources.history import OpenHistory
from .sources.reports import FloodReader, LandslideReader, StormReader
from .sources.weather import RainForecast
from .store import Collection, make_store


@dataclass
class Container:
    settings: Settings
    hazard: HazardProfile
    rivers: RiverService
    outlook: OutlookService
    places: PlaceService
    flood_maps: FloodMaps
    flood_model: FloodModel
    divisions: DsDivisions
    met_archive: MetArchive
    official: OfficialWarnings
    geocoder: Geocoder
    warnings: WarningDesk
    reports: ReportInbox
    audit: AuditLog
    collector: Collector
    dmc: DmcReports
    gemini: Gemini
    drafter: WarningDrafter
    listener: Listener
    citizen: CitizenHelper
    assistant: Assistant


def build(settings: Settings) -> Container:
    store = make_store(settings)
    hazard = FLOOD
    gauges = Collection(store, "gauges", Gauge)
    log = ReadingLog(Collection(store, "readings", ReadingDay))
    rivers = RiverService(gauges, log, hazard)
    geocoder = Geocoder()
    warnings = WarningDesk(Collection(store, "warnings", PublicWarning))
    audit = AuditLog(Collection(store, "ai_log", AuditEntry))
    gemini = Gemini(
        [settings.gemini_model, settings.gemini_backup_model], settings.gemini_speech_model, audit, settings.ai_enabled
    )
    help_finder = GooglePlaces(settings.maps_key) if settings.maps_key else OpenStreetMap()
    flood_maps, flood_model, divisions = FloodMaps(), FloodModel(), DsDivisions()
    met_archive = MetArchive(MetWarnings(divisions), Collection(store, "met_warnings", SavedMetWarning))
    dmc = DmcReports()
    official = OfficialWarnings(
        dmc, [LandslideReader(divisions), FloodReader(divisions), StormReader()], divisions,
        Collection(store, "official_warnings", WarningBoard),
    )
    weather = RainForecast()
    flood_risk = FloodRiskService(divisions, weather, rivers)
    outlook = OutlookService(rivers, weather, flood_risk, geocoder, Collection(store, "outlook", Outlook))
    places = PlaceService(
        rivers, outlook, flood_risk, weather, geocoder, help_finder, flood_maps, flood_model, met_archive, official,
        warnings, hazard,
    )
    citizen = CitizenHelper(gemini, rivers)
    return Container(
        settings=settings,
        hazard=hazard,
        rivers=rivers,
        outlook=outlook,
        places=places,
        flood_maps=flood_maps,
        flood_model=flood_model,
        divisions=divisions,
        met_archive=met_archive,
        official=official,
        geocoder=geocoder,
        warnings=warnings,
        reports=ReportInbox(
            Collection(store, "reports", Report), citizen.check_photo if settings.ai_enabled else None
        ),
        audit=audit,
        collector=Collector(IrrigationGauges(), OpenHistory(), geocoder, gauges, log, met_archive, official, outlook),
        dmc=dmc,
        gemini=gemini,
        drafter=WarningDrafter(gemini, dmc, rivers, outlook, met_archive, official, warnings, hazard),
        listener=Listener(gemini, audit),
        citizen=citizen,
        assistant=Assistant(gemini, places, rivers, outlook, geocoder),
    )
