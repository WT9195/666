# -*- coding: utf-8 -*-

import base64
import hashlib
import json
import random
import re
import string
import time
import uuid
from urllib.parse import parse_qsl, quote, unquote, urlencode, urljoin

# ==================== 站点与网址常量 ====================
WEBSITE_NAME = "91社区"
DEFAULT_HOST = "https://a1b2c3.opf1x78l.work"
HOST_TEMPLATE = "https://%s.opf1x78l.work"
DEFAULT_PIC_DOMAIN = "https://972pb3r10qxz.dfgwsx.com/"
LOCAL_PROXY_FALLBACK = "http://127.0.0.1:9978/proxy?"

API_LOGIN_PATH = "/api/user/traveler/%s/login"
API_VIDEO_QUERY = "/api/video/queryVideos?pageSize=20&page=%d&classifyId=%s"
API_VIDEO_HOME = "/api/video/queryVideos?pageSize=20&page=1&classifyId=2"
API_VIDEO_DETAIL = "/api/video/getVideoById?videoId=%s"
API_SEARCH = "/api/search/keyWordVideo?searchWord=%s&pageSize=20&page=%d"
API_M3U8 = "/api/m3u8/decode/by/id?videoId=%s"

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        def getCache(self, key): return None
        def setCache(self, key, value): return "fail"
        def delCache(self, key): return "fail"
        def getProxyUrl(self, params=None, flag=False): return ""
        def fetch(self, url, headers=None): return None
        def post(self, url, data=None, headers=None): return None


# ==================== AES ====================
_SBOX = (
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
_SBOX_INV = [0] * 256
for _i in range(256):
    _SBOX_INV[_SBOX[_i]] = _i
_SBOX_INV = tuple(_SBOX_INV)
_RCON = (0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80, 0x1b, 0x36)


def _xtime(b):
    return ((b << 1) ^ 0x11b) & 0xff if b & 0x80 else (b << 1) & 0xff


def _gf_mul(a, b):
    r = 0
    while b:
        if b & 1: r ^= a
        a = _xtime(a); b >>= 1
    return r & 0xff


def _sub_bytes(st, sbox):
    for i in range(16): st[i] = sbox[st[i]]


def _shift_rows(st):
    st[1], st[5], st[9], st[13] = st[5], st[9], st[13], st[1]
    st[2], st[6], st[10], st[14] = st[10], st[14], st[2], st[6]
    st[3], st[7], st[11], st[15] = st[15], st[3], st[7], st[11]


def _inv_shift_rows(st):
    st[1], st[5], st[9], st[13] = st[13], st[1], st[5], st[9]
    st[2], st[6], st[10], st[14] = st[10], st[14], st[2], st[6]
    st[3], st[7], st[11], st[15] = st[7], st[11], st[15], st[3]


def _mix_cols(st):
    for c in range(0, 16, 4):
        a0, a1, a2, a3 = st[c], st[c+1], st[c+2], st[c+3]
        st[c]   = _gf_mul(a0,2) ^ _gf_mul(a1,3) ^ a2 ^ a3
        st[c+1] = a0 ^ _gf_mul(a1,2) ^ _gf_mul(a2,3) ^ a3
        st[c+2] = a0 ^ a1 ^ _gf_mul(a2,2) ^ _gf_mul(a3,3)
        st[c+3] = _gf_mul(a0,3) ^ a1 ^ a2 ^ _gf_mul(a3,2)


def _inv_mix_cols(st):
    for c in range(0, 16, 4):
        a0, a1, a2, a3 = st[c], st[c+1], st[c+2], st[c+3]
        st[c]   = _gf_mul(a0,14) ^ _gf_mul(a1,11) ^ _gf_mul(a2,13) ^ _gf_mul(a3,9)
        st[c+1] = _gf_mul(a0,9)  ^ _gf_mul(a1,14) ^ _gf_mul(a2,11) ^ _gf_mul(a3,13)
        st[c+2] = _gf_mul(a0,13) ^ _gf_mul(a1,9)  ^ _gf_mul(a2,14) ^ _gf_mul(a3,11)
        st[c+3] = _gf_mul(a0,11) ^ _gf_mul(a1,13) ^ _gf_mul(a2,9)  ^ _gf_mul(a3,14)


def _key_expand(key):
    nk = 4
    w = [list(key[i*4:(i+1)*4]) for i in range(nk)]
    for i in range(nk, 44):
        t = list(w[i-1])
        if i % nk == 0:
            t = t[1:] + t[:1]
            t = [_SBOX[b] for b in t]
            t[0] ^= _RCON[i//nk - 1]
        w.append([w[i-nk][j] ^ t[j] for j in range(4)])
    return w


def _add_round_key(st, w, rnd):
    base = 4 * rnd
    for i in range(16): st[i] ^= w[base + i//4][i%4]


def _encrypt_block(block, w):
    st = list(block); _add_round_key(st, w, 0)
    for rnd in range(1, 10):
        _sub_bytes(st, _SBOX); _shift_rows(st); _mix_cols(st); _add_round_key(st, w, rnd)
    _sub_bytes(st, _SBOX); _shift_rows(st); _add_round_key(st, w, 10)
    return st


def _decrypt_block(block, w):
    st = list(block); _add_round_key(st, w, 10)
    _inv_shift_rows(st); _sub_bytes(st, _SBOX_INV)
    for rnd in range(9, 0, -1):
        _add_round_key(st, w, rnd); _inv_mix_cols(st); _inv_shift_rows(st); _sub_bytes(st, _SBOX_INV)
    _add_round_key(st, w, 0)
    return st


def _aes_ecb_encrypt(plain, key):
    w = _key_expand(key)
    padded = plain + bytes([16 - len(plain)%16]) * (16 - len(plain)%16)
    out = b""
    for i in range(0, len(padded), 16):
        out += bytes(_encrypt_block(padded[i:i+16], w))
    return out


def _aes_ecb_decrypt(data, key):
    w = _key_expand(key); out = bytearray()
    for i in range(0, len(data), 16):
        out += bytes(_decrypt_block(data[i:i+16], w))
    padn = out[-1] if out else 0
    if 0 < padn <= 16: out = out[:-padn]
    return bytes(out)


def _aes_cbc_decrypt(data, key, iv):
    w = _key_expand(key); prev = list(iv); out = bytearray()
    for i in range(0, len(data), 16):
        blk = data[i:i+16]
        dec = _decrypt_block(blk, w)
        out += bytes([dec[j] ^ prev[j] for j in range(16)])
        prev = list(blk)
    padn = out[-1] if out else 0
    if 0 < padn <= 16: out = out[:-padn]
    return bytes(out)


PIC_KEY = b"2020-zq3-888"
PIC_HEAD = 100
PIC_CACHE_MAX = 8 * 1024 * 1024
IMG_MAGIC = (
    (b"\xff\xd8\xff", "image/jpeg"),
    (b"RIFF", "image/webp"),
    (b"\x89PNG\r\n\x1a\n", "image/png"),
    (b"GIF8", "image/gif")
)


def _xor_pic(data):
    n = len(data)
    if not n: return b""
    m = min(PIC_HEAD, n); out = bytearray(data)
    for i in range(m): out[i] ^= PIC_KEY[i % len(PIC_KEY)]
    return bytes(out)


def _xor_pic_full(data):
    n = len(data)
    if not n: return b""
    k = (PIC_KEY * (n // len(PIC_KEY) + 1))[:n]
    return (int.from_bytes(data, "big") ^ int.from_bytes(k, "big")).to_bytes(n, "big")


def _img_type(data):
    for magic, ctype in IMG_MAGIC:
        if data.startswith(magic): return ctype
    return ""


def format_remarks(meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    return clean_meta if clean_meta else "超清"


STATIC_CLASSES = [
    {"type_id": "2", "type_name": "精选推荐"},
    {"type_id": "3", "type_name": "吃瓜爆料"},
    {"type_id": "4", "type_name": "网红流出"},
    {"type_id": "5", "type_name": "黑料合集"},
    {"type_id": "6", "type_name": "热搜追踪"},
    {"type_id": "7", "type_name": "明星八卦"},
    {"type_id": "8", "type_name": "素人自拍"},
    {"type_id": "9", "type_name": "反差专区"}
]


class Spider(BaseSpider):
    def __init__(self):
        super(Spider, self).__init__()
        self.play_from = WEBSITE_NAME + "专线"
        self.extend = ""
        self.host = DEFAULT_HOST
        self.ua = (
            "Mozilla/5.0 (Linux; Android 14; 22127RK46C Build/TP1A.220624.014; wv) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/120.0.0.0 "
            "Mobile Safari/537.36/SuiRui/twitter/ver=3.1.1"
        )
        self.device_id = uuid.uuid4().hex
        self.token = None
        self._domain = None
        self._auth_domain = None
        self._classes_cache = None
        self._pic_cache = {}
        self._pic_size = 0
        self._play_vid = ""

    def getName(self):
        return WEBSITE_NAME

    def getDependence(self):
        return []

    def init(self, extend=""):
        self.extend = extend or ""
        sub = "".join(random.choice(string.ascii_lowercase + string.digits)
                      for _ in range(random.randint(5, 8)))
        self.host = HOST_TEMPLATE % sub
        self.device_id = uuid.uuid4().hex
        self.token = None
        self._domain = None
        self._auth_domain = None
        self._classes_cache = None
        self._pic_cache = {}
        self._pic_size = 0
        self._play_vid = ""

    @staticmethod
    def _b64d(s): return base64.b64decode(s)

    @staticmethod
    def _b64e(b): return base64.b64encode(b).decode()

    # ==================== URL 编解码 ====================
    @staticmethod
    def _encode_u(u):
        return base64.urlsafe_b64encode(str(u).encode("utf-8")).decode("ascii").rstrip("=")

    @staticmethod
    def _decode_u(s):
        s = str(s or "")
        if not s:
            return ""
        pad = (-len(s)) % 4
        if pad:
            s += "=" * pad
        try:
            return base64.urlsafe_b64decode(s.encode("ascii")).decode("utf-8")
        except Exception:
            try:
                return unquote(s)
            except Exception:
                return ""

    def _login_key(self, epoch):
        path = format(epoch, "x")[:8] + uuid.uuid4().hex[:16]
        off = epoch % 8
        return path, path[off:16 + off][::-1]

    def _ensure_token(self):
        if self.token: return
        epoch = int(time.time())
        path, ek = self._login_key(epoch)
        req = json.dumps({"deviceId": self.device_id, "tt": "a"}, separators=(",", ":"))
        enc = self._b64e(_aes_ecb_encrypt(req.encode(), ek.encode()))
        h = self._headers()
        h["Content-Type"] = "application/json"
        h["Accept"] = "application/json"
        try:
            r = self.post(self.host + API_LOGIN_PATH % path,
                          data=json.dumps({"encStr": enc}, separators=(",", ":")),
                          headers=h)
            txt = getattr(r, "text", "") or ""
            j = json.loads(txt)
            if j.get("code") == 200 and j.get("data"):
                plain = _aes_ecb_decrypt(self._b64d(j["data"]), ek.encode())
                ui = json.loads(plain.decode("utf-8", "ignore"))
                self.token = ui.get("token")
        except Exception:
            self.token = None

    def _headers(self, with_aut=True):
        t = str(int(time.time() * 1000))
        s = hashlib.md5(t[3:8].encode()).hexdigest()
        h = {"User-Agent": self.ua,
             "Accept": "application/json, text/plain, */*",
             "deviceId": self.device_id, "t": t, "s": s}
        if with_aut and self.token:
            h["aut"] = self.token
        return h

    def _req(self, path):
        if not self.token:
            self._ensure_token()
        h = self._headers()
        r = self.fetch(self.host + path, headers=h)
        txt = getattr(r, "text", "") or ""
        try:
            j = json.loads(txt)
        except Exception:
            return None
        if j.get("code") in (400, 1001) and j.get("msg") and "token" in str(j.get("msg")):
            self.token = None
            self._ensure_token()
            r = self.fetch(self.host + path, headers=self._headers())
            try:
                j = json.loads(getattr(r, "text", "") or "")
            except Exception:
                return None
        if j.get("encData"):
            try:
                dec = _aes_cbc_decrypt(self._b64d(j["encData"]),
                                       self.token[2:18].encode(),
                                       self.token[2:18].encode())
                dj = json.loads(dec.decode("utf-8", "ignore"))
                if isinstance(dj, dict):
                    self._domain = dj.get("domain") or self._domain
                    self._auth_domain = dj.get("authDomain") or self._auth_domain
                return dj
            except Exception:
                return j
        return j

    def _m3u8(self, vid, _retry=True):
        if not self.token:
            self._ensure_token()
        r = self.fetch(self.host + API_M3U8 % vid, headers=self._headers())
        txt = getattr(r, "text", "") or ""
        if txt.startswith("#EXTM3U"):
            return txt
        try:
            j = json.loads(txt)
            if j.get("encData"):
                dec = _aes_cbc_decrypt(self._b64d(j["encData"]),
                                       self.token[2:18].encode(),
                                       self.token[2:18].encode())
                return dec.decode("utf-8", "ignore")
            if _retry and j.get("code") in (400, 401, 1001):
                self.token = None
                self._ensure_token()
                return self._m3u8(vid, _retry=False)
        except Exception:
            pass
        return txt

    def _pic(self, rel, auth=False):
        del auth
        if not rel: return ""
        if rel.startswith("http"): return rel
        rel = rel.split("?", 1)[0]
        return self._proxy_url(type="pic", p=rel)

    def _proxy_url(self, **params):
        q = urlencode(params)
        try:
            base = str(self.getProxyUrl())
            if base:
                sep = "&" if "?" in base else "?"
                return base + sep + q
        except Exception:
            pass
        try:
            return str(self.getProxyUrl(params, True))
        except Exception:
            pass
        return LOCAL_PROXY_FALLBACK + q

    def _pic_candidates(self, rel):
        out = []
        if rel.startswith("http"): return [rel]
        rel = rel.split("?", 1)[0]
        for d in (self._domain, self._auth_domain, DEFAULT_PIC_DOMAIN):
            if d:
                u = d.rstrip("/") + "/" + rel.lstrip("/")
                if u not in out: out.append(u)
        return out

    def _load_pic(self, rel):
        hit = self._pic_cache.get(rel)
        if hit: return hit
        raw = b""
        for url in self._pic_candidates(rel):
            try:
                r = self.fetch(url, headers={"User-Agent": self.ua})
                content = getattr(r, "content", None)
                if content:
                    raw = content; break
            except Exception:
                continue
        if not raw: return (None, None)
        out = _xor_pic(raw); ctype = _img_type(out)
        if not ctype:
            alt = _xor_pic_full(raw); ct2 = _img_type(alt)
            if ct2: out, ctype = alt, ct2
        if not ctype: out, ctype = raw, "image/jpeg"
        if self._pic_size + len(out) > PIC_CACHE_MAX and self._pic_cache:
            self._pic_cache.clear(); self._pic_size = 0
        self._pic_cache[rel] = (out, ctype); self._pic_size += len(out)
        return (out, ctype)

    def _vod(self, v):
        tags = " ".join(v.get("tagTitles") or [])
        pt = v.get("playTime") or 0
        raw_meta = tags[:18] if tags else ("%d分钟" % int(pt // 60) if pt else "")
        pic = self._pic((v.get("coverImg") or [None])[0] or "")
        if not pic:
            pic = self._pic((v.get("authCoverImg") or [None])[0] or "", auth=True)
        return {
            "vod_id": str(v.get("videoId") or v.get("id")),
            "vod_name": v.get("title") or "",
            "vod_pic": pic,
            "vod_remarks": format_remarks(raw_meta),
            # ★ 海报竖版：3:4（宽/高 = 0.75）
            "style": {"type": "rect", "ratio": 0.75}
        }

    def homeContent(self, filter):
        return {
            "class": self._classes_cache if self._classes_cache else STATIC_CLASSES,
            "filters": {} if filter else {},
            "list": []
        }

    def homeVideoContent(self):
        lst = []
        try:
            d = self._req(API_VIDEO_HOME)
            data = d.get("data") if isinstance(d, dict) else None
            if isinstance(data, list): lst = [self._vod(v) for v in data]
        except Exception:
            pass
        return {"list": lst}

    def categoryContent(self, tid, pg, filter, extend):
        del filter, extend
        try: page = int(pg)
        except Exception: page = 1
        if page < 1: page = 1
        lst = []
        try:
            d = self._req(API_VIDEO_QUERY % (page, tid))
            data = d.get("data") if isinstance(d, dict) else None
            if isinstance(data, list): lst = [self._vod(v) for v in data]
        except Exception:
            pass
        if not lst:
            return {"list": [], "page": page, "pagecount": page, "limit": 20, "total": 0}
        return {"list": lst, "page": page, "pagecount": page + 1,
                "limit": 20, "total": (page + 1) * 20}

    def detailContent(self, ids):
        raw_id = ids[0] if isinstance(ids, (list, tuple)) else str(ids)
        vid = str(raw_id).split("://")[-1]
        vod = {"vod_id": vid, "vod_name": "", "vod_pic": "",
               "vod_actor": "", "vod_director": "", "vod_remarks": "超清",
               "vod_content": "暂无简介", "vod_play_from": self.play_from,
               "vod_play_url": ""}
        try:
            d = self._req(API_VIDEO_DETAIL % vid)
            if isinstance(d, dict):
                title = d.get("title") or ""
                vod["vod_name"] = title
                pic = self._pic((d.get("coverImg") or [None])[0] or "")
                if not pic:
                    pic = self._pic((d.get("authCoverImg") or [None])[0] or "", auth=True)
                vod["vod_pic"] = pic; vod["vod_bg"] = pic
                vod["vod_background"] = pic; vod["vod_banner"] = pic

                tags = " ".join([str(t.get("videoTagValue"))
                                 for t in d.get("videoTags") or []
                                 if t.get("videoTagValue")]).strip()
                subtitle = str(d.get("subtitle") or "").strip()
                desc_parts = []
                if subtitle: desc_parts.append(subtitle)
                if tags: desc_parts.append("标签：" + tags)
                for key in ("description", "intro", "content"):
                    val = d.get(key)
                    if val:
                        val = str(val).strip()
                        if val and val not in desc_parts: desc_parts.append(val)
                vod["vod_content"] = "\n".join(desc_parts) if desc_parts else "暂无简介"
                vod["vod_remarks"] = format_remarks(tags[:18] if tags else "超清")
                if d.get("videoUrl"):
                    vod["vod_play_from"] = self.play_from
                    clean_title = re.sub(r"[\$#]", " ", title or "正片").strip()
                    vod["vod_play_url"] = "%s$%s" % (clean_title, "m3u8://" + vid)
        except Exception:
            pass
        return {"list": [vod]}

    def searchContent(self, key, quick, pg="1"):
        del quick
        try: page = int(pg)
        except Exception: page = 1
        if page < 1: page = 1
        lst = []
        try:
            d = self._req(API_SEARCH % (quote(key), page))
            data = d.get("data") if isinstance(d, dict) else None
            if isinstance(data, list): lst = [self._vod(v) for v in data]
        except Exception:
            pass
        if not lst:
            return {"list": [], "page": page, "pagecount": page, "limit": 20, "total": 0}
        return {"list": lst, "page": page, "pagecount": page + 1,
                "limit": 20, "total": (page + 1) * 20}

    def playerContent(self, flag, id, vipFlags=None):
        vid = str(id or "").split("://")[-1].strip()
        self._play_vid = vid
        if not vid:
            return {"parse": 0, "url": "", "header": {}}
        proxy_url = self._proxy_url(type="m3u8", vid=vid)
        return {
            "parse": 0,
            "playUrl": "",
            "url": proxy_url,
            "header": {
                "User-Agent": self.ua,
                "Referer": self.host + "/",
                "Origin": self.host,
                "Accept": "*/*"
            }
        }

    def isVideoFormat(self, url):
        return False

    def manualVideoCheck(self):
        return False

    def action(self, action):
        del action
        return {"msg": "ok"}

    def liveContent(self):
        return ""

    def _abs_url(self, u, base):
        u = str(u or "").strip()
        if not u:
            return ""
        if u.startswith(("http://", "https://")):
            return u
        if u.startswith("//"):
            return "https:" + u
        if u.startswith("data:"):
            return u
        if not base:
            return u
        try:
            return urljoin(base, u)
        except Exception:
            return u

    def _rewrite_m3u8(self, text, base_url, referer):
        if not text:
            return text
        lines = text.splitlines()

        need_rewrite = False
        for line in lines:
            s = line.strip()
            if not s:
                continue
            if s.startswith("#"):
                m = re.search(r'URI="([^"]+)"', s)
                if m and not m.group(1).startswith(("http://", "https://", "data:")):
                    need_rewrite = True
                    break
            else:
                if not s.startswith(("http://", "https://", "data:")):
                    need_rewrite = True
                    break
        if not need_rewrite:
            return text

        out = []
        for line in lines:
            s = line.strip()
            if not s:
                out.append(line)
                continue
            if s.startswith("#"):
                def _repl(m):
                    uri = m.group(1)
                    abs_uri = self._abs_url(uri, base_url)
                    return 'URI="%s"' % self._proxy_url(
                        type="bin", u=self._encode_u(abs_uri), ref=referer)
                s = re.sub(r'URI="([^"]+)"', _repl, s)
                out.append(s)
            else:
                abs_url = self._abs_url(s, base_url)
                out.append(self._proxy_url(
                    type="bin", u=self._encode_u(abs_url), ref=referer))
        return "\n".join(out)

    def localProxy(self, param):
        def _pack(code, ctype, body, headers=None):
            if body is None: body = b""
            if isinstance(body, str): body = body.encode("utf-8")
            return [code, ctype, body, headers or {}]

        if not isinstance(param, dict):
            try:
                param = dict(parse_qsl(str(param or "").lstrip("?"), keep_blank_values=True))
            except Exception:
                param = {}

        typ = param.get("type") or ""

        if typ == "pic":
            rel = param.get("p") or param.get("u") or ""
            if not rel:
                return _pack(404, "text/plain", b"no pic")
            try:
                data, ctype = self._load_pic(rel)
            except Exception:
                return _pack(502, "text/plain", b"pic fail")
            if not data:
                return _pack(404, "text/plain", b"pic empty")
            return _pack(200, ctype, data, {"Cache-Control": "max-age=86400"})

        if typ == "m3u8":
            vid = str(param.get("vid") or "")
            if not vid:
                url = str(param.get("url") or "")
                m = re.search(r"[?&]vid=([^&]+)", url)
                vid = m.group(1) if m else (self._play_vid or "")
            if not vid:
                return _pack(200, "application/vnd.apple.mpegurl", b"")
            try:
                m3 = self._m3u8(vid)
            except Exception:
                m3 = ""
            if not m3:
                return _pack(200, "application/vnd.apple.mpegurl", b"")
            base = self._domain or self._auth_domain or DEFAULT_PIC_DOMAIN or self.host
            referer = self.host + "/"
            m3 = self._rewrite_m3u8(m3, base, referer)
            return _pack(200, "application/vnd.apple.mpegurl",
                         m3.encode("utf-8"),
                         {"User-Agent": self.ua,
                          "Access-Control-Allow-Origin": "*"})

        if typ == "bin":
            u = self._decode_u(param.get("u") or "")
            if not u:
                return _pack(404, "text/plain", b"no url")
            ref = param.get("ref") or ""
            try:
                ref = unquote(ref) if ref else ""
            except Exception:
                ref = ref or ""
            headers = {
                "User-Agent": self.ua,
                "Referer": ref or (self.host + "/"),
                "Accept": "*/*",
            }
            try:
                r = self.fetch(u, headers=headers)
                content = getattr(r, "content", None)
                if content is None:
                    content = (getattr(r, "text", "") or "").encode("utf-8", "replace")
                ctype = "application/octet-stream"
                try:
                    hh = getattr(r, "headers", {}) or {}
                    ctype = hh.get("Content-Type") or hh.get("content-type") or ctype
                except Exception:
                    pass
                return _pack(200, ctype, content,
                             {"Access-Control-Allow-Origin": "*",
                              "Cache-Control": "max-age=300"})
            except Exception as e:
                return _pack(502, "text/plain", str(e).encode("utf-8", "replace"))

        vid = str(param.get("vid") or "")
        if not vid:
            url = str(param.get("url") or "")
            m = re.search(r"[?&]vid=([^&]+)", url)
            vid = m.group(1) if m else (self._play_vid or "")
        if not vid:
            return _pack(200, "application/vnd.apple.mpegurl", "")
        try:
            m3 = self._m3u8(vid)
            return _pack(200, "application/vnd.apple.mpegurl",
                         m3.encode("utf-8"), {"User-Agent": self.ua})
        except Exception:
            return _pack(200, "application/vnd.apple.mpegurl", "")

    def destroy(self):
        self._pic_cache.clear()
        self._pic_size = 0