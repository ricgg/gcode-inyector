"""
Config service — JSON persistence for profiles and app settings.
"""

from __future__ import annotations
import json
import os
from pathlib import Path

from app.models.models import Profile, AppSettings


def _config_dir() -> Path:
    """Return platform-appropriate config directory."""
    base = os.environ.get("APPDATA") or os.path.expanduser("~")
    d = Path(base) / "GCodeEditor"
    d.mkdir(parents=True, exist_ok=True)
    return d


PROFILES_FILE = _config_dir() / "profiles.json"
SETTINGS_FILE = _config_dir() / "settings.json"


class ConfigService:

    # ── Profiles ──────────────────────────────────────────────────────────────

    def load_profiles(self) -> list[Profile]:
        if not PROFILES_FILE.exists():
            return []
        try:
            with open(PROFILES_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            return [Profile.from_dict(p) for p in data]
        except Exception:
            return []

    def save_profiles(self, profiles: list[Profile]) -> None:
        with open(PROFILES_FILE, "w", encoding="utf-8") as f:
            json.dump([p.to_dict() for p in profiles], f, indent=2)

    def add_or_update_profile(self, profile: Profile) -> list[Profile]:
        profiles = self.load_profiles()
        for i, p in enumerate(profiles):
            if p.id == profile.id:
                profiles[i] = profile
                self.save_profiles(profiles)
                return profiles
        profiles.append(profile)
        self.save_profiles(profiles)
        return profiles

    def delete_profile(self, profile_id: str) -> list[Profile]:
        profiles = [p for p in self.load_profiles() if p.id != profile_id]
        self.save_profiles(profiles)
        return profiles

    # ── Settings ──────────────────────────────────────────────────────────────

    def load_settings(self) -> AppSettings:
        if not SETTINGS_FILE.exists():
            return AppSettings()
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            return AppSettings.from_dict(data)
        except Exception:
            return AppSettings()

    def save_settings(self, settings: AppSettings) -> None:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(settings.to_dict(), f, indent=2)
