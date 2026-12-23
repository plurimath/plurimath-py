"""The number formatter option schema (plurimath#747).

The Ruby engine's export carries ``option_schema``
(``Plurimath::Formatter::OptionSchema``): the one machine-readable definition
of the formatter options. This package forwards formatter options to the
native (Rust) facade, so this test holds that facade to the schema: the
defaults-layer values render as the plain standard profile, the hanging enum
accepts (and refuses) the schema's values with the schema's message, and
each schema type's refusals hold for the option it names.
"""

import json
from pathlib import Path
import unittest

import plurimath

DIR = Path(__file__).parent
SCHEMA = json.loads((DIR / "number-formatter-option-schema.json").read_bytes())["options"]

NUMBER = {"class": "Math::Number", "fields": {"value": "1234567.891"}}

REFUSALS = {"integer": -1, "separator": True, "symbol": 5, "hex_capital": 5}


class FormatterOptionSchema(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.kernel = plurimath.initialize_facade()
        cls.number = cls.kernel.from_model(NUMBER)

    def write(self, options):
        return self.number.to_asciimath(
            formatter_options={"locale": "en", "options": options}
        )

    def test_defaults_layer_options_match_the_plain_standard_profile(self):
        plain = self.write({})
        tested = 0
        for name, spec in SCHEMA.items():
            if not spec["defaults_layer"] or spec["default"] is None:
                continue
            tested += 1
            with self.subTest(option=name):
                self.assertEqual(self.write({name: spec["default"]}), plain)
        self.assertGreater(tested, 0)

    def test_hanging_uses_the_schema_enum_values(self):
        values = SCHEMA["hanging"]["values"]
        for value in values:
            with self.subTest(value=value):
                self.assertIsInstance(self.write({"hanging": value}), str)
        with self.assertRaises(plurimath.FacadeError) as caught:
            self.write({"hanging": "drop"})
        details = caught.exception.details
        self.assertEqual(details.get("source_class"), "Plurimath::ConfigurationError")
        self.assertIn("one of " + ", ".join(values), details.get("message", ""))

    def test_schema_types_refuse_invalid_values(self):
        tested = 0
        for name, spec in SCHEMA.items():
            value = REFUSALS.get(spec["type"])
            if value is None:
                continue
            tested += 1
            with self.subTest(option=name, type=spec["type"]):
                with self.assertRaises(plurimath.FacadeError) as caught:
                    self.write({name: value})
                details = caught.exception.details
                self.assertEqual(details.get("source_class"), "Plurimath::ConfigurationError")
                self.assertIn(":" + name, details.get("message", ""))
        self.assertEqual(tested, 21)


if __name__ == "__main__":
    unittest.main()
