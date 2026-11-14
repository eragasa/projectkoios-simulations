from __future__ import annotations

import unittest

from projectkoios.simulations.dft.pw.settings import (
    PW_DFT_TAG_ALIGNMENT_REGISTRY,
    PwDftTag,
)


class PwDftTagAlignmentRegistryTest(unittest.TestCase):
    def test_contains_one_alignment_for_every_semantic_tag(self) -> None:
        tags = tuple(alignment.tag for alignment in PW_DFT_TAG_ALIGNMENT_REGISTRY)

        self.assertEqual(len(tags), len(set(tags)))
        self.assertEqual(set(tags), set(PwDftTag))


if __name__ == "__main__":
    unittest.main()
