import unittest
from pathlib import Path

from pcfinder.catalog import Catalog
from pcfinder.search import MAX_QUERY, search

FIXTURES = Path(__file__).parent / "fixtures" / "devices"


def types(result):
    return [device.type_code for device in result.devices]


class TestSearch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = Catalog.load(FIXTURES)

    def test_type_forms(self):
        for q in ["RM-696", "rm696", "RM 696", " Rm-696 ", "nokia rm-696"]:
            r = search(self.catalog, q)
            self.assertEqual((r.kind, types(r)), ("type", ["RM-696"]), q)
        self.assertEqual(types(search(self.catalog, "RM-99999")), [])

    def test_code_lookup(self):
        r = search(self.catalog, "059k394")
        self.assertEqual(r.kind, "code")
        self.assertEqual(sorted(d.type_code for d, _ in r.codes), ["RM-707", "RM-807"])

    def test_family_match_excludes_longer_numbers(self):
        self.assertEqual(types(search(self.catalog, "N9")), ["RM-696"])          # not N900
        self.assertEqual(types(search(self.catalog, "Nokia N9")), ["RM-696"])
        self.assertEqual(types(search(self.catalog, "E7")), ["RM-626"])          # not E71
        self.assertEqual(types(search(self.catalog, "X7")), ["RM-707", "RM-659"])

    def test_exact_before_prefix_and_substring(self):
        self.assertEqual(types(search(self.catalog, "Lumia 920")), ["RM-821", "RM-867"])
        self.assertEqual(types(search(self.catalog, "N95")), ["RM-160", "RM-320"])  # base 3 > run 2
        self.assertEqual(types(search(self.catalog, "808")), ["RM-807"])
        self.assertEqual(types(search(self.catalog, "pureview")), ["RM-807"])
        self.assertEqual(types(search(self.catalog, "109")), ["RM-907"])
        self.assertEqual(types(search(self.catalog, "C1-02i")), ["RM-907"])

    def test_degenerate_queries(self):
        self.assertEqual(search(self.catalog, "").kind, "empty")
        for q in ["Nokia", "-", "!!!", "   "]:
            self.assertEqual(types(search(self.catalog, q)), [], repr(q))
        self.assertEqual(types(search(self.catalog, "zz")), [])
        self.assertLessEqual(len(search(self.catalog, "x" * 1000).query), MAX_QUERY)


if __name__ == "__main__":
    unittest.main()
