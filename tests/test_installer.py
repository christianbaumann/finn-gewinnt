import struct
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from finn_gewinnt.web.app import STATIC_DIR
from finn_gewinnt.web.assign_app import create_assign_app
from finn_gewinnt.web.no_cameras_app import create_no_cameras_app
from tools.installer import build


def icon_sizes(path: Path) -> set[int]:
    data = path.read_bytes()
    _, _, count = struct.unpack_from("<HHH", data)
    # Breite 0 steht für 256
    return {data[6 + 16 * n] or 256 for n in range(count)}


def test_download_with_wrong_checksum_is_rejected(tmp_path):
    file = tmp_path / "python.zip"
    file.write_bytes(b"anderer Inhalt")

    with pytest.raises(build.BuildError, match="Prüfsumme"):
        build.verify(file, build.PYTHON_SHA256)


def test_embedded_python_sees_only_the_package():
    assert build.path_file_content().splitlines() == ["python314.zip", ".", "Lib\\site-packages"]


def test_installer_has_the_project_version(tmp_path):
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text('[project]\nversion = "1.2.3"\n', encoding="utf-8")

    assert build.project_version(pyproject) == "1.2.3"


def test_tag_matching_the_project_version_passes():
    build.verify_tag("v0.1.0", "0.1.0")


@pytest.mark.parametrize("tag", ["v0.2.0", "0.1.0", "v0.1.0-rc1"])
def test_tag_differing_from_the_project_version_is_rejected(tag):
    with pytest.raises(build.BuildError, match="0.1.0"):
        build.verify_tag(tag, "0.1.0")


def test_packages_without_license_text_are_named(tmp_path):
    (tmp_path / "frei-1.0.dist-info" / "licenses").mkdir(parents=True)
    (tmp_path / "frei-1.0.dist-info" / "licenses" / "LICENSE.md").write_text("MIT")
    (tmp_path / "ohne-1.0.dist-info").mkdir()

    assert build.without_license(tmp_path) == ["ohne-1.0.dist-info"]


def test_program_icon_has_all_sizes():
    assert icon_sizes(build.HERE / "finn-gewinnt.ico") == {16, 24, 32, 48, 64, 128, 256}
    assert icon_sizes(STATIC_DIR / "favicon.ico") == {16, 32, 48}


@pytest.mark.parametrize(
    "app",
    [
        create_assign_app({}, {}, lambda chosen: None),
        create_no_cameras_app("keine", lambda: None, lambda target: None),
    ],
    ids=["assign", "no_cameras"],
)
def test_pages_without_static_folder_serve_the_favicon(app):
    response = TestClient(app, base_url="http://127.0.0.1").get("/favicon.ico")

    assert response.content == (STATIC_DIR / "favicon.ico").read_bytes()
