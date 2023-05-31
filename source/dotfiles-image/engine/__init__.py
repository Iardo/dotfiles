import sys
from pathlib import Path

# The shared code lives in dotfiles-core, which is not installed, so it goes on the path here.
sys.path.append(str(Path(__file__).resolve().parents[3] / "source" / "dotfiles-core"))
