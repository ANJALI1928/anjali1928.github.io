"""Local browser smoke checks; do not publish or upload personal assets."""
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from threading import Thread
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]

def main():
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(ROOT)))
    worker=Thread(target=server.serve_forever,daemon=True)
    worker.start()
    url=f'http://127.0.0.1:{server.server_port}/'
    try:
        with sync_playwright() as p:
            browser=p.chromium.launch()
            for width,height in [(1440,900),(390,844)]:
                page=browser.new_page(viewport={'width':width,'height':height})
                errors=[]
                page.on('pageerror',lambda e:errors.append(str(e)))
                response=page.goto(url,wait_until='load')
                assert response.status==200
                assert page.title().strip()
                assert page.locator('body').is_visible()
                assert page.locator('meta[name=viewport]').count()==1
                assert page.locator('img:not([alt])').count()==0
                links=page.locator('a[href]').evaluate_all('(els) => els.map(e=>e.getAttribute("href"))')
                for link in links:
                    if not link or link.startswith(('#','mailto:','tel:','data:','javascript:')):
                        continue
                    parsed=urlparse(link)
                    if parsed.scheme or parsed.netloc:
                        continue
                    target=ROOT/parsed.path.lstrip('/')
                    assert target.exists(),f'Missing local link: {parsed.path}'
                assert not errors, f'JavaScript errors: {errors}'
                print(f'{width}x{height}: title, rendering, local links, alt attributes and runtime JS passed')
                page.close()
            browser.close()
    finally:
        server.shutdown()
        server.server_close()

if __name__=='__main__':
    main()
