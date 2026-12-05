"""Allow ``python -m churn_autopsy``."""

from churn_autopsy.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
