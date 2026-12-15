"""Local face lock (opt-in, experimental).

Everything stays on this machine: face images are captured from the local
camera, turned into a local LBPH model (OpenCV contrib) and stored under
``data/face_lock/``. Nothing is uploaded and no cloud recognition is used.

Honest limits: LBPH is a lightweight recogniser, not a security control. It is
convenient unlocking, not protection against a determined attacker. It is off
unless you enrol, and it never gates the backend by itself.
"""

from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Callable, Optional

MODEL_DIR = Path(__file__).resolve().parents[3] / "data" / "face_lock"
MODEL_PATH = MODEL_DIR / "face_model.yml"
LABEL_PATH = MODEL_DIR / "label.json"

_CAPTURE_LOCK = threading.Lock()
_LABEL = 0


def _cv2():
    import cv2

    return cv2


def _cascade(cv2):
    return cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")


def _detect_face(cv2, image):
    """Return a grayscale face crop, or None."""
    cascade = _cascade(cv2)
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if image.ndim == 3 else image
    faces = cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(64, 64))
    if len(faces) == 0:
        return None
    x, y, w, h = max(faces, key=lambda f: f[2] * f[3])
    crop = gray[y:y + h, x:x + w]
    return cv2.resize(crop, (200, 200))


def status() -> dict:
    enrolled = MODEL_PATH.is_file() and LABEL_PATH.is_file()
    samples = 0
    if enrolled:
        try:
            samples = int(json.loads(LABEL_PATH.read_text(encoding="utf-8")).get("samples", 0))
        except (OSError, ValueError):
            samples = 0
    return {
        "enrolled": enrolled,
        "samples": samples,
        "model_path": str(MODEL_PATH),
        "local_only": True,
        "note": "Face data never leaves this machine. LBPH is convenient unlocking, not a security control.",
    }


def _train(images: list) -> tuple:
    """Pure part (unit-testable): build an LBPH model from face crops."""
    cv2 = _cv2()
    recogniser = cv2.face.LBPHFaceRecognizer_create()
    recogniser.train(images, np_labels(len(images)))
    return recogniser


def np_labels(count: int):
    import numpy as np

    return np.full(count, _LABEL, dtype=np.int32)


def _predict(recogniser, face) -> tuple:
    """Pure part: (label, confidence). Lower confidence is a closer match."""
    label, confidence = recogniser.predict(face)
    return int(label), float(confidence)


def _default_frame_source(device: int = 0, warmup: int = 5):
    """Open the local camera. Returns a callable that yields BGR frames."""
    cv2 = _cv2()
    camera = cv2.VideoCapture(device)
    if not camera.isOpened():
        raise RuntimeError("camera unavailable")
    for _ in range(warmup):
        camera.read()

    def read_frame() -> Optional[object]:
        ok, frame = camera.read()
        return frame if ok else None

    read_frame.camera = camera  # type: ignore[attr-defined]
    return read_frame


def enroll(samples: int = 20, device: int = 0, frame_source=None, progress: Callable[[int, int], None] = None) -> dict:
    """Capture `samples` face images and train a local model."""
    with _CAPTURE_LOCK:
        source = frame_source or _default_frame_source(device)
        cv2 = _cv2()
        faces = []
        attempts = 0
        while len(faces) < samples and attempts < samples * 6:
            attempts += 1
            frame = source()
            if frame is None:
                continue
            face = _detect_face(cv2, frame)
            if face is None:
                continue
            faces.append(face)
            if progress:
                progress(len(faces), samples)
        try:
            source.camera.release()  # type: ignore[attr-defined]
        except Exception:
            pass
        if len(faces) < max(5, samples // 2):
            return {"enrolled": False, "samples": len(faces),
                    "error": "Not enough clear face images. Look at the camera in good light and try again."}
        recogniser = _train(faces)
        MODEL_DIR.mkdir(parents=True, exist_ok=True)
        recogniser.save(str(MODEL_PATH))
        LABEL_PATH.write_text(json.dumps({"samples": len(faces), "label": _LABEL}), encoding="utf-8")
        return {"enrolled": True, "samples": len(faces), "error": None}


def verify(device: int = 0, frame_source=None, threshold: float = 70.0) -> dict:
    """Compare a live frame against the enrolled model."""
    if not status()["enrolled"]:
        return {"match": False, "confidence": None, "error": "Face lock is not enrolled yet."}
    with _CAPTURE_LOCK:
        source = frame_source or _default_frame_source(device)
        cv2 = _cv2()
        frame = source()
        try:
            source.camera.release()  # type: ignore[attr-defined]
        except Exception:
            pass
        if frame is None:
            return {"match": False, "confidence": None, "error": "Could not read the camera."}
        face = _detect_face(cv2, frame)
        if face is None:
            return {"match": False, "confidence": None, "error": "No face detected."}
        recogniser = cv2.face.LBPHFaceRecognizer_create()
        try:
            recogniser.read(str(MODEL_PATH))
        except Exception:
            return {"match": False, "confidence": None, "error": "Stored face model is unreadable; re-enrol."}
        _label, confidence = _predict(recogniser, face)
        return {"match": confidence <= threshold, "confidence": round(confidence, 1),
                "threshold": threshold, "error": None}


def disable() -> dict:
    for path in (MODEL_PATH, LABEL_PATH):
        try:
            path.unlink()
        except OSError:
            pass
    return {"enrolled": False, "samples": 0}
