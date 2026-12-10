# -*- coding: utf-8 -*-
"""X.Keepers (Godot 4.6) 存档读写：collection / profile。"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import time
from pathlib import Path
from typing import Any

SAVE_FORMAT = "keepers.save"
SAVE_VERSION = 2
MAX_DATE_STAGE = 5
IMAGES_PER_STAGE = 10
VIDEOS_PER_STAGE = 3

DEFAULT_USERDATA = (
    Path(os.environ.get("APPDATA", ""))
    / "Godot"
    / "app_userdata"
    / "Keepers Steam Review"
    / "saves"
    / "v2"
)

GSE_ACHIEVEMENTS = (
    Path(os.environ.get("APPDATA", "")) / "GSE Saves" / "4839040" / "achievements.json"
)


def _app_dir() -> Path:
    return Path(__file__).resolve().parent


def load_catalog() -> dict[str, Any]:
    path = _app_dir() / "catalog.json"
    return json.loads(path.read_text(encoding="utf-8"))


def characters(catalog: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    catalog = catalog or load_catalog()
    return list(catalog.get("characters") or [])


def character_by_id(character_id: str, catalog: dict[str, Any] | None = None) -> dict[str, Any]:
    for item in characters(catalog):
        if item["id"] == character_id:
            return item
    raise KeyError(f"未知角色：{character_id}")


def find_steam_dirs(root: Path | None = None) -> list[Path]:
    root = root or DEFAULT_USERDATA
    if not root.is_dir():
        return []
    return sorted(p for p in root.glob("steam_*") if p.is_dir())


def _sha256_payload(payload_str: str) -> str:
    return hashlib.sha256(payload_str.encode("utf-8")).hexdigest()


def read_save(path: Path) -> dict[str, Any]:
    wrapper = json.loads(path.read_text(encoding="utf-8"))
    payload_str = wrapper["payload"]
    if not isinstance(payload_str, str):
        raise ValueError(f"{path.name}: payload 应为 JSON 字符串")
    digest = _sha256_payload(payload_str)
    if digest != wrapper.get("sha256"):
        raise ValueError(f"{path.name}: sha256 不匹配（文件可能已损坏）")
    payload = json.loads(payload_str)
    return {
        "path": path,
        "wrapper": wrapper,
        "payload": payload,
        "payload_str": payload_str,
    }


def write_save(
    path: Path,
    *,
    kind: str,
    payload: dict[str, Any],
    backup: bool = True,
) -> None:
    payload_str = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    wrapper = {
        "format": SAVE_FORMAT,
        "kind": kind,
        "payload": payload_str,
        "sha256": _sha256_payload(payload_str),
        "version": SAVE_VERSION,
    }
    if path.exists() and backup:
        bak = path.with_suffix(path.suffix + ".bak")
        shutil.copy2(path, bak)
    path.write_text(json.dumps(wrapper, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def collection_path(steam_dir: Path) -> Path:
    return steam_dir / "collection.sav"


def profile_paths(steam_dir: Path) -> list[Path]:
    profiles = steam_dir / "profiles"
    if not profiles.is_dir():
        return []
    return sorted(profiles.glob("*.sav"))


def story_keys_for_character(character_id: str, max_stage: int = MAX_DATE_STAGE) -> list[str]:
    return [f"{character_id}_date_{i:02d}" for i in range(1, max_stage + 1)]


def gallery_ids_for_character(character: dict[str, Any], catalog: dict[str, Any]) -> list[str]:
    prefix = character.get("gallery_photo_prefix")
    if not prefix:
        return []
    return [item for item in catalog.get("gallery_photo_ids") or [] if item.startswith(prefix)]


def media_totals(max_stage: int = MAX_DATE_STAGE) -> tuple[int, int]:
    return max_stage * IMAGES_PER_STAGE, max_stage * VIDEOS_PER_STAGE


def _clamp_stage(value: Any, max_stage: int = MAX_DATE_STAGE) -> int:
    try:
        return max(0, min(int(value or 0), max_stage))
    except (TypeError, ValueError):
        return 0


def _read_collection_payload(steam_dir: Path) -> dict[str, Any]:
    col_path = collection_path(steam_dir)
    if col_path.exists():
        return read_save(col_path)["payload"]
    return {
        "artifact_image_ids": [],
        "date_image_stages": {},
        "date_video_stages": {},
        "unlocked_collectible_ids": [],
        "version": SAVE_VERSION,
    }


def _read_primary_profile(steam_dir: Path) -> dict[str, Any]:
    paths = profile_paths(steam_dir)
    if not paths:
        return {}
    return read_save(paths[0])["payload"]


def _read_date_stories(steam_dir: Path) -> dict[str, int]:
    date_stories: dict[str, int] = {}
    for pp in profile_paths(steam_dir):
        stories = read_save(pp)["payload"].get("completed_story_versions") or {}
        for key, value in stories.items():
            if "_date_" in key:
                date_stories[key] = int(value)
    return date_stories


def _stage_from_state(state: Any) -> int:
    if isinstance(state, (int, float)):
        return _clamp_stage(state)
    if not isinstance(state, dict):
        return 0
    for key in ("date_stage", "stage", "affection_stage", "care_stage", "unlock_stage"):
        if key in state:
            return _clamp_stage(state.get(key))
    return 0


def _build_survivor_state(existing: Any, stage: int) -> dict[str, Any]:
    """写入安置档案好感阶段。真实字段：stage / stage_progress / unlocked / delivered_by_stage。"""
    state: dict[str, Any] = dict(existing) if isinstance(existing, dict) else {}
    state["stage"] = max(_clamp_stage(state.get("stage")), stage)
    state["stage_progress"] = int(state.get("stage_progress") or 0)
    state["unlocked"] = True
    if "delivered_by_stage" not in state or not isinstance(state.get("delivered_by_stage"), dict):
        state["delivered_by_stage"] = {}
    return state


def character_status(steam_dir: Path, character_id: str, catalog: dict[str, Any] | None = None) -> dict[str, Any]:
    catalog = catalog or load_catalog()
    character = character_by_id(character_id, catalog)
    max_stage = int(character.get("max_stage") or MAX_DATE_STAGE)
    images_total, videos_total = media_totals(max_stage)

    collection = _read_collection_payload(steam_dir)
    image_stages = collection.get("date_image_stages") or {}
    video_stages = collection.get("date_video_stages") or {}
    profile = _read_primary_profile(steam_dir)
    survivor_states = profile.get("survivor_states") or {}
    stories = _read_date_stories(steam_dir)

    image_stage = _clamp_stage(image_stages.get(character_id), max_stage)
    video_stage_collection = _clamp_stage(video_stages.get(character_id), max_stage)
    care_stage = _stage_from_state(survivor_states.get(character_id))
    story_keys = story_keys_for_character(character_id, max_stage)
    unlocked_stories = [key for key in story_keys if int(stories.get(key, 0) or 0) >= 1]
    story_stage = len(unlocked_stories)

    # 视频进度：取 collection.date_video_stages / 好感阶段 / 剧情完成 的最大阶段
    video_stage = max(video_stage_collection, care_stage, story_stage)
    images_unlocked = image_stage * IMAGES_PER_STAGE
    videos_unlocked = video_stage * VIDEOS_PER_STAGE

    gallery_ids = gallery_ids_for_character(character, catalog)
    unlocked_collectibles = set(collection.get("unlocked_collectible_ids") or [])
    unlocked_gallery = [item for item in gallery_ids if item in unlocked_collectibles]

    return {
        "id": character_id,
        "name": character["name"],
        "max_stage": max_stage,
        "image_stage": image_stage,
        "video_stage": video_stage,
        "care_stage": care_stage,
        "story_stage": story_stage,
        "images_total": images_total,
        "images_unlocked": images_unlocked,
        "images_done": images_unlocked >= images_total,
        "videos_total": videos_total,
        "videos_unlocked": videos_unlocked,
        "videos_done": videos_unlocked >= videos_total,
        "gallery_total": len(gallery_ids),
        "gallery_done": len(unlocked_gallery),
        "story_keys": story_keys,
        "unlocked_story_keys": unlocked_stories,
    }


def list_character_status(steam_dir: Path, catalog: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    catalog = catalog or load_catalog()
    return [character_status(steam_dir, item["id"], catalog) for item in characters(catalog)]


def _merge_collection(
    steam_dir: Path,
    *,
    image_stages: dict[str, int] | None = None,
    video_stages: dict[str, int] | None = None,
    collectible_ids: list[str] | None = None,
    artifacts: list[str] | None = None,
    backup: bool = True,
) -> dict[str, Any]:
    col_path = collection_path(steam_dir)
    current = _read_collection_payload(steam_dir)

    merged_image_stages = dict(current.get("date_image_stages") or {})
    for key, value in (image_stages or {}).items():
        merged_image_stages[key] = max(_clamp_stage(merged_image_stages.get(key)), _clamp_stage(value))

    merged_video_stages = dict(current.get("date_video_stages") or {})
    for key, value in (video_stages or {}).items():
        merged_video_stages[key] = max(_clamp_stage(merged_video_stages.get(key)), _clamp_stage(value))

    merged_collectibles = sorted(
        set(current.get("unlocked_collectible_ids") or []) | set(collectible_ids or [])
    )
    merged_artifacts = sorted(
        set(current.get("artifact_image_ids") or []) | set(artifacts or [])
    )
    new_collection = {
        "artifact_image_ids": merged_artifacts,
        "date_image_stages": merged_image_stages,
        "date_video_stages": merged_video_stages,
        "unlocked_collectible_ids": merged_collectibles,
        "version": SAVE_VERSION,
    }
    write_save(col_path, kind="collection", payload=new_collection, backup=backup)
    return new_collection


def _merge_profiles(
    steam_dir: Path,
    *,
    story_versions: dict[str, int] | None = None,
    survivor_stage_ids: list[str] | None = None,
    stage_value: int = MAX_DATE_STAGE,
    collectible_ids: list[str] | None = None,
    artifacts: list[str] | None = None,
    rescue_ids: list[str] | None = None,
    backup: bool = True,
) -> list[str]:
    synced: list[str] = []
    for pp in profile_paths(steam_dir):
        save = read_save(pp)
        payload = save["payload"]
        if collectible_ids:
            payload["unlocked_collectible_ids"] = sorted(
                set(payload.get("unlocked_collectible_ids") or []) | set(collectible_ids)
            )
        if artifacts:
            payload["archived_story_artifact_ids"] = sorted(
                set(payload.get("archived_story_artifact_ids") or []) | set(artifacts)
            )
        if story_versions:
            stories = dict(payload.get("completed_story_versions") or {})
            for key, value in story_versions.items():
                stories[key] = max(int(stories.get(key, 0) or 0), int(value))
            payload["completed_story_versions"] = stories
        if survivor_stage_ids:
            states = dict(payload.get("survivor_states") or {})
            for character_id in survivor_stage_ids:
                states[character_id] = _build_survivor_state(states.get(character_id), stage_value)
            payload["survivor_states"] = states
        if rescue_ids:
            rescued = set(payload.get("rescued_elite_survivor_ids") or [])
            rescued.update(rescue_ids)
            payload["rescued_elite_survivor_ids"] = sorted(rescued)
            payload["total_rescued"] = max(int(payload.get("total_rescued") or 0), len(rescued))
        write_save(pp, kind="profile", payload=payload, backup=backup)
        synced.append(pp.name)
    return synced


def _unlock_gse_achievements(character_ids: list[str]) -> None:
    if not GSE_ACHIEVEMENTS.exists():
        return
    data = json.loads(GSE_ACHIEVEMENTS.read_text(encoding="utf-8"))
    now = int(time.time())
    changed = False
    for character_id in character_ids:
        if character_id.startswith("survivor_"):
            suffix = character_id.split("_")[-1]
            for api in (f"ACH_DATE_LOCATIONS_{suffix}", f"ACH_RESCUE_SURVIVOR_{suffix}"):
                entry = data.get(api)
                if isinstance(entry, dict) and not entry.get("earned"):
                    entry["earned"] = True
                    entry["earned_time"] = now
                    changed = True
    if changed:
        bak = GSE_ACHIEVEMENTS.with_suffix(".json.bak")
        if not bak.exists():
            shutil.copy2(GSE_ACHIEVEMENTS, bak)
        GSE_ACHIEVEMENTS.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def unlock_character(
    steam_dir: Path,
    character_id: str,
    *,
    unlock_images: bool = True,
    unlock_videos: bool = True,
    unlock_gallery_photos: bool = True,
    backup: bool = True,
) -> dict[str, Any]:
    catalog = load_catalog()
    character = character_by_id(character_id, catalog)
    max_stage = int(character.get("max_stage") or MAX_DATE_STAGE)

    image_stages: dict[str, int] = {}
    video_stages: dict[str, int] = {}
    story_versions: dict[str, int] = {}
    collectible_ids: list[str] = []
    survivor_stage_ids: list[str] = []
    rescue_ids: list[str] = []

    if unlock_images:
        image_stages[character_id] = max_stage
    if unlock_videos:
        video_stages[character_id] = max_stage
        survivor_stage_ids.append(character_id)
        for key in story_keys_for_character(character_id, max_stage):
            story_versions[key] = 1
        if character_id.startswith("survivor_"):
            rescue_ids.append(character_id)
    if unlock_gallery_photos:
        collectible_ids = gallery_ids_for_character(character, catalog)

    collection = _merge_collection(
        steam_dir,
        image_stages=image_stages or None,
        video_stages=video_stages or None,
        collectible_ids=collectible_ids or None,
        backup=backup,
    )
    profiles = _merge_profiles(
        steam_dir,
        story_versions=story_versions or None,
        survivor_stage_ids=survivor_stage_ids or None,
        stage_value=max_stage,
        collectible_ids=collectible_ids or None,
        rescue_ids=rescue_ids or None,
        backup=backup,
    )
    if unlock_videos:
        _unlock_gse_achievements([character_id])

    return {
        "character_id": character_id,
        "name": character["name"],
        "collection": collection_path(steam_dir),
        "profiles": profiles,
        "image_stages": collection.get("date_image_stages") or {},
        "video_stages": collection.get("date_video_stages") or {},
        "story_versions": story_versions,
        "gallery_photos": collectible_ids,
        "status": character_status(steam_dir, character_id, catalog),
    }


def unlock_characters(
    steam_dir: Path,
    character_ids: list[str],
    *,
    unlock_images: bool = True,
    unlock_videos: bool = True,
    unlock_gallery_photos: bool = True,
    backup: bool = True,
) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    for index, character_id in enumerate(character_ids):
        results.append(
            unlock_character(
                steam_dir,
                character_id,
                unlock_images=unlock_images,
                unlock_videos=unlock_videos,
                unlock_gallery_photos=unlock_gallery_photos,
                backup=backup if index == 0 else False,
            )
        )
    return results


def unlock_all_atlases(steam_dir: Path, *, backup: bool = True) -> dict[str, Any]:
    catalog = load_catalog()
    ids = [item["id"] for item in characters(catalog)]
    per_character = unlock_characters(steam_dir, ids, backup=backup)

    music = list(catalog["date_music_ids"])
    artifacts = list(catalog["artifact_image_ids"])
    _merge_collection(
        steam_dir,
        collectible_ids=music,
        artifacts=artifacts,
        backup=False,
    )
    profiles = _merge_profiles(
        steam_dir,
        collectible_ids=music,
        artifacts=artifacts,
        backup=False,
    )
    summary = summarize_collection(steam_dir)
    return {
        "collection": collection_path(steam_dir),
        "profiles": profiles,
        "characters": per_character,
        "counts": {
            "characters": len(ids),
            "gallery": len(catalog["gallery_photo_ids"]),
            "date_music": len(music),
            "artifacts": len(artifacts),
            "collectibles": summary.get("unlocked_collectible_ids") or 0,
            "date_stages": summary.get("date_image_stages") or {},
            "date_stories": len(summary.get("date_stories") or {}),
        },
    }


def summarize_collection(steam_dir: Path) -> dict[str, Any]:
    col_path = collection_path(steam_dir)
    if not col_path.exists():
        return {"exists": False, "path": str(col_path)}
    payload = read_save(col_path)["payload"]
    return {
        "exists": True,
        "path": str(col_path),
        "artifact_image_ids": len(payload.get("artifact_image_ids") or []),
        "unlocked_collectible_ids": len(payload.get("unlocked_collectible_ids") or []),
        "date_image_stages": payload.get("date_image_stages") or {},
        "date_video_stages": payload.get("date_video_stages") or {},
        "date_stories": _read_date_stories(steam_dir),
        "characters": list_character_status(steam_dir),
        "sample_collectibles": (payload.get("unlocked_collectible_ids") or [])[:8],
    }
