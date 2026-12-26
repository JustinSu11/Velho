"""Serves a baked floor to studio_preview.luau. Only on this computer: python serve_preview.py <folder>"""
import http.server, os, sys, zlib
os.chdir(sys.argv[1])
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        f = os.path.basename(self.path.split("?")[0])
        if os.path.exists(f): data = open(f, "rb").read()
        elif os.path.exists(f + ".z"): data = zlib.decompress(open(f + ".z", "rb").read())
        else: return self.send_error(404)
        self.send_response(200); self.send_header("Content-Type", "application/octet-stream"); self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)
    def log_message(self, *a): pass
http.server.ThreadingHTTPServer(("localhost", 8765), H).serve_forever()
