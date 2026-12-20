from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from insightlab.data import load_uploaded


@pytest.fixture(scope="session")
def project_root() -> Path:
    return ROOT


@pytest.fixture(scope="session")
def sample_path(project_root: Path) -> Path:
    return project_root / "data" / "retail_sales.csv"


@pytest.fixture(scope="session")
def sample_frame(sample_path: Path):
    frame, _ = load_uploaded(sample_path.read_bytes(), sample_path.name)
    return frame

