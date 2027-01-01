"""Setzt gerenderte Darts samt Schatten in die Fotos der Kameras, braucht die Gruppe `synth`.

Mitsuba rendert nur die Darts, die sich dabei gegenseitig verdecken und beschatten. Ihr Schatten
auf der Scheibe entsteht geometrisch: Die Umrisse werden entlang des Lichts auf die Scheibenebene
geworfen und das Foto dort abgedunkelt. Sonst bleibt das Foto, bis auf neues Rauschen.
"""

import zlib
from collections.abc import Mapping

import cv2
import numpy as np

from finn_gewinnt.domain import board
from finn_gewinnt.vision.calibration import Calibration
from finn_gewinnt.vision.camera import Camera, camera_from
from tools.synth.dart_mesh import build_parts, mitsuba_shapes
from tools.synth.model import Darts

Images = dict[str, np.ndarray]
Box = tuple[int, int, int, int]  # x0, y0, x1, y1

# Nur diese Variante liefert bei gleichem Startwert immer gleiche Bilder, metal_ad_rgb nicht
VARIANT = "scalar_rgb"
SAMPLES = 64

# Licht, gemessen an den Schatten echter Würfe, auf die Scheibe zurückgerechnet:
# Versatz des Schattens in x und y je mm Höhe über der Scheibe
LIGHT_SLOPE = (0.05, -0.95)
LIGHT_SPREAD = 0.15  # Radius der Lichtquelle im selben Maß, macht Schatten weich
LIGHT_SAMPLES = 24
SHADOW_STRENGTH = 0.35  # Abdunkelung im Kernschatten
# Beleuchtung der Darts
SUN_IRRADIANCE = 2.5
AMBIENT_RADIANCE = (1.0, 1.0, 1.15)  # Mittel der Umgebung
# Helle Stellen der Umgebung (Fenster, Lampen) spiegeln sich im Metall und in der Folie:
# (Azimut, Höhe, Öffnung in Grad, Helligkeit gegenüber dem Grund). Höhe zur 20, Azimut 0 nach
# vorn aus der Scheibe
SKY_SPOTS = ((-50.0, 25.0, 14.0, 12.0), (35.0, 50.0, 20.0, 7.0), (80.0, -5.0, 10.0, 8.0))
SKY_SIZE = (64, 128)  # Zeilen, Spalten

# Kamera: Unschärfe und Rauschen wie in den Aufnahmen
DART_BLUR_PX = 0.8
# Die Kameras sind unterschiedlich scharf, Faktor auf DART_BLUR_PX. Gemessen an den Kantenbreiten
# echter Darts am bisherigen Aufbau, die Namen binden an cam1 bis cam3; andere bekommen Faktor 1
CAMERA_BLUR = {"cam1": 0.95, "cam2": 0.8, "cam3": 1.25}
# Schwarz erscheint in den Fotos aufgehellt und bläulich. Die Darts bekommen denselben Schwarzpunkt,
# je Kanal aus diesem Perzentil des Fotos. Die Grenze greift bei Fotos ohne dunkle Stellen
BLACK_PERCENTILE = 2
MAX_BLACK = 60.0
# Grauwerte je Bild und Kanal. Vorher und nachher stammen aus demselben Foto, dessen Rauschen
# sich in der Differenz aufhebt. Bei echten Kameras streut sie mit 3,87, also 3,87 / Wurzel 2.
NOISE_STD = 2.7
NOISE_SHARED = 0.6  # Anteil der Varianz, den die 3 Kanäle gemeinsam haben
NOISE_BLUR_PX = 0.85


def _box(pixels: np.ndarray, size: tuple[int, int]) -> Box | None:
    """Rechteck um die Bildpunkte mit Rand für die Unschärfe, None außerhalb des Bilds."""
    margin = int(np.ceil(4 * DART_BLUR_PX * max(1.0, *CAMERA_BLUR.values())))
    low = np.clip(np.floor(pixels.min(axis=0)).astype(int) - margin, 0, size)
    high = np.clip(np.ceil(pixels.max(axis=0)).astype(int) + margin + 1, 0, size)
    if (high <= low).any():
        return None
    return int(low[0]), int(low[1]), int(high[0]), int(high[1])


def _outlines(darts: Darts) -> list[tuple[np.ndarray, bool]]:
    """Je Teil die Eckpunkte in Scheiben-mm und ob sein Schatten ihre konvexe Hülle ist."""
    outlines = []
    for spec, placement in darts:
        for part in build_parts(spec):
            points = part.vertices
            is_round = part.material != "flight"
            if not is_round:
                # Umriss des Flügels: außen hin, auf der Achse zurück
                outer, inner = np.split(points, 2)
                points = np.vstack([outer, inner[::-1]])
            outlines.append((placement.to_board(points), is_round))
    return outlines


def _light_slopes() -> np.ndarray:
    """Richtungen über die Fläche der Lichtquelle, gleichmäßig auf einer Spirale."""
    number = np.arange(LIGHT_SAMPLES)
    radius = LIGHT_SPREAD * np.sqrt((number + 0.5) / LIGHT_SAMPLES)
    angle = number * np.pi * (3 - np.sqrt(5))
    return np.array(LIGHT_SLOPE) + radius[:, None] * np.c_[np.cos(angle), np.sin(angle)]


def shadow(calibration: Calibration, darts: Darts) -> np.ndarray:
    """Anteil des Lichts, den die Darts an jedem Pixel der Scheibe verdecken, 0 bis 1."""
    width, height = calibration.size
    outlines = _outlines(darts)
    circle = [board.polar(board.BOARD_RADIUS, d) for d in range(0, 360, 5)]
    disc = calibration.project(np.array([(p.x, p.y) for p in circle]))
    total = np.zeros((height, width), np.float32)
    layer = np.zeros((height, width), np.uint8)
    for slope in _light_slopes():
        layer[:] = 0
        for points, is_round in outlines:
            # Was unter der Scheibe steckt, wirft keinen Schatten
            flat = points[:, :2] + np.maximum(points[:, 2:], 0) * slope
            pixels = calibration.project(flat).astype(np.float32)
            if is_round:
                pixels = cv2.convexHull(pixels)[:, 0]
            # 4 Nachkommabits, damit der Rand nicht auf ganze Pixel springt
            cv2.fillPoly(layer, [np.round(pixels * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
        total += layer
    on_board = np.zeros((height, width), np.uint8)
    cv2.fillConvexPoly(on_board, disc.round().astype(np.int32), 1)
    return total / (255 * LIGHT_SAMPLES) * on_board


def _sensor(mi, camera: Camera, box: Box) -> dict:
    """Mitsuba-Kamera, die nur den Ausschnitt `box` rendert."""
    width, height = camera.size
    # Mitsuba blickt entlang +z mit x nach links und y nach oben
    to_world = np.eye(4)
    to_world[:3, :3] = camera.rotation.T * (-1, -1, 1)
    to_world[:3, 3] = camera.position
    # Pixel (0, 0) ist in OpenCV dessen Mitte, in Mitsuba dessen Ecke
    offset = (np.array((width, height)) / 2 - (camera.center + 0.5)) / (width, height)
    x0, y0, x1, y1 = box
    return {
        "type": "perspective",
        "fov": float(np.degrees(2 * np.arctan(width / 2 / camera.focal))),
        "fov_axis": "x",
        "principal_point_offset_x": float(offset[0]),
        "principal_point_offset_y": float(offset[1]),
        "to_world": mi.ScalarTransform4f(to_world.tolist()),
        "near_clip": 1.0,
        "far_clip": 5000.0,
        "sampler": {"type": "independent", "sample_count": SAMPLES},
        "film": {
            "type": "hdrfilm",
            "width": width,
            "height": height,
            "crop_offset_x": x0,
            "crop_offset_y": y0,
            "crop_width": x1 - x0,
            "crop_height": y1 - y0,
            "pixel_format": "rgba",
        },
    }


def _sky(mi) -> dict:
    """Umgebungslicht mit hellen Stellen, im Mittel über die Kugel AMBIENT_RADIANCE."""
    rows, cols = SKY_SIZE
    # Wie Mitsubas Umgebungskarte: Zeilen von +y nach -y, Spalten um die y-Achse
    theta = (np.arange(rows) + 0.5) / rows * np.pi
    phi = (np.arange(cols) + 0.5) / cols * 2 * np.pi
    theta, phi = np.meshgrid(theta, phi, indexing="ij")
    directions = np.stack(
        [np.sin(theta) * np.sin(phi), np.cos(theta), -np.sin(theta) * np.cos(phi)], axis=-1
    )
    light = np.ones((rows, cols))
    for azimuth, elevation, width, strength in SKY_SPOTS:
        a, e = np.radians((azimuth, elevation))
        spot = np.array((np.cos(e) * np.sin(a), np.sin(e), np.cos(e) * np.cos(a)))
        angle = np.degrees(np.arccos(np.clip(directions @ spot, -1, 1)))
        light += strength * np.exp(-((angle / width) ** 2))
    light /= np.average(light, weights=np.sin(theta))
    radiance = (light[..., None] * AMBIENT_RADIANCE).astype(np.float32)
    return {"type": "envmap", "bitmap": mi.Bitmap(radiance)}


def _render(mi, camera: Camera, shapes: Mapping, box: Box) -> tuple[np.ndarray, np.ndarray]:
    """Darts im Ausschnitt: Farbe (BGR, 0 bis 255, mit Deckung vormultipliziert) und Deckung."""
    travel = np.array((*LIGHT_SLOPE, -1.0))
    scene = {
        "type": "scene",
        "integrator": {"type": "path", "max_depth": 3, "hide_emitters": True},
        "sensor": _sensor(mi, camera, box),
        "ambient": _sky(mi),
        "sun": {
            "type": "directional",
            "direction": (travel / np.linalg.norm(travel)).tolist(),
            "irradiance": {"type": "rgb", "value": [SUN_IRRADIANCE] * 3},
        },
        **shapes,
    }
    # Mitsuba 3.10 warnt vor hide_emitters, der Ersatz fehlt aber bei diesem Licht noch
    level = mi.log_level()
    mi.set_log_level(mi.LogLevel.Error)
    try:
        loaded = mi.load_dict(scene)
    finally:
        mi.set_log_level(level)
    image = np.array(mi.render(loaded, seed=0))
    alpha = np.clip(image[..., 3:], 0, 1)
    linear = np.clip(image[..., :3] / np.maximum(alpha, 1e-6), 0, 1)
    srgb = np.where(linear <= 0.0031308, linear * 12.92, 1.055 * linear ** (1 / 2.4) - 0.055)
    return (srgb[..., ::-1] * 255 * alpha).astype(np.float32), alpha.astype(np.float32)


def _noise(shape: tuple[int, ...], rng: np.random.Generator) -> np.ndarray:
    """Rauschen einer Aufnahme: benachbarte Pixel und Farbkanäle hängen zusammen."""
    shared = rng.standard_normal((*shape[:2], 1), np.float32)
    own = rng.standard_normal(shape, np.float32)
    noise = np.sqrt(NOISE_SHARED) * shared + np.sqrt(1 - NOISE_SHARED) * own
    noise = cv2.GaussianBlur(noise, (0, 0), NOISE_BLUR_PX)
    return noise * (NOISE_STD / noise.std())


def _black_point(photo: np.ndarray) -> np.ndarray:
    """Dunkelster Ton des Fotos je Kanal, ohne das Schwarz um den Zuschnitt."""
    pixels = photo[photo_area(photo)].reshape(-1, 3)
    return np.minimum(np.percentile(pixels, BLACK_PERCENTILE, axis=0), MAX_BLACK)


def photo_area(photo: np.ndarray) -> tuple[slice, slice]:
    """Ausschnitt des Fotos, außen liegt das Schwarz, das `ReplaySource` um den Zuschnitt legt.

    Schwarze Pixel im Foto selbst liegen innerhalb des umschließenden Rechtecks.
    """
    x, y, width, height = cv2.boundingRect(photo.any(axis=2).astype(np.uint8))
    return np.s_[y : y + height, x : x + width]


def render_throw(
    photos: Images,
    calibrations: Mapping[str, Calibration],
    darts: Darts,
    *,
    seed: int | None = None,
) -> Images:
    """Fotos der Kameras mit den Darts darin, jedes mit eigenem Rauschen.

    Außerhalb eines Zuschnitts bleibt das Bild schwarz. Setzt die Mitsuba-Variante auf `VARIANT`.

    Für Vorher und Nachher je ein Aufruf mit anderem `seed`, ohne Angabe ist er zufällig.
    Gleicher `seed` ergibt gleiche Bilder.
    """
    if seed is None:
        seed = np.random.SeedSequence().entropy
    shapes = {}
    if darts:
        import mitsuba as mi

        if mi.variant() != VARIANT:
            mi.set_variant(VARIANT)
        for number, (spec, placement) in enumerate(darts):
            shapes |= mitsuba_shapes(spec, placement, f"dart{number}")
    result = {}
    for name, photo in photos.items():
        calibration = calibrations[name]
        image = photo.astype(np.float32)
        if darts:
            camera = camera_from(calibration)
            image *= 1 - SHADOW_STRENGTH * shadow(calibration, darts)[..., None]
            points = np.vstack([p for p, _ in _outlines(darts)])
            box = _box(camera.project(points), camera.size)
            if box:
                color, alpha = _render(mi, camera, shapes, box)
                black = _black_point(photo).astype(np.float32)
                color = color * (1 - black / 255) + black * alpha
                blur = DART_BLUR_PX * CAMERA_BLUR.get(name, 1.0)
                color = cv2.GaussianBlur(color, (0, 0), blur)
                alpha = cv2.GaussianBlur(alpha, (0, 0), blur)[..., None]
                area = np.s_[box[1] : box[3], box[0] : box[2]]
                image[area] = color + (1 - alpha) * image[area]
        image += _noise(photo.shape, np.random.default_rng([seed, zlib.crc32(name.encode())]))
        area = photo_area(photo)
        result[name] = photo.copy()
        result[name][area] = np.clip(image[area].round(), 0, 255).astype(np.uint8)
    return result
