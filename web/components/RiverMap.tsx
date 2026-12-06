"use client";
// The map of Sri Lanka. It only draws the markers, areas and pictures it is given, so each screen decides what to show.

import "leaflet/dist/leaflet.css";
import { createLeafletContext, LeafletContext, type LeafletContextInterface } from "@react-leaflet/core";
import type { Geometry } from "geojson";
import { Map as LeafletMap } from "leaflet";
import { type ReactNode, useEffect, useRef, useState } from "react";
import { CircleMarker, GeoJSON, ImageOverlay, Pane, TileLayer, Tooltip, useMap, useMapEvents } from "react-leaflet";
import type { Point } from "../lib/types";

export type MapMarker = Point & {
  id: string;
  colour: string;
  label: string;
  size?: number;
  onClick?: () => void;
};

export type MapArea = {
  id: string;
  geometry: Geometry;
  colour: string;
  label: string;
  credit: string; // who the area comes from, shown in the map's corner
  outline?: boolean; // a dashed outline under everything else, e.g. a large warning area
};

/** A see-through picture laid over the map, e.g. a flood model. */
export type MapImage = {
  id: string;
  url: string;
  bounds: [[number, number], [number, number]]; // [[south, west], [north, east]]
};

const SRI_LANKA_CENTRE: [number, number] = [7.87, 80.77];
const PICKED_COLOUR = "#1565c0";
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
  return (
    <MapView>
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      />
      <Pane name="areas" style={{ zIndex: 350 }}>{/* under the markers, which Leaflet draws at 400 */}
        {areas.filter((area) => area.outline).map((area) => (
          <GeoJSON
            key={area.id}
            data={area.geometry}
            style={{ color: area.colour, weight: 3, dashArray: "8 6", fillOpacity: 0.04 }}
            interactive={false} // large, so it would hide the tooltips of what lies inside it
            attribution={area.credit}
          />
        ))}
        {areas.filter((area) => !area.outline).map((area) => (
          <GeoJSON
            key={area.id}
            data={area.geometry}
            style={{ color: area.colour, weight: 1, fillOpacity: 0.3 }}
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
            opacity={0.75}
            className="flood-model"
            attribution={FLOOD_MODEL_CREDIT}
          />
        ))}
      </Pane>
      {markers.map((marker) => (
        <CircleMarker
          key={marker.id}
          center={[marker.lat, marker.lon]}
          radius={marker.size ?? 8}
          pathOptions={{ color: "#fff", weight: 2, fillColor: marker.colour, fillOpacity: 0.95 }}
          eventHandlers={marker.onClick ? { click: marker.onClick } : undefined}
        >
          <Tooltip>{marker.label}</Tooltip>
        </CircleMarker>
      ))}
      {picked && (
        <CircleMarker
          center={[picked.lat, picked.lon]}
          radius={10}
          pathOptions={{ color: PICKED_COLOUR, weight: 3, fillOpacity: 0.15 }}
        />
      )}
      {onPick && <PickOnClick onPick={onPick} />}
      {picked && <FlyTo point={picked} />}
    </MapView>
  );
}

/** Holds the Leaflet map. Used instead of react-leaflet's MapContainer, which keeps using a
 *  removed map when React re-runs effects (after a crash or a hot reload), so nothing draws. */
function MapView({ children }: { children: ReactNode }) {
  const element = useRef<HTMLDivElement>(null);
  const [context, setContext] = useState<LeafletContextInterface | null>(null);

  useEffect(() => {
    const map = new LeafletMap(element.current!, { minZoom: 7 }).setView(SRI_LANKA_CENTRE, 8);
    setContext(createLeafletContext(map));
    return () => {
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
