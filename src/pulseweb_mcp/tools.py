# SPDX-License-Identifier: MIT
from . import core
def _s(props, required=()):
    return {"type":"object","properties":props,"required":list(required)}
STR={"type":"string"}; INT={"type":"integer"}; BOOL={"type":"boolean"}
SRC={"url":STR,"html":STR,"text":STR}
TOOLS={
 "fetch_url":("Streaming fetch with TTL cache + SSRF guard",_s({"url":STR,"ttl_seconds":INT,"max_bytes":INT,"allow_private":BOOL},["url"]),
   lambda a: {k:v for k,v in core.fetch(a["url"],a.get("ttl_seconds",300),a.get("max_bytes",2000000),a.get("allow_private",False)).items() if k!="content"} | {"preview":core.fetch(a["url"],a.get("ttl_seconds",300),a.get("max_bytes",2000000),a.get("allow_private",False))["content"][:2000]}),
 "extract_article":("Readability-style article extraction",_s({"url":STR,"html":STR}),
   lambda a: core.extract_article(a.get("url"),a.get("html"))),
 "summarize":("Extractive summary (TF-IDF sentence ranking)",_s({**SRC,"sentences":INT}),
   lambda a: core.summarize(a.get("text"),a.get("url"),a.get("html"),a.get("sentences",3))),
 "keywords":("Keyword + keyphrase extraction",_s({**SRC,"top_k":INT}),
   lambda a: core.keywords(a.get("text"),a.get("url"),a.get("html"),a.get("top_k",10))),
 "sentiment":("Sentiment analysis with confidence",_s({**SRC}),
   lambda a: core.sentiment(a.get("text"),a.get("url"),a.get("html"))),
 "extract_prices":("Extract prices (BDT/Tk, USD, EUR, GBP)",_s({**SRC}),
   lambda a: core.extract_prices(a.get("text"),a.get("url"),a.get("html"))),
 "extract_links":("Extract links, internal/external split",_s({"url":STR,"html":STR,"base_url":STR}),
   lambda a: core.extract_links(a.get("url"),a.get("html"),a.get("base_url"))),
 "extract_tables":("HTML tables to JSON",_s({"url":STR,"html":STR}),
   lambda a: core.extract_tables(a.get("url"),a.get("html"))),
 "parse_rss":("Parse RSS/Atom feed",_s({"url":STR,"xml":STR}),
   lambda a: core.parse_rss(a.get("xml"),a.get("url"))),
 "parse_sitemap":("Parse sitemap.xml",_s({"url":STR,"xml":STR}),
   lambda a: core.parse_sitemap(a.get("xml"),a.get("url"))),
 "watch_add":("Start watching a page for changes",_s({"url":STR,"html":STR,"watch_path":STR},["url"]),
   lambda a: core.watch_add(a["url"],a.get("html"),a.get("watch_path"))),
 "watch_check":("Check watched page, returns diff if changed",_s({"url":STR,"html":STR,"watch_path":STR},["url"]),
   lambda a: core.watch_check(a["url"],a.get("html"),a.get("watch_path"))),
 "watch_list":("List watched pages",_s({"watch_path":STR}),lambda a: core.watch_list(a.get("watch_path"))),
 "watch_remove":("Stop watching a page",_s({"url":STR,"watch_path":STR},["url"]),
   lambda a: core.watch_remove(a["url"],a.get("watch_path"))),
 "diff_text":("Unified diff + similarity",_s({"old":STR,"new":STR},["old","new"]),
   lambda a: core.diff_text(a["old"],a["new"])),
 "robots_check":("Check robots.txt permission",_s({"url":STR,"user_agent":STR},["url"]),
   lambda a: core.robots_check(a["url"],a.get("user_agent","*"))),
 "cache_stats":("Fetch cache statistics",_s({}),lambda a: core.cache_stats()),
 "cache_clear":("Clear fetch cache",_s({}),lambda a: core.cache_clear()),
}
def tool_schemas():
    return [{"name":n,"description":d,"inputSchema":s} for n,(d,s,_) in TOOLS.items()]
def call(name,args=None):
    if name not in TOOLS: raise ValueError(f"unknown tool: {name}")
    return TOOLS[name][2](args or {})
