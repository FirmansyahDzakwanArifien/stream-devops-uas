"""Service order: membuat dan mengecek pesanan. Stok diminta ke service app."""
import json
import os
import secrets
import urllib.error
import urllib.request
from datetime import datetime, timezone

from flask import abort, jsonify, request
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from .common import create_base, wait_for_database

SCHEMA = """
CREATE TABLE IF NOT EXISTS orders (
    code VARCHAR(8) PRIMARY KEY,
    buyer VARCHAR(60) NOT NULL,
    items TEXT NOT NULL,
    total INTEGER NOT NULL,
    created VARCHAR(32) NOT NULL
)
"""
MAX_LINES, MAX_QTY = 10, 10


def catalog_call(path, payload):
    """(status, isi) dari service app."""
    base = os.environ.get("CATALOG_URL", "http://app:8000")
    req = urllib.request.Request(base + path, data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=5) as res:
            return res.status, json.load(res)
    except urllib.error.HTTPError as err:
        return err.code, json.load(err) if err.headers.get_content_type() == "application/json" else {}
    except (urllib.error.URLError, TimeoutError):
        return 503, {}


def check_order(data):
    """Pesan kesalahan, atau None bila isian benar."""
    buyer, items = data.get("buyer"), data.get("items")
    if not isinstance(buyer, str) or not 2 <= len(buyer.strip()) <= 60:
        return "Nama pemesan 2 sampai 60 huruf."
    if not isinstance(items, list) or not 1 <= len(items) <= MAX_LINES:
        return "Keranjang kosong atau terlalu banyak."
    for item in items:
        if not (isinstance(item, dict) and type(item.get("id")) is int and type(item.get("qty")) is int
                and 1 <= item["qty"] <= MAX_QTY and isinstance(item.get("size", ""), str)):
            return "Isi keranjang tidak valid."
    return None


def create_app(url=None, catalog=catalog_call):
    app = create_base("order", url)
    wait_for_database(app.engine)
    with app.engine.begin() as db:
        db.execute(text(SCHEMA))

    @app.post("/api/orders")
    def create_order():
        data = request.get_json(silent=True)
        problem = check_order(data) if isinstance(data, dict) else "Permintaan tidak valid."
        if problem:
            return jsonify(error=problem), 400
        wanted = [{"id": i["id"], "qty": i["qty"]} for i in data["items"]]
        status, body = catalog("/internal/reserve", {"items": wanted})
        if status == 409:
            return jsonify(error=body.get("error", "Stok tidak cukup.")), 409
        if status != 200:
            app.log.error("service app menjawab %s saat reservasi stok", status)
            return jsonify(error="Toko sedang bermasalah. Coba lagi sebentar."), 502

        lines = []
        for item, product in zip(data["items"], body["items"]):
            size = item.get("size", "")
            if product["sizes"] and size not in product["sizes"]:
                catalog("/internal/release", {"items": wanted})
                return jsonify(error=f"Pilih ukuran untuk {product['name']}."), 400
            lines.append({"name": product["name"], "size": size if product["sizes"] else "",
                          "qty": item["qty"], "price": product["price"]})
        order = {"code": secrets.token_hex(4).upper(), "buyer": data["buyer"].strip(), "items": lines,
                 "total": sum(i["qty"] * i["price"] for i in lines),
                 "created": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        try:
            with app.engine.begin() as db:
                db.execute(text("INSERT INTO orders (code, buyer, items, total, created) "
                                "VALUES (:code, :buyer, :items, :total, :created)"),
                           {**order, "items": json.dumps(lines)})
        except SQLAlchemyError:
            app.log.error("pesanan gagal disimpan, stok dikembalikan")
            catalog("/internal/release", {"items": wanted})
            return jsonify(error="Pesanan gagal disimpan."), 500
        app.log.info("pesanan %s dibuat, total %s", order["code"], order["total"])
        return jsonify(order), 201

    @app.get("/api/orders/<code>")
    def find_order(code):
        with app.engine.connect() as db:
            row = db.execute(text("SELECT * FROM orders WHERE code = :code"), {"code": code.upper()}).first()
        if not row:
            abort(404)
        return jsonify({**row._mapping, "items": json.loads(row.items)})

    return app
