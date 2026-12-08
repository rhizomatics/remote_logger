"""Tests that all translation files match the structure of en.json."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest

_ROOT = Path(__file__).parent.parent / "custom_components" / "remote_logger"
_TRANSLATIONS_DIR = _ROOT / "translations"
_ENGLISH = _TRANSLATIONS_DIR / "en.json"
_OTHER_TRANSLATIONS = sorted(p for p in _TRANSLATIONS_DIR.glob("*.json") if p != _ENGLISH)


def _all_key_paths(obj: object, prefix: str = "") -> set[str]:
    """Recursively collect every dot-separated key path in a nested dict."""
    if not isinstance(obj, dict):
        return {prefix} if prefix else set()
    paths: set[str] = set()
    for k, v in obj.items():
        child = f"{prefix}.{k}" if prefix else k
        paths |= _all_key_paths(v, child)
    return paths


def _load(path: Path) -> dict[str, Any]:
    data: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return data


@pytest.fixture(scope="module")
def english_keys() -> set[str]:
    return _all_key_paths(_load(_ENGLISH))


@pytest.fixture(scope="module")
def translation_files() -> list[Path]:
    return sorted(_TRANSLATIONS_DIR.glob("*.json"))


def test_at_least_one_translation_file(translation_files: list[Path]) -> None:
    assert translation_files, "No translation files found"


@pytest.mark.parametrize(
    "translation_path",
    _OTHER_TRANSLATIONS,
    ids=lambda p: p.stem,
)
def test_translation_has_all_english_keys(translation_path: Path, english_keys: set[str]) -> None:
    """Every key in en.json must be present in the translation file."""
    translation_keys = _all_key_paths(_load(translation_path))
    missing = english_keys - translation_keys
    assert not missing, f"{translation_path.name} is missing {len(missing)} key(s):\n" + "\n".join(
        f"  {k}" for k in sorted(missing)
    )


@pytest.mark.parametrize(
    "translation_path",
    _OTHER_TRANSLATIONS,
    ids=lambda p: p.stem,
)
def test_translation_has_no_extra_keys(translation_path: Path, english_keys: set[str]) -> None:
    """Translation files must not contain keys absent from en.json."""
    translation_keys = _all_key_paths(_load(translation_path))
    extra = translation_keys - english_keys
    assert not extra, f"{translation_path.name} has {len(extra)} extra key(s) not in en.json:\n" + "\n".join(
        f"  {k}" for k in sorted(extra)
    )


def _all_strings(obj: object, prefix: str = "") -> list[tuple[str, str]]:
    """Recursively collect (key path, value) for every string in a nested dict."""
    if isinstance(obj, dict):
        return [pair for k, v in obj.items() for pair in _all_strings(v, f"{prefix}.{k}" if prefix else k)]
    return [(prefix, obj)] if isinstance(obj, str) else []


@pytest.mark.parametrize("translation_path", sorted(_TRANSLATIONS_DIR.glob("*.json")), ids=lambda p: p.stem)
def test_translation_has_no_html(translation_path: Path) -> None:
    """hassfest rejects strings containing HTML, which includes placeholders such as `<number>`."""
    html = [(k, v) for k, v in _all_strings(_load(translation_path)) if re.search(r"<[^<>]*>", v)]
    assert not html, f"{translation_path.name} has HTML in:\n" + "\n".join(f"  {k}: {v}" for k, v in html)


def test_icons_cover_sensors_and_actions() -> None:
    """icons.json has an icon for every sensor translation key and every action."""
    from homeassistant.util.yaml import load_yaml_dict

    from custom_components.remote_logger.sensor import SENSORS

    icons = _load(_ROOT / "icons.json")
    assert set(icons["entity"]["sensor"]) == {d.translation_key for d in SENSORS}
    services = load_yaml_dict(_ROOT / "services.yaml")
    assert set(icons["services"]) == set(services)


@pytest.mark.parametrize("path", sorted(_TRANSLATIONS_DIR.glob("*.json")), ids=lambda p: p.stem)
def test_described_defaults_match_code(path: Path) -> None:
    """Regression: setup forms said the default batch size was 100 and the default facility user."""
    from custom_components.remote_logger.const import DEFAULT_BATCH_MAX_SIZE
    from custom_components.remote_logger.syslog.const import DEFAULT_FACILITY

    steps = _load(path)["config"]["step"]
    for step in ("otel", "reconfigure_otel"):
        assert re.search(rf"\b{DEFAULT_BATCH_MAX_SIZE}\b", steps[step]["data_description"]["batch_max_size"]), step
    for step in ("syslog", "reconfigure_syslog"):
        assert re.search(rf"\b{DEFAULT_FACILITY}\b", steps[step]["data_description"]["facility"]), step


_FORM_SCHEMAS: dict[str, str] = {
    "config.otel": "OTEL_DATA_SCHEMA",
    "config.reconfigure_otel": "OTEL_DATA_SCHEMA",
    "config.reauth_otel": "REAUTH_OTEL_DATA_SCHEMA",
    "config.syslog": "SYSLOG_DATA_SCHEMA",
    "config.reconfigure_syslog": "SYSLOG_DATA_SCHEMA",
    "config.common": "COMMON_DATA_SCHEMA",
    "options.events": "COMMON_DATA_SCHEMA",
}


@pytest.mark.parametrize("path", sorted(_TRANSLATIONS_DIR.glob("*.json")), ids=lambda p: p.stem)
def test_every_form_field_has_label_and_description(path: Path) -> None:
    """Regression: client_timeout, and batch_max_size on the Syslog forms, had no label or description."""
    from custom_components.remote_logger import config_flow

    translations = _load(path)
    missing: list[str] = []
    for step_path, schema_name in _FORM_SCHEMAS.items():
        flow, step = step_path.split(".")
        texts = translations[flow]["step"][step]
        for key in (str(k) for k in getattr(config_flow, schema_name).schema):
            if key in texts.get("sections", {}):
                continue  # a section's own fields are checked by name in the en.json structure test
            for part in ("data", "data_description"):
                if key not in texts[part]:
                    missing.append(f"{step_path}.{part}.{key}")
    assert missing == []


# Steps whose description links to their settings page: the dialog's ? is the manifest
# documentation URL, the same for every step. The {learn_more} on the events forms was lost
# with strings.json, so the link it was passed was never shown.
_DOC_LINK_STEPS = (
    "config.otel",
    "config.reconfigure_otel",
    "config.syslog",
    "config.reconfigure_syslog",
    "config.common",
    "options.events",
)


@pytest.mark.parametrize("path", sorted(_TRANSLATIONS_DIR.glob("*.json")), ids=lambda p: p.stem)
def test_forms_link_to_their_settings_page(path: Path) -> None:
    translations = _load(path)
    unlinked = [
        step_path
        for step_path in _DOC_LINK_STEPS
        if "]({docs_url})" not in translations[step_path.split(".")[0]]["step"][step_path.split(".")[1]]["description"]
    ]
    assert unlinked == []
