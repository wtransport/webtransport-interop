"""Pure function reporting layer for serializing execution outcomes."""

from __future__ import annotations

import json
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from webtransport_interop.configuration import HarnessConfiguration
from webtransport_interop.types import ScenarioResult


def write_report(*, output_file: str = "matrix_result.json", results: list[ScenarioResult]) -> Path:
    """Serialize scenario outcomes into a versioned JSON report."""
    sorted_results = sorted(
        results,
        key=lambda result: (result.scenario_name, result.client_name, result.server_name),
    )

    raw_data: list[dict[str, Any]] = [asdict(obj=result) for result in sorted_results]

    report_envelope = {
        "meta": {
            "protocol": HarnessConfiguration.PROTOCOL_VERSION,
            "timestamp": int(datetime.now(tz=timezone.utc).timestamp()),
            "version": HarnessConfiguration.VERSION,
        },
        "results": raw_data,
    }

    report_path = Path(output_file).resolve()
    report_path.parent.mkdir(parents=True, exist_ok=True)

    with open(file=report_path, mode="w", encoding="utf-8") as report_file:
        json.dump(obj=report_envelope, fp=report_file, ensure_ascii=False, indent=2)

    return report_path
