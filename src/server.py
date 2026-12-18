from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

handler = partial(SimpleHTTPRequestHandler, directory="./")

with ThreadingHTTPServer(("0.0.0.0", 0), handler) as server:
    host, port = server.server_address
    print(f"http://{host}:{port}")
    server.serve_forever() 