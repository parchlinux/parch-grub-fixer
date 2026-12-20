"""Allow running the tool with ``python -m parch_grub_fixer``."""

from .launcher import main

if __name__ == "__main__":
    raise SystemExit(main())