"""Load a site from a local folder or a URL behind one small interface."""
from __future__ import annotations

import os
import posixpath
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path

UA = "siteaudit/1.0 (+https://github.com/GetProjectsIdea/Website-Audit-Tool-Python)"
SKIP_DIRS = {".git", "node_modules", "venv", ".venv", "__pycache__", "dist-info"}
MAX_BYTES = 5_000_000


@dataclass
class PageSource:
    key: str          # relative path (folder mode) or absolute URL (url mode)
    html: str
    size: int


def is_external_ref(ref: str) -> bool:
    r = ref.strip().lower()
    return r.startswith(("mailto:", "tel:", "javascript:", "data:", "#", "sms:", "blob:"))


class LocalSite:
    mode = "folder"

    def __init__(self, target: str, max_pages: int = 25):
        p = Path(target).resolve()
        if not p.exists():
            raise FileNotFoundError(f"No such file or folder: {target}")
        self.root = p.parent if p.is_file() else p
        self.single = p if p.is_file() else None
        self.target = target
        self.max_pages = max_pages

    def pages(self):
        files = [self.single] if self.single else []
        if not files:
            for dp, dns, fns in os.walk(self.root):
                dns[:] = sorted(d for d in dns if d not in SKIP_DIRS and not d.startswith("."))
                for fn in sorted(fns):
                    if fn.lower().endswith((".html", ".htm")):
                        files.append(Path(dp) / fn)
            files.sort(key=lambda f: (f.name.lower() != "index.html", len(f.relative_to(self.root).parts), str(f)))
        out = []
        for f in files[: self.max_pages]:
            data = f.read_bytes()
            out.append(PageSource(f.relative_to(self.root).as_posix(), data.decode("utf-8", "replace"), len(data)))
        return out

    def resolve(self, page_key: str, ref: str):
        """Return a site-relative key for an internal reference, or None for external ones."""
        ref = ref.strip()
        if not ref or is_external_ref(ref) or ref.startswith("//") or "://" in ref.split("?")[0].split("#")[0]:
            return None
        path = urllib.parse.unquote(ref.split("#")[0].split("?")[0])
        if not path:
            return page_key
        base = "" if path.startswith("/") else posixpath.dirname(page_key)
        joined = posixpath.normpath(posixpath.join(base, path.lstrip("/")))
        if joined.startswith(".."):
            return "../escaped"
        if path.endswith("/") or (self.root / joined).is_dir():
            joined = posixpath.join(joined, "index.html")
        return joined

    def exists(self, key: str) -> bool:
        return not key.startswith("..") and (self.root / key).is_file()

    def size(self, key: str):
        f = self.root / key
        return f.stat().st_size if not key.startswith("..") and f.is_file() else None

    def read_text(self, key: str):
        f = self.root / key
        if key.startswith("..") or not f.is_file():
            return None
        return f.read_text("utf-8", "replace")

    def display(self, key: str) -> str:
        return key


class RemoteSite:
    mode = "url"

    def __init__(self, target: str, max_pages: int = 25, timeout: float = 10.0):
        if not target.startswith(("http://", "https://")):
            raise ValueError("URL targets must start with http:// or https://")
        self.target = target
        self.max_pages = max_pages
        self.timeout = timeout
        self.origin = urllib.parse.urlsplit(target)
        self._cache = {}

    def fetch(self, url: str):
        """Return (status, bytes, content_type). Network errors give status 0."""
        url = url.split("#")[0]
        if url in self._cache:
            return self._cache[url]
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                res = (r.status, r.read(MAX_BYTES), r.headers.get("Content-Type", ""))
        except urllib.error.HTTPError as e:
            res = (e.code, b"", e.headers.get("Content-Type", "") if e.headers else "")
        except Exception:
            res = (0, b"", "")
        self._cache[url] = res
        return res

    def _same_origin(self, url: str) -> bool:
        return urllib.parse.urlsplit(url).netloc == self.origin.netloc

    def pages(self):
        from .links import extract_page_links
        queue, seen, out = [self.target.split("#")[0]], set(), []
        while queue and len(out) < self.max_pages:
            url = queue.pop(0)
            for tail in ("index.html", "index.htm"):
                if url.endswith("/" + tail):
                    url = url[: -len(tail)]
            if url in seen:
                continue
            seen.add(url)
            status, body, ctype = self.fetch(url)
            if status != 200 or "html" not in ctype.lower():
                if not out:
                    raise RuntimeError(f"Could not fetch {url} (status {status})")
                continue
            html = body.decode("utf-8", "replace")
            out.append(PageSource(url, html, len(body)))
            for ref in extract_page_links(html):
                nxt = self.resolve(url, ref)
                if nxt and self._same_origin(nxt) and nxt not in seen and not nxt.lower().endswith(
                        (".png", ".jpg", ".jpeg", ".gif", ".webp", ".pdf", ".zip", ".css", ".js", ".svg", ".ico")):
                    queue.append(nxt)
        return out

    def resolve(self, page_key: str, ref: str):
        ref = ref.strip()
        if not ref or is_external_ref(ref):
            return None
        return urllib.parse.urljoin(page_key, ref).split("#")[0]

    def exists(self, key: str) -> bool:
        return self.fetch(key)[0] in range(200, 400)

    def size(self, key: str):
        status, body, _ = self.fetch(key)
        return len(body) if status == 200 else None

    def read_text(self, key: str):
        status, body, _ = self.fetch(key)
        return body.decode("utf-8", "replace") if status == 200 else None

    def display(self, key: str) -> str:
        return key


def open_site(target: str, max_pages: int = 25):
    if target.startswith(("http://", "https://")):
        return RemoteSite(target, max_pages)
    return LocalSite(target, max_pages)
