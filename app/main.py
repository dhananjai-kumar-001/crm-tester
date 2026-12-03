#!/usr/bin/env python3
"""Live CRM Payload Tester - desktop app.

Serves Index.html on 127.0.0.1 and relays each update to the CRM API from this
machine (no browser CORS). Opens in its own window; falls back to the browser.

Dev run:      python3 app/main.py
Browser mode: python3 app/main.py --browser
"""
import http.client
import json
import os
import platform
import signal
import ssl
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse

APP_NAME = "Live CRM Payload Tester"
APP_ID = "LiveCRMPayloadTester"
PORT = 8765
ALLOWED_DOMAINS = {"squadstack.com", "squadstack.ai"}   # any subdomain of these is allowed
OK_HOSTS = {f"127.0.0.1:{PORT}", f"localhost:{PORT}"}
RES = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))


def _read(name, default=""):
    for base in (RES, os.path.dirname(RES)):
        p = os.path.join(base, name)
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                return f.read().strip()
    return default


VERSION = _read("version.txt", "dev") or "dev"
try:
    CONFIG = json.loads(_read("config.json", "{}") or "{}")
except ValueError:
    CONFIG = {}
UPDATE = None


def data_dir():
    if sys.platform == "darwin":
        base = os.path.expanduser("~/Library/Application Support")
    elif os.name == "nt":
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
    else:
        base = os.path.expanduser("~/.local/share")
    p = os.path.join(base, APP_ID)
    os.makedirs(p, exist_ok=True)
    return p


# A windowed app has no console, so keep a log for troubleshooting.
if getattr(sys, "frozen", False):
    try:
        _log = open(os.path.join(data_dir(), "app.log"), "a", buffering=1, encoding="utf-8")
        sys.stdout = sys.stderr = _log
    except OSError:
        pass


# ---------------- HTTPS to the CRM API ----------------
def _make_ctx():
    ctx = ssl.create_default_context()
    for cafile in ("/etc/ssl/cert.pem",):          # macOS system bundle
        if os.path.exists(cafile):
            try:
                ctx.load_verify_locations(cafile=cafile)
            except Exception:
                pass
    try:
        import certifi
        ctx.load_verify_locations(cafile=certifi.where())
    except Exception:
        pass
    return ctx


_ctx = _make_ctx()
_pool, _lock = {}, threading.Lock()


def _take(netloc, host, port):
    with _lock:
        conns = _pool.setdefault(netloc, [])
        if conns:
            return conns.pop()
    return http.client.HTTPSConnection(host, port, timeout=30, context=_ctx)


def _give(netloc, conn):
    with _lock:
        _pool.setdefault(netloc, []).append(conn)


def forward(url, body, auth):
    u = urlparse(url)
    path = u.path + ("?" + u.query if u.query else "")
    headers = {"Content-Type": "application/json", "Authorization": auth,
               "Content-Length": str(len(body))}
    for attempt in (1, 2):
        conn = _take(u.netloc, u.hostname, u.port or 443)
        try:
            conn.request("POST", path, body=body, headers=headers)
            resp = conn.getresponse()
            data = resp.read()
            if resp.will_close:
                conn.close()
            else:
                _give(u.netloc, conn)
            return resp.status, data
        except (http.client.RemoteDisconnected, http.client.CannotSendRequest,
                ConnectionResetError, BrokenPipeError):
            conn.close()                              # stale keep-alive; retry once
            if attempt == 2:
                raise


# ---------------- update check ----------------
def _vt(v):
    try:
        return tuple(int(x) for x in str(v).lstrip("v").split("."))
    except ValueError:
        return ()


def check_update():
    global UPDATE
    url = CONFIG.get("update_url")
    if not url or not _vt(VERSION):
        return
    try:
        req = urllib.request.Request(url, headers={"User-Agent": APP_ID})
        with urllib.request.urlopen(req, timeout=8, context=_ctx) as r:
            info = json.load(r)
        if _vt(info.get("version", "")) > _vt(VERSION):
            UPDATE = info
    except Exception as e:  # noqa: BLE001
        print("Update check skipped:", e)


# ---------------- local server ----------------
class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=RES, **k)

    def log_message(self, fmt, *args):
        pass

    def _send(self, status, data, ctype="application/json"):
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def _local_only(self):
        if self.headers.get("Host", "") not in OK_HOSTS:
            self._send(403, b'{"relay_error":"Open the tester from the app."}')
            return False
        return True

    def do_GET(self):
        if not self._local_only():
            return
        p = self.path.split("?")[0]
        if p == "/__app":
            info = {"name": APP_NAME, "version": VERSION, "update": UPDATE,
                    "platform": sys.platform, "arch": platform.machine().lower()}
            return self._send(200, json.dumps(info).encode())
        if p in ("/", "/index.html", "/Index.html"):
            self.path = "/Index.html"
            return super().do_GET()
        self.send_error(404)

    def do_POST(self):
        if not self._local_only():
            return
        if self.path == "/__shutdown":
            if self.headers.get("X-LCPT-App") != "1":
                return self.send_error(403)
            self._send(200, b'{"ok":true}')
            threading.Timer(0.2, lambda: os._exit(0)).start()
            return
        if self.path != "/relay":
            return self.send_error(404)
        target = self.headers.get("X-Target-Url", "")
        u = urlparse(target)
        host = (u.hostname or "").lower()
        if u.scheme != "https" or not any(host == d or host.endswith("." + d) for d in ALLOWED_DOMAINS):
            msg = json.dumps({"relay_error": f"Endpoint not allowed: {u.hostname}. Only squadstack.com and squadstack.ai addresses can be called."})
            return self._send(400, msg.encode())
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        try:
            status, data = forward(target, body, self.headers.get("Authorization", ""))
        except ssl.SSLCertVerificationError as e:
            detail = str(getattr(e, "verify_message", "") or e)
            msg = {"relay_error": f"SSL certificate check failed ({detail}). If it says self-signed certificate in chain, "
                                  "your network inspects HTTPS: ask IT for the root certificate, or try another network."}
            return self._send(502, json.dumps(msg).encode())
        except Exception as e:  # noqa: BLE001
            return self._send(502, json.dumps({"relay_error": str(e)}).encode())
        self._send(status, data)


class Server(ThreadingHTTPServer):
    allow_reuse_address = os.name != "nt"   # on Windows this would let two copies share the port
    daemon_threads = True


def _stop_running_copy():
    """Ask a copy of this app (or the old server.py) holding the port to quit."""
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        req = urllib.request.Request(f"http://127.0.0.1:{PORT}/__shutdown", data=b"",
                                     method="POST", headers={"X-LCPT-App": "1"})
        opener.open(req, timeout=2)
        return True
    except Exception:
        pass
    if os.name == "nt":
        return False
    try:   # older server.py had no /__shutdown
        pids = subprocess.run(["lsof", "-nP", "-ti", f"tcp:{PORT}", "-sTCP:LISTEN"],
                              capture_output=True, text=True).stdout.split()
    except FileNotFoundError:
        return False
    stopped = False
    for pid in pids:
        cmd = subprocess.run(["ps", "-p", pid, "-o", "command="], capture_output=True, text=True).stdout
        if "server.py" in cmd and int(pid) != os.getpid():
            try:
                os.kill(int(pid), signal.SIGTERM)
                stopped = True
            except ProcessLookupError:
                pass
    return stopped


def bind():
    for attempt in range(8):
        try:
            return Server(("127.0.0.1", PORT), Handler)
        except OSError:
            if attempt == 0 and not _stop_running_copy():
                break
            time.sleep(0.5)
    raise RuntimeError(f"Port {PORT} is being used by another program. Close it and open the tester again.")


def show_message(text):
    try:
        import webview
        html = ("<body style='font:15px -apple-system,Segoe UI,sans-serif;padding:28px;line-height:1.5'>"
                f"<h3 style='margin-top:0'>{APP_NAME}</h3><p>{text}</p></body>")
        webview.create_window(APP_NAME, html=html, width=520, height=240)
        webview.start()
    except Exception:
        print(text)


def main():
    print(f"--- {APP_NAME} {VERSION} starting {time.strftime('%Y-%m-%d %H:%M:%S')}")
    try:
        srv = bind()
    except RuntimeError as e:
        show_message(str(e))
        return
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    threading.Thread(target=check_update, daemon=True).start()
    url = f"http://127.0.0.1:{PORT}/"

    if "--browser" not in sys.argv:
        try:
            import webview
            try:
                webview.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] = True
            except Exception:
                pass
            webview.create_window(APP_NAME, url, width=1280, height=880, min_size=(900, 640))
            webview.start(private_mode=False, storage_path=data_dir())
            srv.shutdown()
            os._exit(0)
        except ImportError:
            pass
        except Exception as e:  # noqa: BLE001  e.g. WebView2 missing on Windows
            print("Window failed, using the browser instead:", e)

    print(f"Running at {url}  (Ctrl+C to stop)")
    webbrowser.open(url)
    try:
        while True:
            time.sleep(3600)
    except KeyboardInterrupt:
        os._exit(0)


if __name__ == "__main__":
    main()
