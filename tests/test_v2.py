import os
import tempfile
import unittest


class TestHorrorStudioV2(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        os.environ["STORY_DATA_DIR"] = self.tmp_dir.name

    def tearDown(self):
        self.tmp_dir.cleanup()

    def test_lorebook_and_folklore_fallback(self):
        import knowledge_base as kb

        kb.ensure_data_dirs()

        # Test Lorebook CRUD
        entry = kb.save_lore_entry(
            name="Ông Ba Tư",
            category="Nhân vật",
            description="Người giữ miếu cổ đầu làng.",
            traits_or_rules="Không bao giờ bước ra khỏi cổng miếu sau 12 giờ đêm.",
        )
        self.assertEqual(entry["name"], "Ông Ba Tư")
        entries = kb.list_lore_entries()
        self.assertEqual(len(entries), 1)

        ctx = kb.build_lore_context(["Ông Ba Tư"])
        self.assertIn("Ông Ba Tư", ctx)
        self.assertIn("Không bao giờ bước ra khỏi cổng miếu", ctx)

        deleted = kb.delete_lore_entry(entry["id"])
        self.assertTrue(deleted)
        self.assertEqual(len(kb.list_lore_entries()), 0)

        # Test Folklore save & keyword fallback retrieval (no Ollama needed)
        kb.save_folklore_file(
            "ma_da.md",
            "Truyền thuyết ma da ở vùng sông nước miền Tây thường kéo chân người bơi đêm.",
        )
        files = kb.list_folklore_files()
        self.assertIn("ma_da.md", files)

        res = kb.retrieve_folklore("ma da sông nước", top_k=1)
        self.assertIn("miền Tây", res)

    def test_exporter_all_formats(self):
        import exporter

        sample_story = (
            "# Tiếng Gõ Cửa Lúc Hai Giờ Sáng\n\n"
            "Mưa phùn rơi lộp bộp trên mái tôn cũ.\n\n"
            "Ngoài hành lang, bóng đèn huỳnh quang chớp tắt liên hồi."
        )
        paths = exporter.export_story(sample_story)
        self.assertEqual(len(paths), 3)
        for p in paths:
            self.assertTrue(os.path.exists(p), f"Missing exported file: {p}")
            self.assertGreater(os.path.getsize(p), 0, f"Empty exported file: {p}")
        self.assertTrue(paths[0].endswith(".md"))
        self.assertTrue(paths[1].endswith(".docx"))
        self.assertTrue(paths[2].endswith(".epub"))


if __name__ == "__main__":
    unittest.main()
