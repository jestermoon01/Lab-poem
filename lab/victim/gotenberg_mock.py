#!/usr/bin/env python3
"""Two-line Flask stub: stands in for Gotenberg so the scanner test (H9) has a
second, unrelated open port to find on each victim."""
from flask import Flask, jsonify

app = Flask(__name__)

@app.get("/")
def root():
    return jsonify(status="ok")

if __name__ == "__main__":
    app.run("0.0.0.0", 3000)
