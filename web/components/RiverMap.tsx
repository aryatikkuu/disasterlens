"use client";
// The map of Sri Lanka. It only draws the markers, areas and pictures it is given, so each screen
// decides what to show. Kept calm on purpose: a plain grey base map, soft areas without borders,
// and words next to the few markers that matter.

import "leaflet/dist/leaflet.css";
import { createLeafletContext, LeafletContext, type LeafletContextInterface } from "@react-leaflet/core";
import type { Geometry } from "geojson";
import { type DivIcon, divIcon, Map as LeafletMap } from "leaflet";
import { type ReactNode, useEffect, useRef, useState } from "react";
import { CircleMarker, GeoJSON, ImageOverlay, Marker, Pane, TileLayer, Tooltip, useMap, useMapEvents } from "react-leaflet";
import { useWords } from "../lib/language";
import type { Point } from "../lib/types";

export type MapMarker = Point & {
  id: string;
  colour: string;
  label: string; // shown on hover
  tag?: string; // a short label always shown beside it, for the markers that matter
  icon?: string; // an emoji drawn instead of a dot, e.g. "🏥"
  number?: number; // written inside the marker, e.g. millimetres of rain
  size?: number;
  onClick?: () => void;
};

export type MapArea = {
  id: string;
  geometry: Geometry;
  colour: string;
  credit: string; // who the area comes from, shown in the map's corner
  label?: string; // shown on hover; areas without one are a pale background, e.g. a warning area
};

/** A see-through picture laid over the map, e.g. a flood model. */
export type MapImage = {
  id: string;
  url: string;
  bounds: [[number, number], [number, number]]; // [[south, west], [north, east]]
};

const SRI_LANKA: [[number, number], [number, number]] = [[5.85, 79.5], [9.9, 82]]; // [[south, west], [north, east]]
const PICKED_COLOUR = "#1f2933";
const BASE_MAP = "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png";
const BASE_MAP_CREDIT = '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors';
const FLOOD_MODEL_CREDIT =
  'Flood model: <a href="https://global-flood.emergency.copernicus.eu/">EU Copernicus GloFAS</a> (ODbL)';

type Props = {
  markers: MapMarker[];
  areas?: MapArea[];
  images?: MapImage[];
  picked?: Point | null;
  onPick?: (point: Point) => void;
};

export default function RiverMap({ markers, areas = [], images = [], picked, onPick }: Props) {
  const { t } = useWords();
  return (
    <MapView>
      <TileLayer attribution={BASE_MAP_CREDIT} url={BASE_MAP} className="base-map" />
      <Pane name="areas" style={{ zIndex: 350 }}>{/* under the markers, which Leaflet draws at 400 */}
        {areas.filter((area) => !area.label).map((area) => (
          <GeoJSON
            key={area.id}
            data={area.geometry}
            style={{ stroke: false, fillColor: area.colour, fillOpacity: 0.18, fillRule: "nonzero" }}
            interactive={false} // large, so it would hide the tooltips of what lies inside it
            attribution={area.credit}
          />
        ))}
        {areas.filter((area) => area.label).map((area) => (
          <GeoJSON
            key={area.id}
            data={area.geometry}
            style={{ color: area.colour, weight: 1, fillOpacity: 0.4 }}
            attribution={area.credit}
          >
            <Tooltip sticky>{area.label}</Tooltip>
          </GeoJSON>
        ))}
        {images.map((image) => (
          <ImageOverlay
            key={image.id}
            url={image.url}
            bounds={image.bounds}
            opacity={0.6}
            className="flood-model"
            attribution={FLOOD_MODEL_CREDIT}
          />
        ))}
      </Pane>
      {markers.map((marker) => <Dot key={marker.id} marker={marker} />)}
      {picked && (
        <CircleMarker center={[picked.lat, picked.lon]} radius={12} pathOptions={{ color: PICKED_COLOUR, weight: 3, fillOpacity: 0 }}>
          <Tooltip permanent direction="top" offset={[0, -10]} className="map-tag">{t("Your place")}</Tooltip>
        </CircleMarker>
      )}
      {onPick && <PickOnClick onPick={onPick} />}
      {picked && <FlyTo point={picked} />}
    </MapView>
  );
}

/** One marker: an emoji, a number, or a coloured dot with its short label beside it when it has one. */
function Dot({ marker }: { marker: MapMarker }) {
  const events = marker.onClick ? { click: marker.onClick } : undefined;
  const label = marker.tag // the keys make a new tooltip when it changes kind, as Leaflet can't change one in place
    ? <Tooltip key="tag" permanent direction="auto" offset={[8, 0]} className="map-tag">{marker.tag}</Tooltip>
    : <Tooltip key="label">{marker.label}</Tooltip>;
  const icon = marker.icon ? mapIcon(marker.icon, "map-icon")
    : marker.number !== undefined ? mapIcon(`<b style="background:${marker.colour}">${marker.number}</b>`, "map-number") : null;
  if (icon) {
    return <Marker position={[marker.lat, marker.lon]} icon={icon} eventHandlers={events}>{label}</Marker>;
  }
  return (
    <CircleMarker
      center={[marker.lat, marker.lon]}
      radius={marker.size ?? 8}
      pathOptions={{ color: "#fff", weight: 2, fillColor: marker.colour, fillOpacity: 0.95 }}
      eventHandlers={events}
    >
      {label}
    </CircleMarker>
  );
}

const icons = new Map<string, DivIcon>();

/** A map icon showing an emoji or a number, made once for each. */
function mapIcon(html: string, className: string): DivIcon {
  if (!icons.has(html)) {
    icons.set(html, divIcon({ html, className, iconSize: [26, 26], iconAnchor: [13, 13] }));
  }
  return icons.get(html)!;
}

/** Holds the Leaflet map, with the whole country in view until it is moved. Used instead of react-leaflet's MapContainer, which keeps using a
 *  removed map when React re-runs effects (after a crash or a hot reload), so nothing draws. */
function MapView({ children }: { children: ReactNode }) {
  const element = useRef<HTMLDivElement>(null);
  const [context, setContext] = useState<LeafletContextInterface | null>(null);

  useEffect(() => {
    const map = new LeafletMap(element.current!, { minZoom: 6.5, zoomSnap: 0.1 }); // small steps, so the country fits closely
    let fitting = false;
    let moved = false;
    map.on("movestart", () => {
      moved ||= !fitting;
    });
    const fit = () => {
      map.invalidateSize();
      if (moved) return;
      fitting = true;
      map.fitBounds(SRI_LANKA, { animate: false, paddingBottomRight: [0, 30] }); // above the credits
      fitting = false;
    };
    fit();
    const resized = new ResizeObserver(fit); // the map shrinks as the legend below it loads
    resized.observe(element.current!);
    setContext(createLeafletContext(map));
    return () => {
      resized.disconnect();
      setContext(null);
      map.remove();
    };
  }, []);

  return (
    <div ref={element} className="map">
      {context && <LeafletContext value={context}>{children}</LeafletContext>}
    </div>
  );
}

/** Report where the person tapped. */
function PickOnClick({ onPick }: { onPick: (point: Point) => void }) {
  useMapEvents({ click: (event) => onPick({ lat: event.latlng.lat, lon: event.latlng.lng }) });
  return null;
}

/** Zoom in to a picked or searched place. */
function FlyTo({ point }: { point: Point }) {
  const map = useMap();
  useEffect(() => {
    map.flyTo([point.lat, point.lon], Math.max(map.getZoom(), 12), { duration: 0.8 });
  }, [map, point]);
  return null;
}
