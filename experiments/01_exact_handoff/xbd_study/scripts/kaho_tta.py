"""Earlier module name. The code is now in hawk/handoff/adapters.py."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from hawk.handoff.adapters import *  # noqa: E402,F401,F403
