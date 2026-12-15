"""Arch install must resolve on Python 3.14 without building from source.

The owner's Arch PC ships Python 3.14. numpy 2.2.6 has no cp314 wheel, so pip
tried to compile it and the compiler rejected the AVX512 'evex512' target.
The requirements/constraints therefore pick a wheel-bearing numpy on 3.14+.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_numpy_has_a_python314_wheel_line():
    for name in ("requirements.txt", "constraints.txt"):
        text = (ROOT / name).read_text(encoding="utf-8")
        assert 'numpy==2.2.6 ; python_version < "3.14"' in text, name
        assert 'numpy==2.4.3 ; python_version >= "3.14"' in text, name
        # No unconditional pin may shadow the marker-based lines.
        assert "numpy==2.2.6\n" not in text, name
