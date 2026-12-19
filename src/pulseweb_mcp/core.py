# SPDX-License-Identifier: MIT
"""PulseWeb core: streaming fetch + cache, extraction, NLP, change monitoring."""
import difflib, hashlib, html as htmlmod, ipaddress, json, math, os, re, socket
import time, urllib.parse, urllib.request, xml.etree.ElementTree as ET
from collections import Counter, OrderedDict
from html.parser import HTMLParser

_cache = OrderedDict(); _hits = 0; _misses = 0; CACHE_MAX = 128
UA = "PulseWeb-MCP/0.1 (+https://github.com/abusamet/pulseweb-mcp)"
STOP = set("the a an and or of to in is are was were for on with as by at from this that it be has have had will would can could".split())
POS = set("good great excellent amazing love best happy win success growth profit fast easy beautiful strong recommend perfect awesome fantastic".split())
NEG = set("bad terrible awful hate worst sad lose loss fail failure slow difficult broken scam fraud angry poor disappointing horrible".split())

def _guard(url, allow_private=False):
    p = urllib.parse.urlparse(url)
    if p.scheme not in ("http", "https"): raise ValueError("only http/https URLs allowed")
    if not allow_private and p.hostname:
        try:
            for info in socket.getaddrinfo(p.hostname, None):
                ip = ipaddress.ip_address(info[4][0])
                if (ip.is_private and ip not in ipaddress.ip_network("198.18.0.0/15")) or ip.is_loopback or ip.is_link_local:
                    raise ValueError("private/loopback addresses blocked (SSRF guard)")
        except socket.gaierror:
            raise ValueError(f"cannot resolve host: {p.hostname}")
    return p

def fetch(url, ttl_seconds=300, max_bytes=2_000_000, allow_private=False, use_cache=True):
    """Streaming fetch (64KB chunks) with TTL LRU cache."""
    global _hits, _misses
    _guard(url, allow_private)
    now = time.time()
    if use_cache and url in _cache and now - _cache[url]["at"] < ttl_seconds:
        _hits += 1; _cache.move_to_end(url)
        return {**_cache[url]["data"], "cached": True}
    _misses += 1
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,application/xhtml+xml,*/*"})
    chunks, total = [], 0
    with urllib.request.urlopen(req, timeout=20) as r:
        final, status, ctype = r.geturl(), r.status, r.headers.get("Content-Type", "")
        while True:
            chunk = r.read(65536)
            if not chunk: break
            total += len(chunk)
            if total > max_bytes: raise ValueError(f"response exceeds max_bytes={max_bytes}")
            chunks.append(chunk)
    raw = b"".join(chunks)
    text = raw.decode("utf-8", "replace")
    data = {"url": url, "final_url": final, "status": status, "content_type": ctype,
            "bytes": total, "sha256": hashlib.sha256(raw).hexdigest(), "content": text, "cached": False}
    if use_cache:
        _cache[url] = {"at": now, "data": data}
        if len(_cache) > CACHE_MAX: _cache.popitem(last=False)
    return data

def cache_stats():
    t = _hits + _misses
    return {"entries": len(_cache), "hits": _hits, "misses": _misses,
            "hit_rate": round(_hits/t, 4) if t else 0.0}
def cache_clear():
    n = len(_cache); _cache.clear(); return {"cleared": n}

class _Parser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = ""; self.meta = {}; self.links = []; self.tables = []
        self._skip = 0; self._in_title = False; self._a = None
        self._table = None; self._row = None; self._cell = None; self.text_parts = []
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("script", "style", "noscript", "svg"): self._skip += 1
        if tag == "title": self._in_title = True
        if tag == "meta" and (a.get("name") or a.get("property")):
            self.meta[a.get("name") or a.get("property")] = a.get("content", "")
        if tag == "a" and a.get("href"): self._a = [a["href"], ""]
        if tag == "table": self._table = []
        if tag == "tr" and self._table is not None: self._row = []
        if tag in ("td", "th") and self._row is not None: self._cell = ""
        if tag in ("p", "br", "div", "li", "h1", "h2", "h3", "tr"): self.text_parts.append("\n")
    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript", "svg") and self._skip: self._skip -= 1
        if tag == "title": self._in_title = False
        if tag == "a" and self._a: self.links.append({"href": self._a[0], "text": self._a[1].strip()}); self._a = None
        if tag in ("td", "th") and self._cell is not None: self._row.append(self._cell.strip()); self._cell = None
        if tag == "tr" and self._row is not None:
            if self._row: self._table.append(self._row)
            self._row = None
        if tag == "table" and self._table is not None: self.tables.append(self._table); self._table = None
    def handle_data(self, data):
        if self._skip: return
        if self._in_title: self.title += data
        if self._a is not None: self._a[1] += data
        if self._cell is not None: self._cell += data
        self.text_parts.append(data)

def parse_html(html_text):
    p = _Parser(); p.feed(html_text or "")
    text = re.sub(r"\n{3,}", "\n\n", "".join(p.text_parts))
    text = "\n".join(l.strip() for l in text.splitlines() if l.strip())
    return p, text

def _content(url=None, html_text=None, text=None, **kw):
    if text is not None: return text, ""
    if html_text is None:
        if not url: raise ValueError("url, html or text is required")
        html_text = fetch(url, **{k: v for k, v in kw.items() if k in ("ttl_seconds", "allow_private")})["content"]
    return parse_html(html_text)[1], html_text

def extract_article(url=None, html=None):
    if html is None:
        if not url: raise ValueError("url or html is required")
        html = fetch(url)["content"]
    p, text = parse_html(html)
    words = len(text.split())
    return {"title": p.title.strip(), "description": p.meta.get("description", ""),
            "author": p.meta.get("author", ""), "text": text, "word_count": words,
            "reading_minutes": round(words/200, 1), "links_found": len(p.links)}

def summarize(text=None, url=None, html=None, sentences=3):
    body, _ = _content(url, html, text)
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", body) if len(s.split()) >= 4]
    if not sents: return {"summary": body[:500], "sentences": []}
    freq = Counter(w for w in re.findall(r"[a-z0-9]+", body.lower()) if w not in STOP)
    scored = []
    for i, s in enumerate(sents):
        ws = [w for w in re.findall(r"[a-z0-9]+", s.lower()) if w not in STOP]
        score = sum(freq[w] for w in ws)/max(len(ws), 1) + (0.5 if i == 0 else 0)
        scored.append((score, i, s))
    picked = sorted(sorted(scored, reverse=True)[:sentences], key=lambda x: x[1])
    return {"summary": " ".join(s for _, _, s in picked), "sentences": [s for _, _, s in picked],
            "source_sentences": len(sents)}

def keywords(text=None, url=None, html=None, top_k=10):
    body, _ = _content(url, html, text)
    toks = [w for w in re.findall(r"[a-z][a-z0-9-]{2,}", body.lower()) if w not in STOP]
    freq = Counter(toks); total = max(len(toks), 1)
    phrases = Counter(a+" "+b for a, b in zip(toks, toks[1:]))
    return {"keywords": [{"term": t, "count": c, "density": round(c/total, 4)}
                          for t, c in freq.most_common(top_k)],
            "phrases": [{"phrase": p, "count": c} for p, c in phrases.most_common(5) if c > 1]}

def sentiment(text=None, url=None, html=None):
    body, _ = _content(url, html, text)
    toks = re.findall(r"[a-z]+", body.lower())
    pos = sum(t in POS for t in toks); neg = sum(t in NEG for t in toks)
    score = (pos-neg)/max(pos+neg, 1)
    label = "positive" if score > 0.15 else "negative" if score < -0.15 else "neutral"
    return {"label": label, "score": round(score, 4), "positive_hits": pos, "negative_hits": neg,
            "confidence": round(min(1.0, (pos+neg)/10), 4)}

PRICE_RE = re.compile(r"(Tk\.?|BDT|৳|\$|USD|€|EUR|£|GBP)\s?([\d,]+(?:\.\d{1,2})?)|([\d,]+(?:\.\d{1,2})?)\s?(Tk\.?|BDT|৳|USD|EUR|GBP)", re.I)
def extract_prices(text=None, url=None, html=None):
    body, _ = _content(url, html, text)
    out = []
    for m in PRICE_RE.finditer(body):
        cur = (m.group(1) or m.group(4) or "").upper().replace(".", "")
        amt = (m.group(2) or m.group(3) or "").replace(",", "")
        try: val = float(amt)
        except ValueError: continue
        cur = {"TK": "BDT", "৳": "BDT", "$": "USD", "€": "EUR", "£": "GBP"}.get(cur, cur)
        out.append({"currency": cur, "amount": val, "raw": m.group(0).strip()})
    return {"prices": out, "count": len(out)}

def extract_links(url=None, html=None, base_url=None):
    if html is None:
        if not url: raise ValueError("url or html is required")
        html = fetch(url)["content"]; base_url = base_url or url
    p, _ = parse_html(html)
    host = urllib.parse.urlparse(base_url).hostname if base_url else None
    links = []
    for l in p.links:
        href = urllib.parse.urljoin(base_url, l["href"]) if base_url else l["href"]
        links.append({**l, "href": href,
                      "internal": (urllib.parse.urlparse(href).hostname == host) if host else None})
    return {"links": links, "count": len(links),
            "internal": sum(1 for l in links if l["internal"]), "external": sum(1 for l in links if l["internal"] is False)}

def extract_tables(url=None, html=None):
    if html is None:
        if not url: raise ValueError("url or html is required")
        html = fetch(url)["content"]
    p, _ = parse_html(html)
    return {"tables": p.tables, "count": len(p.tables)}

def parse_rss(xml_text=None, url=None):
    if xml_text is None:
        if not url: raise ValueError("url or xml is required")
        xml_text = fetch(url)["content"]
    root = ET.fromstring(xml_text)
    items = []
    for it in root.iter():
        if it.tag.rsplit("}", 1)[-1] in ("item", "entry"):
            d = {}
            for ch in it:
                tag = ch.tag.rsplit("}", 1)[-1]
                if tag in ("title", "link", "pubDate", "published", "updated", "description", "summary"):
                    d[tag] = (ch.text or ch.get("href") or "").strip()
            if d: items.append(d)
    return {"items": items, "count": len(items)}

def parse_sitemap(xml_text=None, url=None):
    if xml_text is None:
        if not url: raise ValueError("url or xml is required")
        xml_text = fetch(url)["content"]
    urls = re.findall(r"<loc>\s*([^<]+?)\s*</loc>", xml_text)
    return {"urls": urls, "count": len(urls)}

def diff_text(old, new):
    diff = list(difflib.unified_diff(old.splitlines(), new.splitlines(), lineterm="", n=2))
    return {"changed": old != new, "similarity": round(difflib.SequenceMatcher(None, old, new).ratio(), 4),
            "diff": "\n".join(diff[:200])}

def _watch_path(arg=None):
    return arg or os.environ.get("PULSEWEB_WATCH") or os.path.expanduser("~/.pulseweb-watch.json")
def _load_watch(path=None):
    p = _watch_path(path)
    if not os.path.exists(p): return {}
    with open(p) as f: return json.load(f)
def _save_watch(data, path=None):
    p = _watch_path(path); os.makedirs(os.path.dirname(p) or ".", exist_ok=True)
    with open(p, "w") as f: json.dump(data, f, indent=2)

def watch_add(url, html=None, watch_path=None):
    content = html if html is not None else fetch(url, use_cache=False)["content"]
    text = parse_html(content)[1]
    data = _load_watch(watch_path)
    data[url] = {"hash": hashlib.sha256(text.encode()).hexdigest(), "text": text[:50000],
                 "added": time.time(), "checks": 0}
    _save_watch(data, watch_path)
    return {"watching": url, "hash": data[url]["hash"][:16]}

def watch_check(url, html=None, watch_path=None):
    data = _load_watch(watch_path)
    if url not in data: raise ValueError(f"not watching: {url} (call watch_add first)")
    content = html if html is not None else fetch(url, use_cache=False)["content"]
    text = parse_html(content)[1]
    h = hashlib.sha256(text.encode()).hexdigest()
    old = data[url]; changed = h != old["hash"]
    result = {"url": url, "changed": changed, **(diff_text(old["text"], text) if changed else {"similarity": 1.0, "diff": ""})}
    data[url] = {**old, "hash": h, "text": text[:50000], "checks": old.get("checks", 0)+1, "last_check": time.time()}
    _save_watch(data, watch_path)
    return result

def watch_list(watch_path=None):
    data = _load_watch(watch_path)
    return {"watching": [{"url": u, "checks": v.get("checks", 0), "hash": v["hash"][:16]} for u, v in data.items()]}
def watch_remove(url, watch_path=None):
    data = _load_watch(watch_path); gone = data.pop(url, None) is not None
    _save_watch(data, watch_path); return {"removed": gone, "url": url}

def robots_check(url, user_agent="*"):
    p = urllib.parse.urlparse(url)
    robots_url = f"{p.scheme}://{p.netloc}/robots.txt"
    try: body = fetch(robots_url, ttl_seconds=3600)["content"]
    except Exception as e: return {"url": url, "allowed": True, "note": f"no robots.txt readable: {e}"}
    rules, active = [], False
    for line in body.splitlines():
        line = line.split("#")[0].strip()
        if line.lower().startswith("user-agent:"):
            active = line.split(":", 1)[1].strip() in ("*", user_agent)
        elif active and line.lower().startswith(("disallow:", "allow:")):
            kind, path = line.split(":", 1); rules.append((kind.lower(), path.strip()))
    path = p.path or "/"; allowed, best = True, -1
    for kind, rule in rules:
        if rule and path.startswith(rule) and len(rule) > best:
            best = len(rule); allowed = kind == "allow"
    return {"url": url, "allowed": allowed, "rules_matched": len(rules)}
