"""Service order: pesanan dan pembayaran. Stok diminta ke service app.

Pembayaran online hanya SIMULASI: tidak ada uang atau penyedia pembayaran sungguhan.
"""
import json
import os
import secrets
import urllib.error
import urllib.request
from datetime import datetime, timezone

from flask import abort, jsonify, request
from sqlalchemy import inspect, text
from sqlalchemy.exc import SQLAlchemyError

from .common import create_base, wait_for_database

SCHEMA = """
CREATE TABLE IF NOT EXISTS orders (
    code VARCHAR(8) PRIMARY KEY,
    buyer VARCHAR(60) NOT NULL,
    items TEXT NOT NULL,
    total INTEGER NOT NULL,
    created VARCHAR(32) NOT NULL,
    method VARCHAR(12) NOT NULL DEFAULT 'koperasi',
    status VARCHAR(12) NOT NULL DEFAULT 'menunggu'
)
"""
# Kolom yang ditambahkan setelah versi pertama: (nama, nilai bawaan)
NEW_COLUMNS = (("method", "koperasi"), ("status", "menunggu"))
METHODS = ("koperasi", "online")
MAX_LINES, MAX_QTY = 10, 10
RELEASE_PATH = "/internal/release"


def init_db(engine):
    with engine.begin() as db:
        db.execute(text(SCHEMA))
        have = {c["name"] for c in inspect(db).get_columns("orders")}
        for name, default in NEW_COLUMNS:
            if name not in have:
                db.execute(text(f"ALTER TABLE orders ADD COLUMN {name} VARCHAR(12) NOT NULL DEFAULT '{default}'"))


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
    if data.get("method", "koperasi") not in METHODS:
        return "Pilih cara bayar."
    for item in items:
        if not (isinstance(item, dict) and type(item.get("id")) is int and type(item.get("qty")) is int
                and 1 <= item["qty"] <= MAX_QTY and isinstance(item.get("size", ""), str)):
            return "Isi keranjang tidak valid."
    return None


def load_order(engine, code):
    with engine.connect() as db:
        row = db.execute(text("SELECT * FROM orders WHERE code = :code"), {"code": code.upper()}).first()
    if not row:
        abort(404)
    return {**row._mapping, "items": json.loads(row.items)}


def move_order(engine, code, status):
    """Ubah status hanya bila masih menunggu, supaya tidak bisa dibayar atau dibatalkan dua kali."""
    with engine.begin() as db:
        done = db.execute(text("UPDATE orders SET status = :status WHERE code = :code AND status = 'menunggu'"),
                          {"status": status, "code": code.upper()})
    return done.rowcount == 1


def build_lines(items, products):
    """(baris pesanan, None), atau (None, nama barang) bila ukurannya belum dipilih."""
    lines = []
    for item, product in zip(items, products):
        size = item.get("size", "")
        if product["sizes"] and size not in product["sizes"]:
            return None, product["name"]
        lines.append({"id": item["id"], "name": product["name"], "size": size if product["sizes"] else "",
                      "qty": item["qty"], "price": product["price"]})
    return lines, None


def save_order(engine, order):
    with engine.begin() as db:
        db.execute(text("INSERT INTO orders (code, buyer, items, total, created, method, status) "
                        "VALUES (:code, :buyer, :items, :total, :created, :method, :status)"),
                   {**order, "items": json.dumps(order["items"])})


def place_order(app, catalog, data):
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

    lines, missing_size = build_lines(data["items"], body["items"])
    if missing_size:
        catalog(RELEASE_PATH, {"items": wanted})
        return jsonify(error=f"Pilih ukuran untuk {missing_size}."), 400
    order = {"code": secrets.token_hex(4).upper(), "buyer": data["buyer"].strip(), "items": lines,
             "total": sum(i["qty"] * i["price"] for i in lines),
             "created": datetime.now(timezone.utc).isoformat(timespec="seconds"),
             "method": data.get("method", "koperasi"), "status": "menunggu"}
    try:
        save_order(app.engine, order)
    except SQLAlchemyError:
        app.log.error("pesanan gagal disimpan, stok dikembalikan")
        catalog(RELEASE_PATH, {"items": wanted})
        return jsonify(error="Pesanan gagal disimpan."), 500
    app.log.info("pesanan %s dibuat, total %s", order["code"], order["total"])
    return jsonify(order), 201


def pay_order(app, code):
    """Simulasi gerbang pembayaran: menandai pesanan online sebagai lunas."""
    order = load_order(app.engine, code)
    if order["method"] != "online":
        return jsonify(error="Pesanan ini dibayar di koperasi."), 409
    if not move_order(app.engine, code, "lunas"):
        return jsonify(error="Pesanan sudah dibayar atau dibatalkan."), 409
    app.log.info("pembayaran simulasi diterima untuk pesanan %s", order["code"])
    return jsonify(load_order(app.engine, code))


def cancel_order(app, catalog, code):
    order = load_order(app.engine, code)
    if not move_order(app.engine, code, "dibatalkan"):
        return jsonify(error="Pesanan sudah dibayar atau dibatalkan."), 409
    # Pesanan lama belum menyimpan id barang, jadi stoknya tidak bisa dikembalikan otomatis
    items = [{"id": i["id"], "qty": i["qty"]} for i in order["items"] if "id" in i]
    if items:
        status, _ = catalog(RELEASE_PATH, {"items": items})
        if status != 200:
            app.log.error("stok pesanan %s gagal dikembalikan", order["code"])
    return jsonify(load_order(app.engine, code))


def create_app(url=None, catalog=catalog_call):
    app = create_base("order", url)
    wait_for_database(app.engine)
    init_db(app.engine)

    @app.post("/api/orders")
    def create_order():
        return place_order(app, catalog, request.get_json(silent=True))

    @app.get("/api/orders/<code>")
    def find_order(code):
        return jsonify(load_order(app.engine, code))

    @app.post("/api/orders/<code>/pay")
    def pay(code):
        return pay_order(app, code)

    @app.post("/api/orders/<code>/cancel")
    def cancel(code):
        return cancel_order(app, catalog, code)

    return app
