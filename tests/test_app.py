import os
import tempfile
import unittest
from uuid import uuid4
from unittest.mock import patch

tmp = tempfile.TemporaryDirectory()
os.environ["CHAT_DB"] = "sqlite:///" + tmp.name + "/test.db"
from fastapi.testclient import TestClient
from langchain_core.language_models.fake_chat_models import FakeListChatModel
from backend.main import app
from backend.database import engine

def tearDownModule():
    engine.dispose()
    tmp.cleanup()

from backend.chains import memory

class ApiTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app, headers={"X-Workspace":str(uuid4())})
        self.url = "/api/chats"
        self.key = self.client.post(self.url).json()["id"]
        self.row = self.url + "/" + self.key

    def ask(self, responses, **options):
        with patch("backend.service.build_chat",return_value=FakeListChatModel(responses=responses)):
            res = self.client.post("/api",json=dict(session_id=self.key,message="hi",**options))
            self.assertIn('"done": true',res.text,res.text)

    def test_modes(self):
        for mode in ("Chat","Summary","Code","Interview"):
            self.ask(["hello"],mode=mode)
        self.ask(["again"], regenerate=True,stream=False)
        turns = self.client.get(self.row).json()["messages"]
        self.assertEqual(len(turns),8)
        self.assertEqual(turns[-1]["text"],"again")
        self.assertEqual(len(memory(turns)),8)
        self.assertEqual(self.client.get(self.row,headers={"X-Workspace":str(uuid4())}).status_code,404)
        self.client.patch(self.row,json={"title":"renamed"})
        self.assertEqual(self.client.get(self.row).json()["title"],"renamed")
        self.client.delete(self.row+"/messages")
        self.assertFalse(self.client.get(self.row).json()["messages"])
        self.client.delete(self.row)
        self.assertFalse(self.client.get(self.url).json())

    def test_json(self):
        self.ask(["invalid","{}",'{"answer":"hi","category":"chat","summary":"hi","key_points":[],"follow_up_questions":[]}'],mode="JSON")




    def test_fallback(self):
        import httpx
        for status in (402, 429):
            error = httpx.HTTPStatusError("limit", request=httpx.Request("POST","https://example.com"),
                                          response=httpx.Response(status))
            with patch("backend.service.build_chat", side_effect=error), patch(
                "backend.service.build_groq", return_value=FakeListChatModel(responses=["ok"])
            ):
                response = self.client.post("/api/chat", json={"session_id":self.key,"message":"test"})
                self.assertIn('"done": true', response.text)
                self.assertIn("Groq",self.client.get(self.row).json()["messages"][-1]["provider"])

