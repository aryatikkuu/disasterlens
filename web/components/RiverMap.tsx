"use client";
// The map of Sri Lanka. It only draws markers it is given, so each screen decides what to show.

import "leaflet/dist/leaflet.css";
import { useEffect } from "react";
import { CircleMarker, MapContainer, TileLayer, Tooltip, useMap, useMapEvents } from "react-leaflet";
import type { Point } from "../lib/types";

export type MapMarker = Point & {
  id: string;
  colour: string;
  label: string;
  size?: number;
  onClick?: () => void;
};

const SRI_LANKA_CENTRE: [number, number] = [7.87, 80.77];
const PICKED_COLOUR = "#1565c0";

type Props = {
  markers: MapMarker[];
  picked?: Point | null;
  onPick?: (point: Point) => void;
};

export default function RiverMap({ markers, picked, onPick }: Props) {
  return (
    <MapContainer center={SRI_LANKA_CENTRE} zoom={8} minZoom={7} className="map">
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      />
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
    </MapContainer>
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
