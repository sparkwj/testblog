from __future__ import annotations

import http.client
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.parse import urlencode

from testblog.app import create_server
from testblog.store import BlogStore


class BlogStoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.store = BlogStore(Path(self.tempdir.name) / "test.db")

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_crud(self) -> None:
        post_id = self.store.create_post("First", "Hello")
        self.assertEqual(self.store.get_post(post_id)["title"], "First")
        self.assertTrue(self.store.update_post(post_id, "Updated", "World"))
        self.assertEqual(self.store.get_post(post_id)["body"], "World")
        self.assertEqual(len(self.store.list_posts()), 1)
        self.assertTrue(self.store.delete_post(post_id))
        self.assertIsNone(self.store.get_post(post_id))

    def test_validation(self) -> None:
        with self.assertRaises(ValueError):
            self.store.create_post("", "body")
        with self.assertRaises(ValueError):
            self.store.create_post("title", "")


class BlogHttpTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.server = create_server(0, str(Path(self.tempdir.name) / "test.db"))
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
        self.tempdir.cleanup()

    def request(self, method: str, path: str, data: dict[str, str] | None = None) -> tuple[int, str | None, str]:
        body = urlencode(data).encode("utf-8") if data is not None else None
        headers = {"Content-Type": "application/x-www-form-urlencoded"} if data is not None else {}
        connection = http.client.HTTPConnection("127.0.0.1", self.server.server_port)
        connection.request(method, path, body=body, headers=headers)
        response = connection.getresponse()
        content = response.read().decode("utf-8")
        status = response.status
        location = response.getheader("Location")
        connection.close()
        return status, location, content

    def test_create_list_and_view(self) -> None:
        status, location, _ = self.request("POST", "/posts", {"title": "Hello", "body": "World"})
        self.assertEqual(status, 303)
        self.assertEqual(location, "/posts/1")
        status, _, content = self.request("GET", "/posts/1")
        self.assertEqual(status, 200)
        self.assertIn("Hello", content)
        self.assertIn("World", content)
        _, _, content = self.request("GET", "/")
        self.assertIn("Hello", content)

    def test_edit_and_delete(self) -> None:
        self.request("POST", "/posts", {"title": "Hello", "body": "World"})
        status, _, _ = self.request("POST", "/posts/1/edit", {"title": "Updated", "body": "New"})
        self.assertEqual(status, 303)
        _, _, content = self.request("GET", "/posts/1")
        self.assertIn("Updated", content)
        status, _, _ = self.request("POST", "/posts/1/delete")
        self.assertEqual(status, 303)
        status, _, _ = self.request("GET", "/posts/1")
        self.assertEqual(status, 404)

    def test_escapes_html(self) -> None:
        self.request("POST", "/posts", {"title": "<script>alert(1)</script>", "body": "<b>bold</b>"})
        _, _, content = self.request("GET", "/posts/1")
        self.assertNotIn("<script>alert(1)</script>", content)
        self.assertIn("&lt;script&gt;", content)
        self.assertIn("&lt;b&gt;bold&lt;/b&gt;", content)

    def test_empty_form_returns_400(self) -> None:
        status, _, _ = self.request("POST", "/posts", {"title": "", "body": ""})
        self.assertEqual(status, 400)


if __name__ == "__main__":
    unittest.main()
