"""Service app: halaman toko, daftar produk, dan stok."""
from flask import abort, jsonify, render_template, request
from sqlalchemy import text

from .common import create_base, wait_for_database

SCHEMA = """
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    category VARCHAR(40) NOT NULL,
    price INTEGER NOT NULL,
    stock INTEGER NOT NULL CHECK (stock >= 0),
    sizes VARCHAR(40) NOT NULL DEFAULT '',
    image VARCHAR(60) NOT NULL,
    description VARCHAR(300) NOT NULL
)
"""

PRODUCTS = [
    (1, "Kaos Angkatan", "Pakaian", 85000, 40, "S,M,L,XL", "kaos.jpg", "Katun combed 30s, warna hijau sage."),
    (2, "Hoodie Himpunan", "Pakaian", 185000, 15, "M,L,XL", "hoodie.jpg", "Fleece tebal, warna cokelat muda."),
    (3, "Totebag Kanvas", "Perlengkapan", 45000, 30, "", "totebag.jpg", "Muat laptop 14 inci dan buku kuliah."),
    (4, "Lanyard Kampus", "Aksesori", 20000, 100, "", "lanyard.jpg", "Lebar 2 cm, sudah termasuk tempat kartu mahasiswa."),
    (5, "Tumbler 500 ml", "Perlengkapan", 75000, 25, "", "tumbler.jpg", "Baja tahan karat, tutup ulir."),
    (6, "Paket Stiker", "Aksesori", 15000, 80, "", "stiker.jpg", "Isi enam stiker vinil tahan air."),
]
COLUMNS = ("id", "name", "category", "price", "stock", "sizes", "image", "description")


def init_db(engine):
    with engine.begin() as db:
        db.execute(text(SCHEMA))
        if db.execute(text("SELECT COUNT(*) FROM products")).scalar() == 0:
            marks = ", ".join(":" + c for c in COLUMNS)
            db.execute(text(f"INSERT INTO products ({', '.join(COLUMNS)}) VALUES ({marks})"),
                       [dict(zip(COLUMNS, row)) for row in PRODUCTS])
        # Foto dan deskripsi mengikuti kode, juga pada database yang sudah terisi; stok tidak disentuh
        db.execute(text("UPDATE products SET image = :image, description = :description WHERE id = :id"),
                   [dict(zip(COLUMNS, row)) for row in PRODUCTS])


def as_product(row):
    product = dict(row._mapping)
    product["sizes"] = [s for s in product["sizes"].split(",") if s]
    return product


def read_items():
    """Daftar {id, qty} dari badan permintaan, atau 400."""
    items = (request.get_json(silent=True) or {}).get("items")
    valid = isinstance(items, list) and items and all(
        isinstance(i, dict) and type(i.get("id")) is int and type(i.get("qty")) is int and i["qty"] > 0
        for i in items)
    if not valid:
        abort(400)
    return items


def create_app(url=None):
    app = create_base("app", url)
    wait_for_database(app.engine)
    init_db(app.engine)

    @app.template_filter("rupiah")
    def rupiah(value):
        return "Rp" + f"{value:,}".replace(",", ".")

    def products(category=None):
        query = "SELECT * FROM products"
        if category:
            query += " WHERE category = :category"
        with app.engine.connect() as db:
            return [as_product(r) for r in db.execute(text(query + " ORDER BY id"), {"category": category})]

    @app.get("/")
    def home():
        category = request.args.get("kategori")
        categories = sorted({p["category"] for p in products()})
        return render_template("index.html", products=products(category), categories=categories, current=category)

    @app.get("/keranjang")
    def cart():
        return render_template("keranjang.html")

    @app.get("/pesanan")
    def order_page():
        return render_template("pesanan.html")

    @app.get("/api/products")
    def list_products():
        return jsonify(products(request.args.get("kategori")))

    @app.get("/api/products/<int:product_id>")
    def one_product(product_id):
        found = [p for p in products() if p["id"] == product_id]
        if not found:
            abort(404)
        return jsonify(found[0])

    @app.post("/internal/reserve")
    def reserve():
        """Kurangi stok untuk semua barang sekaligus; gagal satu berarti batal semua."""
        items = read_items()
        reserved = []
        with app.engine.connect() as db:
            for item in items:
                taken = db.execute(text("UPDATE products SET stock = stock - :qty WHERE id = :id AND stock >= :qty"), item)
                row = db.execute(text("SELECT * FROM products WHERE id = :id"), item).first()
                if taken.rowcount != 1:
                    db.rollback()
                    app.log.warning("stok tidak cukup untuk produk %s", item["id"])
                    return jsonify(error=f"Stok {row.name if row else 'produk'} tidak cukup."), 409
                reserved.append({**as_product(row), "qty": item["qty"]})
            db.commit()
        return jsonify(items=reserved)

    @app.post("/internal/release")
    def release():
        with app.engine.begin() as db:
            db.execute(text("UPDATE products SET stock = stock + :qty WHERE id = :id"), read_items())
        return jsonify(ok=True)

    @app.get("/api/debug/error")
    def debug_error():
        """Untuk menguji alert. Tidak tersedia di production."""
        if app.config["DEPLOY_ENV"] == "production":
            abort(404)
        app.log.error("error percobaan dipicu dari /api/debug/error")
        return jsonify(error="Error percobaan."), 500

    return app
