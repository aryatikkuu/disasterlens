"""Land a 1-in-100-year river flood could reach, from a computer model: the global river flood
hazard maps of the EU's Copernicus Global Flood Awareness System (GloFAS), made by the European
Commission's Joint Research Centre (JRC).

It is not an official map and not a record of a real flood, so it is used only where a river
has no official flood map, and always labelled as a model. About 90 m per grid cell.

Licence: Open Data Commons Open Database License (ODbL) 1.0. The Sri Lanka grid saved in
app/data is made from it and is shared under the same licence.
"""

import base64
import io
import json
import warnings
import zlib
from math import cos, radians
from pathlib import Path

from PIL import Image, ImageDraw

from ..cache import cached
from ..models import ModelledFlood
from .http import client

TILE_URL = "https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/CEMS-GLOFAS/flood_hazard/RP100/{}_RP100_depth_reclass.tif"
TILES = ("ID186_N10_E70", "ID194_N10_E80")  # the two model tiles that cover Sri Lanka
SRI_LANKA = {"west": 79.5, "south": 5.85, "east": 82.0, "north": 9.9}
DATA = Path(__file__).parent.parent / "data"
GRID, GRID_INFO = DATA / "flood_model_rp100.png", DATA / "flood_model_rp100.json"

DEPTHS = {1: "under 1 metre", 2: "1 to 3 metres", 3: "3 to 10 metres", 4: "over 10 metres"}  # the model's classes
COLOURS = {1: "#80deea", 2: "#26c6da", 3: "#00838f", 4: "#006064"}  # light to dark with depth
KM_PER_DEGREE = 111.32
RADIUS_KM = 15  # how far around a gauge or place the model is drawn (a prototype choice)


class FloodModel:
    """Looks up the saved Sri Lanka grid. Needs no network once the grid is built."""

    def depth_class(self, lat: float, lon: float) -> int:
        """0 if the model has no flood here, else 1-4 (see DEPTHS)."""
        grid, info = _grid()
        x, y = _cell(info, lat, lon)
        inside = 0 <= x < grid.width and 0 <= y < grid.height
        return grid.getpixel((x, y)) if inside else 0

    @cached(seconds=24 * 3600)
    def around(self, lat: float, lon: float, radius_km: float = RADIUS_KM) -> ModelledFlood:
        """A see-through picture of the modelled flood within `radius_km` of a point."""
        grid, info = _grid()
        reach_lat = radius_km / KM_PER_DEGREE
        reach_lon = reach_lat / cos(radians(lat))
        left, top = _cell(info, lat + reach_lat, lon - reach_lon)
        right, bottom = _cell(info, lat - reach_lat, lon + reach_lon)
        window = grid.crop((left, top, right, bottom))

        circle = Image.new("L", window.size, 0)  # keep only the cells inside the circle
        ImageDraw.Draw(circle).ellipse((0, 0, window.width - 1, window.height - 1), fill=255)
        picture = Image.composite(window, Image.new("L", window.size, 0), circle)
        picture = Image.frombytes("P", picture.size, picture.tobytes())
        picture.putpalette(_palette())

        size = info["degrees_per_cell"]
        north, west = info["north"] - top * size, info["west"] + left * size
        return ModelledFlood(
            south=north - window.height * size, west=west, north=north, east=west + window.width * size,
            image="data:image/png;base64," + base64.b64encode(_png(picture)).decode(),
        )


def build_grid() -> dict:
    """Download the model tiles once and save Sri Lanka's part as a small grid of depth classes.
    Run with: python -m app.cli flood-model"""
    tiles = [_read_tile(client.get(TILE_URL.format(name)).content) for name in TILES]
    size = tiles[0]["degrees_per_cell"]
    info = {
        "west": tiles[0]["west"] + round((SRI_LANKA["west"] - tiles[0]["west"]) / size) * size,
        "north": tiles[0]["north"] - round((tiles[0]["north"] - SRI_LANKA["north"]) / size) * size,
        "degrees_per_cell": size,
        "source": "EU Copernicus GloFAS global river flood hazard maps v2.1, 1-in-100-year flood (JRC)",
        "licence": "ODbL 1.0",
    }
    width = round((SRI_LANKA["east"] - info["west"]) / size)
    height = round((info["north"] - SRI_LANKA["south"]) / size)
    grid = Image.new("L", (width, height), 0)
    for tile in tiles:
        left = round((tile["west"] - info["west"]) / size)  # where the tile sits in our grid
        top = round((info["north"] - tile["north"]) / size)
        for (x, y), block in tile["blocks"].items():
            grid.paste(block, (left + x, top + y))
    DATA.mkdir(exist_ok=True)
    grid.point(lambda value: value if value in DEPTHS else 0).save(GRID, optimize=True)  # 255 = no data
    GRID_INFO.write_text(json.dumps(info, indent=2))
    return {"cells": width * height, "bytes": GRID.stat().st_size}


@cached(seconds=10**9)
def _grid() -> tuple[Image.Image, dict]:
    """The saved grid, loaded once."""
    grid = Image.open(GRID)
    grid.load()  # read it now, not lazily while several requests use it
    return grid, json.loads(GRID_INFO.read_text())


def _cell(info: dict, lat: float, lon: float) -> tuple[int, int]:
    """The grid column and row of a point."""
    size = info["degrees_per_cell"]
    return int((lon - info["west"]) / size), int((info["north"] - lat) / size)


def _read_tile(data: bytes) -> dict:
    """Read a GeoTIFF tile's blocks. The tiles leave out blocks with nothing in them (open sea),
    which Pillow cannot read, so each block is unpacked here (they are zlib-compressed)."""
    with warnings.catch_warnings():  # a whole tile is large, but only its small blocks are unpacked
        warnings.simplefilter("ignore", Image.DecompressionBombWarning)
        tags = Image.open(io.BytesIO(data)).tag_v2  # only the tags; the pixels are read below
    width, height, block_w, block_h = tags[256], tags[257], tags[322], tags[323]
    across = -(-width // block_w)  # blocks per row, rounded up
    blocks = {}
    for index, (offset, length) in enumerate(zip(tags[324], tags[325])):
        if length:
            x, y = index % across * block_w, index // across * block_h
            block = Image.frombytes("L", (block_w, block_h), zlib.decompress(data[offset:offset + length]))
            blocks[(x, y)] = block.crop((0, 0, min(block_w, width - x), min(block_h, height - y)))  # no padding
    _, _, _, west, north, _ = tags[33922]  # where the top-left cell sits
    return {"west": west, "north": north, "degrees_per_cell": tags[33550][0], "blocks": blocks}


def _palette() -> list[int]:
    """Colours for depth classes 1-4; class 0 (no flood) is made see-through when saved."""
    colours = [(0, 0, 0)] + [tuple(int(COLOURS[k][i:i + 2], 16) for i in (1, 3, 5)) for k in sorted(COLOURS)]
    return [channel for colour in colours for channel in colour]


def _png(picture: Image.Image) -> bytes:
    buffer = io.BytesIO()
    picture.save(buffer, "PNG", transparency=0, optimize=True)
    return buffer.getvalue()
