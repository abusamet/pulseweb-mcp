import os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from pulseweb_mcp import core
from pulseweb_mcp.cli import DEMO_HTML
from pulseweb_mcp.tools import TOOLS, call
from pulseweb_mcp.server import handle

class T(unittest.TestCase):
    def test_extract_article(self):
        a = core.extract_article(html=DEMO_HTML)
        self.assertEqual(a["title"], "Plot Prices Rise in Purbachal")
        self.assertIn("Asian Highway", a["text"]); self.assertGreater(a["word_count"], 20)
    def test_summarize_keywords_sentiment(self):
        s = core.summarize(html=DEMO_HTML, sentences=2)
        self.assertEqual(len(s["sentences"]), 2)
        self.assertTrue(core.keywords(html=DEMO_HTML)["keywords"])
        self.assertEqual(core.sentiment(text="great excellent love best success")["label"], "positive")
        self.assertEqual(core.sentiment(text="terrible awful hate scam failure")["label"], "negative")
    def test_prices(self):
        p = core.extract_prices(text="Booking Tk 1,00,000, price $499 and ৳280 only")["prices"]
        self.assertEqual([(x["currency"], x["amount"]) for x in p],
                         [("BDT", 100000.0), ("USD", 499.0), ("BDT", 280.0)])
    def test_links_tables(self):
        l = core.extract_links(html=DEMO_HTML, base_url="https://site.example/page")
        self.assertEqual((l["internal"], l["external"]), (1, 1))
        self.assertEqual(core.extract_tables(html=DEMO_HTML)["tables"][0][1], ["5 katha", "Tk 20,00,000"])
    def test_rss_sitemap(self):
        rss = "<rss><channel><item><title>Hi</title><link>https://x.example/1</link></item></channel></rss>"
        self.assertEqual(core.parse_rss(rss)["items"][0]["title"], "Hi")
        sm = "<urlset><url><loc>https://x.example/a</loc></url></urlset>"
        self.assertEqual(core.parse_sitemap(sm)["urls"], ["https://x.example/a"])
    def test_watch_diff(self):
        wp = os.path.join(tempfile.mkdtemp(), "w.json")
        core.watch_add("https://x.example/p", html="<p>price 100</p>", watch_path=wp)
        same = core.watch_check("https://x.example/p", html="<p>price 100</p>", watch_path=wp)
        self.assertFalse(same["changed"])
        diff = core.watch_check("https://x.example/p", html="<p>price 120</p>", watch_path=wp)
        self.assertTrue(diff["changed"]); self.assertIn("120", diff["diff"])
        self.assertEqual(len(core.watch_list(wp)["watching"]), 1)
        self.assertTrue(core.watch_remove("https://x.example/p", wp)["removed"])
    def test_ssrf_guard_and_cache(self):
        with self.assertRaises(ValueError): core.fetch("http://127.0.0.1/admin")
        with self.assertRaises(ValueError): core.fetch("file:///etc/passwd")
        self.assertIn("hit_rate", core.cache_stats())
    def test_diff(self):
        d = core.diff_text("a\nb", "a\nc")
        self.assertTrue(d["changed"]); self.assertLess(d["similarity"], 1)
    def test_mcp_protocol(self):
        self.assertEqual(handle({"method":"initialize","id":1})["result"]["serverInfo"]["name"], "pulseweb-mcp")
        self.assertEqual(len(handle({"method":"tools/list","id":2})["result"]["tools"]), len(TOOLS))
        out = handle({"method":"tools/call","id":3,"params":{"name":"sentiment","arguments":{"text":"great success"}}})
        self.assertEqual(out["result"]["structuredContent"]["label"], "positive")
if __name__ == "__main__": unittest.main()
