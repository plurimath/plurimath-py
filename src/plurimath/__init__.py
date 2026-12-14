"""Native Plurimath format, common-model and serialized evaluation APIs."""

from functools import lru_cache
import json

from plurimath_numeric import NumericKernel

__all__ = ["NumericKernel", "initialize", "evaluate", "evaluate_json"]


@lru_cache(maxsize=1)
def _kernel():
    return NumericKernel()


def initialize():
    """Load and verify the bundled kernel before evaluating requests."""
    return _kernel()


def evaluate_json(request):
    """Return the engine's serialized result for a JSON request string."""
    return _kernel().evaluate_json(request)


def evaluate(request):
    """Return the native response unchanged for a JSON-compatible request.

    Explicit quantity decimal/rational/binary64 tags and numeric_value results
    remain JSON mappings; this layer performs no numeric or unit conversion.
    """
    return _kernel().evaluate(request)


from .facade import (FacadeError, FacadeUnavailableError, FacadeProtocolError,
                     FacadeKernel, Formula, SourceFormula, RUBY_VALUES_PROFILE,
                     initialize_facade, parse, from_model, from_source_model)
__all__ += ["FacadeError", "FacadeUnavailableError", "FacadeProtocolError",
            "FacadeKernel", "Formula", "SourceFormula", "RUBY_VALUES_PROFILE",
            "initialize_facade", "parse", "from_model", "from_source_model"]
