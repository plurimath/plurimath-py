"""Thin consumer of the PyO3 numeric transport. The Rust engine owns all
numeric semantics."""
import json

try:  # the wheel's PyO3 extension over the plurimath-rs engines
    from plurimath import _plurimath_native as _extension
except ImportError:  # pragma: no cover - a source checkout without a maturin build
    _extension = None


class NumericKernel:
    def __init__(self, library_path=None):
        # The PyO3 extension rides the wheel; the ctypes library-path
        # pipeline is gone.
        if _extension is None or library_path is not None:
            raise RuntimeError("this installation has no native numeric kernel")
        if _extension.numeric_abi_version() != 1:
            raise RuntimeError("unsupported numeric kernel ABI")

    def evaluate_json(self, text):
        return _extension.numeric_evaluate_json(text)

    def evaluate(self, request):
        return json.loads(self.evaluate_json(json.dumps(request, ensure_ascii=False, separators=(",", ":"))))
