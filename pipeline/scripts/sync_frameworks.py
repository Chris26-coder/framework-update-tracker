"""
Sync frameworks from pipeline/configs/frameworks.yaml into Supabase `frameworks` table.

Usage:
    python -m pipeline.scripts.sync_frameworks
"""

from __future__ import annotations

import logging
from pathlib import Path

import yaml

from ..db import _get_client

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


def sync_frameworks() -> int:
    """Upsert all frameworks from frameworks.yaml into Supabase."""
    yaml_path = Path(__file__).resolve().parent.parent / "configs" / "frameworks.yaml"
    with open(yaml_path, encoding="utf-8") as f:
        data = yaml.safe_load(f)

    frameworks = data.get("frameworks", [])
    if not frameworks:
        logger.warning("No frameworks found in %s", yaml_path)
        return 0

    client = _get_client()
    rows = [
        {
            "slug": fw["slug"],
            "name": fw["name"],
            "tier": fw["tier"],
            "source_url": fw["source_url"],
            "source_type": fw["source_type"],
            "parser_key": fw["parser_key"],
            "check_config": fw.get("check_config", {}),
            "enabled": fw.get("enabled", True),
        }
        for fw in frameworks
    ]

    resp = client.table("frameworks").upsert(rows, on_conflict="slug").execute()
    logger.info("Synced %d frameworks into Supabase `frameworks` table.", len(resp.data))
    return len(resp.data)


if __name__ == "__main__":
    sync_frameworks()
