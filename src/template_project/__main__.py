"""Allow ``python -m template_project``."""

import sys

from template_project.cli import main

if __name__ == "__main__":
    sys.exit(main())
