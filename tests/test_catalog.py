import tempfile
import unittest
from pathlib import Path

from pcfinder.catalog import Catalog, CatalogError, parse_codes, parse_filename

FIXTURES = Path(__file__).parent / "fixtures" / "devices"
REAL = Path(__file__).parents[1] / "data" / "devices"


class TestCatalog(unittest.TestCase):
    def test_parse_filename(self):
        self.assertEqual(parse_filename("808_PureView_RM-807.txt"), ("808 PureView", "RM-807"))
        self.assertEqual(parse_filename("X2_DualSIM_(Normandy)_RM-1013.txt"), ("X2 DualSIM (Normandy)", "RM-1013"))
        self.assertEqual(parse_filename("9300_Communicator_RAE-6.txt"), ("9300 Communicator", "RAE-6"))
        self.assertIsNone(parse_filename("README"))
        self.assertIsNone(parse_filename("RM-807.txt"))

    def test_parse_codes_formats(self):
        text = "059J390: a\n0576682 09.55 RM-543 EURO\n0592193_CTR_EURO\n\t059K7D0: tabbed\n0541676\n"
        (section,) = parse_codes(text)
        self.assertIsNone(section.title)
        self.assertEqual([e.code for e in section.entries], ["059J390", "0576682", "0592193", "059K7D0", "0541676"])
        self.assertEqual(section.entries[1].description, "09.55 RM-543 EURO")
        self.assertEqual(section.entries[2].description, "CTR_EURO")
        self.assertEqual(section.entries[4].description, "")

    def test_parse_codes_sections(self):
        text = "AMERICAS:\n0590001 x\n\nOperators:\n\nEURO:\n0590002 y\n"
        sections = parse_codes(text)
        self.assertEqual([s.title for s in sections], ["AMERICAS", "EURO"])

    def test_load_fixtures(self):
        catalog = Catalog.load(FIXTURES)          # README skipped, logs a warning
        self.assertEqual(len(catalog.devices), 12)
        self.assertEqual(catalog.get("rm-807").name, "Nokia 808 PureView")
        self.assertIsNone(catalog.get("RM-1"))
        self.assertIn("–", catalog.get("RM-707").sections[0].entries[0].description)
        # find_code returns every line, so a code listed three times in RM-707 comes back three times
        self.assertEqual(sorted(d.type_code for d, _ in catalog.find_code("059k394")),
                         ["RM-707", "RM-707", "RM-707", "RM-807"])

    def test_load_logs_skipped_file(self):
        with self.assertLogs("pcfinder.catalog", "WARNING") as logs:
            Catalog.load(FIXTURES)
        self.assertIn("README", "\n".join(logs.output))

    def test_duplicate_type_is_an_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "A_RM-1.txt").write_text("0590001: a\n", encoding="utf-8")
            Path(tmp, "B_RM-1.txt").write_text("0590002: b\n", encoding="utf-8")
            with self.assertRaisesRegex(CatalogError, r"A_RM-1\.txt.*B_RM-1\.txt|B_RM-1\.txt.*A_RM-1\.txt"):
                Catalog.load(tmp)

    def test_missing_dir_is_an_error(self):
        with self.assertRaises(CatalogError):
            Catalog.load(FIXTURES / "nope")

    def test_natural_order(self):
        models = [d.model for d in Catalog.load(FIXTURES).devices]
        self.assertLess(models.index("E7-00"), models.index("E71-2"))
        self.assertLess(models.index("N9-00"), models.index("N900"))

    def test_real_data(self):
        catalog = Catalog.load(REAL)
        self.assertEqual(len(catalog.devices), 399)
        self.assertEqual(catalog.total_codes, 30668)
        self.assertTrue(all(d.code_count > 0 for d in catalog.devices))
        self.assertEqual(catalog.get("RM-907").model, "C1-02i (109)")


if __name__ == "__main__":
    unittest.main()
