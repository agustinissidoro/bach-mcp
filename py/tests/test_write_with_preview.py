import os, sqlite3, tempfile, unittest
from unittest import mock

from bach_mcp.audio_processing import freesound
from bach_mcp.audio_processing.settings import BufferSettings


class WriteWithPreviewTests(unittest.TestCase):
    def test_setting(self):
        s = BufferSettings()
        self.assertFalse(s.freesound_write_with_preview)
        self.assertIsNone(s.set("freesound_write_with_preview", ["1"]))
        self.assertTrue(s.freesound_write_with_preview)
        self.assertEqual(BufferSettings.from_dict(s.as_dict()).freesound_write_with_preview, True)
        self.assertIn("1 or 0", s.set("freesound_write_with_preview", ["maybe"]))

    def test_original_takes_the_previews_place(self):
        with tempfile.TemporaryDirectory() as root:
            store = freesound.Store(root)
            store.db.execute("INSERT INTO sounds(id, name, preview_path) VALUES(7, 'x', ?)",
                             (os.path.join(store.previews, "7.mp3"),))
            store.db.commit()
            store.close()
            prev = os.path.join(root, "freesound", "previews", "7.mp3")
            orig = os.path.join(root, "freesound", "7-x.wav")
            for f in (prev, orig):
                open(f, "wb").write(b"x")
            with mock.patch("bach_mcp.audio_processing.database_core.add") as add, \
                    mock.patch("bach_mcp.audio_processing.database_core.remove"):
                freesound.adopt_original(prev, orig, root)
            self.assertFalse(os.path.exists(prev))
            add.assert_called_once()
            row = sqlite3.connect(os.path.join(root, "freesound", "search.db")).execute(
                "SELECT preview_path, original_path FROM sounds WHERE id = 7").fetchone()
            self.assertEqual(row, (orig, orig))
            self.assertFalse(freesound.is_preview(orig, root))


if __name__ == "__main__":
    unittest.main()
