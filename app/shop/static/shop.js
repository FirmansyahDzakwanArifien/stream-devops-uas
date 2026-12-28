const KEY = 'lapak-keranjang';
const rupiah = n => 'Rp' + n.toLocaleString('id-ID');
const $ = id => document.getElementById(id);
const load = () => { try { return JSON.parse(localStorage.getItem(KEY)) || []; } catch { return []; } };
const save = items => { localStorage.setItem(KEY, JSON.stringify(items)); count(); };
const count = () => { $('cart-count').textContent = load().reduce((n, i) => n + i.qty, 0); };
let timer;
const say = text => {
  $('pesan').textContent = text;
  clearTimeout(timer);
  timer = setTimeout(() => { $('pesan').textContent = ''; }, 3500);
};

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

function changeQty(index, step) {
  const items = load();
  if (step === 0) items.splice(index, 1);
  else items[index].qty = Math.min(Math.max(items[index].qty + step, 1), 10);
  save(items);
  showCart();
}

function button(text, label, action, disabled) {
  const node = el('button', text);
  node.type = 'button';
  node.setAttribute('aria-label', label);
  node.disabled = Boolean(disabled);
  node.addEventListener('click', action);
  return node;
}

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

    const image = el('img');
    image.src = `/static/img/${p.image}`;
    image.alt = '';

    const name = el('div');
    name.append(el('strong', p.name), el('small', `${item.size ? `Ukuran ${item.size} · ` : ''}${rupiah(p.price)}`));

    const qty = el('div');
    qty.className = 'jumlah';
    qty.append(
      button('−', `Kurangi ${p.name}`, () => changeQty(index, -1), item.qty <= 1),
      el('output', item.qty),
      button('+', `Tambah ${p.name}`, () => changeQty(index, 1), item.qty >= 10),
    );

    const price = el('div', rupiah(p.price * item.qty));
    price.className = 'subtotal';
    const remove = button('Hapus', `Hapus ${p.name}`, () => changeQty(index, 0));
    remove.className = 'hapus';
    price.append(remove);

    const row = el('li');
    row.append(image, name, qty, price);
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
      $('isi').hidden = true;
      $('kode').textContent = body.code;
      $('ringkas').textContent = `Atas nama ${body.buyer}, total ${rupiah(body.total)}.`;
      $('berhasil').hidden = false;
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
    order.items.forEach(i => {
      const row = el('li');
      row.append(el('span', `${i.qty} × ${i.name}${i.size ? ` (${i.size})` : ''}`), el('span', rupiah(i.price * i.qty)));
      list.append(row);
    });
    const total = el('p');
    total.className = 'total';
    total.append(el('span', 'Total'), el('strong', rupiah(order.total)));
    const card = el('div');
    card.className = 'kotak';
    card.append(el('h2', `Pesanan ${order.code}`), el('p', `Atas nama ${order.buyer}`), list, total);
    $('hasil').replaceChildren(card);
  });
}

count();
