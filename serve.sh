mkdir -p ~/.config/systemd/user && cat <<'EOF' > ~/.config/systemd/user/pyhttp.service
[Unit]
Description=Python HTTP Server
After=network.target

[Service]
ExecStart=/usr/bin/python3 -m http.server 8080 -d %h/Tomie_Wants_to_Get_Married_Expansion-v1.3801-Linux
Restart=on-failure

[Install]
WantedBy=default.target
EOF
systemctl --user daemon-reload
systemctl --user reset-failed pyhttp.service
systemctl --user enable --now pyhttp.service
systemctl --user status pyhttp.service
