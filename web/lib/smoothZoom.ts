// Zooms the map smoothly, by scrolling or with buttons. Leaflet's own zoom moves in jumps and ignores more
// scrolling or clicks until each jump ends, so it feels stuck.

import type { LatLng, Map as LeafletMap, Point } from "leaflet";

const LEVELS_PER_PIXEL = 1 / 160; // how far scrolling one pixel zooms
const PIXELS_PER_LINE = 20; // some mice scroll in lines
const PINCH = 6; // a pinch on a trackpad arrives as very small scrolls
const CATCH_UP = 0.25; // how much of the way left is covered in each frame
const CLOSE_ENOUGH = 0.01; // levels

/** What Leaflet's own pinch zoom uses to move the map a little at a time. Its types leave them out. */
type Mover = LeafletMap & {
  _moveStart(zooming: boolean, noMoveStart: boolean): void;
  _move(centre: LatLng, zoom: number, details: object): void;
  _moveEnd(zoomed: boolean): void;
};

export class SmoothZoom {
  private readonly map: Mover;
  private goal = 0; // the zoom it is on its way to
  private frame = 0; // 0 while it is still
  private at!: Point; // the spot on screen that stays still, and what is there on the map
  private under!: LatLng;

  constructor(map: LeafletMap) {
    this.map = map as Mover;
    map.getContainer().addEventListener("wheel", this.onWheel, { passive: false });
    map.on("dragstart remove", this.stop);
  }

  /** Zoom in by some levels, or out if negative. Asked again while moving, it just goes further. */
  by(levels: number, at = this.middle()) {
    const { map } = this;
    if (!this.frame) {
      map.stop();
      map._moveStart(true, false);
      this.goal = map.getZoom();
      this.frame = requestAnimationFrame(this.step);
    }
    this.goal = Math.min(map.getMaxZoom(), Math.max(map.getMinZoom(), this.goal + levels));
    this.at = at;
    this.under = map.containerPointToLatLng(at);
  }

  private onWheel = (event: WheelEvent) => {
    event.preventDefault(); // or the page would scroll too
    const pixels = event.deltaY * (event.deltaMode === WheelEvent.DOM_DELTA_LINE ? PIXELS_PER_LINE : 1);
    this.by(-pixels * LEVELS_PER_PIXEL * (event.ctrlKey ? PINCH : 1), this.map.mouseEventToContainerPoint(event));
  };

  private step = () => {
    const { map, goal } = this;
    const left = goal - map.getZoom();
    const arrived = Math.abs(left) < CLOSE_ENOUGH;
    const zoom = arrived ? goal : map.getZoom() + left * CATCH_UP;
    const centre = map.unproject(map.project(this.under, zoom).subtract(this.at).add(this.middle()), zoom);
    map._move(centre, zoom, { pinch: true });
    if (arrived) this.stop();
    else this.frame = requestAnimationFrame(this.step);
  };

  private stop = () => {
    if (!this.frame) return;
    cancelAnimationFrame(this.frame);
    this.frame = 0;
    this.map._moveEnd(true);
  };

  private middle = () => this.map.getSize().divideBy(2);
}
