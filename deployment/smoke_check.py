"""Read-only deployment checks. No signups, uploaded files, or private records."""
import argparse,urllib.request,json
def main():
    p=argparse.ArgumentParser();p.add_argument("origin",help="e.g. http://127.0.0.1:8000");a=p.parse_args()
    base=a.origin.rstrip("/")
    for path in ("/api/v1/health","/","/src/main.js","/src/styles/global.css"):
        with urllib.request.urlopen(base+path,timeout=15) as r:
            assert r.status==200,path
            if path.endswith("health"):assert json.load(r)["status"]=="ok"
            if path=="/":assert "frame-ancestors 'none'" in r.headers.get("Content-Security-Policy","")
            print("PASS",path)
if __name__=="__main__":main()
