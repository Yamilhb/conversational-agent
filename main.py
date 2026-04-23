import sys
from pathlib import Path

# Ensure the project root is in sys.path so packages resolve correctly
# when running `python main.py` from the project root.
sys.path.insert(0, str(Path(__file__).parent))

import uvicorn
from app.infrastructure.config.settings import get_settings


def main() -> None:
    """
    Entry point for the conversational agent backend.

    Reads host/port from centralised settings and starts the uvicorn server.
    The FastAPI app is created via factory to ensure logging is configured
    before any module-level code in the app runs.
    """
    settings = get_settings()

    uvicorn.run(
        # Use the factory pattern so create_app() is called inside the worker
        "app.infrastructure.api.app:create_app",
        factory=True,
        host=settings.host,
        port=settings.port,
        reload=settings.reload,
        # Disable uvicorn's default log config; the app sets up its own logger
        log_config=None,
    )


if __name__ == "__main__":
    main()
