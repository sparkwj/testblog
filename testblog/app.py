from __future__ import annotations

import argparse
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from . import views
from .store import BlogStore


POST_PATH = re.compile(r"/posts/(\d+)")
EDIT_PATH = re.compile(r"/posts/(\d+)/edit")
DELETE_PATH = re.compile(r"/posts/(\d+)/delete")


class BlogRequestHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        path = urlsplit(self.path).path
        if path == "/":
            self._send_html(200, views.post_list(self.server.store.list_posts()))
            return
        if path == "/posts/new":
            self._send_html(200, views.post_form())
            return
        match = POST_PATH.fullmatch(path)
        if match:
            post = self.server.store.get_post(int(match.group(1)))
            if post is None:
                self._send_html(404, views.message_page("没找到", "文章不存在。"))
                return
            self._send_html(200, views.post_detail(post))
            return
        match = EDIT_PATH.fullmatch(path)
        if match:
            post = self.server.store.get_post(int(match.group(1)))
            if post is None:
                self._send_html(404, views.message_page("没找到", "文章不存在。"))
                return
            self._send_html(200, views.post_form(post))
            return
        self._send_html(404, views.message_page("没找到", "页面不存在。"))

    def do_POST(self) -> None:
        path = urlsplit(self.path).path
        if path == "/posts":
            self._create_post()
            return
        match = EDIT_PATH.fullmatch(path)
        if match:
            self._update_post(int(match.group(1)))
            return
        match = DELETE_PATH.fullmatch(path)
        if match:
            self.server.store.delete_post(int(match.group(1)))
            self._redirect("/")
            return
        self._send_html(404, views.message_page("没找到", "页面不存在。"))

    def _create_post(self) -> None:
        form = self._read_form()
        try:
            post_id = self.server.store.create_post(
                form.get("title", [""])[0],
                form.get("body", [""])[0],
            )
        except ValueError as error:
            self._send_html(400, views.post_form(error=str(error)))
            return
        self._redirect(f"/posts/{post_id}")

    def _update_post(self, post_id: int) -> None:
        post = self.server.store.get_post(post_id)
        if post is None:
            self._send_html(404, views.message_page("没找到", "文章不存在。"))
            return
        form = self._read_form()
        try:
            self.server.store.update_post(
                post_id,
                form.get("title", [""])[0],
                form.get("body", [""])[0],
            )
        except ValueError as error:
            self._send_html(400, views.post_form(post, str(error)))
            return
        self._redirect(f"/posts/{post_id}")

    def _read_form(self) -> dict[str, list[str]]:
        length = int(self.headers.get("Content-Length", "0"))
        data = self.rfile.read(length).decode("utf-8")
        return parse_qs(data, keep_blank_values=True)

    def _send_html(self, status: int, content: str) -> None:
        data = content.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _redirect(self, location: str) -> None:
        self.send_response(303)
        self.send_header("Location", location)
        self.send_header("Content-Length", "0")
        self.end_headers()


class BlogServer(ThreadingHTTPServer):
    def __init__(self, port: int, store: BlogStore) -> None:
        super().__init__(("127.0.0.1", port), BlogRequestHandler)
        self.store = store


def create_server(port: int, db_path: str) -> BlogServer:
    return BlogServer(port, BlogStore(db_path))


def main() -> None:
    parser = argparse.ArgumentParser(description="Run testblog locally")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--db", default="blog.db")
    args = parser.parse_args()
    server = create_server(args.port, args.db)
    print(f"Blog running at http://127.0.0.1:{server.server_port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
