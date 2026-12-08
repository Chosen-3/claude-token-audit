"""Run the token audit from anywhere: python path/to/audit.py [--out DIR] [--no-ccusage] ..."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from token_audit.__main__ import main  # noqa: E402

if __name__ == '__main__':
    sys.exit(main())
