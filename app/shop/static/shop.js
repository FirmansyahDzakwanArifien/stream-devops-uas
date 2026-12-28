const KEY = 'lapak-keranjang';
const rupiah = n => 'Rp' + n.toLocaleString('id-ID');
const $ = id => document.getElementById(id);
const load = () => { try { return JSON.parse(localStorage.getItem(KEY)) || []; } catch { return []; } };
const save = items => { localStorage.setItem(KEY, JSON.stringify(items)); count(); };
const count = () => { $('cart-count').textContent = load().reduce((n, i) => n + i.qty, 0); };
const say = text => { $('pesan').textContent = text; };

function el(tag, text) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  return node;
}

document.querySelectorAll('form.tambah').forEach(form => form.addEventListener('submit', event => {
  event.preventDefault();
  const id = Number(form.dataset.id);
  const size = form.elements.size ? form.elements.size.value : '';
  const items = load();
  const found = items.find(i => i.id === id && i.size === size);
  if (found) found.qty = Math.min(found.qty + 1, 10);
  else items.push({ id, size, qty: 1 });
  save(items);
  say('Barang masuk keranjang.');
}));

async function showCart() {
  const items = load();
  $('kosong').hidden = items.length > 0;
  $('isi').hidden = items.length === 0;
  if (!items.length) return;
  const products = await (await fetch('/api/products')).json();
  let total = 0;
  const rows = items.map((item, index) => {
    const p = products.find(x => x.id === item.id);
    if (!p) return null;
    total += p.price * item.qty;
    const row = el('tr');
    const remove = el('button', 'Hapus');
    remove.type = 'button';
    remove.addEventListener('click', () => { save(load().filter((_, i) => i !== index)); showCart(); });
    const last = el('td');
    last.append(remove);
    row.append(el('td', item.size ? `${p.name} (${item.size})` : p.name), el('td', item.qty), el('td', rupiah(p.price * item.qty)), last);
    return row;
  });
  $('baris').replaceChildren(...rows.filter(Boolean));
  $('total').textContent = rupiah(total);
}

if ($('pesan-form')) {
  showCart();
  $('pesan-form').addEventListener('submit', async event => {
    event.preventDefault();
    const button = event.target.querySelector('button');
    button.disabled = true;
    try {
      const res = await fetch('/api/orders', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ buyer: event.target.elements.buyer.value, items: load() }),
      });
      const body = await res.json();
      if (!res.ok) return say(body.error);
      save([]);
      showCart();
      $('kosong').hidden = true;
      say(`Pesanan tercatat. Simpan kode ${body.code}, total ${rupiah(body.total)}.`);
    } catch {
      say('Tidak bisa menghubungi toko. Coba lagi.');
    } finally {
      button.disabled = false;
    }
  });
}

if ($('cek-form')) {
  $('cek-form').addEventListener('submit', async event => {
    event.preventDefault();
    say('');
    $('hasil').replaceChildren();
    const res = await fetch('/api/orders/' + encodeURIComponent(event.target.elements.code.value));
    if (!res.ok) return say('Kode pesanan tidak ditemukan.');
    const order = await res.json();
    const list = el('ul');
    order.items.forEach(i => list.append(el('li', `${i.qty} × ${i.name}${i.size ? ` (${i.size})` : ''}`)));
    $('hasil').append(el('p', `Atas nama ${order.buyer}`), list, el('p', `Total ${rupiah(order.total)}`));
  });
}

count();
