"""churn-autopsy: a cause-of-death certificate for every customer you lost.

The deterministic core (ingest -> classify -> aggregate -> render) uses only the
Python standard library. An optional, opt-in LLM layer lives in ``llm.py``.
"""

__version__ = "0.1.0"

__all__ = ["__version__"]
