"""Local visual memories: a photo plus a short caption, kept on this machine.

Photos are stored in a private runtime directory and are never sent to a model
unless the owner later opens that memory.  Each record binds the exact stored
bytes by SHA-256 so a swapped file cannot be presented as the approved one.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from backend.app.runtime_paths import runtime_data_path

_INDEX_NAME = "visual_memories.json"
_IMAGES_DIR = "visual_memories"
_MAX_ITEMS = 50
_MAX_BYTES = 15 * 1024 * 1024
_ALLOWED_TYPES = {
    "image/png": ".png",
    "image/jpeg": ".jpg",
    "image/webp": ".webp",
    "image/gif": ".gif",
}
_SAFE_ID = re.compile(r"^[A-Za-z0-9._-]{1,80}$")


def _index_path() -> Path:
    return runtime_data_path(_IMAGES_DIR, _INDEX_NAME)


def _images_dir() -> Path:
    return runtime_data_path(_IMAGES_DIR, "images")


def _load() -> List[Dict[str, Any]]:
    try:
        data = json.loads(_index_path().read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return []
    return [item for item in data if isinstance(item, dict)] if isinstance(data, list) else []


def _save(items: List[Dict[str, Any]]) -> None:
    path = _index_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(items, indent=1), encoding="utf-8")
    os.chmod(tmp, 0o600)
    tmp.replace(path)


def list_visual_memories(project_id: str = "personal") -> List[Dict[str, Any]]:
    """Return bounded public records for one project, newest first."""
    clean = str(project_id or "personal").strip() or "personal"
    items = [item for item in _load() if str(item.get("project_id") or "personal") == clean]
    items.sort(key=lambda item: str(item.get("created_at") or ""), reverse=True)
    return [_public(item) for item in items[:_MAX_ITEMS]]


def get_visual_memory(item_id: str, project_id: str = "personal") -> Optional[Dict[str, Any]]:
    if not _SAFE_ID.fullmatch(str(item_id)):
        return None
    for item in _load():
        if item.get("id") == item_id and str(item.get("project_id") or "personal") == str(project_id or "personal"):
            return _public(item)
    return None


def add_visual_memory(
    project_id: str,
    caption: str,
    content_type: str,
    data: bytes,
    *,
    filename: str = "memory",
) -> Dict[str, Any]:
    """Store one image with its caption. Raises ValueError on invalid input."""
    clean_project = str(project_id or "personal").strip() or "personal"
    caption = str(caption or "").strip()
    if not caption:
        raise ValueError("A short caption is required so the memory means something later.")
    if len(caption) > 500:
        raise ValueError("Caption must be 500 characters or fewer.")
    content_type = str(content_type or "").split(";")[0].strip().lower()
    if content_type not in _ALLOWED_TYPES:
        raise ValueError("Only PNG, JPEG, WebP or GIF images are accepted.")
    if not isinstance(data, (bytes, bytearray)) or not data:
        raise ValueError("Image data is empty.")
    if len(data) > _MAX_BYTES:
        raise ValueError("Image exceeds the 15 MiB limit.")
    items = _load()
    if len(items) >= _MAX_ITEMS:
        raise ValueError(f"At most {_MAX_ITEMS} visual memories are kept; delete one first.")
    item_id = uuid.uuid4().hex
    images = _images_dir()
    images.mkdir(parents=True, exist_ok=True)
    image_path = images / f"{item_id}{_ALLOWED_TYPES[content_type]}"
    tmp = image_path.with_suffix(image_path.suffix + ".tmp")
    tmp.write_bytes(bytes(data))
    os.chmod(tmp, 0o600)
    tmp.replace(image_path)
    record = {
        "id": item_id,
        "project_id": clean_project,
        "caption": caption,
        "content_type": content_type,
        "sha256": hashlib.sha256(bytes(data)).hexdigest(),
        "bytes": len(data),
        "filename": str(filename or "memory")[:120],
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    items.append(record)
    _save(items)
    return _public(record)


def delete_visual_memory(item_id: str, project_id: str = "personal") -> bool:
    """Delete one visual memory and its image file."""
    if not _SAFE_ID.fullmatch(str(item_id)):
        return False
    items = _load()
    remaining: List[Dict[str, Any]] = []
    removed: Optional[Dict[str, Any]] = None
    for item in items:
        if item.get("id") == item_id and str(item.get("project_id") or "personal") == str(project_id or "personal"):
            removed = item
            continue
        remaining.append(item)
    if removed is None:
        return False
    _save(remaining)
    for path in _images_dir().glob(f"{item_id}.*"):
        try:
            path.unlink()
        except OSError:
            pass
    return True


def read_image_bytes(item_id: str, project_id: str = "personal") -> Optional[tuple[bytes, str, str]]:
    """Return (bytes, content_type, sha256) only if the stored bytes still match."""
    record = None
    for item in _load():
        if item.get("id") == item_id and str(item.get("project_id") or "personal") == str(project_id or "personal"):
            record = item
            break
    if record is None:
        return None
    matches = list(_images_dir().glob(f"{item_id}.*"))
    if len(matches) != 1:
        return None
    try:
        data = matches[0].read_bytes()
    except OSError:
        return None
    if hashlib.sha256(data).hexdigest() != record.get("sha256"):
        return None
    return data, str(record.get("content_type")), str(record.get("sha256"))


def _public(item: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "id": str(item.get("id")),
        "project_id": str(item.get("project_id") or "personal"),
        "caption": str(item.get("caption") or "")[:500],
        "content_type": str(item.get("content_type") or ""),
        "sha256": str(item.get("sha256") or ""),
        "bytes": int(item.get("bytes") or 0),
        "created_at": str(item.get("created_at") or ""),
        "image_url": f"/api/memory/visual/{item.get('id')}/image?project_id={item.get('project_id') or 'personal'}",
    }
