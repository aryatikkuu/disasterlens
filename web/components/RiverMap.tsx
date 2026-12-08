"use client";
// The map of Sri Lanka. It only draws the layers it is given, so each screen decides what to show. Kept
// calm on purpose: a plain grey base map, soft areas without borders, and words next to the few markers
// that matter.

import "leaflet/dist/leaflet.css";
import { createLeafletContext, LeafletContext, type LeafletContextInterface } from "@react-leaflet/core";
import { canvas, type DivIcon, divIcon, type FitBoundsOptions, Map as LeafletMap, type PathOptions } from "leaflet";
import { memo, type ReactNode, useEffect, useRef, useState } from "react";
import { CircleMarker, GeoJSON, ImageOverlay, Marker, Pane, TileLayer, Tooltip, useMap, useMapEvents } from "react-leaflet";
import { ICONS } from "../lib/icons";
import { useWords } from "../lib/language";
import type { MapArea, MapLayer, MapMarker } from "../lib/map";
import { SmoothZoom } from "../lib/smoothZoom";
import type { Point } from "../lib/types";
import LocateButton from "./LocateButton";

const SRI_LANKA: [[number, number], [number, number]] = [[5.85, 79.5], [9.9, 82]]; // [[south, west], [north, east]]
const BASE_MAP = "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png";
const BASE_MAP_CREDIT = '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors';
const FLOOD_MODEL_CREDIT =
  'Flood model: <a href="https://global-flood.emergency.copernicus.eu/">EU Copernicus GloFAS</a> (ODbL)';

const STEP = 1.5; // levels each press of + or − zooms
const CLOSE = 13; // the zoom for a picked place: its streets, with the help and the river near it
const FLY = { duration: 0.8 }; // seconds
const BUTTONS = 80, CREDITS = 30, NARROW = 600; // pixels: how tall they are, and when the buttons would cover the island

// Which is drawn over which. Leaflet draws dots at 400, icons at 600, and their labels at 650.
const TILES = { zIndex: 330 }, BACKGROUND = { zIndex: 340 }, AREAS = { zIndex: 350 }, PICKED = { zIndex: 690 };

type Props = {
  layers: MapLayer[];
  wide?: boolean; // what it shows is for the whole country, so a picked place doesn't zoom it in
  picked?: Point | null;
  onPick?: (point: Point) => void;
};

export default function RiverMap({ layers, wide = false, picked, onPick }: Props) {
  const { t } = useWords();
  const areas = layers.flatMap((layer) => layer.areas ?? []);
  const images = layers.flatMap((layer) => layer.images ?? []);
  const markers = layers.flatMap((layer) => layer.markers ?? []);
  return (
    <MapView onPick={onPick}>
      <TileLayer attribution={BASE_MAP_CREDIT} url={BASE_MAP} className="base-map" />
      <Pane name="tiles" style={TILES}>
        {areas.filter((area) => area.tile).map((area) => <Area key={area.id} area={area} />)}
      </Pane>
      <Pane name="background" style={BACKGROUND}>
        {areas.filter((area) => !area.label).map((area) => <Area key={area.id} area={area} />)}
      </Pane>
      <Pane name="areas" style={AREAS}>
        {areas.filter((area) => area.label && !area.tile).map((area) => <Area key={area.id} area={area} />)}
        {images.map(({ id, url, bounds }) => (
          <ImageOverlay key={id} url={url} bounds={bounds} opacity={0.6} className="flood-model" attribution={FLOOD_MODEL_CREDIT} />
        ))}
      </Pane>
      {markers.map((marker) => <Dot key={marker.id} marker={marker} />)}
      {picked && (
        <Pane name="picked" style={PICKED}>
          <CircleMarker center={[picked.lat, picked.lon]} radius={11} pathOptions={{ color: "#fff", weight: 4, fillColor: "#000", fillOpacity: 1 }}>
            <Tooltip permanent direction="top" offset={[0, -12]} pane="picked" className="map-tag mine">{t("Your place")}</Tooltip>
          </CircleMarker>
        </Pane>
      )}
      {onPick && <PickOnClick onPick={onPick} />}
      <ZoomTo point={wide || !picked ? null : picked} />
    </MapView>
  );
}

const tiles = canvas({ pane: "tiles" }); // one picture, as hundreds of shapes would be slow on a phone

/** A shaded area. One without a label is large and pale, and lets taps through to what lies inside it. */
const Area = memo(function Area({ area: { label, tile, geometry, colour, credit } }: { area: MapArea }) {
  const style: PathOptions = tile ? { color: "#fff", weight: 1, fillColor: colour, fillOpacity: 0.7, renderer: tiles }
    : label ? { color: colour, weight: 1, fillOpacity: 0.4 }
    : { stroke: false, fillColor: colour, fillOpacity: 0.12, fillRule: "nonzero" };
  return (
    <GeoJSON data={geometry} style={style} interactive={!!label} attribution={credit}>
      {label && <Tooltip sticky pane="tooltipPane">{label}</Tooltip>}
    </GeoJSON>
  );
});

/** One marker: an icon, a number, or a coloured dot with its short label beside it when it has one. */
function Dot({ marker }: { marker: MapMarker }) {
  const { lat, lon, colour, icon, number } = marker;
  const events = marker.onClick ? { click: marker.onClick } : undefined;
  const label = marker.tag // the keys make a new tooltip when it changes kind, as Leaflet can't change one in place
    ? <Tooltip key="tag" permanent direction="auto" offset={[8, 0]} className="map-tag">{marker.tag}</Tooltip>
    : <Tooltip key="label">{marker.label}</Tooltip>;
  const drawn = icon ? mapIcon(`<svg class="icon" viewBox="0 0 24 24"><path d="${ICONS[icon]}"/></svg>`, "map-icon")
    : number !== undefined ? mapIcon(`<b style="background:${colour}">${number}</b>`, "map-number") : null;
  if (drawn) return <Marker position={[lat, lon]} icon={drawn} eventHandlers={events}>{label}</Marker>;
  return (
    <CircleMarker
      center={[lat, lon]}
      radius={marker.size ?? 8}
      pathOptions={{ color: "#fff", weight: 2, fillColor: colour, fillOpacity: 1 }}
      eventHandlers={events}
    >
      {label}
    </CircleMarker>
  );
}

const icons = new Map<string, DivIcon>();

/** A map icon showing a picture or a number, made once for each. */
function mapIcon(html: string, className: string): DivIcon {
  if (!icons.has(html)) {
    icons.set(html, divIcon({ html, className, iconSize: [26, 26], iconAnchor: [13, 13] }));
  }
  return icons.get(html)!;
}

/** Holds the Leaflet map, with the whole country in view until it is moved. Used instead of react-leaflet's
 *  MapContainer, which keeps using a removed map when React re-runs effects (after a crash or a hot reload),
 *  so nothing draws. */
function MapView({ onPick, children }: Pick<Props, "onPick"> & { children: ReactNode }) {
  const { t } = useWords();
  const element = useRef<HTMLDivElement>(null);
  const [context, setContext] = useState<LeafletContextInterface | null>(null);
  const [zoom, setZoom] = useState<SmoothZoom | null>(null);

  useEffect(() => {
    const map = new LeafletMap(element.current!, {
      minZoom: 6.5,
      zoomSnap: 0.1, // small steps, so the country fits closely
      scrollWheelZoom: false, // SmoothZoom does it, and the buttons
      zoomControl: false,
    });
    let fitting = false;
    let moved = false;
    map.on("movestart", () => {
      moved ||= !fitting;
    });
    const fit = () => {
      map.invalidateSize();
      if (moved) return;
      fitting = true;
      seeAll(map, false);
      fitting = false;
    };
    fit();
    const resized = new ResizeObserver(fit); // the map shrinks as the legend below it loads
    resized.observe(element.current!);
    setContext(createLeafletContext(map));
    setZoom(new SmoothZoom(map));
    return () => {
      resized.disconnect();
      setContext(null);
      map.remove();
    };
  }, []);

  return (
    <div className="map-box">
      <div ref={element} className="map">
        {context && <LeafletContext value={context}>{children}</LeafletContext>}
      </div>
      <div className="map-buttons">
        <button aria-label={t("Zoom in")} onClick={() => zoom?.by(STEP)}>+</button>
        <button aria-label={t("Zoom out")} onClick={() => zoom?.by(-STEP)}>−</button>
        <button onClick={() => context && seeAll(context.map)}>{t("All of Sri Lanka")}</button>
        {onPick && <LocateButton onFound={onPick} iconOnly />}
      </div>
    </div>
  );
}

/** Show the whole country, clear of the buttons above it and the credits below it. */
function seeAll(map: LeafletMap, fly = true) {
  const top = map.getSize().x < NARROW ? BUTTONS : 0;
  const room: FitBoundsOptions = { paddingTopLeft: [0, top], paddingBottomRight: [0, CREDITS] };
  if (fly) map.flyToBounds(SRI_LANKA, { ...room, ...FLY });
  else map.fitBounds(SRI_LANKA, { ...room, animate: false });
}

/** Report where the person tapped. */
function PickOnClick({ onPick }: { onPick: (point: Point) => void }) {
  useMapEvents({ click: (event) => onPick({ lat: event.latlng.lat, lon: event.latlng.lng }) });
  return null;
}

/** Zoom in to a place, at once when the map opens on it and flying there after that, or out to the whole country
 *  when there is none. */
function ZoomTo({ point }: { point: Point | null }) {
  const map = useMap();
  const open = useRef(false);
  useEffect(() => {
    if (point) map.flyTo([point.lat, point.lon], Math.max(map.getZoom(), CLOSE), { animate: open.current, ...FLY });
    else if (open.current) seeAll(map);
    open.current = true;
  }, [map, point]);
  return null;
}
