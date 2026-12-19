# SPDX-License-Identifier: MIT
import argparse, json
from .server import serve
from .tools import TOOLS, call
DEMO_HTML="""<html><head><title>Plot Prices Rise in Purbachal</title>
<meta name="description" content="Demand grows near Asian Highway"></head><body>
<h1>Plot Prices Rise</h1><p>Demand for Purbachal plots is growing fast near the Asian Highway.
Prices start at Tk 4,00,000 per katha with booking at Tk 1,00,000.</p>
<p>Buyers love the location and growth is excellent. Investors recommend early booking.</p>
<a href="/plots">See plots</a> <a href="https://example.com/news">News</a>
<table><tr><th>Size</th><th>Price</th></tr><tr><td>5 katha</td><td>Tk 20,00,000</td></tr></table>
</body></html>"""
def main(argv=None):
    p=argparse.ArgumentParser(prog="pulseweb-mcp",description="PulseWeb MCP server + CLI")
    p.add_argument("--version",action="store_true"); sub=p.add_subparsers(dest="cmd")
    sub.add_parser("serve"); sub.add_parser("tools"); sub.add_parser("demo")
    c=sub.add_parser("call"); c.add_argument("name"); c.add_argument("--args",default="{}")
    a=p.parse_args(argv)
    if a.version: print("pulseweb-mcp 0.1.0"); return
    if a.cmd=="tools":
        for n,(d,_,_) in TOOLS.items(): print(f"{n}: {d}")
    elif a.cmd=="call": print(json.dumps(call(a.name,json.loads(a.args)),ensure_ascii=False,indent=2))
    elif a.cmd=="demo":
        for tool,args in [("extract_article",{"html":DEMO_HTML}),("summarize",{"html":DEMO_HTML,"sentences":2}),
                          ("extract_prices",{"html":DEMO_HTML}),("sentiment",{"html":DEMO_HTML}),
                          ("extract_tables",{"html":DEMO_HTML})]:
            print(tool, json.dumps(call(tool,args),ensure_ascii=False,indent=2))
    else: serve()
if __name__=="__main__": main()
