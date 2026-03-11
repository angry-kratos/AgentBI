from __future__ import annotations

from agent_bi.core.config import Config
from agent_bi.telemetry.exporters.http_api import HttpApiExporter
from agent_bi.telemetry.exporters.local_sqlite import LocalSQLiteExporter


def build_exporters(*, api_url: str):
    exporters = []
    if Config.EXPORTER_LOCAL_ENABLED:
        exporters.append(LocalSQLiteExporter())
    if Config.EXPORTER_HTTP_ENABLED:
        exporters.append(HttpApiExporter(api_url))
    return exporters
