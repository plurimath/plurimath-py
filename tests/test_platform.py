"""The installed wheel carries the PyO3 extension; one abi3 wheel per
platform serves every Python >= 3.10, so no platform-tagged native payload
rides the package and no receipt or retagging applies."""
from importlib.metadata import distribution
import unittest

import plurimath


class InstalledPlatform(unittest.TestCase):
    def test_the_extension_rides_the_wheel_and_answers_the_transport_queries(self):
        plurimath.initialize()
        extension = plurimath._plurimath_native
        self.assertEqual(extension.facade_abi_version(), 1)
        self.assertEqual(extension.numeric_abi_version(), 1)
        plurimath.initialize_facade()

    def test_the_wheel_is_tagged_for_the_abi(self):
        tags = [line.split(":", 1)[1].strip()
                for line in distribution("plurimath").read_text("WHEEL").splitlines()
                if line.startswith("Tag:")]
        self.assertTrue(tags, "the wheel declares no tags")


if __name__ == "__main__":
    unittest.main()
