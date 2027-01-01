"""Lage der Kameras aus der Homografie ihrer `Calibration`, ohne Mitsuba nutzbar.

Kamerakoordinaten wie bei OpenCV: x nach rechts, y nach unten, z in Blickrichtung.
"""

from dataclasses import dataclass

import numpy as np

from finn_gewinnt.vision.calibration import Calibration

# Die Homografie lässt Brennweite und vertikalen Hauptpunkt offen, alle Kameras sind baugleich.
# An den Dartachsen echter Würfe liegt das Minimum bei 725 px, es ist aber flach:
# 600 bis 800 px passen fast gleich gut.
FOCAL_PX = 725.0


@dataclass(frozen=True)
class Camera:
    focal: float  # Pixel
    center: np.ndarray  # Hauptpunkt (x, y) in Pixel
    rotation: np.ndarray  # 3x3, Scheibe nach Kamera
    translation: np.ndarray  # mm
    size: tuple[int, int]  # Breite, Höhe

    @property
    def position(self) -> np.ndarray:
        """Ort der Kamera in Scheiben-mm."""
        return -self.rotation.T @ self.translation

    def project(self, points: np.ndarray) -> np.ndarray:
        """Scheibe (N, 3) in mm nach Bild (N, 2) in Pixel, für Punkte vor der Kamera."""
        seen = points @ self.rotation.T + self.translation
        return self.focal * seen[:, :2] / seen[:, 2:] + self.center


def _principal_point(homography: np.ndarray, size: tuple[int, int], focal: float) -> np.ndarray:
    """Hauptpunkt, mit dem die Achsen der Scheibe senkrecht und gleich lang sind.

    Als komplexe Zahlen ist das eine Gleichung: (p - cx)² + (q - cy)² + f² = 0. Ihr Imaginärteil
    ist eine Gerade, der Realteil ein Kreis, gewählt wird der Schnitt nahe der Bildmitte.
    """
    first, second = homography[:, 0], homography[:, 1]
    x, y, w = first + 1j * second
    pq = np.array([x, y]) / w
    total = (pq**2).sum()
    normal = pq.imag
    middle = np.array(size) / 2
    foot = middle + (total.imag / 2 - normal @ middle) * normal / (normal @ normal)
    along = np.array([-normal[1], normal[0]]) / np.linalg.norm(normal)
    half = along @ (foot - pq.real)
    rest = foot @ foot - 2 * foot @ pq.real + total.real + focal**2
    if half**2 < rest:
        raise ValueError(f"Brennweite {focal} px passt nicht zur Kalibrierung.")
    roots = -half + np.array([1, -1]) * np.sqrt(half**2 - rest)
    return foot + roots[np.abs(roots).argmin()] * along


def camera_from(calibration: Calibration, focal: float = FOCAL_PX) -> Camera:
    """Lochkamera, die die Scheibenebene wie `calibration.project` abbildet."""
    homography = calibration.board_to_image
    center = _principal_point(homography, calibration.size, focal)
    intrinsic = np.array([[focal, 0, center[0]], [0, focal, center[1]], [0, 0, 1]])
    scaled = np.linalg.solve(intrinsic, homography)
    scaled /= np.linalg.norm(scaled[:, :2], axis=0).mean()
    # Die Scheibe liegt vor der Kamera
    if scaled[2, 2] < 0:
        scaled = -scaled
    first, second, translation = scaled.T
    u, _, vt = np.linalg.svd(np.column_stack([first, second, np.cross(first, second)]))
    return Camera(focal, center, u @ vt, translation, calibration.size)
