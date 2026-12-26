import unittest

import xuong

DE = [{"ma": "a", "nhom": "x"}, {"ma": "b", "nhom": "y"}, {"ma": "c", "nhom": "x"}]


class Chon(unittest.TestCase):
    def test_nhom_chua_do_duoc_truoc(self):
        sl = {"a": {"nhom": "x", "luot_xem": 100}}
        self.assertEqual(xuong.chon(DE, {"a"}, sl)["ma"], "b")

    def test_chon_nhom_an_khach(self):
        sl = {"a": {"nhom": "x", "luot_xem": 900}, "b": {"nhom": "y", "luot_xem": 10}}
        self.assertEqual(xuong.chon(DE, {"a"}, sl, kham_pha=0)["ma"], "c")

    def test_het_de_tai(self):
        self.assertIsNone(xuong.chon(DE, {"a", "b", "c"}, {}))


if __name__ == "__main__":
    unittest.main()
