import unittest

from engine.media import netinst

LISTING = '<a href="Fedora-Everything-netinst-x86_64-44-1.7.iso">x</a><a href="Fedora-Everything-netinst-x86_64-44-1.10.iso">y</a>'


class NetinstTest(unittest.TestCase):
    def test_the_newest_build_wins(self):
        self.assertEqual(netinst.latest_netinst(LISTING), "Fedora-Everything-netinst-x86_64-44-1.10.iso")

    def test_the_checksum_file_is_named_after_the_build(self):
        self.assertEqual(netinst.checksum_name("Fedora-Everything-netinst-x86_64-44-1.7.iso"), "Fedora-Everything-44-1.7-x86_64-CHECKSUM")

    def test_the_expected_hash_is_read_from_the_checksum_file(self):
        digest = "a" * 64
        text = f"SHA256 (Fedora-Everything-netinst-x86_64-44-1.7.iso) = {digest}\n"
        self.assertEqual(netinst.expected_checksum(text, "Fedora-Everything-netinst-x86_64-44-1.7.iso"), digest)
