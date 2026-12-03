#!/usr/bin/env python3
"""
ECWMS - Electronics Components Warehouse Management System
Development entry point.

Usage:
    python run.py                 # start on http://127.0.0.1:5000
    HOST=0.0.0.0 python run.py    # expose on the LAN for the scanning station
    PORT=8080 python run.py
"""
from app import create_app

app = create_app()

if __name__ == "__main__":
    import os

    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "5000"))
    # host=0.0.0.0 lets a USB hand-held scanner PC / phone camera on the same
    # LAN reach the scanning station page.
    app.run(host=host, port=port, debug=True)
