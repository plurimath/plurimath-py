import json
from pathlib import Path
import unittest

import plurimath


class InstalledFontStyles(unittest.TestCase):
    def test_source_writer_outputs_and_refusal_classes(self):
        reference = json.loads(Path(__file__).with_name("font-styles-reference.json").read_bytes())
        kernel = plurimath.initialize_facade()
        outputs = refusals = 0
        self.assertEqual(len(reference["rows"]), 230)
        for row in reference["rows"]:
            formula = kernel.from_model(row["model"])
            for output_format, expected in row["writers"].items():
                with self.subTest(case=row["id"], output_format=output_format):
                    if "output" in expected:
                        self.assertEqual(formula.write(output_format), expected["output"])
                        outputs += 1
                    else:
                        with self.assertRaises(plurimath.FacadeError) as refusal:
                            formula.write(output_format)
                        self.assertEqual(refusal.exception.details.get("source_class"),
                                         expected["error"]["class"])
                        refusals += 1
        self.assertEqual((outputs, refusals), (1127, 253))
        self.assertEqual(kernel.parse("x", "asciimath").to_latex(), "x")


class SourceMrowMathVariant(unittest.TestCase):
    def test_mrow_mathvariant_round_trips_and_converts(self):
        for variant, class_suffix, latex, asciimath in (
            ("script", "Script", r"\mathcal{R N}", "mathcal(R N)"),
            ("bold", "Bold", r"\mathbf{R N}", "mathbf(R N)"),
            ("double-struck", "DoubleStruck", r"\mathbb{R N}", "mathbb(R N)"),
            ("fraktur", "Fraktur", r"\mathfrak{R N}", "mathfrak(R N)"),
        ):
            source = ('<math xmlns="http://www.w3.org/1998/Math/MathML">'
                      f'<mrow mathvariant="{variant}"><mi>R</mi><mi>N</mi></mrow></math>')
            with self.subTest(variant=variant):
                formula = plurimath.parse(source, "mathml")
                row = formula.model["fields"]["value"][0]
                self.assertEqual(row["class"], f"Math::Function::FontStyle::{class_suffix}")
                self.assertEqual(row["fields"]["parameter_two"], variant)
                mathml = formula.to_mathml()
                self.assertIn(f'<mrow mathvariant="{variant}">', mathml)
                self.assertIn("<mi>R</mi>", mathml)
                self.assertIn("<mi>N</mi>", mathml)
                reparsed = plurimath.parse(mathml, "mathml")
                self.assertEqual(reparsed.model["fields"]["value"],
                                 formula.model["fields"]["value"])
                self.assertEqual(formula.to_latex(), latex)
                self.assertEqual(formula.to_asciimath(), asciimath)
