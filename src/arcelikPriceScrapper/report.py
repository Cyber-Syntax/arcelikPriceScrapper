from __future__ import annotations

import json
import logging
import os
import subprocess
import uuid
from datetime import UTC, datetime
from importlib import metadata
from pathlib import Path
from typing import Any

log = logging.getLogger("scrapper.report")


def _app_version() -> str:
    try:
        return metadata.version("arcelikPriceScrapper")
    except metadata.PackageNotFoundError:
        return "0.1.0"


def _git_commit() -> str:
    if os.environ.get("GITHUB_SHA"):
        return os.environ["GITHUB_SHA"]
    try:
        out = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
            timeout=5,
        )
        return out.stdout.strip() or "unknown"
    except (OSError, subprocess.SubprocessError):
        return "unknown"


class Report:
    def __init__(self, command: str):
        self._start = datetime.now(UTC)
        self.data: dict[str, Any] = {
            "command": command,
            "started_at": self._start.isoformat(timespec="seconds"),
            "run_id": uuid.uuid4().hex,
            "app_version": _app_version(),
            "git_commit": _git_commit(),
            "warnings": [],
        }

    def set(self, key: str, value: Any) -> None:
        self.data[key] = value

    def warn(self, msg: str) -> None:
        log.warning(msg)
        self.data["warnings"].append(msg)

    def mark_finished(self, exit_code: int) -> None:
        if "finished_at" not in self.data:
            end = datetime.now(UTC)
            self.data["finished_at"] = end.isoformat(timespec="seconds")
            self.data["duration_s"] = round(
                (end - self._start).total_seconds(), 1
            )
        self.data["exit_code"] = exit_code

    def finish(self, path: Path, exit_code: int) -> None:
        self.mark_finished(exit_code)
        path.write_text(
            json.dumps(self.data, ensure_ascii=False, indent=2, default=str),
            encoding="utf-8",
        )
        summary = os.environ.get("GITHUB_STEP_SUMMARY")
        if summary:
            lines = [
                f"## scrapper `{self.data['command']}`",
                "",
                f"- exit code: **{exit_code}**",
                f"- duration: {self.data['duration_s']} s",
            ]
            for key in (
                "abort_reason",
                "products",
                "missing_count",
                "empty_price_count",
                "price_live_count",
                "price_changed_count",
                "price_unchanged_count",
                "price_new_count",
                "campaigns",
                "warranty_rows",
                "specs_products",
                "specs_rows",
                "features_rows",
            ):
                if key in self.data and self.data[key] not in (None, ""):
                    lines.append(f"- {key}: {self.data[key]}")
            if self.data.get("http_status"):
                lines.append(f"- http: `{self.data['http_status']}`")
            lines.append(f"- warnings: {len(self.data['warnings'])}")
            with open(summary, "a", encoding="utf-8") as f:
                f.write("\n".join(lines) + "\n")
