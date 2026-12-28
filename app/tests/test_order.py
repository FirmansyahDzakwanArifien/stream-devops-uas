import io
import urllib.error
from email.message import Message

import pytest
from sqlalchemy import text

from shop import order


def kirim(orders, items, buyer="Budi"):
    return orders.post("/api/orders", json={"buyer": buyer, "items": items})


def test_pesanan_berhasil_dan_bisa_dicek(orders, client):
    res = kirim(orders, [{"id": 1, "qty": 2, "size": "L"}, {"id": 4, "qty": 1}])
    assert res.status_code == 201
    made = res.get_json()
    assert made["total"] == 190000
    found = orders.get(f"/api/orders/{made['code'].lower()}").get_json()
    assert found["items"][0]["size"] == "L"
    assert client.get("/api/products/1").get_json()["stock"] == 38


def test_pesanan_tidak_ada(orders):
    assert orders.get("/api/orders/TIDAKADA").status_code == 404


@pytest.mark.parametrize("payload", [
    None, {"buyer": "A", "items": [{"id": 1, "qty": 1}]}, {"buyer": "Budi", "items": []},
    {"buyer": "Budi", "items": [{"id": 1, "qty": 11}]},
])
def test_isian_salah_ditolak(orders, payload):
    assert orders.post("/api/orders", json=payload).status_code == 400


def test_ukuran_wajib_dan_stok_dikembalikan(orders, client):
    assert kirim(orders, [{"id": 1, "qty": 1}]).status_code == 400
    assert client.get("/api/products/1").get_json()["stock"] == 40


def test_stok_kurang(orders, client):
    client.post("/internal/reserve", json={"items": [{"id": 2, "qty": 14}]})
    res = kirim(orders, [{"id": 2, "qty": 2, "size": "M"}])
    assert res.status_code == 409 and "Hoodie" in res.get_json()["error"]


def test_service_app_mati(tmp_path):
    app = order.create_app(f"sqlite:///{tmp_path}/o.db", catalog=lambda path, payload: (503, {}))
    assert kirim(app.test_client(), [{"id": 1, "qty": 1}]).status_code == 502


def test_gagal_simpan_mengembalikan_stok(order_app, client):
    with order_app.engine.begin() as db:
        db.execute(text("DROP TABLE orders"))
    assert kirim(order_app.test_client(), [{"id": 4, "qty": 1}]).status_code == 500
    assert client.get("/api/products/4").get_json()["stock"] == 100


class Balasan(io.BytesIO):
    status = 200


def test_panggilan_ke_service_app(monkeypatch):
    monkeypatch.setattr(order.urllib.request, "urlopen", lambda req, timeout: Balasan(b'{"ok": true}'))
    assert order.catalog_call("/x", {}) == (200, {"ok": True})


@pytest.mark.parametrize("ctype,body,expected", [
    ("application/json", b'{"error": "habis"}', {"error": "habis"}), ("text/html", b"<p>", {}),
])
def test_panggilan_ke_service_app_ditolak(monkeypatch, ctype, body, expected):
    headers = Message()
    headers["Content-Type"] = ctype

    def gagal(req, timeout):
        raise urllib.error.HTTPError(req.full_url, 409, "x", headers, io.BytesIO(body))

    monkeypatch.setattr(order.urllib.request, "urlopen", gagal)
    assert order.catalog_call("/x", {}) == (409, expected)


def test_panggilan_ke_service_app_tak_terhubung(monkeypatch):
    def gagal(req, timeout):
        raise urllib.error.URLError("mati")

    monkeypatch.setattr(order.urllib.request, "urlopen", gagal)
    assert order.catalog_call("/x", {}) == (503, {})
