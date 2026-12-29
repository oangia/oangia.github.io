mkdir -p ~/.config/systemd/user && cat <<'EOF' > ~/.config/systemd/user/pyhttp.service
[Unit]
Description=Serve Single Remote File
After=network-online.target
Wants=network-online.target

[Service]
ExecStart=/usr/bin/python3 -c 'import http.server, urllib.request; data = urllib.request.urlopen("https://oangia.github.io/index.html").read(); H = type("H", (http.server.BaseHTTPRequestHandler,), {"do_GET": lambda self: (self.send_response(200), self.send_header("Content-Length", str(len(data))), self.end_headers(), self.wfile.write(data)), "log_message": lambda *a: None}); http.server.ThreadingHTTPServer(("127.0.0.1", 8080), H).serve_forever()'
Restart=on-failure

[Install]
WantedBy=default.target
EOF
systemctl --user daemon-reload
systemctl --user reset-failed pyhttp.service
systemctl --user enable --now pyhttp.service
systemctl --user status pyhttp.service
