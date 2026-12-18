"""Launch the desktop application; restart cleanly after a language change."""
import os
import subprocess
import sys
from pathlib import Path

if __name__ == '__main__':
    from app.ui.main_window import main
    result = main()
    if result == 42:
        env = os.environ.copy()
        env.pop('HALO_LANGUAGE', None)
        subprocess.Popen([sys.executable, str(Path(__file__).resolve())], env=env)
        result = 0
    raise SystemExit(result)
