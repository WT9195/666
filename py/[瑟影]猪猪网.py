# -*- coding: utf-8 -*-
import re
import base64
import time
import threading
import gzip
import html as _html
from collections import OrderedDict
from urllib.parse import unquote, quote

try:
    import requests as _rq
    from requests.adapters import HTTPAdapter
except Exception:
    _rq = None
    HTTPAdapter = None


class _TTLCache:
    def __init__(self, maxsize=1024):
        self._data = OrderedDict()
        self._lock = threading.RLock()
        self._max = maxsize

    def get(self, key):
        with self._lock:
            item = self._data.get(key)
            if item is None:
                return None
            exp, val = item
            if time.time() > exp:
                self._data.pop(key, None)
                return None
            self._data.move_to_end(key)
            return val

    def set(self, key, val, ttl=180):
        with self._lock:
            self._data[key] = (time.time() + ttl, val)
            self._data.move_to_end(key)
            while len(self._data) > self._max:
                self._data.popitem(last=False)

    def clear(self):
        with self._lock:
            self._data.clear()


class Spider:
    _PLACEHOLDER_HINTS = (
        "blank.", "placeholder", "spacer.", "loading.", "1x1", "data:image",
        "transparent.", "lazyload.",
    )

    _ANCHOR_RE = re.compile(
        r'<a[^>]+href\s*=\s*["\']([^"\']*?/v/(\d+)\.html[^"\']*)["\'][^>]*>(.*?)</a>',
        re.S | re.I
    )
    _IMG_TAG_RE = re.compile(r'<img\b[^>]*>', re.I | re.S)
    _SRC_ATTR_RE = re.compile(
        r'\b(data-original|data-src|data-lazy-src|data-echo|src)\s*=\s*["\']([^"\']+)["\']',
        re.I
    )
    _TITLE_ATTR_RE = re.compile(r'(?:^|\s)title\s*=\s*["\']([^"\']*)["\']', re.I)
    _ALT_ATTR_RE = re.compile(r'(?:^|\s)alt\s*=\s*["\']([^"\']*)["\']', re.I)
    _PERMALINK_RE = re.compile(r'^Permanent Link to\s+', re.I)
    _NAV_A_RE = re.compile(r'<a\b[^>]+href\s*=\s*["\']([^"\']+)["\'][^>]*>([^<]{1,20})</a>', re.I)
    _NAV_TAG_RE = re.compile(r'<nav[^>]*>(.*?)</nav>', re.S | re.I)

    # ---- 播放线路相关 ----
    _M3U8_RE = re.compile(
        r'https?://[^\s"\'<>\\)]+?\.(?:m3u8|mp4|flv|mkv|ts|m4v|mov|avi)(?:\?[^\s"\'<>\\)]*)?',
        re.I
    )
    _PAYLOAD_ATTR_RE = re.compile(
        r'\bdata-(payload|video|src|url|source|link|play|file)\s*=\s*["\']([^"\']+)["\']',
        re.I
    )
    _JS_PAIR_RE = re.compile(
        r'''(?:url|src|file|source|video|play|path|m3u8|link|stream|videoUrl|playUrl|video_url|play_url)\s*[:=]\s*["']([^"']{8,})["']''',
        re.I
    )
    _ATOB_RE = re.compile(r'atob\(\s*["\']([A-Za-z0-9+/=]+)["\']\s*\)', re.I)
    _DECODE_URI_RE = re.compile(r'decodeURIComponent\(\s*["\']([^"\']+)["\']\s*\)', re.I)
    _UNICODE_ESC_RE = re.compile(r'\\u([0-9a-fA-F]{4})')
    _PCTU_RE = re.compile(r'%u([0-9a-fA-F]{4})')
    _VIDEO_SRC_RE = re.compile(r'<video\b[^>]*?\bsrc\s*=\s*["\']([^"\']+)["\']', re.I | re.S)
    _SOURCE_TAG_RE = re.compile(r'<source\b[^>]*?\bsrc\s*=\s*["\']([^"\']+)["\']', re.I | re.S)
    _IFRAME_RE = re.compile(r'<iframe\b[^>]*?\bsrc\s*=\s*["\']([^"\']+)["\']', re.I | re.S)
    _STATIC_RE = re.compile(
        r'\.(js|css|png|jpe?g|gif|svg|ico|webp|woff2?|ttf|eot|map)(?:[?#]|$)', re.I
    )
    _MEDIA_RE = re.compile(
        r'\.(m3u8|mp4|flv|mkv|ts|m4v|mov|avi)(?:[?#]|$)', re.I
    )

    def __init__(self):
        self.site = "https://zzz9111.ttta1.cfd"
        self.name = "猪猪网"
        self.header = {
            "User-Agent": "Mozilla/5.0 (Linux; Android 13; SM-S9080) AppleWebKit/537.36 "
                          "(KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36",
            "Referer": self.site,
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Connection": "keep-alive",
        }
        self._cache = _TTLCache(maxsize=1024)
        self.s = self.session = self.sess = self._build_session()

    # ---------- session / http ----------
    def _build_session(self):
        if not _rq:
            return None
        s = _rq.Session()
        if HTTPAdapter:
            try:
                adapter = HTTPAdapter(pool_connections=16, pool_maxsize=32, max_retries=0)
                s.mount("http://", adapter)
                s.mount("https://", adapter)
            except Exception:
                pass
        try:
            s.headers.update(self.header)
        except Exception:
            pass
        return s

    def _get_fresh(self, url):
        if not url:
            return ""
        if self.s is not None:
            try:
                r = self.s.get(url, timeout=(3, 10), allow_redirects=True)
                if r.status_code < 400:
                    return r.text
            except Exception:
                pass
        try:
            import urllib.request
            req = urllib.request.Request(url, headers=self.header)
            try:
                req.add_header("Accept-Encoding", "gzip, deflate")
            except Exception:
                pass
            with urllib.request.urlopen(req, timeout=12) as resp:
                raw = resp.read()
                enc = (resp.headers.get("Content-Encoding") or "").lower()
                if "gzip" in enc:
                    try:
                        raw = gzip.decompress(raw)
                    except Exception:
                        pass
                return raw.decode("utf-8", "ignore")
        except Exception:
            return ""

    def _get(self, url, ttl=180, force=False):
        if not url:
            return ""
        key = ("html", url)
        if not force:
            hit = self._cache.get(key)
            if hit is not None:
                return hit
        text = self._get_fresh(url)
        if text:
            self._cache.set(key, text, ttl)
        return text

    # ---------- utils ----------
    def _u(self, u):
        if not u:
            return u
        u = u.strip()
        if u.startswith("//"):
            return "https:" + u
        if u.startswith("http") or u.startswith("data:"):
            return u
        if u.startswith("/"):
            return self.site + u
        return self.site + "/" + u.lstrip("/")

    def _pick_img_src(self, tag):
        hits = {}
        for m in self._SRC_ATTR_RE.finditer(tag):
            attr, val = m.group(1).lower(), m.group(2).strip()
            if not val:
                continue
            low = val.lower()
            if any(h in low for h in self._PLACEHOLDER_HINTS):
                continue
            if attr not in hits:
                hits[attr] = val
        for attr in ("data-original", "data-src", "data-lazy-src", "data-echo", "src"):
            if attr in hits:
                return hits[attr]
        return None

    def _pick_title(self, anchor_html, img_tag, inner):
        for src, rx in (
            (anchor_html, self._TITLE_ATTR_RE),
            (img_tag, self._TITLE_ATTR_RE),
            (img_tag, self._ALT_ATTR_RE),
            (inner, self._ALT_ATTR_RE),
        ):
            m = rx.search(src)
            if m:
                v = m.group(1).strip()
                if v:
                    return v
        return ""

    def _items(self, html):
        if not html:
            return []
        out = []
        seen = set()
        for m in self._ANCHOR_RE.finditer(html):
            href, vid = m.group(1), m.group(2)
            if vid in seen:
                continue
            anchor_html = m.group(0)
            inner = m.group(3) or ""
            im = self._IMG_TAG_RE.search(inner) or self._IMG_TAG_RE.search(anchor_html)
            if not im:
                continue
            img_tag = im.group(0)
            src = self._pick_img_src(img_tag)
            if not src:
                continue
            title = self._pick_title(anchor_html, img_tag, inner)
            if not title:
                continue
            title = self._PERMALINK_RE.sub("", title)
            title = _html.unescape(title).strip()
            if not title:
                continue
            seen.add(vid)
            out.append({
                "vod_id": vid + "|" + src,
                "vod_name": title,
                "vod_pic": self._u(src),
                "vod_remarks": "",
            })
        return out

    def _fetch_items(self, url):
        items = self._items(self._get(url, ttl=180))
        if items:
            return items
        return self._items(self._get(url, ttl=180, force=True))

    # ---------- API ----------
    def getName(self):
        return self.name

    def getDependence(self):
        return []

    def manualVideoCheck(self):
        return False

    def isVideoFormat(self, url):
        if not url:
            return False
        u = str(url).lower()
        return bool(self._MEDIA_RE.search(u)) or "m3u8" in u

    def destroy(self):
        try:
            if self.s is not None:
                self.s.close()
        except Exception:
            pass
        self._cache.clear()

    def action(self, action):
        return {}

    def init(self, extend=""):
        pass

    def _nav(self):
        hit = self._cache.get(("nav",))
        if hit is not None:
            return hit
        html = self._get(self.site, ttl=300)
        out = []
        seen = set()
        m = self._NAV_TAG_RE.search(html)
        seg = m.group(1) if m else html
        for am in self._NAV_A_RE.finditer(seg):
            href, name = am.group(1), am.group(2).strip()
            if not name or name in ("首页",):
                continue
            if "zzz9111.ttta1.cfd" not in href and not href.startswith("/"):
                continue
            path = re.sub(r'^https?://[^/]+', '', href)
            if not path or path == "/" or path in seen:
                continue
            seen.add(path)
            out.append({"type_id": path, "type_name": name})
        if out:
            self._cache.set(("nav",), out, 600)
        return out

    def homeContent(self, filter=None):
        cats = self._nav()
        if not cats:
            cats = [
                {"type_id": "/jp国产", "type_name": "jp国产"},
                {"type_id": "/jp网红主播", "type_name": "jp网红主播"},
                {"type_id": "/jp有码", "type_name": "jp有码"},
                {"type_id": "/jp无码", "type_name": "jp无码"},
            ]
        return {"class": cats, "filters": {}, "list": self._fetch_items(self.site)}

    def homeVideoContent(self):
        return {"list": self._fetch_items(self.site)}

    def categoryContent(self, tid, pg=1, filter=None, extend=None):
        try:
            pg = int(pg)
        except Exception:
            pg = 1
        tid = str(tid)
        url = self.site + tid
        if pg > 1:
            url = url.rstrip("/") + "/page/%d" % pg
        items = self._fetch_items(url)
        return {
            "list": items,
            "page": pg,
            "pagecount": 9999,
            "limit": len(items) or 32,
            "total": 9999,
        }

    # ---------- 播放解析（精修） ----------
    def _unescape_js(self, s):
        if not s:
            return s
        s = s.replace('\\/', '/').replace('\\"', '"').replace("\\'", "'")
        s = self._UNICODE_ESC_RE.sub(lambda m: chr(int(m.group(1), 16)), s)
        s = self._PCTU_RE.sub(lambda m: chr(int(m.group(1), 16)), s)
        s = _html.unescape(s)
        return s

    def _decode_payload(self, s, depth=3):
        s = (s or "").strip()
        if not s:
            return
        yield s
        if depth <= 0:
            return
        variants = set()
        try:
            u = unquote(s)
            if u and u != s:
                variants.add(u)
        except Exception:
            pass
        if len(s) >= 8 and re.fullmatch(r'[A-Za-z0-9+/=_\-]+', s):
            pad = s + "=" * (-len(s) % 4)
            for dec in (base64.b64decode, base64.urlsafe_b64decode):
                try:
                    raw = dec(pad).decode("utf-8", "ignore")
                    if raw and any(c in raw for c in ("http", "/", "url", "{")):
                        variants.add(raw)
                except Exception:
                    pass
        for m in self._ATOB_RE.finditer(s):
            try:
                pad = m.group(1) + "=" * (-len(m.group(1)) % 4)
                raw = base64.b64decode(pad).decode("utf-8", "ignore")
                if raw:
                    variants.add(raw)
            except Exception:
                pass
        for m in self._DECODE_URI_RE.finditer(s):
            try:
                variants.add(unquote(m.group(1)))
            except Exception:
                pass
        for v in variants:
            v = v.strip()
            if v and v != s:
                yield from self._decode_payload(v, depth - 1)

    def _candidates_from_text(self, text):
        out = []
        if not text:
            return out
        t = self._unescape_js(text)
        for m in re.finditer(r'[?&]url=([^&\s"\'<>]+)', t, re.I):
            try:
                out.append(unquote(m.group(1)))
            except Exception:
                pass
        for m in self._JS_PAIR_RE.finditer(t):
            out.append(m.group(1))
        for m in self._M3U8_RE.finditer(t):
            out.append(m.group(0))
        return out

    def _normalize_url(self, u):
        if not u:
            return None
        u = self._unescape_js(str(u)).strip().strip("\"'")
        if not u:
            return None
        low = u.lower()
        if low.startswith(("javascript:", "about:", "data:", "#", "mailto:", "blob:")):
            return None
        if self._STATIC_RE.search(low):
            return None
        if not self._MEDIA_RE.search(low):
            return None
        if u.startswith("//"):
            u = "https:" + u
        elif u.startswith("http"):
            pass
        elif u.startswith("/"):
            u = self.site + u
        else:
            u = self.site + "/" + u.lstrip("./")
        return u

    def _rank(self, u):
        low = u.lower()
        if ".m3u8" in low:
            return 0
        if ".mp4" in low:
            return 1
        if ".flv" in low:
            return 2
        if ".mkv" in low:
            return 3
        if ".ts" in low:
            return 4
        return 9

    def _playurl_all(self, html):
        results = []
        seen = set()

        def add(u):
            if u and u not in seen:
                seen.add(u)
                results.append(u)

        if not html:
            return results

        # 1) data-* payload（多线路）
        for m in self._PAYLOAD_ATTR_RE.finditer(html):
            val = _html.unescape(m.group(2))
            for dec in self._decode_payload(val):
                for cand in self._candidates_from_text(dec):
                    add(self._normalize_url(cand))

        # 2) HTML 内 JS / JSON / url= 跳转 / 直链
        for cand in self._candidates_from_text(html):
            add(self._normalize_url(cand))

        # 3) <video> / <source> / <iframe>
        for rx in (self._VIDEO_SRC_RE, self._SOURCE_TAG_RE, self._IFRAME_RE):
            for m in rx.finditer(html):
                add(self._normalize_url(_html.unescape(m.group(1))))

        # 4) 兜底：裸 m3u8
        for m in self._M3U8_RE.finditer(html):
            add(self._normalize_url(m.group(0)))

        results.sort(key=self._rank)
        return results

    def _playurl(self, html):
        lst = self._playurl_all(html)
        return lst[0] if lst else ""

    def detailContent(self, ids):
        vid = ids[0] if isinstance(ids, (list, tuple)) else ids
        vid = str(vid or "")
        pic = ""
        if "|" in vid:
            vid, pic = vid.split("|", 1)
        key = ("detail", vid)
        hit = self._cache.get(key)
        if hit is not None:
            return hit
        url = self.site + "/v/%s.html" % vid
        html = self._get(url, ttl=600) or self._get(url, ttl=600, force=True)
        name = ""
        tm = re.search(r'<title>([^<]+)</title>', html, re.S)
        if tm:
            name = _html.unescape(tm.group(1)).strip()
            if name.endswith(" - 猪猪网"):
                name = name[: -len(" - 猪猪网")]

        plays = self._playurl_all(html)
        if len(plays) == 1:
            vurl = "播放$%s" % plays[0]
        elif plays:
            vurl = "#".join("线路%d$%s" % (i + 1, u) for i, u in enumerate(plays))
        else:
            vurl = ""

        res = {"list": [{
            "vod_id": vid,
            "vod_name": name,
            "vod_pic": self._u(pic),
            "vod_play_from": "猪猪网" if vurl else "",
            "vod_play_url": vurl,
        }]}
        self._cache.set(key, res, 600)
        return res

    def searchContent(self, key, quick=False, pg="1"):
        key = str(key or "").strip()
        if not key:
            return {"list": []}
        ck = ("search", key, str(pg))
        hit = self._cache.get(ck)
        if hit is not None:
            return {"list": hit}
        url = self.site + "/?s=" + quote(key)
        items = self._items(self._get(url, ttl=300))
        if not items:
            items = self._items(self._get(url, ttl=300, force=True))
        if items:
            self._cache.set(ck, items, 300)
        return {"list": items}

    def playerContent(self, flag, ids, vipFlags=None):
        url = ids[0] if isinstance(ids, (list, tuple)) else ids
        url = str(url or "").strip()
        if "$" in url:
            url = url.split("$", 1)[1]
        if url.startswith("//"):
            url = "https:" + url
        elif not url.startswith("http"):
            url = self._u(url)
        header = dict(self.header)
        header["Accept"] = "*/*"
        header["Range"] = "bytes=0-"
        return {"parse": 0, "url": url, "header": header}