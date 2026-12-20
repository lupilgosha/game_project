import re
import shutil
from string import Formatter

import pytest

from game_localization import ASSETS, app, load_tables, read_asset


@pytest.fixture
def client():
    return app.test_client()


def test_health(client, monkeypatch):
    monkeypatch.setenv("APP_VERSION", "a1b2c3d4")
    result = client.get("/health")
    assert result.status_code == 200
    assert result.json == {"status": "ok", "version": "a1b2c3d4"}


@pytest.mark.parametrize("locale, play", [("ru", "Начать игру"), ("en", "Start game")])
def test_unity_strings(client, locale, play):
    response = client.get(f"/strings/{locale}")
    assert response.status_code == 200
    strings = response.json
    assert strings["Play"] == play
    for key, text in strings.items():
        assert isinstance(text, str) and text.strip(), f"Empty {locale} string: {key}"

    for script in ("MainMenu.cs", "GameHUD.cs"):
        code = (ASSETS.parent / "Scripts" / script).read_text(encoding="utf-8")
        for expression in re.findall(r"GetEntry\(([^)]+)\)", code):
            for key in re.findall(r'"([^"]+)"', expression):
                assert key in strings, f"{script} uses missing translation: {key}"

    # GameHUD.Refresh passes six arguments to string.Format.
    fields = [
        name
        for _, name, _, _ in Formatter().parse(strings["Counters"])
        if name is not None
    ]
    assert sorted(fields) == list("012345")


def test_invalid_asset_header(tmp_path):
    asset = tmp_path / "bad.asset"
    asset.write_text("invalid", encoding="utf-8")
    with pytest.raises(ValueError, match="MonoBehaviour"):
        read_asset(asset)


@pytest.mark.parametrize(
    "asset, old, new, error",
    [
        ("Game Shared Data", "m_Key: Play", "m_Key: Title", "duplicate"),
        ("Game_en", "m_Code: en", "m_Code: ru", "unexpected locale"),
        ("Game_ru", "m_Id: 401596416", "m_Id: 0", "translation IDs"),
    ],
)
def test_inconsistent_tables(tmp_path, asset, old, new, error):
    for name in ("Game Shared Data", "Game_en", "Game_ru"):
        shutil.copy(ASSETS / f"{name}.asset", tmp_path)
    path = tmp_path / f"{asset}.asset"
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new, 1), encoding="utf-8")
    with pytest.raises(ValueError, match=error):
        load_tables(tmp_path)


def test_unsupported_locale(client):
    response = client.get("/strings/fr")
    assert response.status_code == 404
    assert response.json == {"error": "Unsupported locale"}
