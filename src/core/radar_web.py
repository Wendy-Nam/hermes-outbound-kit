"""Bounded HTTPS reads for public evidence. Search snippets are discovery hints only."""
from __future__ import annotations

import ipaddress
import socket
import urllib.error
import urllib.parse as urlparse
import urllib.request
from html.parser import HTMLParser

from sources_common import _NoRedirect


def public_url(url: str, *, resolve: bool = False) -> bool:
    try:
        if any(ord(c) < 32 for c in url) or "\\" in url:
            return False
        p = urlparse.urlsplit(url)
        host = p.hostname or ""
        if (p.scheme != "https" or not host or p.username is not None or
                p.port not in (443, None) or "%" in host or " " in host):
            return False
        try:
            addresses = [ipaddress.ip_address(host)]
        except ValueError:
            if "." not in host or host.rstrip(".").endswith((".local", ".localhost", ".internal")):
                return False
            if not resolve:
                return True
            addresses = [ipaddress.ip_address(a[4][0])
                         for a in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)]
        return bool(addresses) and all(a.is_global and not a.is_multicast for a in addresses)
    except (OSError, ValueError):
        return False


def fetch(url: str, *, max_bytes: int = 16777216, same_host: bool = False) -> bytes:
    if same_host:
        if not public_url(url):
            raise ValueError("공개 HTTPS 주소 확인 실패")
        source_host = (urlparse.urlsplit(url).hostname or "").removeprefix("www.")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect())
    for _ in range(5):
        if not public_url(url, resolve=True):
            raise ValueError("공개 HTTPS 주소 확인 실패")
        target = urlparse.quote(urlparse.urldefrag(url)[0], safe=":/?%&=+,;@!$'()*[]~")
        request = urllib.request.Request(target, headers={
            "User-Agent": "Hermes-Outbound-Kit/Public-Documents", "Accept-Encoding": "identity"})
        try:
            with opener.open(request, timeout=12) as response:
                data = response.read(max_bytes + 1)
                if len(data) > max_bytes:
                    raise ValueError("문서 크기 초과")
                return data
        except urllib.error.HTTPError as exc:
            with exc:
                if exc.code in (301, 302, 303, 307, 308) and exc.headers.get("Location"):
                    redirect = urlparse.urljoin(url, exc.headers["Location"])
                    if same_host and (not public_url(redirect) or
                                      (urlparse.urlsplit(redirect).hostname or "").removeprefix("www.") != source_host):
                        raise ValueError("공식 사이트 밖으로 이동하는 주소") from None
                    url = redirect
                    continue
                raise ValueError(f"HTTP {exc.code}") from None
        except OSError:
            raise ValueError("원문 연결 실패") from None
    raise ValueError("리디렉션 횟수 초과")


def text(data: bytes) -> str:
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp949", "replace")


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = {}
        self.current = ""

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.current = dict(attrs).get("href") or ""

    def handle_endtag(self, tag):
        if tag == "a":
            self.current = ""

    def handle_data(self, data):
        if self.current and data.strip():
            self.links.setdefault(self.current, []).append(data.strip())


def search(query: str, limit: int = 10) -> list[tuple[str, str]]:
    page = fetch("https://search.naver.com/search.naver?query=" + urlparse.quote(query))
    parser = Links()
    parser.feed(text(page))
    found = []
    for url, words in parser.links.items():
        if not public_url(url):
            continue
        host = urlparse.urlsplit(url).hostname
        if host.endswith((".naver.com", ".naver.net", ".pstatic.net", ".naver.me")) or host in (
                "naver.com", "naver.me", "nid.naver.com"):
            continue
        found.append((url, " ".join(words)[:400]))
    return found[:limit]
