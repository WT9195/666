# -*- coding: utf-8 -*-
# 福音影视 · TVBox 爬虫
# 目标站: https://m.fuyinyss.cc

import re
import json
import html as html_module
import threading
from urllib.parse import quote

try:
    from base.spider import Spider as BaseSpider
except ImportError:
    class BaseSpider:
        pass

import requests

# ============================================================
#  配置
# ============================================================
CONFIG = {
    "name": "福音影视",
    "host": "https://m.fuyinyss.cc",
    "headers": {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        "Referer": "https://m.fuyinyss.cc/",
    },
}

# 四大类固定配置：大类名 → [(子分类名, cate编号)]
BIG_CLASSES = [
    ("每日大赛", [
        ("会员定制", "cate18"),
        ("Stripchat", "cate19"),
        ("SWAG订阅", "cate20"),
    ]),
    ("精品推荐", [
        ("推荐", "cate22"),
        ("黑料吃瓜", "cate23"),
        ("乱伦", "cate24"),
        ("福利姬", "cate25"),
        ("网黄", "cate26"),
        ("探花", "cate27"),
        ("主播", "cate28"),
        ("SM调教", "cate29"),
        ("偷拍", "cate30"),
        ("明星换脸", "cate31"),
        ("迷奸强奸", "cate32"),
        ("重口猎奇", "cate33"),
        ("绿帽", "cate34"),
        ("TS人妖", "cate35"),
        ("同性恋", "cate36"),
    ]),
    ("日韩AV", [
        ("日韩精选", "cate38"),
        ("中文字幕", "cate39"),
        ("AV解说", "cate40"),
        ("FC2无码", "cate41"),
        ("素人AV", "cate42"),
    ]),
    ("欧美色情", [
        ("欧美色情", "cate43"),
    ]),
]


# ============================================================
#  工具函数
# ============================================================
def clean_text(raw):
    if not raw:
        return ""
    text = re.sub(r"<[^>]+>", "", str(raw))
    text = html_module.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def fix_pic(url):
    """图片地址修正：处理 https:/xxx 单斜杠、双重前缀、相对路径"""
    if not url:
        return ""
    url = str(url).replace("\\/", "/").strip()
    # 修正 https:/xxx → https://xxx
    url = re.sub(r'^(https?):/(?!/)', r'\1://', url)
    # 修正 https://cdn/https://cdn/image/... 双重前缀
    m = re.match(r'^https?://[^/]+/(https?://.+)$', url)
    if m:
        url = m.group(1)
    if url.startswith("//"):
        return "https:" + url
    if url.startswith("http"):
        return url
    if url.startswith("/"):
        return CONFIG["host"] + url
    return CONFIG["host"] + "/" + url.lstrip("/")


def parse_list(html):
    """列表页解析：只取 /video/{数字}/ 结构的真实卡片，过滤广告"""
    videos = []
    seen = set()

    pattern = re.compile(
        r'<a[^>]*href="(/video/(\d+)/)"[^>]*>(.*?)</a>',
        re.S
    )
    for m in pattern.finditer(html):
        href, vid, inner = m.group(1), m.group(2), m.group(3)
        if vid in seen:
            continue

        pic_m = re.search(r'<img[^>]*(?:data-src)="([^"]+)"', inner, re.I)
        if not pic_m:
            pic_m = re.search(r'<img[^>]*src="([^"]+)"[^>]*>', inner, re.I)
        pic = pic_m.group(1) if pic_m else ""
        if "loading.gif" in pic:
            pic = ""

        title_m = re.search(r'<h3[^>]*class="[^"]*bst-card-title[^"]*"[^>]*>([^<]+)</h3>', inner)
        if not title_m:
            title_m = re.search(r'<img[^>]*alt="([^"]*)"', inner)
        title = clean_text(title_m.group(1)) if title_m else ""
        if not title:
            continue

        remark_m = re.search(r'<span[^>]*class="[^"]*bst-duration[^"]*"[^>]*>([^<]+)</span>', inner)
        remark = remark_m.group(1).strip() if remark_m else ""

        seen.add(vid)
        videos.append({
            "vod_id": vid,
            "vod_name": title,
            "vod_pic": fix_pic(pic),
            "vod_remarks": remark,
        })
    return videos


def _normalize_cdn(cdn):
    """把 cdnLine 统一成合法的 https://host 形式"""
    cdn = (cdn or "").replace("\\/", "/").strip()
    cdn = re.sub(r'^(https?):/(?!/)', r'\1://', cdn).rstrip("/")
    if cdn and not cdn.startswith("http"):
        cdn = "https://" + cdn.lstrip("/")
    return cdn


def extract_play_url(html):
    """从播放页提取 m3u8/mp4 地址

    福音影视的播放页结构：
        window.__ARCHIVE_PLAYER__ = {"rawPath":"/video/xxx.m3u8","cdnLine":"https:/dfdf.tjacq.com",...}
    真实播放地址 = cdnLine + rawPath
    """
    # 1) 优先解析 __ARCHIVE_PLAYER__
    m = re.search(r'window\.__ARCHIVE_PLAYER__\s*=\s*(\{.*?\})\s*;', html, re.S)
    if m:
        try:
            data = json.loads(m.group(1))
            raw = (data.get("rawPath") or "").replace("\\/", "/").strip()
            cdn = _normalize_cdn(data.get("cdnLine"))
            if raw:
                if raw.startswith("http"):
                    return raw
                if raw.startswith("//"):
                    return "https:" + raw
                if cdn:
                    return cdn + "/" + raw.lstrip("/")
        except Exception:
            pass

    # 2) 兜底：尝试解析 cdn_lines（多线路），取第一条可用线路拼 rawPath
    m_raw = re.search(r'"rawPath"\s*:\s*"([^"]+)"', html)
    if m_raw:
        raw = m_raw.group(1).replace("\\/", "/")
        lines = re.findall(r'"cdnLine"\s*:\s*"([^"]+)"', html)
        for cdn in lines:
            cdn = _normalize_cdn(cdn)
            if cdn.startswith("http"):
                return cdn + "/" + raw.lstrip("/")

    # 3) 正则兜底
    patterns = [
        r'["\'](https?://[^"\']+\.m3u8[^"\']*)["\']',
        r'["\'](https?://[^"\']+\.mp4[^"\']*)["\']',
        r'url\s*[:=]\s*["\']([^"\']+\.(?:m3u8|mp4)[^"\']*)["\']',
        r'source\s*[:=]\s*["\']([^"\']+\.(?:m3u8|mp4)[^"\']*)["\']',
        r'["\'](\/\/[^"\']+\.(?:m3u8|mp4)[^"\']*)["\']',
        r'["\'](https?://[^"\']+/[^"\']*\.(?:m3u8|mp4)[^"\']*)["\']',
    ]
    for p in patterns:
        m = re.search(p, html, re.S | re.I)
        if m:
            url = m.group(1).replace("\\/", "/").strip()
            if url.startswith("//"):
                url = "https:" + url
            return url
    return None


# ============================================================
#  主类
# ============================================================
class Spider(BaseSpider):

    def __init__(self):
        super().__init__()
        self.host = CONFIG["host"]
        self.headers = dict(CONFIG["headers"])
        self._local = threading.local()

    def _session(self):
        if not hasattr(self._local, "s"):
            s = requests.Session()
            s.headers.update(self.headers)
            self._local.s = s
        return self._local.s

    def _get(self, url, **kw):
        try:
            return self._session().get(url, timeout=15, allow_redirects=True, **kw)
        except Exception:
            return None

    def _post(self, url, data=None, **kw):
        try:
            return self._session().post(url, data=data, timeout=15, **kw)
        except Exception:
            return None

    # ---------- TVBox 接口 ----------
    def init(self, extend=""):
        pass

    def getName(self):
        return CONFIG["name"]

    def isVideoFormat(self, url):
        return any(x in url.lower() for x in [".m3u8", ".mp4", ".flv", ".ts"])

    def manualVideoCheck(self):
        return False

    def homeContent(self, filter=False):
        classes = []
        filters = {}

        for big_name, subs in BIG_CLASSES:
            first_cate = subs[0][1]
            classes.append({
                "type_id": first_cate,
                "type_name": big_name,
            })
            sub_options = [{"n": name, "v": cate} for name, cate in subs]
            filters[first_cate] = [
                {"key": "sub", "name": "分类", "value": sub_options},
            ]

        return {"class": classes, "filters": filters}

    def categoryContent(self, tid, pg, filter, extend):
        try:
            pg = int(pg or 1)

            real_cate = tid
            if extend and isinstance(extend, dict):
                v = extend.get("sub")
                if v:
                    real_cate = str(v)

            if pg <= 1:
                url = f"{self.host}/category/{real_cate}/"
            else:
                url = f"{self.host}/category/{real_cate}/{pg}/"

            r = self._get(url)
            if not r:
                return {"list": [], "page": pg, "pagecount": 1}

            videos = parse_list(r.text)

            page_nums = re.findall(rf'/category/{re.escape(real_cate)}/(\d+)/', r.text)
            has_next = False
            if page_nums:
                max_pg = max(int(p) for p in page_nums)
                has_next = max_pg > pg
            else:
                has_next = bool(re.search(r'下一页|Next', r.text, re.I))

            return {
                "list": videos,
                "page": pg,
                "pagecount": pg + 1 if has_next else pg,
                "limit": len(videos),
                "total": 999999,
            }
        except Exception as e:
            print(f"[category] {e}")
            return {"list": [], "page": int(pg or 1), "pagecount": 1}

    def detailContent(self, ids):
        try:
            vod_id = ids[0] if isinstance(ids, list) else ids
            if not vod_id:
                return {"list": []}

            url = f"{self.host}/video/{vod_id}/"
            r = self._get(url)
            if not r:
                return {"list": []}
            html = r.text

            title_m = re.search(r'<h1[^>]*>([^<]+)</h1>', html) \
                      or re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]*)"', html) \
                      or re.search(r'<title>([^<]+)</title>', html)
            title = clean_text(title_m.group(1)) if title_m else ""
            title = re.sub(r'\s*[-|_]\s*福音影视.*$', '', title).strip()

            pic_m = re.search(r'<meta[^>]*property="og:image"[^>]*content="([^"]*)"', html) \
                    or re.search(r'<img[^>]*(?:data-src|src)="([^"]+)"', html, re.I)
            pic = fix_pic(pic_m.group(1)) if pic_m else ""

            desc_m = re.search(r'<meta[^>]*name="description"[^>]*content="([^"]*)"', html, re.I)
            desc = desc_m.group(1).strip() if desc_m else ""

            real_url = extract_play_url(html)

            play_from = "默认"
            play_url = f"正片${url}"
            if real_url:
                play_url = f"正片${real_url}"

            return {"list": [{
                "vod_id": str(vod_id),
                "vod_name": title,
                "vod_pic": pic,
                "vod_content": desc,
                "vod_play_from": play_from,
                "vod_play_url": play_url,
            }]}
        except Exception as e:
            print(f"[detail] {e}")
            return {"list": []}

    def playerContent(self, flag, id, vipFlags=None):
        try:
            if not id:
                return {"parse": 0, "url": "", "header": {}}

            url = id if id.startswith("http") else self.host + id

            if self.isVideoFormat(url):
                return {"parse": 0, "url": url, "header": {"Referer": self.host + "/"}}

            r = self._get(url)
            if not r:
                return {"parse": 1, "url": url, "header": {"Referer": self.host + "/"}}

            real_url = extract_play_url(r.text)
            if real_url:
                return {
                    "parse": 0,
                    "url": real_url,
                    "header": {"Referer": self.host + "/"},
                }

            return {"parse": 1, "url": url, "header": {"Referer": self.host + "/"}}
        except Exception as e:
            print(f"[play] {e}")
            return {"parse": 1, "url": id, "header": {}}

    def searchContent(self, key, quick, pg="1"):
        try:
            url = f"{self.host}/search/{quote(key)}/"
            r = self._get(url)
            if not r:
                return {"list": [], "page": 1, "pagecount": 1}
            videos = parse_list(r.text)
            return {"list": videos, "page": int(pg), "pagecount": 1}
        except Exception as e:
            print(f"[search] {e}")
            return {"list": [], "page": 1, "pagecount": 1}

    def homeVideoContent(self):
        r = self._get(f"{self.host}/category/cate22/")
        return {"list": parse_list(r.text) if r else []}


# ============================================================
#  TVBox 入口
# ============================================================
def get_spider():
    return Spider()