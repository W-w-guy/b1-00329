(function () {
  "use strict";
  var DATA = null;
  var state = { cat: "__all__", q: "", cart: {}, seq: 0 };

  function $(id) { return document.getElementById(id); }
  function money(fen) { return "¥" + Math.floor(fen / 100) + "." + ("0" + (fen % 100)).slice(-2); }
  function dishOf(code) {
    for (var i = 0; i < DATA.dishes.length; i++) { if (DATA.dishes[i].code === code) { return DATA.dishes[i]; } }
    return null;
  }
  function pad4(n) { var s = String(n); while (s.length < 4) { s = "0" + s; } return s; }

  function renderCats() {
    var box = $("cats"); box.innerHTML = "";
    var cats = ["__all__"].concat(DATA.categories);
    cats.forEach(function (c) {
      var b = document.createElement("button");
      b.type = "button"; b.className = "cat-btn"; b.setAttribute("data-cat", c);
      b.textContent = (c === "__all__") ? "全部" : c;
      b.setAttribute("aria-pressed", c === state.cat ? "true" : "false");
      b.addEventListener("click", function () { state.cat = c; renderCats(); renderDishes(); });
      box.appendChild(b);
    });
  }

  function filtered() {
    var q = state.q.trim().toLowerCase();
    return DATA.dishes.filter(function (d) {
      if (state.cat !== "__all__" && d.category !== state.cat) { return false; }
      if (q && d.name.toLowerCase().indexOf(q) < 0) { return false; }
      return true;
    });
  }

  function renderDishes() {
    var list = filtered();
    var box = $("dishList"); box.innerHTML = "";
    list.forEach(function (d) {
      var el = document.createElement("article");
      el.className = "dish" + (d.sold_out ? " soldout" : "");
      el.setAttribute("data-code", d.code);
      el.setAttribute("data-cat", d.category);
      var nm = document.createElement("h3"); nm.className = "dish-name"; nm.textContent = d.name; el.appendChild(nm);
      var ct = document.createElement("p"); ct.className = "dish-cat"; ct.textContent = d.category; el.appendChild(ct);
      var pr = document.createElement("p"); pr.className = "dish-price"; pr.textContent = money(d.price_fen); el.appendChild(pr);
      var btn = document.createElement("button");
      btn.type = "button"; btn.className = "add";
      btn.textContent = d.sold_out ? "已售罄" : "加入购物车";
      if (d.sold_out) { btn.disabled = true; }
      btn.addEventListener("click", function () { addToCart(d.code); });
      el.appendChild(btn);
      box.appendChild(el);
    });
    $("dishCount").textContent = "共 " + list.length + " 道菜";
    $("empty").hidden = list.length !== 0;
    return list.length;
  }

  function addToCart(code) {
    var d = dishOf(code);
    if (!d || d.sold_out) { return; }
    state.cart[code] = (state.cart[code] || 0) + 1;
    renderCart();
  }
  function minus(code) {
    if (!state.cart[code]) { return; }
    state.cart[code] -= 1;
    if (state.cart[code] <= 0) { delete state.cart[code]; }
    renderCart();
  }
  function totals() {
    var sub = 0;
    Object.keys(state.cart).forEach(function (c) { sub += dishOf(c).price_fen * state.cart[c]; });
    var fr = DATA.full_reduction;
    var cut = (sub > 0 && sub >= fr.threshold_fen) ? fr.cut_fen : 0;
    return { sub: sub, cut: cut, pay: sub - cut };
  }

  function renderCart() {
    var ul = $("cartList"); ul.innerHTML = "";
    Object.keys(state.cart).forEach(function (c) {
      var d = dishOf(c); var q = state.cart[c];
      var li = document.createElement("li"); li.className = "cart-item"; li.setAttribute("data-code", c);
      var nm = document.createElement("span"); nm.className = "ci-name"; nm.textContent = d.name; li.appendChild(nm);
      var qn = document.createElement("span"); qn.className = "ci-qty"; qn.textContent = " ×" + q; li.appendChild(qn);
      var lp = document.createElement("span"); lp.className = "ci-line"; lp.textContent = money(d.price_fen * q); li.appendChild(lp);
      var mb = document.createElement("button"); mb.type = "button"; mb.className = "minus"; mb.textContent = "−";
      mb.setAttribute("aria-label", "减少 " + d.name);
      mb.addEventListener("click", function () { minus(c); });
      li.appendChild(mb); ul.appendChild(li);
    });
    var tt = totals();
    $("subtotal").setAttribute("data-fen", String(tt.sub));
    $("subtotal").textContent = "小计：" + money(tt.sub);
    $("discount").setAttribute("data-fen", String(tt.cut));
    $("discount").textContent = "满减：" + (tt.cut ? ("-" + money(tt.cut)) : money(0));
    $("payable").setAttribute("data-fen", String(tt.pay));
    $("payable").textContent = "应付：" + money(tt.pay);
    $("submitBtn").disabled = Object.keys(state.cart).length === 0;
    return tt;
  }

  function submitOrder() {
    if (Object.keys(state.cart).length === 0) { return; }
    var slot = $("slotSel").value;
    if (!slot) { $("cartErr").textContent = "请先选择" + (DATA.slot_label || "桌号"); return; }
    $("cartErr").textContent = "";
    var tt = totals();
    state.seq += 1;
    var no = "ORD-20260302-" + pad4(state.seq);
    var li = document.createElement("li");
    li.className = "order-item"; li.setAttribute("data-order", no);
    li.textContent = no + " · " + (DATA.slot_label || "桌号") + " " + slot + " · 应付 " + money(tt.pay);
    $("orderList").appendChild(li);
    $("orderReceipt").textContent = "已下单：" + no;
    $("orderReceipt").hidden = false;
    state.cart = {};
    renderCart();
  }

  function renderSlots() {
    var sel = $("slotSel"); sel.innerHTML = "";
    var o0 = document.createElement("option"); o0.value = ""; o0.textContent = "请选择"; sel.appendChild(o0);
    DATA.slots.forEach(function (s) {
      var o = document.createElement("option"); o.value = s; o.textContent = s; sel.appendChild(o);
    });
  }

  function bind() {
    $("q").addEventListener("keydown", function (ev) {
      if (ev.key !== "Enter") { return; }
      ev.preventDefault();
      state.q = $("q").value;
      renderDishes();
    });
    $("submitBtn").addEventListener("click", submitOrder);
  }

  function init() {
    bind();
    fetch("../data.json").then(function (r) { return r.json(); }).then(function (d) {
      DATA = d;
      renderCats();
      renderSlots();
      renderDishes();
      renderCart();
      window.__appReady = true;
    }).catch(function (e) { window.__appError = String(e); });
  }

  if (document.readyState === "loading") { document.addEventListener("DOMContentLoaded", init); }
  else { init(); }

  window.__b1 = { state: state, totals: totals, addToCart: addToCart };
})();
