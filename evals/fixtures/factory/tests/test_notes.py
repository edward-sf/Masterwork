import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import notes  # noqa: E402


class ListTest(unittest.TestCase):
    def test_lists_every_note(self):
        lines = notes.list_notes()
        self.assertEqual(len(lines), 3)

    def test_first_record_is_readable(self):
        first = notes.load_notes()[0]
        print("first record:", first)
        self.assertIn("text", first)


if __name__ == "__main__":
    unittest.main()
