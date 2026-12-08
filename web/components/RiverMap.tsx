"use client";
// The map of Sri Lanka. It only draws the layers it is given, so each screen decides what to show. Kept
// calm on purpose: a plain grey base map, soft areas without borders, and words next to the
// few markers that matter.

import "leaflet/dist/leaflet.css";
import { createLeafletContext, LeafletContext, type LeafletContextInterface } from "@react-leaflet/core";
import {
  canvas, type DivIcon, divIcon, type FitBoundsOptions, type LatLngBounds, latLngBounds, Map as LeafletMap, type PathOptions,
} from "leaflet";
import { memo, type ReactNode, useEffect, useMemo, useRef, useState } from "react";
import { CircleMarker, GeoJSON, ImageOverlay, Marker, Pane, Polyline, TileLayer, Tooltip, useMap, useMapEvents } from "react-leaflet";
import { inkOn } from "../lib/colour";
import { ICONS } from "../lib/icons";
import { useWords } from "../lib/language";
import type { MapArea, MapLayer, MapLine, MapMarker } from "../lib/map";
import { SmoothZoom } from "../lib/smoothZoom";
import type { Point } from "../lib/types";
import LocateButton from "./LocateButton";

const SRI_LANKA: [[number, number], [number, number]] = [[5.85, 79.5], [9.9, 82]]; // [[south, west], [north, east]]
const BASE_MAP = "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png";
const BASE_MAP_CREDIT = '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors';
const FLOOD_MODEL_CREDIT =
  'Flood model: <a href="https://global-flood.emergency.copernicus.eu/">EU Copernicus GloFAS</a> (ODbL)';

const STEP = 1.5; // levels each press of + or − zooms
const CLOSE = 11; // the zoom from which small icons show; further out they would cover each other
const FLY = { duration: 0.8 }; // seconds
const BUTTONS = 80, CREDITS = 30, NARROW = 600; // pixels: how tall they are, and when the buttons or tags would cover the island
const SMALL = 26, BIG = 64; // pixels: how wide icons are
const TAG_OFFSETS: Record<string, [number, number]> = { auto: [8, 0], right: [BIG / 2, 0], bottom: [0, 8] }; // clear of the marker

// Which is drawn over which. Leaflet draws dots at 400, icons at 600, and their labels at 650.
const TILES = { zIndex: 330 }, BACKGROUND = { zIndex: 340 }, AREAS = { zIndex: 350 }, PICKED = { zIndex: 690 };

type Props = {
  layers: MapLayer[];
  picked?: Point | null;
  onPick?: (point: Point) => void;
};

export default function RiverMap({ layers, picked, onPick }: Props) {
  const { t } = useWords();
  const areas = layers.flatMap((layer) => layer.areas ?? []);
  const images = layers.flatMap((layer) => layer.images ?? []);
  const lines = layers.flatMap((layer) => layer.lines ?? []);
  const markers = layers.flatMap((layer) => layer.markers ?? []);
  const view = layers.flatMap((layer) => layer.view ?? []);
  const everything = useBounds(view);
  return (
    <MapView everything={everything} picked={picked} onPick={onPick}>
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
      {lines.map((line) => <Path key={line.id} line={line} />)}
      <Dots markers={markers} tagged={!picked} />
      {picked && (
        <Pane name="picked" style={PICKED}>
          <CircleMarker center={[picked.lat, picked.lon]} radius={11} pathOptions={{ color: "#fff", weight: 4, fillColor: "#000", fillOpacity: 1 }}>
            <Tooltip permanent direction="top" offset={[0, -12]} pane="picked" className="map-tag mine">{t("Your place")}</Tooltip>
          </CircleMarker>
        </Pane>
      )}
      {onPick && <PickOnClick onPick={onPick} />}
      <ShowAll everything={everything} />
    </MapView>
  );
}

/** Sri Lanka and whatever else should be in view. Always the same object until that changes, so the map only moves
 *  when it has to. */
function useBounds(view: Point[]): LatLngBounds {
  const points = JSON.stringify(view.map(({ lat, lon }) => [lat, lon]));
  return useMemo(() => latLngBounds([...SRI_LANKA, ...JSON.parse(points)]), [points]);
}

const PATH: PathOptions = { weight: 6, dashArray: "1 12" }, DISTANCE: PathOptions = { weight: 3 };

/** A line of thick dots for a path, e.g. a storm's, or a plain line for a distance. */
const Path = ({ line: { points, colour, credit, path, label } }: { line: MapLine }) => (
  <Polyline positions={points.map(({ lat, lon }) => [lat, lon])} attribution={credit} interactive={false}
    pathOptions={{ color: colour, ...(path ? PATH : DISTANCE) }}>
    {label && <Tooltip permanent direction="center" opacity={1} className="map-tag">{label}</Tooltip>}
  </Polyline>
);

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

/** All the markers. Small icons show only up close, like the tags on phones or where they would cover a picked place. */
function Dots({ markers, tagged }: { markers: MapMarker[]; tagged: boolean }) {
  const map = useMap();
  const [close, setClose] = useState(map.getZoom() >= CLOSE);
  useMapEvents({ zoomend: () => setClose(map.getZoom() >= CLOSE) });
  const isSmall = ({ icon, colour }: MapMarker) => icon && !colour;
  const roomy = close || (tagged && map.getSize().x >= NARROW);
  return markers.filter((marker) => close || !isSmall(marker)).map((marker) => (
    <Dot key={marker.id} marker={roomy || marker.side ? marker : { ...marker, tag: undefined }} /> // a tag with a side has room
  ));
}

/** One marker: an icon, a number, or a coloured dot with its short label beside it when it has one. */
function Dot({ marker }: { marker: MapMarker }) {
  const { lat, lon, colour, icon, number, side = "auto" } = marker;
  const events = marker.onClick ? { click: marker.onClick } : undefined;
  const label = marker.tag // the keys make a new tooltip when it changes kind, as Leaflet can't change one in place
    ? <Tooltip key="tag" permanent opacity={1} direction={side} offset={TAG_OFFSETS[side]} className="map-tag">{marker.tag}</Tooltip>
    : <Tooltip key="label">{marker.label}</Tooltip>;
  const picture = icon && `<svg class="icon" viewBox="0 0 24 24"><path d="${ICONS[icon]}"/></svg>`;
  const drawn = picture && colour ? mapIcon(`<b style="background:${colour};color:${inkOn(colour)}">${picture}</b>`, "map-sign", BIG)
    : picture ? mapIcon(picture, "map-icon")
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
function mapIcon(html: string, className: string, size = SMALL): DivIcon {
  if (!icons.has(html)) {
    icons.set(html, divIcon({ html, className, iconSize: [size, size], iconAnchor: [size / 2, size / 2] }));
  }
  return icons.get(html)!;
}

type ViewProps = Pick<Props, "picked" | "onPick"> & { everything: LatLngBounds; children: ReactNode };

/** Holds the Leaflet map, with everything in view until it is moved. Used instead of react-leaflet's
 *  MapContainer, which keeps using a removed map when React re-runs effects (after a crash or a hot reload),
 *  so nothing draws. */
function MapView({ everything, picked, onPick, children }: ViewProps) {
  const { t } = useWords();
  const element = useRef<HTMLDivElement>(null);
  const [context, setContext] = useState<LeafletContextInterface | null>(null);
  const [zoom, setZoom] = useState<SmoothZoom | null>(null);
  const latest = useRef(everything);

  useEffect(() => {
    latest.current = everything;
  }, [everything]);

  useEffect(() => {
    const map = new LeafletMap(element.current!, {
      minZoom: 5.5,
      zoomSnap: 0.1, // small steps, so the country fits closely
      scrollWheelZoom: false, // SmoothZoom does it, and the buttons
      zoomControl: false,
    });
    map.on("movestart", () => showingAll.delete(map));
    const fit = () => {
      map.invalidateSize();
      if (showingAll.has(map)) seeAll(map, latest.current, false);
    };
    seeAll(map, latest.current, false);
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

  const zoomIn = () => { // towards the picked place, while it is in view
    const map = context!.map;
    const place = picked && map.getBounds().contains([picked.lat, picked.lon]) ? [picked.lat, picked.lon] as [number, number] : null;
    zoom?.by(STEP, place ? map.latLngToContainerPoint(place) : undefined);
  };

  return (
    <div className="map-box">
      <div ref={element} className="map">
        {context && <LeafletContext value={context}>{children}</LeafletContext>}
      </div>
      <div className="map-buttons">
        <button aria-label={t("Zoom in")} onClick={zoomIn}>+</button>
        <button aria-label={t("Zoom out")} onClick={() => zoom?.by(-STEP)}>−</button>
        <button onClick={() => context && seeAll(context.map, everything)}>{t("All of Sri Lanka")}</button>
        {onPick && <LocateButton onFound={onPick} iconOnly />}
      </div>
    </div>
  );
}

const showingAll = new WeakSet<LeafletMap>(); // the maps showing everything, until someone moves them

/** Show everything, clear of the buttons above it and the credits below it. */
function seeAll(map: LeafletMap, everything: LatLngBounds, fly = true) {
  const top = map.getSize().x < NARROW ? BUTTONS : 0;
  const room: FitBoundsOptions = { paddingTopLeft: [0, top], paddingBottomRight: [0, CREDITS] };
  if (fly) map.flyToBounds(everything, { ...room, ...FLY });
  else map.fitBounds(everything, { ...room, animate: false });
  showingAll.add(map); // after it has started moving
}

/** Report where the person tapped. */
function PickOnClick({ onPick }: { onPick: (point: Point) => void }) {
  useMapEvents({ click: (event) => onPick({ lat: event.latlng.lat, lon: event.latlng.lng }) });
  return null;
}

/** Move to show everything when what that is changes, e.g. to make room for a storm. */
function ShowAll({ everything }: { everything: LatLngBounds }) {
  const map = useMap();
  const open = useRef(false);
  useEffect(() => {
    if (open.current) seeAll(map, everything);
    open.current = true; // it opens showing everything
  }, [map, everything]);
  return null;
}
