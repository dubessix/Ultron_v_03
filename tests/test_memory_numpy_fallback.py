"""Memory must survive a broken numpy (the owner's log: "cannot load module
more than once per process" -> episodic memory save failed).

Two guarantees:
1. numpy is imported ONCE at module import and the module reference is cached,
   so evicting ``sys.modules['numpy']`` cannot force a second C-extension init.
2. Every memory path has a pure-Python fallback, so a numpy that cannot load
   still saves and recalls memories (bounded slice, so it stays cheap).
"""

from __future__ import annotations

import asyncio
import contextlib
import shutil
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from backend.app.memory import vector_store as vs


class NoGeminiKeys:
    def has_real_key(self, provider):
        return False

    def get_active_key(self, provider):
        return None


def run(coro):
    return asyncio.run(coro)


class TempDb(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.db = self.dir / "memory.db"

        @contextlib.contextmanager
        def connect():
            conn = sqlite3.connect(str(self.db), timeout=15.0)
            conn.row_factory = sqlite3.Row
            try:
                yield conn
            finally:
                conn.close()

        self.connect = connect
        for target in ("backend.app.memory.vector_store.get_db_connection",
                       "backend.app.database.db.get_db_connection"):
            patcher = patch(target, connect)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.store = vs.VectorStore(key_manager=NoGeminiKeys())


class NumpyReferenceTests(unittest.TestCase):
    def test_module_reference_survives_sys_modules_eviction(self):
        module = vs._lazy_numpy()
        saved = sys.modules.pop("numpy", None)
        try:
            # The cached reference is returned; no second import, no re-init.
            self.assertIs(vs._lazy_numpy(), module)
        finally:
            if saved is not None:
                sys.modules["numpy"] = saved

    def test_failure_is_reported_not_retried_forever(self):
        original = vs._np
        original_error = vs._numpy_error
        vs._np = None
        vs._numpy_error = RuntimeError("cannot load module more than once per process")
        try:
            with self.assertRaises(RuntimeError) as ctx:
                vs._lazy_numpy()
            self.assertIn("cannot load module more than once", str(ctx.exception))
            self.assertIsNone(vs._numpy_or_none())
        finally:
            vs._np = original
            vs._numpy_error = original_error


class PurePythonFallbackTests(unittest.TestCase):
    def test_pure_embedding_matches_numpy_formula(self):
        np = vs._lazy_numpy()
        text, dims = "Ultron remembers this fact.", 32
        pure = vs._pure_embedding(text, dims)
        numpy_vector = np.array(vs.VectorStore._deterministic_offline_embedding(text, dims))
        self.assertEqual(len(pure), dims)
        for left, right in zip(pure, numpy_vector):
            self.assertAlmostEqual(left, float(right), places=4)
        # unit norm
        self.assertAlmostEqual(sum(value * value for value in pure) ** 0.5, 1.0, places=5)

    def test_pure_embedding_is_deterministic(self):
        self.assertEqual(vs._pure_embedding("same text", 16), vs._pure_embedding("same text", 16))
        self.assertNotEqual(vs._pure_embedding("text a", 16), vs._pure_embedding("text b", 16))

    def test_blob_round_trip_matches_numpy_bytes(self):
        np = vs._lazy_numpy()
        vector = [((index % 7) - 3) / 5.0 for index in range(24)]
        blob = vs._to_float32_blob(vector)
        self.assertEqual(blob, np.array(vector, dtype=np.float32).tobytes())
        restored = vs._from_float32_blob(blob)
        self.assertEqual(len(restored), len(vector))
        for left, right in zip(restored, vector):
            self.assertAlmostEqual(left, right, places=5)


class MemoryWithoutNumpyTests(TempDb):
    def setUp(self):
        super().setUp()
        self.original_np = vs._np
        vs._np = None  # simulate a numpy that cannot initialize a second time

    def tearDown(self):
        vs._np = self.original_np
        super().tearDown()

    def test_remember_and_recall_work_without_numpy(self):
        self.assertTrue(run(self.store.remember(
            "episodic", "The owner likes his tea without sugar.",
            {"source": "user", "project_id": "personal"},
        )))
        matches = run(self.store.recall("episodic", "What does the owner take in his tea?", 3))
        self.assertTrue(matches)
        self.assertIn("tea", matches[0]["content"])
        self.assertGreaterEqual(matches[0]["similarity"], -1.0)

    def test_duplicate_detection_still_works_without_numpy(self):
        text = "Ship the Ultron build on Friday."
        self.assertEqual(run(self.store.remember("episodic", text, {"project_id": "personal"})), True)
        # Same words: the bounded cosine scan must still catch the duplicate.
        self.assertEqual(run(self.store.remember("episodic", text, {"project_id": "personal"})), False)

    def test_update_memory_without_numpy(self):
        run(self.store.remember("episodic", "First version of the fact.", {"project_id": "personal"}))
        row = self.store.list_recent_memories(1, mem_type="episodic", project_id="personal")[0]
        self.assertTrue(run(self.store.update_vector_memory(row["id"], "Second version of the fact.")))
        updated = self.store.get_memory(row["id"])
        self.assertEqual(updated["content"], "Second version of the fact.")


if __name__ == "__main__":
    unittest.main()
