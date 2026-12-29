from __future__ import annotations

import html
import sqlite3
from collections.abc import Iterable


def escape(value: object) -> str:
    return html.escape(str(value), quote=True)


def layout(title: str, content: str) -> str:
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)} · testblog</title>
<style>
body {{ margin: 0; font-family: system-ui, sans-serif; background: #f6f7f9; color: #1f2933; }}
.container {{ max-width: 760px; margin: 0 auto; padding: 24px; }}
header {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 24px; }}
a {{ color: #0969da; text-decoration: none; }}
.brand {{ font-size: 1.4rem; font-weight: 700; }}
.post, form, article {{ background: white; padding: 20px; border-radius: 8px; margin-bottom: 16px; }}
label {{ display: block; margin-bottom: 16px; }}
input, textarea {{ box-sizing: border-box; width: 100%; padding: 8px; margin-top: 6px; }}
button, .button {{ display: inline-block; padding: 8px 12px; border: 0; border-radius: 6px; background: #0969da; color: white; cursor: pointer; }}
.time {{ color: #6a737d; font-size: .9rem; }}
.body {{ line-height: 1.7; margin: 20px 0; }}
.error {{ color: #b42318; }}
nav form {{ display: inline; }}
</style>
</head>
<body>
<main class="container">
<header><a class="brand" href="/">testblog</a><a class="button" href="/posts/new">写文章</a></header>
{content}
</main>
</body>
</html>"""


def post_list(posts: Iterable[sqlite3.Row]) -> str:
    items = []
    for post in posts:
        post_id = post["id"]
        title = escape(post["title"])
        created_at = escape(post["created_at"])
        items.append(f"""
<article class="post">
<h2><a href="/posts/{post_id}">{title}</a></h2>
<div class="time">{created_at}</div>
</article>
""")
    content = "".join(items) if items else "<p>还没有文章，点击“写文章”开始。</p>"
    return layout("首页", content)


def post_detail(post: sqlite3.Row) -> str:
    post_id = post["id"]
    title = post["title"]
    title_html = escape(title)
    created_at = escape(post["created_at"])
    body = escape(post["body"]).replace("\n", "<br>")
    content = f"""
<article>
<h1>{title_html}</h1>
<div class="time">{created_at}</div>
<div class="body">{body}</div>
<nav>
<a href="/posts/{post_id}/edit">编辑</a>
<form method="post" action="/posts/{post_id}/delete"><button type="submit">删除</button></form>
</nav>
</article>
"""
    return layout(title, content)


def post_form(post: sqlite3.Row | None = None, error: str = "") -> str:
    if post is None:
        heading = "写文章"
        action = "/posts"
        title = ""
        body = ""
    else:
        heading = "编辑文章"
        action = f"/posts/{post['id']}/edit"
        title = escape(post["title"])
        body = escape(post["body"])
    error_html = f'<p class="error">{escape(error)}</p>' if error else ""
    content = f"""
<h1>{heading}</h1>
{error_html}
<form method="post" action="{action}">
<label>标题<input name="title" value="{title}" required></label>
<label>正文<textarea name="body" rows="12" required>{body}</textarea></label>
<button type="submit">保存</button>
<a href="/">取消</a>
</form>
"""
    return layout(heading, content)


def message_page(title: str, message: str) -> str:
    return layout(title, f"<p>{escape(message)}</p>")
