"""AgentBI Core Configuration — environment-based settings for all components."""

import os
from pathlib import Path


class Config:
    """Central configuration singleton. All settings read from env with sensible defaults."""

    _DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent.parent / "agentbi.db"

    # ── LLM / Ollama ──
    OLLAMA_BASE_URL: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1")
    OLLAMA_MODEL: str = os.getenv("OLLAMA_MODEL", "qwen3.5:4b")
    LLM_TIMEOUT: int = int(os.getenv("LLM_TIMEOUT", "120"))  # seconds
    LLM_MAX_RETRIES: int = int(os.getenv("LLM_MAX_RETRIES", "2"))

    # ── Database ──
    DATABASE_URL: str = os.getenv("DATABASE_URL", f"sqlite:///{_DEFAULT_DB_PATH.as_posix()}")

    # ── Server ──
    DASHBOARD_HOST: str = os.getenv("DASHBOARD_HOST", "0.0.0.0")
    DASHBOARD_PORT: int = int(os.getenv("DASHBOARD_PORT", "8000"))

    # ── Scanner ──
    MAX_FILE_SCAN_SIZE: int = int(os.getenv("MAX_FILE_SCAN_SIZE", str(500 * 1024)))  # 500KB
    SCAN_SKIP_DIRS: list[str] = [
        "venv", ".venv", "env", ".env",
        "node_modules", "__pycache__", ".git",
        ".mypy_cache", ".pytest_cache", ".tox",
        "dist", "build", "egg-info",
    ]
    SCAN_EXTENSIONS: list[str] = [".py"]

    # ── Telemetry ──
    TELEMETRY_BUFFER_SIZE: int = int(os.getenv("TELEMETRY_BUFFER_SIZE", "200"))
    TELEMETRY_FLUSH_INTERVAL: float = float(os.getenv("TELEMETRY_FLUSH_INTERVAL", "2.0"))  # seconds
    TELEMETRY_EXPORT_RETRY_COUNT: int = int(os.getenv("TELEMETRY_EXPORT_RETRY_COUNT", "2"))
    TELEMETRY_EXPORT_CIRCUIT_BREAKER_THRESHOLD: int = int(
        os.getenv("TELEMETRY_EXPORT_CIRCUIT_BREAKER_THRESHOLD", "3")
    )
    TELEMETRY_EXPORT_CIRCUIT_BREAKER_COOLDOWN: float = float(
        os.getenv("TELEMETRY_EXPORT_CIRCUIT_BREAKER_COOLDOWN", "15.0")
    )
    PROMPT_TRUNCATE_LENGTH: int = int(os.getenv("PROMPT_TRUNCATE_LENGTH", "2000"))  # chars
    SESSION_STALE_TIMEOUT_SECONDS: int = int(os.getenv("SESSION_STALE_TIMEOUT_SECONDS", "20"))
    OTEL_ENABLED: bool = os.getenv("AGENTBI_OTEL_ENABLED", "true").lower() not in {"0", "false", "no"}
    OTEL_SERVICE_NAME: str = os.getenv("AGENTBI_OTEL_SERVICE_NAME", "agentbi")
    OTEL_EXPORTER_OTLP_ENDPOINT: str | None = os.getenv("AGENTBI_OTEL_EXPORTER_OTLP_ENDPOINT") or None
    EXPORTER_LOCAL_ENABLED: bool = os.getenv("AGENTBI_EXPORTER_LOCAL_ENABLED", "true").lower() not in {"0", "false", "no"}
    EXPORTER_HTTP_ENABLED: bool = os.getenv("AGENTBI_EXPORTER_HTTP_ENABLED", "false").lower() not in {"0", "false", "no"}

    # ── Data Retention ──
    RETENTION_DAYS: int = int(os.getenv("RETENTION_DAYS", "30"))
    SQLITE_AUTO_VACUUM: bool = os.getenv("AGENTBI_SQLITE_AUTO_VACUUM", "true").lower() not in {"0", "false", "no"}

    # ── Paths ──
    @staticmethod
    def project_root() -> Path:
        """Return the agent_bi_platform root directory."""
        return Path(__file__).resolve().parent.parent.parent

    @staticmethod
    def dashboard_dir() -> Path:
        """Return the preferred frontend build directory."""
        project_root = Config.project_root()
        dist_dir = project_root / "frontend" / "dist"
        if dist_dir.exists():
            return dist_dir
        return project_root / "agent_bi" / "dashboard"

    @staticmethod
    def api_url() -> str:
        return os.getenv("AGENTBI_API_URL", f"http://127.0.0.1:{Config.DASHBOARD_PORT}")

    @staticmethod
    def project_id(default: str = "default") -> str:
        return os.getenv("AGENTBI_PROJECT_ID", default)

    @staticmethod
    def entry_point(default: str | None = None) -> str:
        fallback = default or str(Path.cwd() / "main.py")
        return os.getenv("AGENTBI_ENTRY_POINT", fallback)

    @staticmethod
    def runtime_config() -> dict[str, object]:
        return {
            "api_url": Config.api_url(),
            "database_url": Config.DATABASE_URL,
            "exporter_local_enabled": Config.EXPORTER_LOCAL_ENABLED,
            "exporter_http_enabled": Config.EXPORTER_HTTP_ENABLED,
            "otlp_endpoint": Config.OTEL_EXPORTER_OTLP_ENDPOINT,
            "buffer_size": Config.TELEMETRY_BUFFER_SIZE,
            "flush_interval": Config.TELEMETRY_FLUSH_INTERVAL,
            "retention_days": Config.RETENTION_DAYS,
            "prompt_truncate_length": Config.PROMPT_TRUNCATE_LENGTH,
        }

    @staticmethod
    def telemetry_dead_letter_path() -> Path:
        return Path(os.getenv("AGENTBI_DEAD_LETTER_PATH", str(Config.project_root() / "agentbi_dead_letters.jsonl")))
