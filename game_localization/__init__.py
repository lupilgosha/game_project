"""Read the Unity Game string table and serve it as JSON."""

import os
from pathlib import Path

import yaml
from flask import Flask

ASSETS = Path(__file__).resolve().parents[1] / "Assets" / "Localization"


def read_asset(path: Path) -> dict:
    # Each table is a single Unity MonoBehaviour with a custom !u!114 header.
    text = path.read_text(encoding="utf-8-sig")
    _, marker, body = text.partition("\nMonoBehaviour:\n")
    if not marker:
        raise ValueError(f"{path.name}: expected a Unity MonoBehaviour")
    return yaml.safe_load(body)


def load_tables(directory: Path) -> dict[str, dict[str, str]]:
    shared = read_asset(directory / "Game Shared Data.asset")
    keys = {row["m_Id"]: row["m_Key"] for row in shared["m_Entries"]}
    if (
        not keys
        or len(keys) != len(shared["m_Entries"])
        or len(set(keys.values())) != len(keys)
    ):
        raise ValueError("Empty or duplicate Game keys or IDs")

    tables = {}
    for locale in ("en", "ru"):
        asset = read_asset(directory / f"Game_{locale}.asset")
        if asset["m_LocaleId"]["m_Code"] != locale:
            raise ValueError(f"{locale}: unexpected locale")
        rows = asset["m_TableData"]
        values = {row["m_Id"]: row["m_Localized"] for row in rows}
        if values.keys() != keys.keys() or len(values) != len(rows):
            raise ValueError(f"{locale}: translation IDs do not match Game keys")
        tables[locale] = {key: values[uid] for uid, key in keys.items()}
    return tables


app = Flask(__name__)
app.json.ensure_ascii = False
tables = load_tables(ASSETS)


@app.get("/health")
def health():
    return {"status": "ok", "version": os.getenv("APP_VERSION", "dev")}


@app.get("/strings/<locale>")
def strings(locale):
    if locale not in tables:
        return {"error": "Unsupported locale"}, 404
    return tables[locale]
