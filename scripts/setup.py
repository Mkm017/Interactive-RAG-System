from __future__ import annotations

import sys
from pathlib import Path

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from app.config.settings import get_settings

settings = get_settings()

print(f"App Name: {settings.app_name}")
print(f"Version: {settings.app_version}")
print(f"Debug: {settings.debug}")
print(f"Gemini API Key set: {bool(settings.gemini_api_key)}")
print("Setup complete. Run the app with: uvicorn app.main:app --reload")