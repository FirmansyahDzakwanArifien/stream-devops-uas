import re

import pytest

from shop import order

pytestmark = pytest.mark.csrf

PESANAN = {"buyer": "Budi", "items": [{"id": 4, "qty": 1}]}


def token(client):
    page = client.get("/").get_data(as_text=True)
    return re.search(r'name="csrf-token" content="([^"]+)"', page).group(1)


def test_post_tanpa_token_ditolak(orders):
    res = orders.post("/api/orders", json=PESANAN)
    assert res.status_code == 400 and "Muat ulang" in res.get_json()["error"]
    assert orders.post("/api/orders/AAAA1111/cancel").status_code == 400


def test_token_dari_halaman_toko_diterima_service_order(tmp_path, monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "kunci-uji")
    from shop import catalog

    toko = catalog.create_app(f"sqlite:///{tmp_path}/a.db").test_client()

    def call(path, payload):
        res = toko.post(path, json=payload)
        return res.status_code, res.get_json()

    pesan = order.create_app(f"sqlite:///{tmp_path}/o.db", catalog=call).test_client()
    nilai = token(toko)
    # di browser cookie sesi dari halaman toko ikut terkirim ke service order (host sama)
    cookie = toko.get_cookie("lapak_production")
    pesan.set_cookie(cookie.key, cookie.value)
    assert pesan.post("/api/orders", json=PESANAN, headers={"X-CSRFToken": nilai}).status_code == 201
