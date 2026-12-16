#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import base64
import gzip
import http.cookiejar
import json
import re
import ssl
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import zlib
from urllib.parse import quote, unquote

# ==================== 站点与网址常量：统一放最前面 ====================
WEBSITE_NAME = "四虎视频"
SITE_URL = "https://37cyx4.com"
JSON_BASE = "https://portal.instruno.com/public2/json"
PROXY_FALLBACK = "http://127.0.0.1:9978/proxy"
PLACEHOLDER_URL = "http://127.0.0.1"
USER_AGENT = (
    "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36"
)

CDN_DEFAULT = (
    "https://m3u8.41cdn.com",
    "https://m3u8.44cdn.com",
    "https://m3u8.46cdn.com",
    "https://m3u8.47cdn.com",
    "https://m3u8.48cdn.com",
    "https://m3u8.34cdn.com",
)
CDN_ACTOR = (
    "https://m3u8.73cdn.com",
    "https://m3u8.74cdn.com",
)
CDN_SELF = (
    "https://publices.ttjkbx.com",
)

JSON_HOME = "/category/1-1.json"
JSON_CATEGORY = "/category/%s-%d.json"
JSON_TOP = "/top/top.json"
JSON_VIDEO = "/video/%s.json"
SEARCH_API = SITE_URL + "/api/v2/search?keyword=%s&classid=0&page=%d"

try:
    from base.spider import Spider as SpiderBase
except ImportError:
    class SpiderBase(object):
        def getCache(self, key):
            return None

        def setCache(self, key, value):
            return "fail"

        def delCache(self, key):
            return "fail"


_AES_SBOX = (
    0x63, 0x7c, 0x77, 0x7b, 0xf2, 0x6b, 0x6f, 0xc5, 0x30, 0x01, 0x67, 0x2b, 0xfe, 0xd7, 0xab, 0x76,
    0xca, 0x82, 0xc9, 0x7d, 0xfa, 0x59, 0x47, 0xf0, 0xad, 0xd4, 0xa2, 0xaf, 0x9c, 0xa4, 0x72, 0xc0,
    0xb7, 0xfd, 0x93, 0x26, 0x36, 0x3f, 0xf7, 0xcc, 0x34, 0xa5, 0xe5, 0xf1, 0x71, 0xd8, 0x31, 0x15,
    0x04, 0xc7, 0x23, 0xc3, 0x18, 0x96, 0x05, 0x9a, 0x07, 0x12, 0x80, 0xe2, 0xeb, 0x27, 0xb2, 0x75,
    0x09, 0x83, 0x2c, 0x1a, 0x1b, 0x6e, 0x5a, 0xa0, 0x52, 0x3b, 0xd6, 0xb3, 0x29, 0xe3, 0x2f, 0x84,
    0x53, 0xd1, 0x00, 0xed, 0x20, 0xfc, 0xb1, 0x5b, 0x6a, 0xcb, 0xbe, 0x39, 0x4a, 0x4c, 0x58, 0xcf,
    0xd0, 0xef, 0xaa, 0xfb, 0x43, 0x4d, 0x33, 0x85, 0x45, 0xf9, 0x02, 0x7f, 0x50, 0x3c, 0x9f, 0xa8,
    0x51, 0xa3, 0x40, 0x8f, 0x92, 0x9d, 0x38, 0xf5, 0xbc, 0xb6, 0xda, 0x21, 0x10, 0xff, 0xf3, 0xd2,
    0xcd, 0x0c, 0x13, 0xec, 0x5f, 0x97, 0x44, 0x17, 0xc4, 0xa7, 0x7e, 0x3d, 0x64, 0x5d, 0x19, 0x73,
    0x60, 0x81, 0x4f, 0xdc, 0x22, 0x2a, 0x90, 0x88, 0x46, 0xee, 0xb8, 0x14, 0xde, 0x5e, 0x0b, 0xdb,
    0xe0, 0x32, 0x3a, 0x0a, 0x49, 0x06, 0x24, 0x5c, 0xc2, 0xd3, 0xac, 0x62, 0x91, 0x95, 0xe4, 0x79,
    0xe7, 0xc8, 0x37, 0x6d, 0x8d, 0xd5, 0x4e, 0xa9, 0x6c, 0x56, 0xf4, 0xea, 0x65, 0x7a, 0xae, 0x08,
    0xba, 0x78, 0x25, 0x2e, 0x1c, 0xa6, 0xb4, 0xc6, 0xe8, 0xdd, 0x74, 0x1f, 0x4b, 0xbd, 0x8b, 0x8a,
    0x70, 0x3e, 0xb5, 0x66, 0x48, 0x03, 0xf6, 0x0e, 0x61, 0x35, 0x57, 0xb9, 0x86, 0xc1, 0x1d, 0x9e,
    0xe1, 0xf8, 0x98, 0x11, 0x69, 0xd9, 0x8e, 0x94, 0x9b, 0x1e, 0x87, 0xe9, 0xce, 0x55, 0x28, 0xdf,
    0x8c, 0xa1, 0x89, 0x0d, 0xbf, 0xe6, 0x42, 0x68, 0x41, 0x99, 0x2d, 0x0f, 0xb0, 0x54, 0xbb, 0x16
)
_AES_INV_SBOX = [0] * 256
for _i, _v in enumerate(_AES_SBOX):
    _AES_INV_SBOX[_v] = _i
_AES_INV_SBOX = tuple(_AES_INV_SBOX)
_AES_RCON = (0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80, 0x1b, 0x36)


def _aes_xtime(a):
    return (((a << 1) ^ 0x1b) & 0xff) if (a & 0x80) else ((a << 1) & 0xff)


def _aes_gmul(a, b):
    p = 0
    while b:
        if b & 1:
            p ^= a
        a = _aes_xtime(a)
        b >>= 1
    return p


_AES_M09 = tuple(_aes_gmul(i, 0x09) for i in range(256))
_AES_M0B = tuple(_aes_gmul(i, 0x0b) for i in range(256))
_AES_M0D = tuple(_aes_gmul(i, 0x0d) for i in range(256))
_AES_M0E = tuple(_aes_gmul(i, 0x0e) for i in range(256))


def _aes_expand_key_256(key):
    nk, nr = 8, 14
    w = [list(key[4 * i:4 * i + 4]) for i in range(nk)]
    for i in range(nk, 4 * (nr + 1)):
        t = list(w[i - 1])
        if i % nk == 0:
            t = t[1:] + t[:1]
            t = [_AES_SBOX[x] for x in t]
            t[0] ^= _AES_RCON[(i // nk) - 1]
        elif i % nk == 4:
            t = [_AES_SBOX[x] for x in t]
        w.append([w[i - nk][j] ^ t[j] for j in range(4)])
    return [sum(w[4 * r:4 * r + 4], []) for r in range(nr + 1)], nr


def _aes_decrypt_block_256(blk, rk, nr):
    s = [blk[i] ^ rk[nr][i] for i in range(16)]
    for r in range(nr - 1, 0, -1):
        s = [s[0], s[13], s[10], s[7], s[4], s[1], s[14], s[11],
             s[8], s[5], s[2], s[15], s[12], s[9], s[6], s[3]]
        s = [_AES_INV_SBOX[b] for b in s]
        s = [a ^ b for a, b in zip(s, rk[r])]
        o = [0] * 16
        for c in range(4):
            a0, a1, a2, a3 = s[c * 4], s[c * 4 + 1], s[c * 4 + 2], s[c * 4 + 3]
            o[c * 4] = _AES_M0E[a0] ^ _AES_M0B[a1] ^ _AES_M0D[a2] ^ _AES_M09[a3]
            o[c * 4 + 1] = _AES_M09[a0] ^ _AES_M0E[a1] ^ _AES_M0B[a2] ^ _AES_M0D[a3]
            o[c * 4 + 2] = _AES_M0D[a0] ^ _AES_M09[a1] ^ _AES_M0E[a2] ^ _AES_M0B[a3]
            o[c * 4 + 3] = _AES_M0B[a0] ^ _AES_M0D[a1] ^ _AES_M09[a2] ^ _AES_M0E[a3]
        s = o
    s = [s[0], s[13], s[10], s[7], s[4], s[1], s[14], s[11],
         s[8], s[5], s[2], s[15], s[12], s[9], s[6], s[3]]
    s = [_AES_INV_SBOX[b] for b in s]
    return bytes(a ^ b for a, b in zip(s, rk[0]))


def _aes_encrypt_block_256(blk, rk, nr):
    s = [blk[i] ^ rk[0][i] for i in range(16)]
    for r in range(1, nr):
        s = [_AES_SBOX[x] for x in s]
        s = [s[0], s[5], s[10], s[15], s[4], s[9], s[14], s[3],
             s[8], s[13], s[2], s[7], s[12], s[1], s[6], s[11]]
        o = [0] * 16
        for c in range(4):
            a0, a1, a2, a3 = s[c * 4], s[c * 4 + 1], s[c * 4 + 2], s[c * 4 + 3]
            o[c * 4] = _aes_xtime(a0) ^ (_aes_xtime(a1) ^ a1) ^ a2 ^ a3
            o[c * 4 + 1] = a0 ^ _aes_xtime(a1) ^ (_aes_xtime(a2) ^ a2) ^ a3
            o[c * 4 + 2] = a0 ^ a1 ^ _aes_xtime(a2) ^ (_aes_xtime(a3) ^ a3)
            o[c * 4 + 3] = (_aes_xtime(a0) ^ a0) ^ a1 ^ a2 ^ _aes_xtime(a3)
        s = [a ^ b for a, b in zip(o, rk[r])]
    s = [_AES_SBOX[x] for x in s]
    s = [s[0], s[5], s[10], s[15], s[4], s[9], s[14], s[3],
         s[8], s[13], s[2], s[7], s[12], s[1], s[6], s[11]]
    return bytes(a ^ b for a, b in zip(s, rk[nr]))


class FastAes256Cbc(object):
    def __init__(self, key, iv):
        self.rk, self.nr = _aes_expand_key_256(key)
        self.iv = bytes(iv)

    def decrypt(self, data):
        out = bytearray()
        prev = self.iv
        for i in range(0, len(data) - 15, 16):
            blk = _aes_decrypt_block_256(data[i:i + 16], self.rk, self.nr)
            out += bytes(a ^ b for a, b in zip(blk, prev))
            prev = data[i:i + 16]
        if not out:
            return b""
        pad = out[-1]
        if 1 <= pad <= 16 and bytes(out[-pad:]) == bytes([pad]) * pad:
            del out[-pad:]
        return bytes(out)

    def encrypt(self, data):
        padn = 16 - (len(data) % 16)
        padded = data + bytes([padn]) * padn
        out = bytearray()
        prev = self.iv
        for i in range(0, len(padded), 16):
            chunk = bytes(a ^ b for a, b in zip(padded[i:i + 16], prev))
            enc_chunk = _aes_encrypt_block_256(chunk, self.rk, self.nr)
            out += enc_chunk
            prev = enc_chunk
        return bytes(out)


def format_remarks(meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    return clean_meta if clean_meta else "超清"


def b64u_dec(s):
    s = str(s or "").replace("-", "+").replace("_", "/")
    s += "=" * ((-len(s)) % 4)
    return base64.b64decode(s)


def b64u_enc(b):
    return base64.b64encode(b).decode("utf-8").replace("+", "-").replace("/", "_").rstrip("=")


class Spider(SpiderBase):
    def __init__(self):
        super(Spider, self).__init__()
        self.siteUrl = SITE_URL
        self.jsonBase = JSON_BASE
        self._ua = USER_AGENT
        self.siteKey = ""
        self.cipher = FastAes256Cbc(
            b"22946bc50fd63164b79df55070a85a92",
            b"kaixin1234567890"
        )
        self.ctx = ssl.create_default_context()
        self.ctx.check_hostname = False
        self.ctx.verify_mode = ssl.CERT_NONE

        self.cj = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(self.cj),
            urllib.request.HTTPSHandler(context=self.ctx)
        )

        self._cache = {}
        self._pic_cache = {}

        # ==================== CDN 健康体系 ====================
        self._cdn_health = {}          # cdn_base -> (ok, latency, ts)
        self._cdn_health_lock = threading.Lock()
        self._cdn_health_ttl = 300
        self._cdn_probe = True
        self._cdn_probe_timeout = 1.5
        self._cdn_lines_max = 4

        # ==================== 详情 vod 缓存 ====================
        self._detail_vod_cache = {}
        self._detail_vod_lock = threading.Lock()
        self._detail_cache_ttl = 300

        self.cdn_default = list(CDN_DEFAULT)
        self.cdn_actor = list(CDN_ACTOR)
        self.cdn_self = list(CDN_SELF)

        self.static_classes = [
            {"type_id": "1", "type_name": "国产"},
            {"type_id": "4", "type_name": "自拍视频"},
            {"type_id": "5", "type_name": "淫妻作乐"},
            {"type_id": "6", "type_name": "开放青年"},
            {"type_id": "8", "type_name": "网红主播"},
            {"type_id": "9", "type_name": "手机视频"},
            {"type_id": "28", "type_name": "女优"},
            {"type_id": "37", "type_name": "电影"},
            {"type_id": "38", "type_name": "经典三级"},
            {"type_id": "39", "type_name": "动漫卡通"},
            {"type_id": "40", "type_name": "无码中字"},
            {"type_id": "47", "type_name": "欧美系列"},
            {"type_id": "64", "type_name": "国产传媒"},
            {"type_id": "119", "type_name": "JVID专区"},
            {"type_id": "139", "type_name": "SWAG专区"},
            {"type_id": "157", "type_name": "AI 换脸"},
            {"type_id": "158", "type_name": "AI 黄剧"},
            {"type_id": "day", "type_name": "日排行榜"},
            {"type_id": "week", "type_name": "周排行榜"},
            {"type_id": "moon", "type_name": "月排行榜"}
        ]

    def init(self, extend=""):
        self.siteKey = str(self.__dict__.get("siteKey") or "")
        if not extend:
            return True
        e = None
        if isinstance(extend, dict):
            e = extend
        else:
            try:
                e = json.loads(extend)
            except Exception:
                e = None
        if isinstance(e, dict):
            if not self.siteKey:
                self.siteKey = str(e.get("siteKey") or e.get("site_id") or "")
            self._apply_options(e)
        return True

    def _apply_options(self, e):
        try:
            self._cdn_probe = bool(e.get("cdn_probe", self._cdn_probe))
        except Exception:
            pass
        try:
            self._cdn_probe_timeout = float(
                e.get("cdn_probe_timeout", self._cdn_probe_timeout)
            )
        except Exception:
            pass
        try:
            self._cdn_lines_max = max(
                1, int(e.get("cdn_lines_max", self._cdn_lines_max))
            )
        except Exception:
            pass
        try:
            self._detail_cache_ttl = int(
                e.get("detail_cache_ttl", self._detail_cache_ttl)
            )
        except Exception:
            pass
        if e.get("warm_up_cdn"):
            self._warm_up_cdn_async()

    def getName(self):
        return WEBSITE_NAME

    def isVideoFormat(self, url):
        return True

    def isTextFormat(self, url):
        return False

    def manualVideoCheck(self):
        return False

    def destroy(self):
        self._cache.clear()
        self._pic_cache.clear()
        with self._cdn_health_lock:
            self._cdn_health.clear()
        with self._detail_vod_lock:
            self._detail_vod_cache.clear()

    # ==================== 网络请求 ====================
    def _fetch(self, url, timeout=4, retries=2, use_opener=True, extra_headers=None):
        headers = {
            "User-Agent": self._ua,
            "Referer": self.siteUrl + "/",
            "Accept": "*/*",
            "Accept-Encoding": "gzip, deflate",
            "Connection": "keep-alive"
        }
        if extra_headers:
            headers.update(extra_headers)
        opener = self.opener if use_opener else None
        for attempt in range(max(1, retries)):
            try:
                req = urllib.request.Request(url, headers=headers)
                if opener:
                    resp = opener.open(req, timeout=timeout)
                else:
                    resp = urllib.request.urlopen(
                        req, timeout=timeout, context=self.ctx
                    )
                with resp:
                    raw = resp.read()
                    enc = getattr(resp, "headers", {}).get(
                        "Content-Encoding", ""
                    )
                    if raw.startswith(b"\x1f\x8b") or enc == "gzip":
                        raw = gzip.decompress(raw)
                    elif enc == "deflate":
                        try:
                            raw = zlib.decompress(raw)
                        except Exception:
                            raw = zlib.decompress(raw, -zlib.MAX_WBITS)
                    return raw.decode("utf-8", errors="replace")
            except Exception:
                if attempt < retries - 1:
                    continue
        return ""

    def _aes_dec_json(self, b64_text):
        try:
            raw = b64u_dec(b64_text)
            plain_bytes = self.cipher.decrypt(raw)
            return json.loads(plain_bytes.decode("utf-8", errors="replace"))
        except Exception:
            return {}

    def _aes_enc_b64u(self, text):
        try:
            raw = text.encode("utf-8")
            ct = self.cipher.encrypt(raw)
            return b64u_enc(ct)
        except Exception:
            return ""

    def _json_api(self, path, timeout=4, retries=2):
        if path in self._cache:
            return self._cache[path]
        txt = self._fetch(
            self.jsonBase + path, timeout=timeout, retries=retries
        )
        if not txt:
            return {}
        try:
            d = json.loads(txt)
            if isinstance(d, dict) and "data" in d:
                d = self._aes_dec_json(d["data"])
            self._cache[path] = d
            return d
        except Exception:
            return {}

    def _json_api_fast(self, path, timeout=2):
        txt = self._fetch(
            self.jsonBase + path, timeout=timeout, retries=1,
            use_opener=False
        )
        if not txt:
            return {}
        try:
            d = json.loads(txt)
            if isinstance(d, dict) and "data" in d:
                d = self._aes_dec_json(d["data"])
            return d if isinstance(d, dict) else {}
        except Exception:
            return {}

    # ==================== CDN 健康体系 ====================
    def _cdn_health_get(self, cdn):
        with self._cdn_health_lock:
            return self._cdn_health.get(cdn)

    def _cdn_health_set(self, cdn, ok, latency):
        with self._cdn_health_lock:
            self._cdn_health[cdn] = (ok, latency, time.time())
            if len(self._cdn_health) > 64:
                now = time.time()
                expired = [
                    k for k, v in self._cdn_health.items()
                    if now - v[2] > self._cdn_health_ttl
                ]
                for k in expired:
                    self._cdn_health.pop(k, None)

    def _all_cdns(self):
        seen = set()
        out = []
        for group in (self.cdn_default, self.cdn_actor, self.cdn_self):
            for c in group:
                if c not in seen:
                    seen.add(c)
                    out.append(c)
        return out

    def _sort_cdns(self, cdns):
        now = time.time()

        def key(cdn):
            h = self._cdn_health_get(cdn)
            if not h:
                return (2, 0.0)
            ok, latency, ts = h
            if now - ts > self._cdn_health_ttl:
                return (2, 0.0)
            if ok:
                return (0, latency)
            return (1, 0.0)

        return sorted(cdns, key=key)

    def _probe_url(self, url):
        """探测 URL：仅 200/206 视为健康，返回 (ok, latency)。"""
        t0 = time.time()
        try:
            req = urllib.request.Request(url, headers={
                "User-Agent": self._ua,
                "Range": "bytes=0-1023"
            })
            with urllib.request.urlopen(
                req, timeout=self._cdn_probe_timeout, context=self.ctx
            ) as resp:
                code = resp.getcode()
                resp.read(1024)
            return (code in (200, 206)), time.time() - t0
        except Exception:
            return False, 0.0

    def _probe_cdn_for_path(self, cdn, m3u8_path):
        if m3u8_path.startswith("http"):
            url = m3u8_path
        else:
            url = cdn + m3u8_path
        ok, latency = self._probe_url(url)
        self._cdn_health_set(cdn, ok, latency)

    def _probe_cdns_async(self, cdns, m3u8_path):
        if not self._cdn_probe or not cdns:
            return

        def worker():
            for cdn in cdns:
                try:
                    self._probe_cdn_for_path(cdn, m3u8_path)
                except Exception:
                    pass

        t = threading.Thread(target=worker)
        t.daemon = True
        t.start()

    def _warm_up_cdn_async(self):
        def worker():
            for cdn in self._all_cdns():
                try:
                    ok, latency = self._probe_url(cdn + "/")
                    self._cdn_health_set(cdn, ok, latency)
                except Exception:
                    pass

        t = threading.Thread(target=worker)
        t.daemon = True
        t.start()

    def _swap_cdn(self, url):
        """若 m3u8 URL 的 CDN 已知不健康，换成同组健康 CDN。"""
        if not url or not url.startswith("http"):
            return url
        try:
            p = urllib.parse.urlsplit(url)
            host = p.netloc.lower()
            default_hosts = {}
            for c in self.cdn_default:
                default_hosts[urllib.parse.urlsplit(c).netloc.lower()] = c
            if host not in default_hosts:
                return url
            current = default_hosts[host]
            h = self._cdn_health_get(current)
            if not h:
                return url
            ok, latency, ts = h
            if ok and time.time() - ts <= self._cdn_health_ttl:
                return url
            for alt in self._sort_cdns(self.cdn_default):
                if alt == current:
                    continue
                ah = self._cdn_health_get(alt)
                if ah and ah[0] and time.time() - ah[2] <= self._cdn_health_ttl:
                    ap = urllib.parse.urlsplit(alt)
                    return urllib.parse.urlunsplit(
                        (ap.scheme, ap.netloc, p.path, p.query, "")
                    )
        except Exception:
            pass
        return url

    # ==================== 详情 vod 缓存 ====================
    def _detail_vod_get(self, vid):
        if self._detail_cache_ttl <= 0:
            return None
        now = time.time()
        with self._detail_vod_lock:
            item = self._detail_vod_cache.get(vid)
            if not item:
                return None
            ts, vod = item
            if now - ts > self._detail_cache_ttl:
                self._detail_vod_cache.pop(vid, None)
                return None
            return vod

    def _detail_vod_set(self, vid, vod):
        if self._detail_cache_ttl <= 0:
            return
        with self._detail_vod_lock:
            self._detail_vod_cache[vid] = (time.time(), vod)
            if len(self._detail_vod_cache) > 256:
                items = sorted(
                    self._detail_vod_cache.items(),
                    key=lambda kv: kv[1][0]
                )
                for k, _v in items[:len(items) // 2]:
                    self._detail_vod_cache.pop(k, None)

    # ==================== 其它工具 ====================
    def _get_proxy_url(self):
        try:
            from com.github.catvod import Proxy as JProxy
            return JProxy.getUrl(True)
        except Exception:
            return PROXY_FALLBACK

    def _sk(self):
        sk = str(self.__dict__.get("siteKey") or self.siteKey or "")
        return ("&siteKey=" + quote(sk)) if sk else ""

    def _clean_str(self, s):
        s = str(s or "")
        s = re.sub(r"[\x00-\x1f\x7f]", "", s)
        s = re.sub(r"[$#]", " ", s)
        return re.sub(r"\s+", " ", s).strip()

    def _pic(self, url):
        u = str(url or "").strip()
        if not u:
            return ""
        if u.startswith("data:"):
            return u
        if not re.search(r"(?i)\.txt(\?|$)", u):
            return u
        tok = b64u_enc(u.encode("utf-8"))
        return "%s?do=py&type=pic&url=%s%s" % (
            self._get_proxy_url(), tok, self._sk()
        )

    def _pic_by_id(self, vid):
        k = str(vid)
        if k in self._pic_cache:
            return self._pic_cache[k]
        for path, data in self._cache.items():
            if not path.startswith("/category/"):
                continue
            if not isinstance(data, dict):
                continue
            for it in (data.get("data") or []):
                if str(it.get("id")) == k:
                    return str(it.get("titlepic") or "")
        return ""

    def _pick_pic(self, it):
        pic = str(it.get("titlepic") or "").strip()
        if pic:
            return pic
        return self._pic_by_id(it.get("id"))

    def _fill_pics(self, items, cap=20, budget=3.0):
        """并发补齐缺失的 titlepic，最多 6 线程、总预算 3 秒。"""
        if not items:
            return items
        pending = []
        for it in items:
            if not isinstance(it, dict):
                continue
            if str(it.get("titlepic") or "").strip():
                continue
            vid = str(it.get("id") or "")
            if not vid:
                continue
            cached = self._pic_by_id(vid)
            if cached:
                it["titlepic"] = cached
            elif len(pending) < cap:
                pending.append((it, vid))
        if not pending:
            return items

        deadline = time.time() + budget
        lock = threading.Lock()
        sem = threading.Semaphore(6)
        threads = []

        def worker(it, vid):
            with sem:
                try:
                    d = self._json_api_fast(JSON_VIDEO % vid) or {}
                    tp = str(d.get("titlepic") or "").strip()
                    if tp:
                        with lock:
                            it["titlepic"] = tp
                            self._pic_cache[str(vid)] = tp
                except Exception:
                    pass

        for it, vid in pending:
            if time.time() > deadline:
                break
            t = threading.Thread(target=worker, args=(it, vid))
            t.daemon = True
            t.start()
            threads.append(t)

        for t in threads:
            remain = deadline - time.time()
            if remain <= 0:
                break
            t.join(timeout=remain)
        return items

    def _vod(self, it):
        vid = str(it.get("id") or "")
        if not vid:
            return None
        ts = 0
        try:
            ts = int(str(it.get("newstime") or 0).strip())
        except Exception:
            ts = 0
        year = time.strftime("%Y", time.localtime(ts)) if ts else ""
        cname = self._clean_str(it.get("classname") or "")
        return {
            "vod_id": vid,
            "vod_name": self._clean_str(it.get("title")),
            "vod_pic": self._pic(self._pick_pic(it)),
            "vod_year": year,
            "vod_area": cname,
            "vod_remarks": format_remarks(cname),
            "style": {"type": "rect", "ratio": 1.78}
        }

    def _vods(self, arr):
        out = []
        seen = set()
        for it in (arr or []):
            v = self._vod(it)
            if v and v["vod_id"] not in seen:
                seen.add(v["vod_id"])
                out.append(v)
        return out

    # ==================== 首页 / 分类 / 搜索 ====================
    def homeContent(self, filter):
        result = {"class": list(self.static_classes)}
        if filter:
            result["filters"] = {}
        return result

    def homeVideoContent(self):
        try:
            o = self._json_api(JSON_HOME) or {}
            arr = (o.get("data") or [])[:20]
            return {"list": self._vods(arr)}
        except Exception:
            return {"list": []}

    def categoryContent(self, tid, pg, filter, extend):
        slug = str(tid or "").strip()
        try:
            page_num = max(1, int(str(pg or 1).strip()))
        except Exception:
            page_num = 1

        try:
            if slug in ("day", "week", "moon"):
                o = self._json_api(JSON_TOP) or {}
                arr = o.get(slug) or []
                self._fill_pics(arr, cap=20, budget=2.5)
                lst = self._vods(arr)
                return {
                    "list": lst,
                    "page": 1,
                    "pagecount": 1,
                    "limit": len(lst),
                    "total": len(lst)
                }

            o = self._json_api(JSON_CATEGORY % (slug, page_num)) or {}
            arr = o.get("data") or []
            lst = self._vods(arr)

            last_page = 1
            try:
                last_page = int(str(o.get("last_page") or 1).strip())
            except Exception:
                last_page = 1

            total_items = 0
            try:
                total_items = int(str(o.get("total") or len(lst)).strip())
            except Exception:
                total_items = len(lst)

            per_page = 20
            try:
                per_page = int(
                    str(o.get("per_page") or len(lst) or 20).strip()
                )
            except Exception:
                per_page = 20

            return {
                "list": lst,
                "page": int(page_num),
                "pagecount": max(last_page, 1),
                "limit": per_page,
                "total": total_items
            }
        except Exception:
            return {
                "list": [],
                "page": int(page_num),
                "pagecount": int(page_num),
                "limit": 20,
                "total": 0
            }

    def searchContent(self, key, quick, pg="1"):
        clean_key = str(key or "").strip()
        if not clean_key:
            return {"list": [], "page": 1, "pagecount": 1,
                    "limit": 20, "total": 0}

        try:
            page_num = max(1, int(str(pg or 1).strip()))
        except Exception:
            page_num = 1

        try:
            enc = self._aes_enc_b64u(clean_key)
            if not enc:
                return {
                    "list": [],
                    "page": int(page_num),
                    "pagecount": int(page_num),
                    "limit": 20,
                    "total": 0
                }

            url = SEARCH_API % (enc, page_num)
            txt = self._fetch(url, timeout=4)
            d = json.loads(txt) if txt else {}
            if not isinstance(d, dict) or d.get("status") != 1:
                return {
                    "list": [],
                    "page": int(page_num),
                    "pagecount": int(page_num),
                    "limit": 20,
                    "total": 0
                }

            o = self._aes_dec_json(d.get("data") or "")
            arr = (o or {}).get("data") or []
            self._fill_pics(arr, cap=20, budget=2.5)
            lst = self._vods(arr)

            last_page = page_num + 1 if len(lst) >= 20 else page_num
            return {
                "list": lst,
                "page": int(page_num),
                "pagecount": int(last_page),
                "limit": 20,
                "total": int(page_num * len(lst) + 100) if lst else 0
            }
        except Exception:
            return {
                "list": [],
                "page": int(page_num),
                "pagecount": int(page_num),
                "limit": 20,
                "total": 0
            }

    # ==================== 详情（重点优化） ====================
    def detailContent(self, ids):
        raw_id = ""
        if isinstance(ids, (list, tuple)) and ids:
            raw_id = str(ids[0]).strip("\"' ")
        elif isinstance(ids, str):
            s = ids.strip()
            if s.startswith("["):
                try:
                    raw_id = str(json.loads(s)[0]).strip("\"' ")
                except Exception:
                    raw_id = s.split(",")[0].strip("[]\"' ")
            else:
                raw_id = s.split(",")[0].strip("\"' ")
        else:
            raw_id = str(ids).split(",")[0].strip("\"' ")

        if not raw_id:
            return {"list": []}

        # ① 详情 vod 缓存命中：零请求、零构造
        cached_vod = self._detail_vod_get(raw_id)
        if cached_vod is not None:
            return {"list": [dict(cached_vod)]}

        try:
            # ② 详情 JSON 用更短超时 + 1 次重试，快速失败
            o = self._json_api(JSON_VIDEO % raw_id, timeout=3, retries=1)
            if not isinstance(o, dict):
                return {"list": []}

            crumb = ""
            try:
                bcs = o.get("breadcrumb") or []
                if bcs and isinstance(bcs[0], dict):
                    crumb = str(bcs[0].get("title") or "")
            except Exception:
                crumb = ""

            if crumb == "self":
                cdns = self.cdn_self
            elif crumb == "actor":
                cdns = self.cdn_actor
            else:
                cdns = self.cdn_default

            m3u8 = str(o.get("m3u8") or "").strip()
            mp4 = str(o.get("mp4") or "").strip()

            froms = []
            urls = []

            if mp4:
                froms.append(WEBSITE_NAME + "专线MP4")
                urls.append("正片$" + mp4)

            if m3u8:
                if m3u8.startswith("http"):
                    candidates = [m3u8]
                else:
                    # ③ 按健康度排序，取前 N 条作为线路
                    sorted_cdns = self._sort_cdns(cdns)
                    candidates = [
                        c + m3u8
                        for c in sorted_cdns[: max(1, self._cdn_lines_max)]
                    ]
                    # ④ 后台探测当前组所有 CDN，为下次进入准备
                    self._probe_cdns_async(cdns, m3u8)

                for i, url in enumerate(candidates):
                    label = (
                        "线路%d" % (i + 1) if len(candidates) > 1 else "专线"
                    )
                    if ".m3u8" not in url.lower():
                        sep = "&" if "?" in url else "?"
                        url = url + sep + "format=.m3u8"
                    froms.append(WEBSITE_NAME + label)
                    urls.append("正片$" + url)

            if not froms:
                froms.append(WEBSITE_NAME + "专线")
                urls.append("暂无片源$" + PLACEHOLDER_URL)

            ts = 0
            try:
                ts = int(str(o.get("newstime") or 0).strip())
            except Exception:
                ts = 0
            year = time.strftime("%Y", time.localtime(ts)) if ts else ""
            catn = self._clean_str(o.get("category_name") or "")
            kws = self._clean_str(o.get("keyboard") or "").replace(",", " / ")

            desc_parts = []
            if catn:
                desc_parts.append("分类: " + catn)
            if kws:
                desc_parts.append("标签: " + kws)

            for key in ("description", "content", "intro", "blurb",
                        "summary", "des"):
                val = o.get(key)
                if val:
                    val = self._clean_str(val)
                    if val and val not in desc_parts:
                        desc_parts.append(val)

            full_content = "\n".join(desc_parts) if desc_parts else "暂无简介"
            pic_url = self._pic(o.get("titlepic") or "")

            vod = {
                "vod_id": raw_id,
                "vod_name": self._clean_str(o.get("title")),
                "vod_pic": pic_url,
                "vod_bg": pic_url,
                "vod_background": pic_url,
                "vod_banner": pic_url,
                "vod_year": year,
                "vod_area": catn,
                "vod_remarks": format_remarks(catn),
                "vod_actor": "",
                "vod_director": "",
                "vod_content": full_content,
                "vod_play_from": "$$$".join(froms),
                "vod_play_url": "$$$".join(urls)
            }
            self._detail_vod_set(raw_id, vod)
            return {"list": [dict(vod)]}
        except Exception:
            return {"list": []}

    # ==================== 播放（重点优化） ====================
    def playerContent(self, flag, id, vipFlags):
        raw_val = str(id or "").strip()
        seg = raw_val.split("#")[0]
        cand = seg.rsplit("$", 1)[-1] if "$" in seg else seg

        headers = {
            "User-Agent": self._ua,
            "Referer": self.siteUrl + "/"
        }

        if cand.startswith("http"):
            if ".m3u8" in cand.lower():
                # ⑤ 若当前 CDN 已知不健康，自动换同组健康 CDN
                cand = self._swap_cdn(cand)
                sep = "&" if "?" in cand else "?"
                cand = cand + sep + "format=.m3u8"
            return {
                "parse": 0,
                "playUrl": "",
                "url": cand,
                "header": headers
            }

        return {
            "parse": 1,
            "playUrl": "",
            "url": self.siteUrl + "/",
            "header": headers
        }

    # ==================== 本地代理 ====================
    def localProxy(self, param):
        try:
            typ = str((param or {}).get("type") or "")
            u = str((param or {}).get("url") or "")
            if u:
                try:
                    u = b64u_dec(u).decode("utf-8", "replace")
                except Exception:
                    u = unquote(u)

            if typ == "pic" and u:
                if not re.match(r"^https?://", u, re.I):
                    return [400, "text/plain; charset=utf-8", "Bad Request"]

                headers = {
                    "User-Agent": self._ua,
                    "Referer": self.siteUrl + "/",
                    "Accept": "*/*"
                }
                req = urllib.request.Request(u, headers=headers)
                with self.opener.open(req, timeout=4) as resp:
                    raw = resp.read()
                    enc = getattr(resp, "headers", {}).get(
                        "Content-Encoding", ""
                    )
                    if raw.startswith(b"\x1f\x8b") or enc == "gzip":
                        raw = gzip.decompress(raw)
                    txt = raw.decode("utf-8", "replace").strip()
                    m = re.match(
                        r"data:image/([A-Za-z0-9+.-]+);base64,(.*)",
                        txt, re.S
                    )
                    if m:
                        try:
                            img_data = base64.b64decode(
                                re.sub(r"\s+", "", m.group(2))
                            )
                            mime_sub = m.group(1).lower()
                            if mime_sub in ("jpg", "jpeg"):
                                mime = "image/jpeg"
                            else:
                                mime = "image/" + mime_sub
                            return [200, mime, img_data]
                        except Exception:
                            pass
                    return [200, "image/jpeg", raw]
        except Exception:
            pass
        return [404, "text/plain; charset=utf-8", "Not Found"]

    def action(self, action):
        return {"msg": "ok"}

    def liveContent(self):
        return ""