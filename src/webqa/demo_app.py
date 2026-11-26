"""Demo web shop: the system under test.

A small Flask app with login, an asynchronously loaded and filterable product table, and a
session-backed cart. The product table re-renders on every filter change and API responses carry
latency, which reproduces the timing problems (stale elements, races) that real UIs have.
"""

from __future__ import annotations

import random
import time

from flask import Flask, jsonify, redirect, render_template, request, session, url_for
from jinja2 import DictLoader

USERNAME, PASSWORD = "demo", "secret123"  # fake credentials for the local demo only
DEFAULT_LATENCY_S = 0.25

PRODUCTS = [
    {"sku": "P-100", "name": "Desk Lamp", "category": "home", "price": 24.90},
    {"sku": "P-101", "name": "Wall Clock", "category": "home", "price": 18.50},
    {"sku": "P-102", "name": "Throw Pillow", "category": "home", "price": 12.00},
    {"sku": "P-103", "name": "Floor Lamp", "category": "home", "price": 79.00},
    {"sku": "P-200", "name": "Mechanical Keyboard", "category": "office", "price": 89.00},
    {"sku": "P-201", "name": "Wireless Mouse", "category": "office", "price": 29.50},
    {"sku": "P-202", "name": "Notebook Set", "category": "office", "price": 9.90},
    {"sku": "P-203", "name": "Monitor Stand", "category": "office", "price": 45.00},
    {"sku": "P-300", "name": "Camping Lantern", "category": "outdoor", "price": 21.00},
    {"sku": "P-301", "name": "Water Bottle", "category": "outdoor", "price": 14.50},
    {"sku": "P-302", "name": "Hiking Backpack", "category": "outdoor", "price": 64.00},
    {"sku": "P-303", "name": "Folding Chair", "category": "outdoor", "price": 33.00},
]
BY_SKU = {p["sku"]: p for p in PRODUCTS}
CATEGORIES = sorted({p["category"] for p in PRODUCTS})

TEMPLATES = {
    "base.html": """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>{% block title %}{% endblock %} - Demo Shop</title>
<style>
body{font-family:sans-serif;margin:0;background:#f6f7f9;color:#1d2330}
header{display:flex;gap:16px;align-items:center;background:#1d2330;color:#fff;padding:12px 24px}
header a{color:#fff;text-decoration:none}
main{max-width:900px;margin:24px auto;padding:0 16px}
table{width:100%;border-collapse:collapse;background:#fff}
th,td{text-align:left;padding:8px 10px;border-bottom:1px solid #e3e6ec}
.badge{background:#e5484d;border-radius:10px;padding:1px 8px;font-size:12px}
.error{color:#b42318}.toolbar{display:flex;gap:8px;margin-bottom:12px}
input,select,button{padding:6px 8px;font-size:14px}
</style></head>
<body><header><strong>Demo Shop</strong>
{% if session.get('user') %}
<a href="/products" data-test="nav-products">Products</a>
<a href="/cart" data-test="nav-cart">Cart <span class="badge" id="cart-count">{{ cart_count }}</span></a>
<a href="/logout" id="logout">Log out</a>
{% endif %}
</header><main>{% block body %}{% endblock %}</main></body></html>""",
    "login.html": """{% extends "base.html" %}{% block title %}Sign in{% endblock %}
{% block body %}
<h1 id="page-title">Sign in</h1>
<form method="post" novalidate>
  <p><label>Username <input id="username" name="username" autocomplete="off"></label></p>
  <p><label>Password <input id="password" name="password" type="password"></label></p>
  {% if error %}<p class="error" id="login-error">{{ error }}</p>{% endif %}
  <button type="submit" data-test="login-submit">Sign in</button>
</form>
{% endblock %}""",
    "products.html": """{% extends "base.html" %}{% block title %}Products{% endblock %}
{% block body %}
<h1 id="page-title">Products</h1>
<div class="toolbar">
  <input id="search" placeholder="Search products" autocomplete="off">
  <select id="category"><option value="">All categories</option>
    {% for c in categories %}<option value="{{ c }}">{{ c }}</option>{% endfor %}
  </select>
  <button id="sort-price" type="button" data-sort="">Sort by price</button>
  <span><span id="result-count">0</span> results</span>
</div>
<table><thead><tr><th>Name</th><th>Category</th><th>Price</th><th></th></tr></thead>
<tbody id="products-body" data-state="loading"></tbody></table>
<p id="empty-state" hidden>No products match your filters.</p>
<script>
const body = document.getElementById('products-body');
const q = document.getElementById('search');
const cat = document.getElementById('category');
const sortBtn = document.getElementById('sort-price');
const empty = document.getElementById('empty-state');
const count = document.getElementById('result-count');
const badge = document.getElementById('cart-count');
let seq = 0, timer = null, sort = '';

const esc = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const row = p => '<tr class="product-row" data-sku="' + esc(p.sku) + '">' +
  '<td class="name">' + esc(p.name) + '</td><td class="category">' + esc(p.category) + '</td>' +
  '<td class="price">$' + p.price.toFixed(2) + '</td>' +
  '<td><button class="add-to-cart" type="button">Add</button></td></tr>';

async function load() {
  const mine = seq;  // schedule() bumps seq, so any older in-flight response is already stale
  const params = new URLSearchParams({q: q.value, category: cat.value, sort: sort});
  const res = await fetch('/api/products?' + params);
  const data = await res.json();
  if (mine !== seq) return;  // a newer request superseded this one
  body.innerHTML = data.items.map(row).join('');
  empty.hidden = data.items.length > 0;
  count.textContent = data.items.length;
  body.dataset.state = 'ready';
}
function schedule(delay) {
  seq++;  // invalidate responses to requests that are already in flight
  body.dataset.state = 'loading';  // flipped synchronously, before the debounce and the fetch
  clearTimeout(timer);
  timer = setTimeout(load, delay);
}
q.addEventListener('input', () => schedule(150));
cat.addEventListener('change', () => schedule(0));
sortBtn.addEventListener('click', () => {
  sort = sort === 'price_asc' ? 'price_desc' : 'price_asc';
  sortBtn.dataset.sort = sort;
  schedule(0);
});
body.addEventListener('click', async e => {
  if (!e.target.classList.contains('add-to-cart')) return;
  const sku = e.target.closest('tr').dataset.sku;
  const res = await fetch('/api/cart', {method: 'POST', headers: {'Content-Type': 'application/json'},
                                        body: JSON.stringify({sku})});
  badge.textContent = (await res.json()).count;
});
schedule(0);
</script>
{% endblock %}""",
    "cart.html": """{% extends "base.html" %}{% block title %}Cart{% endblock %}
{% block body %}
<h1 id="page-title">Your cart</h1>
{% if lines %}
<table><thead><tr><th>Item</th><th>Qty</th><th>Total</th><th></th></tr></thead><tbody>
{% for l in lines %}
<tr class="cart-row" data-sku="{{ l.sku }}"><td class="name">{{ l.name }}</td><td class="qty">{{ l.qty }}</td>
<td class="line-total">${{ '%.2f'|format(l.total) }}</td>
<td><form method="post" action="/cart/remove"><input type="hidden" name="sku" value="{{ l.sku }}">
<button class="remove" type="submit">Remove</button></form></td></tr>
{% endfor %}
</tbody></table>
<p>Total: <strong id="cart-total">${{ '%.2f'|format(total) }}</strong></p>
{% else %}<p id="cart-empty">Your cart is empty.</p>{% endif %}
{% endblock %}""",
}


def create_app(latency: float = DEFAULT_LATENCY_S, jitter: float = 0.0) -> Flask:
    """``jitter`` adds up to that many random seconds to each API response, like a real network."""
    app = Flask(__name__)
    app.secret_key = "demo-only-not-a-secret"
    app.jinja_env.loader = DictLoader(TEMPLATES)

    @app.context_processor
    def inject() -> dict:
        return {"cart_count": sum(session.get("cart", {}).values())}

    def logged_in() -> bool:
        return bool(session.get("user"))

    @app.get("/")
    def index():
        return redirect(url_for("products"))

    @app.get("/health")
    def health():
        return jsonify(status="ok")

    @app.route("/login", methods=["GET", "POST"])
    def login():
        error = None
        if request.method == "POST":
            user = request.form.get("username", "").strip()
            password = request.form.get("password", "")
            if not user or not password:
                error = "Username and password are required."
            elif (user, password) != (USERNAME, PASSWORD):
                error = "Invalid username or password."
            else:
                session["user"] = user
                return redirect(url_for("products"))
        return render_template("login.html", error=error)

    @app.get("/logout")
    def logout():
        session.clear()
        return redirect(url_for("login"))

    @app.get("/products")
    def products():
        if not logged_in():
            return redirect(url_for("login"))
        return render_template("products.html", categories=CATEGORIES)

    @app.get("/api/products")
    def api_products():
        if not logged_in():
            return jsonify(error="unauthorized"), 401
        time.sleep(latency + random.uniform(0, jitter))
        query = request.args.get("q", "").strip().lower()
        category = request.args.get("category", "")
        sort = request.args.get("sort", "")
        items = [
            p for p in PRODUCTS if query in p["name"].lower() and (not category or p["category"] == category)
        ]
        if sort in {"price_asc", "price_desc"}:
            items.sort(key=lambda p: p["price"], reverse=sort == "price_desc")
        return jsonify(items=items)

    @app.post("/api/cart")
    def api_cart():
        if not logged_in():
            return jsonify(error="unauthorized"), 401
        sku = (request.get_json(silent=True) or {}).get("sku")
        if sku not in BY_SKU:
            return jsonify(error="unknown sku"), 404
        cart = dict(session.get("cart", {}))
        cart[sku] = cart.get(sku, 0) + 1
        session["cart"] = cart
        return jsonify(count=sum(cart.values()))

    @app.get("/cart")
    def cart():
        if not logged_in():
            return redirect(url_for("login"))
        lines = [
            {"sku": sku, "name": BY_SKU[sku]["name"], "qty": qty, "total": BY_SKU[sku]["price"] * qty}
            for sku, qty in session.get("cart", {}).items()
        ]
        total = sum(line["total"] for line in lines)
        return render_template("cart.html", lines=lines, total=total)

    @app.post("/cart/remove")
    def cart_remove():
        cart = dict(session.get("cart", {}))
        cart.pop(request.form.get("sku", ""), None)
        session["cart"] = cart
        return redirect(url_for("cart"))

    return app
