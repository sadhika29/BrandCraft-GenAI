import os
import sys
import tempfile
import unittest
from pathlib import Path

# Use an isolated temporary SQLite database before importing app
_tmp_dir = tempfile.TemporaryDirectory()
os.environ["DATABASE_URL"] = f"sqlite:///{Path(_tmp_dir.name) / 'test_brandcraft.db'}"

root_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root_dir))
sys.path.insert(0, str(root_dir / "backend"))

from fastapi.testclient import TestClient  # noqa: E402
import main as root_main  # noqa: E402
from app.config import UPLOADS_DIR  # noqa: E402
from app.database import engine  # noqa: E402


class TestBrandCraftE2E(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(root_main.app)

    @classmethod
    def tearDownClass(cls):
        cls.client.close()
        engine.dispose()
        _tmp_dir.cleanup()

    def _register_and_login(self, email: str, password: str = "StrongPass123!"):
        reg = self.client.post(
            "/api/auth/register",
            json={
                "name": "Test User",
                "email": email,
                "password": password,
                "confirm_password": password,
            },
        )
        self.assertEqual(reg.status_code, 200, reg.text)
        login = self.client.post(
            "/api/auth/login",
            json={"email": email, "password": password, "remember_me": True},
        )
        self.assertEqual(login.status_code, 200, login.text)
        token = login.json()["access_token"]
        return {"Authorization": f"Bearer {token}"}

    def test_health_and_frontend_assets(self):
        for path in ("/health", "/api/health"):
            res = self.client.get(path)
            self.assertEqual(res.status_code, 200)
            self.assertEqual(res.json()["status"], "ok")

        self.assertEqual(self.client.get("/").status_code, 200)
        self.assertEqual(self.client.get("/styles.css").status_code, 200)
        js_res = self.client.get("/app.js")
        self.assertEqual(js_res.status_code, 200)
        self.assertIn("window.location.origin", js_res.text)
        self.assertEqual(self.client.get("/favicon.ico").status_code, 200)

    def test_demo_login(self):
        res = self.client.post(
            "/api/auth/login",
            json={"email": "demo@brandcraft.ai", "password": "Demo@1234", "remember_me": True},
        )
        self.assertEqual(res.status_code, 200, res.text)
        token = res.json()["access_token"]
        me = self.client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.json()["email"], "demo@brandcraft.ai")

    def test_brand_generator_and_saved_crud(self):
        headers = self._register_and_login("brands@example.com")
        for lang in ("English", "Telugu", "Turkish", "Dutch"):
            res = self.client.post(
                "/api/generator/names",
                headers=headers,
                json={
                    "business_type": "SaaS",
                    "industry": "Technology",
                    "target_audience": "Startups",
                    "brand_personality": "Bold",
                    "preferred_language": lang,
                    "country": "Global",
                },
            )
            self.assertEqual(res.status_code, 200, res.text)
            brands = res.json()["brands"]
            self.assertGreaterEqual(len(brands), 1)

        save_res = self.client.post(
            "/api/generator/save",
            headers=headers,
            json={
                "brand_name": "NovaSpark",
                "industry": "Tech",
                "target_audience": "Devs",
                "brand_meaning": "Bright spark",
                "tagline": "Build faster",
                "domain_suggestions": ["novaspark.com"],
            },
        )
        self.assertEqual(save_res.status_code, 200, save_res.text)
        brand_id = save_res.json()["id"]

        listed = self.client.get("/api/generator/saved", headers=headers)
        self.assertEqual(listed.status_code, 200)
        self.assertTrue(any(b["id"] == brand_id for b in listed.json()))

        deleted = self.client.delete(f"/api/generator/saved/{brand_id}", headers=headers)
        self.assertEqual(deleted.status_code, 200)

    def test_logo_lifecycle_and_ephemeral_recovery(self):
        headers = self._register_and_login("logos@example.com")
        gen = self.client.post(
            "/api/logo/generate?count=4",
            headers=headers,
            json={
                "brand_name": "Barnes & Noble",
                "industry": "Books",
                "style": "Minimal",
                "colors": "#C9758A",
                "logo_type": "emblem",
            },
        )
        self.assertEqual(gen.status_code, 200, gen.text)
        logos = gen.json()
        self.assertEqual(len(logos), 4)
        first = logos[0]
        logo_id = first["id"]
        filename = Path(first["file_path"]).name

        # Serve image normally
        img_res = self.client.get(f"/backend/uploads/{filename}")
        self.assertEqual(img_res.status_code, 200)
        self.assertTrue(img_res.content.startswith(b"\x89PNG"))

        # Delete file from disk to simulate ephemeral restart, verify auto-regeneration
        disk_file = Path(UPLOADS_DIR) / filename
        if disk_file.exists():
            disk_file.unlink()
        img_res2 = self.client.get(f"/uploads/{filename}")
        self.assertEqual(img_res2.status_code, 200)
        self.assertTrue(img_res2.content.startswith(b"\x89PNG"))

        # Download PNG, JPG, and PDF (with '&' in brand name)
        for fmt in ("png", "jpg", "pdf"):
            dl = self.client.get(f"/api/logo/download/{logo_id}/{fmt}")
            self.assertEqual(dl.status_code, 200, f"Download {fmt} failed: {dl.text}")

        # Clean up generated test logos
        for item in logos:
            del_res = self.client.delete(f"/api/logo/delete/{item['id']}", headers=headers)
            self.assertEqual(del_res.status_code, 200)

    def test_content_sentiment_and_assistant(self):
        headers = self._register_and_login("suite@example.com")

        # Content
        c_res = self.client.post(
            "/api/content/generate",
            headers=headers,
            json={"brand_name": "Aurora", "industry": "Wellness", "tone": "Calm"},
        )
        self.assertEqual(c_res.status_code, 200, c_res.text)
        c_data = c_res.json()["content_data"]
        self.assertEqual(len(c_data["slogans"]), 5)
        self.assertGreaterEqual(len(c_data["product_descriptions"]), 1)

        # Sentiment
        s_res = self.client.post(
            "/api/sentiment/analyze",
            headers=headers,
            json={"reviews": "Amazing product! Very fast delivery and super helpful support."},
        )
        self.assertEqual(s_res.status_code, 200, s_res.text)
        s_json = s_res.json()
        total = round(
            s_json["positive_percentage"] + s_json["negative_percentage"] + s_json["neutral_percentage"],
            1,
        )
        self.assertEqual(total, 100.0)

        # Assistant branding question + follow-up + unrelated filter
        a1 = self.client.post(
            "/api/assistant/chat",
            headers=headers,
            json={"message": "How do I name my coffee shop?", "history": []},
        )
        self.assertEqual(a1.status_code, 200, a1.text)
        self.assertNotIn("Please ask me about", a1.json()["message"])

        a2 = self.client.post(
            "/api/assistant/chat",
            headers=headers,
            json={
                "message": "Give me 3 more ideas",
                "history": [
                    {"sender": "user", "message": "How do I name my coffee shop?"},
                    {"sender": "assistant", "message": a1.json()["message"]},
                ],
            },
        )
        self.assertEqual(a2.status_code, 200, a2.text)
        self.assertNotIn("Please ask me about", a2.json()["message"])

        a3 = self.client.post(
            "/api/assistant/chat",
            headers=headers,
            json={"message": "What is the IPL cricket score today?", "history": []},
        )
        self.assertEqual(a3.status_code, 200, a3.text)
        self.assertIn("specialize in branding", a3.json()["message"].lower())


if __name__ == "__main__":
    unittest.main()
