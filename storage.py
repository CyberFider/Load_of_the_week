import json
import os

import config


def load_schedule():
    if not os.path.exists(config.DATA_FILE):
        return []
    try:
        with open(config.DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError):
        return []
    result = []
    for item in data:
        item.setdefault("start", 9.0)
        item.setdefault("type", "lecture")
        item.setdefault("complexity", "mid")
        result.append(item)
    return result


def save_schedule(schedule):
    with open(config.DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(schedule, f, ensure_ascii=False, indent=2)


def load_profile():
    key = config.DEFAULT_PROFILE
    if os.path.exists(config.SETTINGS_FILE):
        try:
            with open(config.SETTINGS_FILE, "r", encoding="utf-8") as f:
                key = json.load(f).get("profile", config.DEFAULT_PROFILE)
        except (json.JSONDecodeError, OSError):
            key = config.DEFAULT_PROFILE
    return config.NORM_PROFILES.get(key, config.NORM_PROFILES[config.DEFAULT_PROFILE])


def save_profile(key):
    if key in config.NORM_PROFILES:
        with open(config.SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump({"profile": key}, f, ensure_ascii=False)
