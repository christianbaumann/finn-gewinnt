"""3D-Körper eines Darts als Dreiecksnetze, Koordinaten siehe `model`.

Nur `mitsuba_shapes` braucht Mitsuba (Gruppe `synth`).
"""

import zlib
from dataclasses import dataclass, replace
from functools import lru_cache

import cv2
import numpy as np

from finn_gewinnt.vision.placement import Placement
from tools.synth.model import FLIGHT_PATTERNS, DartSpec

SEGMENTS = 32  # Ecken je Querschnitt der runden Teile
FINS = 4

# Barrel: Übergänge zu Spitze und Schaft, Tiefe der Griffrillen
NOSE_LENGTH = 6.0
TAIL_LENGTH = 6.0
GROOVE_DEPTH = 0.35
# Mit Zierringen: Anteil der Rillen an der Länge zwischen den Übergängen, dahinter ein Ring und
# ein glatter, hellerer Abschnitt mit einem schmalen Ring vor dem Ende
GRIP_SHARE = 0.6
ACCENT_LENGTH = 2.2
ACCENT_LINE_LENGTH = 0.8
ACCENT_LINE_FROM_END = 2.5
SLEEVE_LIGHTEN = 2.5  # Faktor in linearem Licht
# Metall ist fleckig und geriffelt: Helligkeitsfaktor je Längen- und Winkelschritt
METAL_PX_PER_MM = 4
METAL_SECTORS = 16
METAL_BLOTCH_MM = 2.0
METAL_BLOTCH = 0.35  # größte Abweichung von 1 durch Flecken
KNURL_MM = 2.2  # Abstand der Riffeln
KNURL = 0.3
# Schaft: zum Barrel hin verdickt
SHAFT_FLARE = 1.4
SHAFT_FLARE_LENGTH = 9.0

# Umriss eines Flügels: (Anteil der Länge ab vorn, Anteil der halben Breite)
FLIGHT_OUTLINES = {
    "standard": (
        (0.0, 0.1),
        (0.2, 0.5),
        (0.38, 0.9),
        (0.52, 1.0),
        (0.82, 0.97),
        (0.94, 0.78),
        (1.0, 0.45),
    ),
    "kite": ((0.0, 0.1), (0.68, 1.0), (1.0, 0.25)),
}

TEXTURE_PX_PER_MM = 5
VEIN_CELL_MM = 6.0
VEIN_STRETCH = 1.4  # Zellen sind längs der Achse leicht gestreckt
WARPS_MM = ((5.0, 1.6), (2.0, 0.7))  # (Fleckgröße, größte Verschiebung)
# Breite schwankt längs der Fläche, Zweige sind feiner und nur stellenweise da
VEIN_WIDTH_MM = (0.15, 0.65)
BRANCH_CELL_MM = 3.8
BRANCH_WIDTH_MM = 0.18
BRANCH_SHARE = 0.4
TRUNKS = 1  # durchgehende Längsadern
TRUNK_WIDTH_MM = 0.25
# Echte Adern sind unterschiedlich hell: Flecken dieser Größe dunkeln sie ab
VEIN_SHADE_MM = 6.0
VEIN_DARKEST = 0.15
# Glänzende Folie: Flecken, in denen auch der Grund zur Aderfarbe hin aufgehellt ist
SHEEN_MM = 12.0
SHEEN_MAX = 0.03
# Jeder Flügel fängt das Licht anders: Grund bis so weit aufgehellt, Adern bis so weit abgedunkelt
FIN_GROUND_LIFT = 0.05
FIN_VEIN_DIM = 0.2
# Der Rand der Folie ist auf dieser Breite durchlässiger, das macht den Umriss weich
EDGE_SOFT_MM = 1.2
EDGE_OPACITY = 0.7
# Durchscheinen der gemusterten Folie zwischen den Adern
FLIGHT_OPACITY = 0.98
GROOVE_SHARE = 0.35  # Anteil der Rille an Rille und Steg
COLORFUL = ("#d8262c", "#f2c314", "#1e9e4a", "#1f62c9", "#e86aa6", "#f4f4f4")


@dataclass(frozen=True)
class Part:
    name: str
    vertices: np.ndarray  # (N, 3) in mm
    faces: np.ndarray  # (M, 3)
    material: str  # "metal", "plastic" oder "flight"
    color: str
    uv: np.ndarray | None = None  # (N, 2)
    texture: np.ndarray | None = None  # (H, W, 3) sRGB, ersetzt `color`
    opacity: np.ndarray | None = None  # (H, W) von 0 bis 1, ohne Angabe undurchsichtig


def _revolve(profile: list[tuple[float, float]]) -> tuple[np.ndarray, np.ndarray]:
    """Drehkörper um die z-Achse aus Paaren (z, Radius)."""
    angles = np.arange(SEGMENTS) * 2 * np.pi / SEGMENTS
    circle = np.column_stack([np.cos(angles), np.sin(angles)])
    vertices = np.concatenate(
        [np.column_stack([circle * r, np.full(SEGMENTS, z)]) for z, r in profile]
    )
    faces = []
    for ring in range(len(profile) - 1):
        for i in range(SEGMENTS):
            a, b = ring * SEGMENTS + i, ring * SEGMENTS + (i + 1) % SEGMENTS
            faces += [(a, b, b + SEGMENTS), (a, b + SEGMENTS, a + SEGMENTS)]
    return vertices, np.array(faces)


def _solid(name: str, profile: list, material: str, color: str) -> Part:
    return Part(name, *_revolve(profile), material, color)


def _lighten(color: str) -> str:
    linear = np.clip(np.array(_linear(color)) * SLEEVE_LIGHTEN, 0, 1)
    srgb = np.where(linear <= 0.0031308, linear * 12.92, 1.055 * linear ** (1 / 2.4) - 0.055)
    return "#" + "".join(f"{round(v * 255):02x}" for v in srgb)


@lru_cache(maxsize=16)
def _metal_field(length_mm: int, seed: int) -> np.ndarray:
    """Faktor je (Länge ab Einstich, Winkel) für Flecken und Riffeln."""
    rng = np.random.default_rng(seed)
    rows = length_mm * METAL_PX_PER_MM
    cells = (int(length_mm / METAL_BLOTCH_MM) + 1, METAL_SECTORS // 2)
    blotches = cv2.resize(rng.uniform(-1, 1, cells), (METAL_SECTORS, rows))
    z = np.arange(rows) / METAL_PX_PER_MM
    knurls = rng.uniform(0.3, 1.0, int(length_mm / KNURL_MM) + 2)
    wave = np.sin(2 * np.pi * z / KNURL_MM) * knurls[(z / KNURL_MM).astype(int)]
    return 1 + METAL_BLOTCH * blotches + KNURL * wave[:, None]


def _weathered(part: Part, spec: DartSpec, seed: int) -> Part:
    """Gibt einem Metallteil fleckige, geriffelte Farbe."""
    field = _metal_field(int(np.ceil(spec.length)), seed)
    z = part.vertices[:, 2]
    low, high = z.min(), z.max()
    rows = max(int((high - low) * METAL_PX_PER_MM), 1)
    start = int(low * METAL_PX_PER_MM)
    texture = np.clip(field[start : start + rows, :, None] * _rgb(part.color), 0, 255)
    # Gespiegelt um den Umfang, so entsteht keine Naht
    around = np.arange(len(z)) % SEGMENTS / SEGMENTS
    uv = np.column_stack([1 - np.abs(2 * around - 1), (z - low) / (high - low)])
    return replace(part, uv=uv, texture=texture.round().astype(np.uint8))


def _barrel(spec: DartSpec) -> list[Part]:
    """Abwechselnd glatte Abschnitte und tiefer liegende Rillen, dahinter ggf. Zierringe."""
    start, radius = spec.tip_length, spec.barrel_diameter / 2
    nose, tail = start + NOSE_LENGTH, start + spec.barrel_length - TAIL_LENGTH
    accent = spec.barrel_accent_color
    grip = tail if accent is None else nose + GRIP_SHARE * (tail - nose)
    parts = [
        _solid(
            "barrel_nose",
            [(start, spec.tip_diameter / 2), (nose, radius)],
            "metal",
            spec.barrel_color,
        )
    ]
    # Abwechselnd Steg und schmalere Rille, außen je ein Steg
    widths = np.resize((1 - GROOVE_SHARE, GROOVE_SHARE), 2 * spec.barrel_rings + 1)
    edges = nose + (grip - nose) * np.concatenate([[0], np.cumsum(widths) / widths.sum()])
    for i, (z0, z1) in enumerate(zip(edges, edges[1:], strict=False)):
        groove = i % 2 == 1
        r = radius - GROOVE_DEPTH if groove else radius
        profile = [(z0, radius), (z0, r), (z1, r), (z1, radius)]
        color = spec.barrel_ring_color if groove else spec.barrel_color
        parts.append(_solid(f"barrel_{i}", profile, "metal", color))
    if accent is not None:
        sleeve = _lighten(spec.barrel_color)
        line = tail - ACCENT_LINE_FROM_END
        sections = (
            ("ring", grip, grip + ACCENT_LENGTH, accent),
            ("sleeve", grip + ACCENT_LENGTH, line, sleeve),
            ("line", line, line + ACCENT_LINE_LENGTH, accent),
            ("sleeve_end", line + ACCENT_LINE_LENGTH, tail, sleeve),
        )
        for name, z0, z1, color in sections:
            parts.append(_solid(f"barrel_{name}", [(z0, radius), (z1, radius)], "metal", color))
    end = start + spec.barrel_length
    profile = [(tail, radius), (end, spec.shaft_diameter / 2 * SHAFT_FLARE)]
    parts.append(_solid("barrel_tail", profile, "metal", spec.barrel_color))
    return parts


def _rgb(color: str) -> np.ndarray:
    return np.array([int(color[i : i + 2], 16) for i in (1, 3, 5)], np.uint8)


def _smooth(size: np.ndarray, spot_mm: float, pixels: tuple, rng) -> np.ndarray:
    """Weiches Zufallsfeld von 0 bis 1 mit Flecken etwa der Größe `spot_mm`."""
    cells = np.ceil(size[::-1] / spot_mm).astype(int) + 1
    return cv2.resize(rng.uniform(0.0, 1.0, cells), pixels)


def _cell_borders(x: np.ndarray, y: np.ndarray, size: np.ndarray, cell: float, rng):
    """Abstandsunterschied zu den zwei nächsten Zellkernen und Nummer der nächsten Zelle."""
    gx, gy = (np.arange(-1, s / cell + 2) * cell for s in size)
    seeds = np.stack(np.meshgrid(gx, gy), axis=-1).reshape(-1, 2)
    seeds = seeds + rng.uniform(-0.45, 0.45, seeds.shape) * cell
    seeds = seeds.astype(np.float32)
    # Quadrate statt Abständen und Wurzel erst danach, das ist deutlich schneller
    squared = (x[..., None] - seeds[:, 0]) ** 2 + (y[..., None] - seeds[:, 1]) ** 2
    nearest = np.sqrt(np.partition(squared, 1, axis=-1)[..., :2])
    return nearest[..., 1] - nearest[..., 0], squared.argmin(-1), len(seeds)


def _edge_ramp(spec: DartSpec, width: int, height: int) -> np.ndarray:
    """Faktor je Texturpunkt, zum Umriss hin von 1 bis EDGE_OPACITY."""
    u, reach = np.array(FLIGHT_OUTLINES[spec.flight_shape]).T
    edge = np.interp((np.arange(width) + 0.5) / width, u, reach)
    out = (np.arange(height) + 0.5) / height
    inside = np.clip((edge - out[:, None]) * spec.flight_width / 2 / EDGE_SOFT_MM, 0, 1)
    return EDGE_OPACITY + (1 - EDGE_OPACITY) * inside


@lru_cache(maxsize=256)  # je Dart mehrfach gebraucht und teuer zu berechnen
def _flight_texture(spec: DartSpec, seed: int) -> tuple[np.ndarray | None, np.ndarray | None]:
    """Muster eines Flügels und seine Deckkraft: Spalten längs der Achse, Zeilen nach außen."""
    if spec.flight_pattern not in FLIGHT_PATTERNS:
        raise ValueError(f"Unbekanntes Muster: {spec.flight_pattern}")
    if spec.flight_pattern == "plain":
        return None, None
    size = np.array([spec.flight_length, spec.flight_width / 2])
    width, height = (int(v) for v in size * TEXTURE_PX_PER_MM)
    y, x = (np.mgrid[0:height, 0:width] / TEXTURE_PX_PER_MM).astype(np.float32)
    rng = np.random.default_rng(seed)
    # Verzerrung in zwei Größen, damit die Adern wie gewachsen verlaufen
    for spot, shift in WARPS_MM:
        x = x + shift * (2 * _smooth(size, spot, (width, height), rng) - 1)
        y = y + shift * (2 * _smooth(size, spot, (width, height), rng) - 1)
    stretched, long = x / VEIN_STRETCH, size / (VEIN_STRETCH, 1)
    border, cell, cells = _cell_borders(stretched, y, long, VEIN_CELL_MM, rng)
    if spec.flight_pattern == "colorful":
        colors = np.array([_rgb(c) for c in COLORFUL])
        return colors[rng.integers(len(colors), size=cells)[cell]], None
    low, high = VEIN_WIDTH_MM
    vein = border < low + (high - low) * _smooth(size, VEIN_SHADE_MM, (width, height), rng)
    branch = _cell_borders(stretched, y, long, BRANCH_CELL_MM, rng)[0] < BRANCH_WIDTH_MM
    vein |= branch & (_smooth(size, VEIN_SHADE_MM, (width, height), rng) < BRANCH_SHARE)
    for offset in (np.arange(TRUNKS) + rng.uniform(0.2, 0.8, TRUNKS)) / TRUNKS * size[1]:
        vein |= np.abs(y - offset) < TRUNK_WIDTH_MM / 2
    shade = _smooth(size, VEIN_SHADE_MM, (width, height), rng)[..., None]
    shade = VEIN_DARKEST + (1 - VEIN_DARKEST) * shade
    sheen = SHEEN_MAX * _smooth(size, SHEEN_MM, (width, height), rng)[..., None] ** 2
    sheen = sheen + rng.uniform(0, FIN_GROUND_LIFT)
    shade = shade * rng.uniform(1 - FIN_VEIN_DIM, 1)
    base = _rgb(spec.flight_color).astype(float)
    step = _rgb(spec.flight_pattern_color) - base
    texture = base + np.where(vein[..., None], shade, sheen) * step
    opacity = np.where(vein, 1.0, FLIGHT_OPACITY) * _edge_ramp(spec, width, height)
    return texture.round().astype(np.uint8), opacity.astype(np.float32)


def _flights(spec: DartSpec, seed: int) -> list[Part]:
    start = spec.tip_length + spec.barrel_length + spec.shaft_length
    outline = np.array(FLIGHT_OUTLINES[spec.flight_shape])
    u = outline[:, 0]
    z = start + u * spec.flight_length
    # Je Umrisspunkt ein Eckpunkt außen und einer auf der Achse
    radius = np.concatenate([outline[:, 1] * spec.flight_width / 2, np.zeros(len(u))])
    uv = np.column_stack([np.tile(u, 2), radius / (spec.flight_width / 2)])
    n = len(u)
    faces = np.array(
        [f for i in range(n - 1) for f in ((i, i + 1, n + i + 1), (i, n + i + 1, n + i))]
    )
    parts = []
    for fin in range(FINS):
        angle = fin * 2 * np.pi / FINS
        vertices = np.column_stack([radius * np.cos(angle), radius * np.sin(angle), np.tile(z, 2)])
        texture, opacity = _flight_texture(spec, seed * FINS + fin)
        parts.append(
            Part(
                f"flight_{fin}", vertices, faces, "flight", spec.flight_color, uv, texture, opacity
            )
        )
    return parts


def build_parts(spec: DartSpec, seed: int = 0) -> list[Part]:
    """Körper aus Spitze, Barrel, Schaft und 4 Flights, Einstich im Ursprung.

    `seed` bestimmt Muster und Flecken, nicht die Form.
    """
    tip_end = spec.tip_length
    shaft_start = tip_end + spec.barrel_length
    flight_start = shaft_start + spec.shaft_length
    tip_radius, shaft_radius = spec.tip_diameter / 2, spec.shaft_diameter / 2
    tip = [(0.0, 0.1), (2.0, tip_radius), (tip_end, tip_radius)]
    # Der Schaft reicht in die Flights hinein
    shaft = [
        (shaft_start, shaft_radius * SHAFT_FLARE),
        (shaft_start + SHAFT_FLARE_LENGTH, shaft_radius),
        (flight_start + spec.flight_length / 3, shaft_radius),
        (flight_start + spec.flight_length / 3, 0.0),
    ]
    return [
        *(
            _weathered(p, spec, seed)
            for p in [_solid("tip", tip, "metal", spec.tip_color), *_barrel(spec)]
        ),
        _solid("shaft", shaft, "plastic", spec.shaft_color),
        *_flights(spec, seed),
    ]


def _linear(color: str) -> list[float]:
    srgb = _rgb(color) / 255
    return np.where(srgb <= 0.04045, srgb / 12.92, ((srgb + 0.055) / 1.055) ** 2.4).tolist()


def _bsdf(mi, part: Part) -> dict:
    if part.texture is None:
        base = {"type": "rgb", "value": _linear(part.color)}
    else:
        base = {"type": "bitmap", "bitmap": mi.Bitmap(part.texture)}
    # Mehr Glanz bei Kunststoff hellt Schwarz sichtbar auf, die echten Schäfte sind fast schwarz
    metallic, roughness, specular = {
        "metal": (0.85, 0.18, 0.5),
        "plastic": (0.0, 0.4, 0.012),
        "flight": (0.0, 0.35, 0.005),
    }[part.material]
    bsdf = {
        "type": "principled",
        "base_color": base,
        "metallic": metallic,
        "roughness": roughness,
        "specular": specular,
    }
    if part.material != "flight":
        return bsdf
    # Flügel sind Flächen ohne Dicke und von beiden Seiten zu sehen
    bsdf = {"type": "twosided", "material": bsdf}
    if part.opacity is None:
        return bsdf
    opacity = mi.Bitmap(np.repeat(part.opacity[..., None], 3, axis=2))
    return {
        "type": "mask",
        "opacity": {"type": "bitmap", "bitmap": opacity, "raw": True},
        "nested": bsdf,
    }


def mitsuba_shapes(spec: DartSpec, placement: Placement, name: str = "dart") -> dict:
    """Formen für `mi.load_dict`, in Scheiben-mm. `name` trennt mehrere Darts einer Szene.

    Muster und Flecken folgen dem Einstich: je Dart verschieden, vorher wie nachher gleich.

    Vorher muss die Mitsuba-Variante gesetzt sein (`mi.set_variant`).
    """
    import mitsuba as mi

    shapes = {}
    seed = zlib.crc32(f"{placement.point.x:.1f} {placement.point.y:.1f}".encode())
    for part in build_parts(spec, seed):
        key = f"{name}_{part.name}"
        mesh = mi.Mesh(key, face_normals=True)
        uv = np.zeros((0, 2)) if part.uv is None else part.uv
        mesh.from_fields(
            mi.TensorXu(part.faces.astype(np.uint32)),
            mi.TensorXf(placement.to_board(part.vertices).astype(np.float32)),
            mi.TensorXf(np.zeros((0, 3), np.float32)),
            mi.TensorXf(uv.astype(np.float32)),
        )
        mesh.set_bsdf(mi.load_dict(_bsdf(mi, part)))
        shapes[key] = mesh
    return shapes
