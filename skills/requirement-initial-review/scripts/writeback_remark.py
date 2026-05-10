from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.zentao_client import ZentaoClient, ZentaoConfig


def main() -> None:
    parser = argparse.ArgumentParser(description="写回禅道备注")
    parser.add_argument("--story-id", required=True)
    parser.add_argument("--remark-file", required=True)
    args = parser.parse_args()

    config = ZentaoConfig(
        base_url=os.environ["REQUIREMENT_REVIEW_ZENTAO_BASE_URL"],
        username=os.environ["REQUIREMENT_REVIEW_ZENTAO_USER"],
        password=os.environ["REQUIREMENT_REVIEW_ZENTAO_PASSWORD"],
    )
    remark = Path(args.remark_file).read_text(encoding="utf-8")
    client = ZentaoClient(config)
    client.write_remark(args.story_id, remark)


if __name__ == "__main__":
    main()
