import pytest
from flask_wtf.csrf import CSRFProtect

from shop import catalog, order


@pytest.fixture(autouse=True)
def tanpa_token(request, monkeypatch):
    """Test logika toko tidak mengirim token; test bertanda "csrf" memakai proteksi asli."""
    if "csrf" not in request.keywords:
        monkeypatch.setattr(CSRFProtect, "protect", lambda self: None)


@pytest.fixture
def shop_app(tmp_path):
    return catalog.create_app(f"sqlite:///{tmp_path}/app.db")


@pytest.fixture
def client(shop_app):
    return shop_app.test_client()


@pytest.fixture
def order_app(tmp_path, client):
    def call(path, payload):
        res = client.post(path, json=payload)
        return res.status_code, res.get_json()

    return order.create_app(f"sqlite:///{tmp_path}/order.db", catalog=call)


@pytest.fixture
def orders(order_app):
    return order_app.test_client()
