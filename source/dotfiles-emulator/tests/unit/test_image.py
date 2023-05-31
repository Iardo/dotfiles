import tempfile
import unittest
from pathlib import Path

from engine.image import fedora

LISTING = """
<a href="Fedora-Cloud-Base-Generic-44-1.7.x86_64.qcow2">a</a>
<a href="Fedora-Cloud-Base-Generic-44-1.10.x86_64.qcow2">b</a>
<a href="Fedora-Cloud-Base-UEFI-UKI-44-1.9.x86_64.qcow2">c</a>
"""
NAME = "Fedora-Cloud-Base-Generic-44-1.10.x86_64.qcow2"
HASH = "a" * 64


class ImageTest(unittest.TestCase):
    def test_picks_the_newest_generic_image_by_number_not_by_text(self):
        self.assertEqual(fedora.latest_image(LISTING), NAME)
        self.assertIsNone(fedora.latest_image("nothing here"))

    def test_the_checksum_file_follows_the_image_name(self):
        self.assertEqual(fedora.checksum_name(NAME), "Fedora-Cloud-44-1.10-x86_64-CHECKSUM")

    def test_reads_the_hash_of_one_image_from_the_checksum_file(self):
        text = f"SHA256 (other.qcow2) = {'b' * 64}\nSHA256 ({NAME}) = {HASH}\n"
        self.assertEqual(fedora.expected_checksum(text, NAME), HASH)
        self.assertIsNone(fedora.expected_checksum(text, "missing.qcow2"))

    def ensure(self, folder: str, content: bytes, downloads: list):
        def fetch(url):
            return LISTING if url.endswith("/") else f"SHA256 ({NAME}) = {fedora.hashlib.sha256(content).hexdigest()}\n"

        def fetch_file(url, dest):
            downloads.append(url)
            dest.write_bytes(content)

        return fedora.ensure_image(Path(folder), "44", fetch, fetch_file)

    def test_downloads_once_and_reuses_the_file(self):
        downloads = []
        with tempfile.TemporaryDirectory() as folder:
            first = self.ensure(folder, b"image", downloads)
            second = self.ensure(folder, b"image", downloads)
        self.assertEqual((first, len(downloads)), (second, 1))
        self.assertEqual(first.name, "fedora-cloud-base-generic-44-1.10.x86-64.qcow2")

    def test_a_file_with_the_wrong_hash_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / fedora.name_local(NAME)).write_bytes(b"corrupt")
            with self.assertRaisesRegex(RuntimeError, "checksum"):
                fedora.ensure_image(
                    Path(folder),
                    "44",
                    lambda url: LISTING if url.endswith("/") else f"SHA256 ({NAME}) = {HASH}\n",
                    lambda url, dest: None,
                )
