const content = document.getElementById("content");
const api = (path, options={}) => fetch(path, {headers: {"Content-Type":"application/json"}, ...options}).then(async r => {
  if (r.status === 401) {
    location.replace("/login");
    throw new Error("Please sign in to continue.");
  }
  if (!r.ok) throw new Error(await r.text());
  return r.status === 204 ? null : r.json();
});
const escapeHtml = value => String(value ?? "").replace(/[&<>"']/g, char => ({
  "&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#039;"
}[char]));

async function dashboard() {
  content.innerHTML = "<p>Loading dashboard…</p>";
  try {
    const [summary, trends] = await Promise.all([api("/api/v1/dashboard/summary"), api("/api/v1/dashboard/trends")]);
    content.innerHTML = `<h1>Dashboard</h1>
      <div class="grid">
        <div class="card"><div class="muted">Waste this month</div><div class="value">${summary.waste_quantity}</div></div>
        <div class="card"><div class="muted">Sales this month</div><div class="value">${summary.sales_quantity}</div></div>
        <div class="card"><div class="muted">Prepared this month</div><div class="value">${summary.prepared_quantity}</div></div>
      </div>
      <h2>Top waste items</h2>
      <div class="card">${summary.top_waste_items.length ? summary.top_waste_items.map(x => `<div>${x.name}: ${x.quantity}</div>`).join("") : "No waste records"}</div>
      <h2>30-day trend</h2><div class="card">${trends.points.map(p => `${p.date}: ${p.sales} sold / ${p.waste} wasted`).slice(-7).join("<br>")}</div>`;
  } catch (e) { content.innerHTML = `<p class="error">${e.message}</p>`; }
}

async function menu() {
  const items = await api("/api/v1/menu-items");
  content.innerHTML = `<h1>Menu</h1>
    <form id="itemForm">
      <input name="name" placeholder="Item name" required>
      <input name="category" value="General" required>
      <input name="cost_per_portion" type="number" min="0" step=".01" value="0">
      <input name="default_unit" value="portion">
      <button>Add item</button>
    </form>
    <table><thead><tr><th>Name</th><th>Category</th><th>Unit</th><th>Cost</th><th>Status</th><th>Actions</th></tr></thead>
    <tbody>${items.map(i => `<tr><td>${escapeHtml(i.name)}</td><td>${escapeHtml(i.category)}</td><td>${escapeHtml(i.default_unit)}</td><td>${i.cost_per_portion}</td><td>${i.active ? "Active" : "Inactive"}</td><td><button class="secondary edit-item" data-id="${i.id}">Edit</button> <button class="danger delete-item" data-id="${i.id}">Delete</button></td></tr>`).join("")}</tbody></table>`;
  document.getElementById("itemForm").onsubmit = async e => {
    e.preventDefault();
    const fd = new FormData(e.target);
    await api("/api/v1/menu-items", {method:"POST", body:JSON.stringify({name:fd.get("name"),category:fd.get("category"),cost_per_portion:Number(fd.get("cost_per_portion")),default_unit:fd.get("default_unit"),active:true})});
    menu();
  };
  document.querySelectorAll(".edit-item").forEach(button => button.onclick = () => {
    const item = items.find(i => i.id === Number(button.dataset.id));
    const name = prompt("Item name", item.name);
    if (name === null) return;
    const category = prompt("Category", item.category) ?? item.category;
    const unit = prompt("Default unit", item.default_unit) ?? item.default_unit;
    api(`/api/v1/menu-items/${item.id}`, {method:"PATCH", body:JSON.stringify({...item, name, category, default_unit:unit})})
      .then(menu).catch(e => alert(e.message));
  });
  document.querySelectorAll(".delete-item").forEach(button => button.onclick = () => {
    if (!confirm("Delete this menu item?")) return;
    api(`/api/v1/menu-items/${button.dataset.id}`, {method:"DELETE"})
      .then(menu).catch(e => alert(e.message));
  });
}

async function records(type) {
  const [items, rows] = await Promise.all([api("/api/v1/menu-items"), api(`/api/v1/${type}`)]);
  const isSales = type === "sales", isProduction = type === "production", isWaste = type === "waste";
  content.innerHTML = `<h1>${type[0].toUpperCase()+type.slice(1)}</h1>
    <form id="recordForm">
      <select name="menu_item_id" required>${items.map(i => `<option value="${i.id}">${i.name}</option>`).join("")}</select>
      ${isSales ? '<input name="quantity" type="number" min=".01" step=".01" placeholder="Quantity sold" required>' : ""}
      ${isProduction ? '<input name="planned" type="number" min="0" step=".01" placeholder="Planned" required><input name="prepared" type="number" min="0" step=".01" placeholder="Prepared" required>' : ""}
      ${isWaste ? '<input name="quantity" type="number" min=".01" step=".01" placeholder="Quantity wasted" required><input name="reason" placeholder="Waste reason" required>' : ""}
      <input name="date" type="date" required value="${new Date().toISOString().slice(0,10)}">
      <button>Add record</button>
    </form>
    <table><thead><tr><th>Date</th><th>Item ID</th><th>Details</th></tr></thead><tbody>
      ${rows.map(r => `<tr><td>${r.record_date}</td><td>${r.menu_item_id}</td><td>${isSales?r.quantity_sold:isProduction?`${r.quantity_planned} planned / ${r.quantity_prepared} prepared`:r.quantity_wasted}</td></tr>`).join("")}
    </tbody></table>`;
  document.getElementById("recordForm").onsubmit = async e => {
    e.preventDefault(); const fd=new FormData(e.target); let body={menu_item_id:Number(fd.get("menu_item_id")),record_date:fd.get("date")};
    if(isSales) body={...body,quantity_sold:Number(fd.get("quantity"))};
    if(isProduction) body={...body,quantity_planned:Number(fd.get("planned")),quantity_prepared:Number(fd.get("prepared"))};
    if(isWaste) body={...body,quantity_wasted:Number(fd.get("quantity")),reason:fd.get("reason")};
    await api(`/api/v1/${type}`, {method:"POST",body:JSON.stringify(body)}); records(type);
  };
}

async function forecasts() {
  const runs = await api("/api/v1/forecasts");
  const items = await api("/api/v1/menu-items");
  const names = new Map(items.map(i => [i.id, i.name]));
  const cards = await Promise.all(runs.map(r => api(`/api/v1/forecasts/${r.menu_item_id}`)));
  content.innerHTML = `<h1>Forecasts</h1>${cards.length ? cards.map((forecast,index) => {
    const run = runs[index];
    return `<div class="card forecast-card"><h2>${escapeHtml(names.get(run.menu_item_id) ?? `Item ${run.menu_item_id}`)}</h2>
      <p><strong>${escapeHtml(forecast.model_name)}</strong> — MAE ${forecast.mae ?? "n/a"}, RMSE ${forecast.rmse ?? "n/a"}</p>
      ${forecast.predictions?.length ? `<table><thead><tr><th>Date</th><th>Predicted</th><th>Range</th><th>Status</th></tr></thead><tbody>${forecast.predictions.map(p => `<tr><td>${p.target_date}</td><td>${p.predicted_quantity}</td><td>${p.lower_bound}–${p.upper_bound}</td><td>${p.status}</td></tr>`).join("")}</tbody></table>` : "<p>No predictions available</p>"}
    </div>`;
  }).join("") : '<div class="card">No forecasts trained yet</div>'}`;
}

document.querySelectorAll(".nav").forEach(b=>b.onclick=()=>{document.querySelectorAll(".nav").forEach(x=>x.classList.remove("active"));b.classList.add("active");
  const v=b.dataset.view; if(v==="dashboard")dashboard(); else if(v==="menu")menu(); else if(v==="forecasts")forecasts(); else records(v);
});
document.getElementById("trainBtn").onclick=async()=>{try{await api("/api/v1/forecasts/train",{method:"POST"});forecasts();}catch(e){content.innerHTML=`<p class="error">${e.message}</p>`}};
document.getElementById("logoutBtn").onclick=async()=>{try{await api("/api/v1/auth/logout",{method:"POST"});location.assign("/login");}catch(e){content.innerHTML=`<p class="error">${e.message}</p>`}};
api("/api/v1/auth/me").then(user=>{
  document.getElementById("accountName").textContent = user.full_name;
  dashboard();
}).catch(()=>{});
