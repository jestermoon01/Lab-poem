import os, sys
sys.path.insert(0, "/lab/lab/implant")
SUPPORT = "http://dropbox/ejejejdfbbebe/nodejs.org/refs/heads/main/static/dash.css"
C2 = "c2"
OUT = "/out/c2.log"

def beacons():
    try:
        return [l for l in open(OUT) if '"ev": "beacon"' in l]
    except FileNotFoundError:
        return []
