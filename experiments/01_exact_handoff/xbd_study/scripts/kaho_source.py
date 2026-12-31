"""Earlier module name. The code is now in hawk/handoff/source_model.py."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from hawk.handoff.source_model import *  # noqa: E402,F401,F403
