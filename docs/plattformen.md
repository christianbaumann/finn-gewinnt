# Plattformen

Unterstützt sind Mac und Windows. iPad und Android sind zurückgestellt, iPhone ist nicht gewünscht. Hier steht, was die Recherche vom 2026-12-30 ergeben hat. Nichts davon ist an Geräten erprobt.

## USB-Kameras

| Gerät | 3 USB-Kameras gleichzeitig | Grundlage |
|---|---|---|
| Mac, Windows | ja | im Betrieb |
| iPhone | nein | Apple: [externe Kameras nur am iPad](https://developer.apple.com/videos/play/wwdc2023/10106/) |
| iPad mit USB-C | unbelegt | zulässige Kombinationen [nur am Gerät abfragbar](https://developer.apple.com/documentation/avfoundation/avcapturedevice/discoverysession/supportedmulticamdevicesets), Entwicklerberichte zu [2](https://developer.apple.com/forums/thread/823696) und [etwa 3](https://developer.apple.com/forums/thread/741750) Kameras |
| Android | unbelegt | Kamera-API nur, [wenn der Hersteller externe Kameras einbaut](https://source.android.com/docs/core/camera/external-usb-cameras); sonst eigener USB-Treiber wie [UVCCamera](https://github.com/saki4510t/UVCCamera) |

Engpass am Android-Gerät ist vermutlich die USB-2.0-Bandbreite: Jede der 3 Kameras muss wenig genug reservieren, auch mit MJPEG (Schlussfolgerung, nicht gemessen). Ein Hub bringt [keine zusätzliche Bandbreite](https://www.96boards.org/documentation/consumer/guides/multi-usb-camera.md.html). Klären kann das nur ein Versuch mit den echten Kameras und dem Zielgerät, ein Simulator hat keine USB-Kameras.

## Eingebaute Kameras

- Die Rückkameras eines Geräts liegen nah beieinander, der Winkel reicht vermutlich nicht für den Linienschnitt. Ein Gerät ersetzt die 3 USB-Kameras also nicht.
- Erkennung mit einer Handykamera gibt es als Produkt ([Autodarts Lens](https://winmau.com/en-us/pages/autodarts-x-lens)). Für dieses Projekt wäre es ein neues Verfahren mit neu nachzuweisender Genauigkeit.

## Python auf iPad und Android

| Baustein | Android ([Chaquopy](https://chaquo.com/pypi-13.1/)) | iOS/iPadOS |
|---|---|---|
| NumPy | im Paketindex | [offiziell unterstützt](http://www.mail-archive.com/numpy-discussion@python.org/msg08680.html) |
| OpenCV | im Paketindex, für Python 3.13 laut einem Bericht fehlend | laut [einer Quelle](https://tubb.ca/apps/fichero/contributor_manual/design/ios-ipad-embedding-plan/) kein Paket auf PyPI, eigener Build nötig |
| `pydantic-core` (für FastAPI) | [laut einem Entwickler](https://github.com/interset-wq/pymobile) nicht im Index, selbst gebaut lauffähig | nicht gefunden |

## Was heute an Mac und Windows gebunden ist

- `cameras/live.py`: Zugriff über `cv2.VideoCapture` (AVFoundation, DSHOW) und `cv2-enumerate-cameras`.
- Server und `TrustedHostMiddleware` lassen nur den eigenen Rechner zu, ein Handy als zweiter Bildschirm kommt nicht drauf.
- Ein Browser hält das Display nur über HTTPS per [Wake Lock](https://developer.mozilla.org/de/docs/Web/API/Screen_Wake_Lock_API) wach, relevant bei Zugriff über das WLAN.
