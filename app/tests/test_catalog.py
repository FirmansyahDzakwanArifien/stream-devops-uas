import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

from shop import catalog, common


def stock(client, product_id):
    return client.get(f"/api/products/{product_id}").get_json()["stock"]


def test_health_dan_metrics(client):
    assert client.get("/health").get_json()["status"] == "ok"
    client.get("/api/products")
    assert b'path="/api/products",service="app",status="200"' in client.get("/metrics").data


def test_health_gagal_bila_database_mati(shop_app, client, tmp_path):
    shop_app.engine = create_engine(f"sqlite:///{tmp_path}/tidak/ada.db")
    assert client.get("/health").status_code == 503


def test_halaman_toko(client):
    page = client.get("/").get_data(as_text=True)
    assert "Kaos Angkatan" in page and "Rp85.000" in page
    assert "Kaos Angkatan" not in client.get("/?kategori=Aksesori").get_data(as_text=True)
    assert client.get("/keranjang").status_code == 200
    assert client.get("/pesanan").status_code == 200


def test_daftar_produk(client):
    assert len(client.get("/api/products").get_json()) == 6
    assert client.get("/api/products/1").get_json()["sizes"] == ["S", "M", "L", "XL"]
    assert client.get("/api/products/99").status_code == 404


def test_reservasi_mengurangi_stok_lalu_dikembalikan(client):
    body = {"items": [{"id": 1, "qty": 3}]}
    assert client.post("/internal/reserve", json=body).status_code == 200
    assert stock(client, 1) == 37
    client.post("/internal/release", json=body)
    assert stock(client, 1) == 40


def test_reservasi_batal_semua_bila_satu_kurang(client):
    res = client.post("/internal/reserve", json={"items": [{"id": 1, "qty": 1}, {"id": 2, "qty": 999}]})
    assert res.status_code == 409
    assert stock(client, 1) == 40


@pytest.mark.parametrize("body", [{}, {"items": []}, {"items": [{"id": "1", "qty": 1}]}, {"items": [{"id": 1, "qty": -5}]}])
def test_reservasi_menolak_isian_salah(client, body):
    assert client.post("/internal/reserve", json=body).status_code == 400


def test_error_percobaan_hanya_di_luar_production(shop_app, client):
    assert client.get("/api/debug/error").status_code == 404
    shop_app.config["DEPLOY_ENV"] = "staging"
    assert client.get("/api/debug/error").status_code == 500


def test_alamat_database(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("DB_NAME", "lapak_staging")
    assert common.database_url().endswith("@db/lapak_staging")
    monkeypatch.setenv("DATABASE_URL", "sqlite://")
    assert common.database_url() == "sqlite://"


def test_menunggu_database_menyerah(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path}/tidak/ada.db")
    with pytest.raises(SQLAlchemyError):
        common.wait_for_database(engine, attempts=2, delay=0)


def test_isi_awal_tidak_digandakan(shop_app):
    catalog.init_db(shop_app.engine)
    assert len(shop_app.test_client().get("/api/products").get_json()) == 6


def test_foto_diperbarui_tanpa_mengubah_stok(tmp_path):
    url = f"sqlite:///{tmp_path}/lama.db"
    lama = catalog.create_app(url)
    with lama.engine.begin() as db:
        db.execute(text("UPDATE products SET image = 'kaos.svg', stock = 7 WHERE id = 1"))
    kaos = catalog.create_app(url).test_client().get("/api/products/1").get_json()
    assert kaos["image"] == "kaos.jpg" and kaos["stock"] == 7
