"""Thin transport for the canonical native parse/common-model/writer facade.

The native implementation owns parsing, model semantics, options and writers.
The Python object retains only the native common-model wire representation.
"""
import json
from pathlib import Path

try:  # the wheel's PyO3 extension over the plurimath-rs engines
    from . import _plurimath_native as _extension
except ImportError:  # pragma: no cover - a source checkout without a maturin build
    _extension = None


class FacadeError(ValueError):
    """A structured refusal from the native format facade."""

    def __init__(self, details):
        self.details = details
        self.code = details.get("code")
        super().__init__(details.get("message", str(details)))


class FacadeUnavailableError(RuntimeError):
    """This installation does not contain a compatible native facade."""


class FacadeProtocolError(RuntimeError):
    """The native component returned an invalid ABI envelope."""


RUBY_VALUES_PROFILE = "plurimath.ruby-values/1"
_UNSET = object()


def _encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


class FacadeKernel:
    """An explicit native context; no environment or global native-path mutation."""

    def __init__(self, library_path=None):
        # The PyO3 extension rides the wheel; the ctypes library-path
        # pipeline is gone. A source checkout without a maturin build
        # (or a caller naming a library) has no facade.
        if _extension is None or library_path is not None:
            raise FacadeUnavailableError(
                "This installation has no bundled native format facade; format support is incomplete"
            )
        if _extension.facade_abi_version() != 1:
            raise FacadeUnavailableError("Unsupported native format facade ABI")

    def request_json(self, text):
        """Return a decoded native envelope over the PyO3 transport."""
        reply = json.loads(_extension.facade_request_json(text.encode("utf-8")))
        if not isinstance(reply, dict) or type(reply.get("abi_version")) is not int or reply["abi_version"] != 1:
            raise FacadeProtocolError("Invalid native format facade ABI envelope")
        if reply.get("ok") is False and isinstance(reply.get("error"), dict):
            raise FacadeError(reply["error"])
        if reply.get("ok") is not True:
            raise FacadeProtocolError("Invalid native format facade outcome")
        return reply

    def request(self, value):
        return self.request_json(_encode(value))

    def parse(self, text, input_format, *, parse_options=_UNSET, **options):
        if parse_options is not _UNSET and options:
            raise TypeError("Use parse_options or keyword parse options, not both")
        payload = options if parse_options is _UNSET else parse_options
        reply = self.request({"op": "parse", "format": input_format, "input": text, "options": payload})
        return Formula._from_reply(reply, self)

    def from_model(self, model):
        """Retain a common model after validation by the native core."""
        return Formula._from_reply(self.request({"op": "model", "model": model}), self)


    def from_source_model(self, document):
        """Validate an explicit Ruby typed-value document through the native core."""
        reply = self.request({"op": "source_model", "model": document})
        return SourceFormula._from_reply(reply, self)


class Formula:
    """A native common-model value, with native writers and isolated snapshots."""

    @classmethod
    def _from_reply(cls, reply, kernel):
        model = reply.get("model")
        if not isinstance(model, dict) or not isinstance(model.get("class"), str) or not isinstance(model.get("fields"), dict):
            raise FacadeProtocolError("Native facade returned an invalid common model")
        result = cls.__new__(cls)
        result._model_json = _encode(model)
        result._kernel = kernel
        return result

    @property
    def model(self):
        """Return a fresh copy of the canonical {class, fields} model wire."""
        return json.loads(self._model_json)

    def _write_request(self, output_format, options):
        return {"op": "write", "format": output_format,
                "model": self.model, "options": options}

    def write(self, output_format, *, formatter_options=_UNSET, **options):
        """Write with request-local formatter settings; native option names also work.

        formatter_options accepts the native formatterOptions object, including
        its standard/base profile. None or False disables formatting.
        """
        if formatter_options is not _UNSET:
            if "formatterOptions" in options:
                raise TypeError("Use either formatter_options or formatterOptions")
            options["formatterOptions"] = formatter_options
        reply = self._kernel.request(self._write_request(output_format, options))
        if not isinstance(reply.get("output"), str):
            raise FacadeProtocolError("Native facade returned a non-string writer result")
        return reply["output"]

    def to_asciimath(self, **options):
        return self.write("asciimath", **options)

    def to_latex(self, **options):
        return self.write("latex", **options)

    def to_mathml(self, **options):
        return self.write("mathml", **options)

    def to_omml(self, **options):
        return self.write("omml", **options)

    def to_unicodemath(self, **options):
        return self.write("unicodemath", **options)

    def to_html(self, **options):
        return self.write("html", **options)


class SourceFormula(Formula):
    """Owned snapshot of an explicitly typed Ruby value-tree document.

    This profile preserves value kinds, not Ruby object identity. Rendering
    support is qualified separately from document transport support.
    """

    @classmethod
    def _from_reply(cls, reply, kernel):
        document = reply.get("model")
        if (not isinstance(document, dict)
                or document.get("schema") != RUBY_VALUES_PROFILE
                or not isinstance(document.get("producer"), dict)
                or not isinstance(document.get("root"), list)):
            raise FacadeProtocolError("Native facade returned an invalid source document")
        instance = cls.__new__(cls)
        instance._model_json = _encode(document)
        instance._kernel = kernel
        return instance

    @property
    def model(self):
        """Return a fresh typed source document rather than a canonical projection."""
        return json.loads(self._model_json)

    @property
    def source_profile(self):
        return RUBY_VALUES_PROFILE

    @property
    def source_model(self):
        """Return a fresh typed document, including its producer assertions."""
        return self.model

    def _write_request(self, output_format, options):
        request = super()._write_request(output_format, options)
        request["source_profile"] = RUBY_VALUES_PROFILE
        return request


def initialize_facade():
    """Load the PyO3-backed facade before format calls (the wheel always
    carries it); a source checkout without a maturin build has none."""
    kernel = FacadeKernel()
    _attach_cldr_data(kernel)
    return kernel


# The locale-symbol authority's data directory is the native engine's one
# process-wide setting, as rhoella's data path is in the Ruby engine; it is
# attached once per process.
_cldr_data_attached = False


def _attach_cldr_data(kernel):
    """Point the native locale-symbol authority at the installed rhoella-cldr data.

    Plurimath MUST USE RHOELLA (plurimath#649): the gem's ``SymbolResolver``
    reads each locale's number symbols from ``Rhoella.number_format`` first and
    the hand table as the fallback. The native engine keeps the same law and
    reads rhoella once a data directory is attached; this attaches the one the
    ``rhoella-cldr`` package installs, when that package is installed and
    carries its data. Without it — the package absent, or a source checkout
    whose wheel-only data has not been laid down — the engine's generated CLDR
    table answers, which is the gem's fallback. The package is not a
    requirement: it needs Python 3.10, and this package supports 3.9.

    Returns whether the data is attached. A facade that refuses the operation
    raises, as a mismatched installation should.
    """
    global _cldr_data_attached
    if _cldr_data_attached:
        return True
    try:
        import rhoella_cldr
    except ImportError:
        return False
    data_directory = getattr(rhoella_cldr, "PATH", None)
    if not data_directory or not Path(data_directory).is_dir():
        return False
    kernel.request({"op": "cldr_data_dir", "path": str(data_directory)})
    _cldr_data_attached = True
    return True


def parse(text, input_format, *, parse_options=_UNSET, **options):
    return initialize_facade().parse(text, input_format, parse_options=parse_options, **options)


def from_model(model):
    return initialize_facade().from_model(model)


def from_source_model(document):
    """Validate and own a plurimath.ruby-values/1 source model document."""
    return initialize_facade().from_source_model(document)
