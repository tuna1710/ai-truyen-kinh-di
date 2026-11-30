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

        import zipfile
        with zipfile.ZipFile(paths[2], "r") as zf:
            names = zf.namelist()
            css_files = [n for n in names if n.endswith("nav.css")]
            self.assertTrue(css_files, "EPUB should include nav.css")
            css_content = zf.read(css_files[0]).decode("utf-8")
            self.assertIn("font-family: serif;", css_content)
            chap_files = [n for n in names if n.endswith("chap_01.xhtml")]
            self.assertTrue(chap_files)
            chap_content = zf.read(chap_files[0]).decode("utf-8")
            self.assertIn("utf-8", chap_content.lower())

    def test_llm_client_vram_and_anti_repetition(self):
        from unittest.mock import MagicMock, patch
        import llm_client

        mock_resp = MagicMock()
        mock_resp.json.return_value = {"message": {"content": "ok"}, "embeddings": [[0.1, 0.2]]}
        mock_resp.raise_for_status.return_value = None

        with patch("llm_client.requests.post", return_value=mock_resp) as mock_post:
            llm_client.chat_completion("hello", "gemma4:12b")
            chat_payload = mock_post.call_args.kwargs["json"]
            self.assertEqual(chat_payload["options"]["repeat_penalty"], 1.15)
            self.assertEqual(chat_payload["options"]["top_k"], 40)

            llm_client.get_embedding("test", "bge-m3")
            embed_payload = mock_post.call_args.kwargs["json"]
            self.assertEqual(embed_payload["keep_alive"], 0)

    def test_llm_client_400_think_fallback_and_error_detail(self):
        from unittest.mock import MagicMock, patch
        import requests
        import llm_client

        bad_resp = MagicMock()
        bad_resp.status_code = 400
        bad_resp.json.return_value = {"error": "model does not support thinking"}
        bad_resp.text = '{"error":"model does not support thinking"}'

        ok_resp = MagicMock()
        ok_resp.status_code = 200
        ok_resp.json.return_value = {"message": {"content": "Xin chào"}}
        ok_resp.raise_for_status.return_value = None

        with patch("llm_client.requests.post", side_effect=[bad_resp, ok_resp]) as mock_post:
            result = llm_client.chat_completion("hello", "qwen2.5:7b")
            self.assertEqual(result, "Xin chào")
            self.assertEqual(mock_post.call_count, 2)
            first_payload = mock_post.call_args_list[0].kwargs["json"]
            second_payload = mock_post.call_args_list[1].kwargs["json"]
            self.assertIn("think", first_payload)
            self.assertNotIn("think", second_payload)

        # Test surfacing Ollama error detail on persistent HTTP error
        err_resp = MagicMock()
        err_resp.status_code = 400
        err_resp.json.return_value = {"error": "invalid model name"}
        err_resp.text = '{"error":"invalid model name"}'
        http_err = requests.exceptions.HTTPError("400 Client Error: Bad Request", response=err_resp)
        err_resp.raise_for_status.side_effect = http_err

        with patch("llm_client.requests.post", return_value=err_resp):
            with self.assertRaises(RuntimeError) as ctx:
                llm_client.chat_completion("hello", "bad-model")
            self.assertIn("invalid model name", str(ctx.exception))

        # Test auto-expanding num_ctx on context length 400 error
        ctx_resp = MagicMock()
        ctx_resp.status_code = 400
        ctx_resp.json.return_value = {
            "error": "the prompt is longer than the context length currently available to the model"
        }
        ctx_resp.text = '{"error":"the prompt is longer than the context length currently available to the model"}'

        with patch("llm_client.requests.post", side_effect=[ctx_resp, ok_resp]) as mock_post:
            result = llm_client.chat_completion("long prompt", "gemma4:12b", num_ctx=4096)
            self.assertEqual(result, "Xin chào")
            self.assertEqual(mock_post.call_count, 2)
            self.assertEqual(mock_post.call_args_list[0].kwargs["json"]["options"]["num_ctx"], 4096)
            self.assertEqual(mock_post.call_args_list[1].kwargs["json"]["options"]["num_ctx"], 8192)

    def test_autosave_and_seed_examples(self):
        import sys
        from unittest.mock import MagicMock

        if "gradio" not in sys.modules:
            sys.modules["gradio"] = MagicMock()

        import app
        import knowledge_base as kb
        import story_engine

        kb.ensure_data_dirs()
        app.seed_examples_if_empty()

        self.assertTrue(len(kb.list_lore_entries()) >= 1)
        self.assertTrue(len(kb.list_folklore_files()) >= 1)
        self.assertNotIn("Chưa có văn mẫu riêng", kb.load_style_samples())

        story_engine._autosave_draft(["Hồi 1: Tiếng bước chân.", "Hồi 2: Cánh cửa hé mở."])
        autosave_path = os.path.join(kb.ensure_data_dirs()["outputs"], "_autosave_last_draft.md")
        self.assertTrue(os.path.exists(autosave_path))
        with open(autosave_path, "r", encoding="utf-8") as f:
            content = f.read()
        self.assertIn("Hồi 1: Tiếng bước chân.", content)
        self.assertIn("Hồi 2: Cánh cửa hé mở.", content)


if __name__ == "__main__":
    unittest.main()
