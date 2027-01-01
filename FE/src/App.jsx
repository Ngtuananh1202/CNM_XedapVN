import { useCallback, useEffect, useMemo, useState } from "react";
import { formatCurrency, formatLocalDate, stockLevel, toLocalInput } from "./utils.js";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1";
const API_ORIGIN = API_BASE.replace(/\/api\/v1\/?$/, "");
const TABS = [
  ["products", "Sản phẩm"],
  ["categories", "Danh mục"],
  ["inventory", "Kho hàng"],
  ["vouchers", "Voucher"],
];

async function api(path, { token, ...options } = {}) {
  const headers = new Headers(options.headers || {});
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (options.body && !(options.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }
  const response = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    const detail = Array.isArray(body.detail)
      ? body.detail.map((item) => item.msg).join(", ")
      : body.detail;
    throw new Error(detail || `Yêu cầu thất bại (${response.status})`);
  }
  return response.status === 204 ? null : response.json();
}

function Login({ onLogin, error, busy }) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");

  function submit(event) {
    event.preventDefault();
    onLogin(email, password);
  }

  return (
    <main className="login-shell">
      <section className="login-card">
        <div className="brand-mark">XV</div>
        <p className="eyebrow">XE ĐẠP VIỆT NAM</p>
        <h1>Chào mừng trở lại</h1>
        <p className="muted">Đăng nhập để quản lý cửa hàng của bạn.</p>
        <form onSubmit={submit} className="stack-form">
          <label>
            Email quản trị
            <input
              type="email"
              autoComplete="username"
              required
              value={email}
              onChange={(event) => setEmail(event.target.value)}
            />
          </label>
          <label>
            Mật khẩu
            <input
              type="password"
              autoComplete="current-password"
              required
              value={password}
              onChange={(event) => setPassword(event.target.value)}
            />
          </label>
          {error && <p className="inline-error">{error}</p>}
          <button className="button primary wide" disabled={busy}>
            {busy ? "Đang đăng nhập…" : "Đăng nhập"}
          </button>
        </form>
      </section>
    </main>
  );
}

function Field({ label, children, className = "" }) {
  return (
    <label className={`field ${className}`}>
      <span>{label}</span>
      {children}
    </label>
  );
}

function CategoryManager({ categories, products, notify, reload, token }) {
  const empty = { name: "", description: "", is_active: true };
  const [form, setForm] = useState(empty);
  const [editingId, setEditingId] = useState(null);
  const [busy, setBusy] = useState(false);

  function edit(category) {
    setEditingId(category.id);
    setForm({ name: category.name, description: category.description || "", is_active: category.is_active });
  }

  async function save(event) {
    event.preventDefault();
    setBusy(true);
    try {
      await api(editingId ? `/admin/categories/${editingId}` : "/admin/categories", {
        token,
        method: editingId ? "PATCH" : "POST",
        body: JSON.stringify(form),
      });
      notify(editingId ? "Đã cập nhật danh mục." : "Đã tạo danh mục.");
      setForm(empty);
      setEditingId(null);
      await reload();
    } catch (error) {
      notify(error.message, "error");
    } finally {
      setBusy(false);
    }
  }

  async function remove(category) {
    if (!window.confirm(`Xóa danh mục “${category.name}”?`)) return;
    try {
      await api(`/admin/categories/${category.id}`, { token, method: "DELETE" });
      notify("Đã xóa danh mục.");
      await reload();
    } catch (error) {
      notify(error.message, "error");
    }
  }

  async function toggle(category) {
    try {
      await api(`/admin/categories/${category.id}`, {
        token,
        method: "PATCH",
        body: JSON.stringify({ is_active: !category.is_active }),
      });
      notify(category.is_active ? "Đã ẩn danh mục." : "Đã hiện danh mục.");
      await reload();
    } catch (error) {
      notify(error.message, "error");
    }
  }

  return (
    <div className="management-grid">
      <section className="panel">
        <div className="panel-heading">
          <div><p className="eyebrow">PHÂN LOẠI</p><h2>{editingId ? "Sửa danh mục" : "Thêm danh mục"}</h2></div>
        </div>
        <form className="stack-form" onSubmit={save}>
          <Field label="Tên danh mục"><input required minLength="2" value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} /></Field>
          <Field label="Mô tả"><textarea rows="4" value={form.description} onChange={(event) => setForm({ ...form, description: event.target.value })} /></Field>
          <label className="check-field"><input type="checkbox" checked={form.is_active} onChange={(event) => setForm({ ...form, is_active: event.target.checked })} /> Hiển thị trên cửa hàng</label>
          <div className="form-actions">
            <button className="button primary" disabled={busy}>{editingId ? "Lưu thay đổi" : "Tạo danh mục"}</button>
            {editingId && <button type="button" className="button ghost" onClick={() => { setForm(empty); setEditingId(null); }}>Hủy</button>}
          </div>
        </form>
      </section>
      <section className="panel">
        <div className="panel-heading"><div><p className="eyebrow">DANH SÁCH</p><h2>Danh mục xe</h2></div><span className="count">{categories.length}</span></div>
        <div className="table-wrap"><table><thead><tr><th>Tên</th><th>Sản phẩm</th><th>Trạng thái</th><th></th></tr></thead><tbody>
          {categories.map((category) => <tr key={category.id}>
            <td><strong>{category.name}</strong><small>/{category.slug}</small></td>
            <td>{products.filter((product) => product.category_id === category.id).length}</td>
            <td><span className={`badge ${category.is_active ? "success" : "quiet"}`}>{category.is_active ? "Đang hiện" : "Đã ẩn"}</span></td>
            <td className="actions"><button className="text-button" onClick={() => edit(category)}>Sửa</button><button className="text-button" onClick={() => toggle(category)}>{category.is_active ? "Ẩn" : "Hiện"}</button><button className="text-button danger-text" onClick={() => remove(category)}>Xóa</button></td>
          </tr>)}
          {!categories.length && <tr><td colSpan="4" className="empty-cell">Chưa có danh mục nào.</td></tr>}
        </tbody></table></div>
      </section>
    </div>
  );
}

function ProductManager({ categories, products, notify, reload, token }) {
  const empty = { name: "", category_id: "", brand: "", description: "", is_active: true };
  const emptyVariant = { color: "", size: "", sku: "", price: "", stock: "0" };
  const [form, setForm] = useState(empty);
  const [editingId, setEditingId] = useState(null);
  const [selectedId, setSelectedId] = useState(null);
  const [variantForm, setVariantForm] = useState(emptyVariant);
  const [editingVariantId, setEditingVariantId] = useState(null);
  const [variantEditForm, setVariantEditForm] = useState({});
  const [search, setSearch] = useState("");
  const [busy, setBusy] = useState(false);

  const visibleProducts = products.filter((product) =>
    `${product.name} ${product.brand || ""} ${product.slug}`.toLowerCase().includes(search.toLowerCase()),
  );

  function edit(product) {
    setEditingId(product.id);
    setForm({
      name: product.name,
      category_id: String(product.category_id),
      brand: product.brand || "",
      description: product.description || "",
      is_active: product.is_active,
    });
    setSelectedId(product.id);
  }

  async function saveProduct(event) {
    event.preventDefault();
    setBusy(true);
    try {
      const payload = { ...form, category_id: Number(form.category_id) };
      const saved = await api(editingId ? `/admin/products/${editingId}` : "/admin/products", {
        token,
        method: editingId ? "PATCH" : "POST",
        body: JSON.stringify(payload),
      });
      notify(editingId ? "Đã cập nhật sản phẩm." : "Đã tạo sản phẩm.");
      setEditingId(null);
      setForm(empty);
      setSelectedId(saved.id);
      await reload();
    } catch (error) {
      notify(error.message, "error");
    } finally {
      setBusy(false);
    }
  }

  async function addVariant(event, productId) {
    event.preventDefault();
    try {
      await api(`/admin/products/${productId}/variants`, {
        token,
        method: "POST",
        body: JSON.stringify({ ...variantForm, price: Number(variantForm.price), stock: Number(variantForm.stock) }),
      });
      notify("Đã thêm biến thể.");
      setVariantForm(emptyVariant);
      await reload();
    } catch (error) {
      notify(error.message, "error");
    }
  }

  async function removeVariant(variant) {
    if (!window.confirm(`Xóa biến thể ${variant.sku}?`)) return;
    try {
      await api(`/admin/variants/${variant.id}`, { token, method: "DELETE" });
      notify("Đã xóa biến thể.");
      await reload();
    } catch (error) {
      notify(error.message, "error");
    }
  }

  async function saveVariant(event, variantId) {
    event.preventDefault();
    try {
      await api(`/admin/variants/${variantId}`, {
        token,
        method: "PATCH",
        body: JSON.stringify({
          ...variantEditForm,
          price: Number(variantEditForm.price),
        }),
      });
      setEditingVariantId(null);
      notify("Đã cập nhật biến thể.");
      await reload();
    } catch (error) {
      notify(error.message, "error");
    }
  }

  async function uploadImage(productId, file) {
    if (!file) return;
    const body = new FormData();
    body.append("image", file);
    try {
      await api(`/admin/products/${productId}/images`, { token, method: "POST", body });
      notify("Đã tải ảnh lên.");
      await reload();
    } catch (error) {
      notify(error.message, "error");
    }
  }

  async function removeProduct(product) {
    if (!window.confirm(`Ngừng bán sản phẩm “${product.name}”?`)) return;
    try {
      await api(`/admin/products/${product.id}`, { token, method: "DELETE" });
      notify("Sản phẩm đã được ngừng bán.");
      await reload();
    } catch (error) {
      notify(error.message, "error");
    }
  }

  async function toggleProduct(product) {
    try {
      await api(`/admin/products/${product.id}`, {
        token,
        method: "PATCH",
        body: JSON.stringify({ is_active: !product.is_active }),
      });
      notify(product.is_active ? "Đã ẩn sản phẩm." : "Đã mở bán sản phẩm.");
      await reload();
    } catch (error) {
      notify(error.message, "error");
    }
  }

  return (
    <div className="products-layout">
      <section className="panel">
        <div className="panel-heading">
          <div><p className="eyebrow">HÀNG HÓA</p><h2>{editingId ? "Cập nhật sản phẩm" : "Thêm sản phẩm"}</h2></div>
        </div>
        <form className="stack-form" onSubmit={saveProduct}>
          <Field label="Tên sản phẩm"><input required minLength="2" value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} /></Field>
          <Field label="Danh mục"><select required value={form.category_id} onChange={(event) => setForm({ ...form, category_id: event.target.value })}><option value="">Chọn danh mục</option>{categories.map((category) => <option key={category.id} value={category.id}>{category.name}</option>)}</select></Field>
          <Field label="Thương hiệu"><input value={form.brand} onChange={(event) => setForm({ ...form, brand: event.target.value })} /></Field>
          <Field label="Mô tả"><textarea rows="4" value={form.description} onChange={(event) => setForm({ ...form, description: event.target.value })} /></Field>
          <label className="check-field"><input type="checkbox" checked={form.is_active} onChange={(event) => setForm({ ...form, is_active: event.target.checked })} /> Đang kinh doanh</label>
          {!categories.length && <p className="inline-error">Hãy tạo danh mục trước khi thêm sản phẩm.</p>}
          <div className="form-actions"><button className="button primary" disabled={busy || !categories.length}>{editingId ? "Lưu thay đổi" : "Tạo sản phẩm"}</button>{editingId && <button type="button" className="button ghost" onClick={() => { setForm(empty); setEditingId(null); }}>Hủy</button>}</div>
        </form>
        <p className="form-hint">Biến thể, giá, SKU, tồn kho và ảnh được quản lý sau khi tạo sản phẩm.</p>
      </section>
      <section className="panel">
        <div className="panel-heading list-heading"><div><p className="eyebrow">DANH SÁCH</p><h2>Sản phẩm & biến thể</h2></div><input className="search-input" placeholder="Tìm sản phẩm…" value={search} onChange={(event) => setSearch(event.target.value)} /></div>
        <div className="product-list">
          {visibleProducts.map((product) => <article className="product-card" key={product.id}>
            <div className="product-top">
              {product.images[0] ? <img className="product-thumb" src={`${API_ORIGIN}${product.images[0].image_url}`} alt="" /> : <div className="product-thumb placeholder">🚲</div>}
              <div className="product-info"><span className="eyebrow">{product.category_name}</span><h3>{product.name}</h3><p>{product.brand || "Chưa có thương hiệu"} · {product.variants.length} biến thể</p></div>
              <span className={`badge ${product.is_active ? "success" : "quiet"}`}>{product.is_active ? "Đang bán" : "Đã ẩn"}</span>
            </div>
            <div className="product-actions"><button className="text-button" onClick={() => edit(product)}>Sửa thông tin</button><button className="text-button" onClick={() => toggleProduct(product)}>{product.is_active ? "Ẩn/mở bán" : "Mở bán"}</button><button className="text-button danger-text" onClick={() => removeProduct(product)}>Ngừng bán</button><button className="text-button" onClick={() => setSelectedId(selectedId === product.id ? null : product.id)}>{selectedId === product.id ? "Thu gọn" : "Biến thể & ảnh"}</button></div>
            {selectedId === product.id && <div className="product-details">
              <div className="subsection-heading"><h4>Biến thể</h4><span className="muted">Mỗi SKU có giá và tồn riêng</span></div>
              <div className="table-wrap"><table><thead><tr><th>Màu</th><th>Size</th><th>SKU</th><th>Giá</th><th>Tồn</th><th></th></tr></thead><tbody>
                {product.variants.map((variant) => editingVariantId === variant.id
                  ? <tr key={variant.id}>
                    <td><input aria-label="Màu" value={variantEditForm.color} onChange={(event) => setVariantEditForm({ ...variantEditForm, color: event.target.value })} /></td>
                    <td><input aria-label="Size" value={variantEditForm.size} onChange={(event) => setVariantEditForm({ ...variantEditForm, size: event.target.value })} /></td>
                    <td><input aria-label="SKU" value={variantEditForm.sku} onChange={(event) => setVariantEditForm({ ...variantEditForm, sku: event.target.value })} /></td>
                    <td><input aria-label="Giá" type="number" min="1" value={variantEditForm.price} onChange={(event) => setVariantEditForm({ ...variantEditForm, price: event.target.value })} /></td>
                    <td><span className={`stock ${stockLevel(variant.stock)}`}>{variant.stock}</span></td>
                    <td className="actions"><button className="text-button" onClick={(event) => saveVariant(event, variant.id)}>Lưu</button><button className="text-button" onClick={() => setEditingVariantId(null)}>Hủy</button></td>
                  </tr>
                  : <tr key={variant.id}><td>{variant.color}</td><td>{variant.size}</td><td><code>{variant.sku}</code></td><td>{formatCurrency(variant.price)}</td><td><span className={`stock ${stockLevel(variant.stock)}`}>{variant.stock}</span></td><td className="actions"><button className="text-button" onClick={() => { setEditingVariantId(variant.id); setVariantEditForm({ color: variant.color, size: variant.size, sku: variant.sku, price: String(variant.price) }); }}>Sửa</button><button className="text-button danger-text" onClick={() => removeVariant(variant)}>Xóa</button></td></tr>)}
                      {!product.variants.length && <tr><td colSpan="6" className="empty-cell">Chưa có biến thể.</td></tr>}
              </tbody></table></div>
              <form className="variant-form" onSubmit={(event) => addVariant(event, product.id)}>
                <Field label="Màu"><input required value={variantForm.color} onChange={(event) => setVariantForm({ ...variantForm, color: event.target.value })} /></Field>
                <Field label="Size"><input required value={variantForm.size} onChange={(event) => setVariantForm({ ...variantForm, size: event.target.value })} /></Field>
                <Field label="SKU"><input required value={variantForm.sku} onChange={(event) => setVariantForm({ ...variantForm, sku: event.target.value })} /></Field>
                <Field label="Giá (₫)"><input required type="number" min="1" step="1" value={variantForm.price} onChange={(event) => setVariantForm({ ...variantForm, price: event.target.value })} /></Field>
                <Field label="Tồn ban đầu"><input required type="number" min="0" step="1" value={variantForm.stock} onChange={(event) => setVariantForm({ ...variantForm, stock: event.target.value })} /></Field>
                <button className="button secondary">Thêm biến thể</button>
              </form>
              <div className="image-manager"><div className="subsection-heading"><h4>Ảnh sản phẩm</h4><label className="button ghost upload-button">Tải ảnh lên<input type="file" accept="image/jpeg,image/png,image/webp,image/gif" hidden onChange={(event) => { uploadImage(product.id, event.target.files[0]); event.target.value = ""; }} /></label></div>
                <div className="image-strip">{product.images.map((image) => <img key={image.id} src={`${API_ORIGIN}${image.image_url}`} alt={product.name} />)}{!product.images.length && <span className="muted">Chưa có ảnh · tối đa 5 MB/ảnh</span>}</div>
              </div>
            </div>}
          </article>)}
          {!visibleProducts.length && <div className="empty-state">Không tìm thấy sản phẩm.</div>}
        </div>
      </section>
    </div>
  );
}

function InventoryManager({ products, movements, lowStock, notify, reload, token }) {
  const variants = useMemo(() => products.flatMap((product) =>
    product.variants.map((variant) => ({ ...variant, product_name: product.name })),
  ), [products]);
  const [form, setForm] = useState({ variant_id: "", quantity_change: "", reason: "" });
  async function adjust(event) {
    event.preventDefault();
    try {
      await api("/admin/inventory/adjustments", {
        token,
        method: "POST",
        body: JSON.stringify({ ...form, variant_id: Number(form.variant_id), quantity_change: Number(form.quantity_change) }),
      });
      notify("Đã ghi nhận điều chỉnh tồn kho.");
      setForm({ variant_id: "", quantity_change: "", reason: "" });
      await reload();
    } catch (error) {
      notify(error.message, "error");
    }
  }

  return (
    <div className="inventory-grid">
      <section className="panel">
        <div className="panel-heading"><div><p className="eyebrow">NHẬP / ĐIỀU CHỈNH</p><h2>Cập nhật tồn kho</h2></div></div>
        <form className="stack-form" onSubmit={adjust}>
          <Field label="Biến thể"><select required value={form.variant_id} onChange={(event) => setForm({ ...form, variant_id: event.target.value })}><option value="">Chọn SKU</option>{variants.map((variant) => <option key={variant.id} value={variant.id}>{variant.product_name} · {variant.sku} (tồn {variant.stock})</option>)}</select></Field>
          <Field label="Số lượng thay đổi"><input required type="number" step="1" value={form.quantity_change} onChange={(event) => setForm({ ...form, quantity_change: event.target.value })} placeholder="Ví dụ: 10 hoặc -2" /></Field>
          <Field label="Lý do"><input required minLength="3" value={form.reason} onChange={(event) => setForm({ ...form, reason: event.target.value })} placeholder="Nhập hàng, kiểm kê…" /></Field>
          <p className="form-hint">Số âm dùng để giảm kho. Không thể giảm tồn xuống dưới 0.</p>
          <button className="button primary" disabled={!variants.length}>Ghi nhận</button>
        </form>
      </section>
      <section className="panel">
        <div className="panel-heading"><div><p className="eyebrow">CẢNH BÁO</p><h2>Sắp hết hàng</h2></div><span className="muted">Ngưỡng cảnh báo ≤ 5</span></div>
        <div className="low-stock-list">{lowStock.flatMap((product) => product.variants.filter((variant) => variant.stock <= 5).map((variant) => <div className="stock-row" key={variant.id}><div><strong>{product.name}</strong><small>{variant.color} · {variant.size} · {variant.sku}</small></div><span className="stock low">{variant.stock} còn lại</span></div>))}
          {!lowStock.some((product) => product.variants.some((variant) => variant.stock <= 5)) && <div className="empty-state">Không có SKU nào dưới ngưỡng.</div>}
        </div>
      </section>
      <section className="panel full-span">
        <div className="panel-heading"><div><p className="eyebrow">NHẬT KÝ</p><h2>Lịch sử biến động kho</h2></div></div>
        <div className="table-wrap"><table><thead><tr><th>Thời gian</th><th>Sản phẩm / SKU</th><th>Thay đổi</th><th>Tồn sau cập nhật</th><th>Lý do</th><th>Quản trị viên</th></tr></thead><tbody>
          {movements.map((movement) => <tr key={movement.id}><td>{new Date(movement.created_at).toLocaleString("vi-VN")}</td><td><strong>{movement.product_name}</strong><small>{movement.sku}</small></td><td className={movement.quantity_change > 0 ? "positive" : "negative"}>{movement.quantity_change > 0 ? "+" : ""}{movement.quantity_change}</td><td>{movement.stock_after}</td><td>{movement.reason}</td><td>{movement.admin_email}</td></tr>)}
          {!movements.length && <tr><td colSpan="6" className="empty-cell">Chưa có lịch sử điều chỉnh.</td></tr>}
        </tbody></table></div>
      </section>
    </div>
  );
}

function VoucherManager({ vouchers, notify, reload, token }) {
  const empty = { code: "", discount_type: "percent", discount_value: "", min_order_total: "0", starts_at: "", ends_at: "", usage_limit: "", is_active: true };
  const [form, setForm] = useState(empty);
  const [editingId, setEditingId] = useState(null);
  const [busy, setBusy] = useState(false);

  function edit(voucher) {
    setEditingId(voucher.id);
    setForm({
      code: voucher.code,
      discount_type: voucher.discount_type,
      discount_value: String(voucher.discount_value),
      min_order_total: String(voucher.min_order_total),
      starts_at: toLocalInput(voucher.starts_at),
      ends_at: toLocalInput(voucher.ends_at),
      usage_limit: voucher.usage_limit == null ? "" : String(voucher.usage_limit),
      is_active: voucher.is_active,
    });
  }

  async function save(event) {
    event.preventDefault();
    setBusy(true);
    const payload = {
      ...form,
      discount_value: Number(form.discount_value),
      min_order_total: Number(form.min_order_total),
      starts_at: new Date(form.starts_at).toISOString(),
      ends_at: new Date(form.ends_at).toISOString(),
      usage_limit: form.usage_limit ? Number(form.usage_limit) : null,
    };
    try {
      await api(editingId ? `/admin/vouchers/${editingId}` : "/admin/vouchers", {
        token,
        method: editingId ? "PATCH" : "POST",
        body: JSON.stringify(payload),
      });
      notify(editingId ? "Đã cập nhật voucher." : "Đã tạo voucher.");
      setForm(empty);
      setEditingId(null);
      await reload();
    } catch (error) {
      notify(error.message, "error");
    } finally {
      setBusy(false);
    }
  }

  async function deactivate(voucher) {
    if (!window.confirm(`Ngừng kích hoạt mã ${voucher.code}?`)) return;
    try {
      await api(`/admin/vouchers/${voucher.id}`, { token, method: "DELETE" });
      notify("Đã ngừng kích hoạt voucher.");
      await reload();
    } catch (error) {
      notify(error.message, "error");
    }
  }

  return (
    <div className="management-grid">
      <section className="panel">
        <div className="panel-heading"><div><p className="eyebrow">ƯU ĐÃI</p><h2>{editingId ? "Sửa voucher" : "Tạo voucher"}</h2></div></div>
        <form className="stack-form" onSubmit={save}>
          <Field label="Mã voucher"><input required minLength="3" value={form.code} onChange={(event) => setForm({ ...form, code: event.target.value.toUpperCase() })} placeholder="VD: XEDEP10" /></Field>
          <div className="form-row">
            <Field label="Loại giảm"><select value={form.discount_type} onChange={(event) => setForm({ ...form, discount_type: event.target.value })}><option value="percent">Phần trăm</option><option value="fixed">Số tiền</option></select></Field>
            <Field label={form.discount_type === "percent" ? "Giảm (%)" : "Giảm (₫)"}><input required type="number" min="0.01" step="0.01" max={form.discount_type === "percent" ? 100 : undefined} value={form.discount_value} onChange={(event) => setForm({ ...form, discount_value: event.target.value })} /></Field>
          </div>
          <Field label="Đơn tối thiểu (₫)"><input type="number" min="0" value={form.min_order_total} onChange={(event) => setForm({ ...form, min_order_total: event.target.value })} /></Field>
          <div className="form-row">
            <Field label="Bắt đầu"><input required type="datetime-local" value={form.starts_at} onChange={(event) => setForm({ ...form, starts_at: event.target.value })} /></Field>
            <Field label="Kết thúc"><input required type="datetime-local" value={form.ends_at} onChange={(event) => setForm({ ...form, ends_at: event.target.value })} /></Field>
          </div>
          <Field label="Giới hạn lượt dùng (để trống = không giới hạn)"><input type="number" min="1" value={form.usage_limit} onChange={(event) => setForm({ ...form, usage_limit: event.target.value })} /></Field>
          <label className="check-field"><input type="checkbox" checked={form.is_active} onChange={(event) => setForm({ ...form, is_active: event.target.checked })} /> Đang kích hoạt</label>
          <div className="form-actions"><button className="button primary" disabled={busy}>{editingId ? "Lưu thay đổi" : "Tạo voucher"}</button>{editingId && <button type="button" className="button ghost" onClick={() => { setForm(empty); setEditingId(null); }}>Hủy</button>}</div>
        </form>
      </section>
      <section className="panel">
        <div className="panel-heading"><div><p className="eyebrow">MÃ GIẢM GIÁ</p><h2>Voucher cửa hàng</h2></div><span className="count">{vouchers.length}</span></div>
        <div className="voucher-list">{vouchers.map((voucher) => <article className="voucher-card" key={voucher.id}>
          <div className="voucher-stamp">{voucher.discount_type === "percent" ? `${voucher.discount_value}%` : formatCurrency(voucher.discount_value)}</div>
          <div className="voucher-main"><div className="voucher-line"><code>{voucher.code}</code><span className={`badge ${voucher.is_active ? "success" : "quiet"}`}>{voucher.is_active ? "Đang bật" : "Đã tắt"}</span></div><p>Đơn từ {formatCurrency(voucher.min_order_total)} · Đã dùng {voucher.used_count}{voucher.usage_limit == null ? "" : `/${voucher.usage_limit}`}</p><small>{formatLocalDate(voucher.starts_at)} – {formatLocalDate(voucher.ends_at)}</small><div className="product-actions"><button className="text-button" onClick={() => edit(voucher)}>Sửa</button><button className="text-button danger-text" onClick={() => deactivate(voucher)}>Ngừng kích hoạt</button></div></div>
        </article>)}{!vouchers.length && <div className="empty-state">Chưa có voucher.</div>}</div>
      </section>
    </div>
  );
}

function App() {
  const [token, setToken] = useState(() => localStorage.getItem("xedapvn_admin_token") || "");
  const [activeTab, setActiveTab] = useState("products");
  const [data, setData] = useState({ categories: [], products: [], vouchers: [], movements: [], lowStock: [] });
  const [notice, setNotice] = useState(null);
  const [loginError, setLoginError] = useState("");
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(false);

  const notify = useCallback((message, kind = "success") => {
    setNotice({ message, kind });
    window.setTimeout(() => setNotice(null), 4500);
  }, []);

  const reload = useCallback(async (currentToken = token) => {
    if (!currentToken) return;
    setLoading(true);
    try {
      const [categories, products, vouchers, movements, lowStock] = await Promise.all([
        api("/admin/categories", { token: currentToken }),
        api("/admin/products", { token: currentToken }),
        api("/admin/vouchers", { token: currentToken }),
        api("/admin/inventory/movements", { token: currentToken }),
        api("/admin/inventory/low-stock", { token: currentToken }),
      ]);
      setData({ categories, products, vouchers, movements, lowStock });
    } catch (error) {
      if (error.message.includes("token") || error.message.includes("Not authenticated")) {
        localStorage.removeItem("xedapvn_admin_token");
        setToken("");
      }
      notify(error.message, "error");
    } finally {
      setLoading(false);
    }
  }, [notify, token]);

  useEffect(() => {
    if (token) reload(token);
  }, [token, reload]);

  async function login(email, password) {
    setBusy(true);
    setLoginError("");
    try {
      const result = await api("/admin/auth/login", {
        method: "POST",
        body: JSON.stringify({ email, password }),
      });
      localStorage.setItem("xedapvn_admin_token", result.access_token);
      setToken(result.access_token);
    } catch (error) {
      setLoginError(error.message);
    } finally {
      setBusy(false);
    }
  }

  function logout() {
    localStorage.removeItem("xedapvn_admin_token");
    setToken("");
    setData({ categories: [], products: [], vouchers: [], movements: [], lowStock: [] });
  }

  if (!token) return <Login onLogin={login} error={loginError} busy={busy} />;

  const currentTab = TABS.find(([key]) => key === activeTab)?.[1] || "Quản trị";
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="sidebar-brand"><span className="brand-mark small">XV</span><div><strong>Xe Đạp VN</strong><small>QUẢN TRỊ CỬA HÀNG</small></div></div>
        <nav className="side-nav" aria-label="Điều hướng quản trị">
          {TABS.map(([key, title], index) => <button key={key} className={activeTab === key ? "nav-item active" : "nav-item"} onClick={() => setActiveTab(key)}><span className="nav-icon">{["▦", "⌂", "↗", "◇"][index]}</span>{title}{key === "inventory" && data.lowStock.length > 0 && <span className="nav-alert">{data.lowStock.length}</span>}</button>)}
        </nav>
        <div className="sidebar-bottom"><div className="profile-dot">A</div><div className="profile-label"><strong>Quản trị viên</strong><small>Toàn quyền cửa hàng</small></div><button className="logout-button" onClick={logout} title="Đăng xuất">↗</button></div>
      </aside>
      <main className="main-area">
        <header className="topbar"><div className="breadcrumbs"><span>Tổng quan</span><b>/</b><strong>{currentTab}</strong></div><div className="topbar-right"><span className="live-dot">Hệ thống hoạt động</span><button className="button ghost refresh-button" onClick={() => reload()} disabled={loading}>{loading ? "Đang tải…" : "↻ Làm mới"}</button></div></header>
        <section className="page-content">
          <div className="page-heading"><div><p className="eyebrow">BẢNG ĐIỀU KHIỂN</p><h1>{currentTab}</h1><p className="muted">Quản lý cửa hàng xe đạp và phụ tùng của bạn.</p></div><div className="date-pill">{new Date().toLocaleDateString("vi-VN", { weekday: "long", day: "2-digit", month: "long", year: "numeric" })}</div></div>
          {notice && <div className={`toast ${notice.kind}`} role="status">{notice.message}<button onClick={() => setNotice(null)} aria-label="Đóng thông báo">×</button></div>}
          <div className="stats-grid">
            <div className="stat-card"><span className="stat-icon green">▦</span><div><small>SẢN PHẨM</small><strong>{data.products.length}</strong><span>trong danh mục</span></div></div>
            <div className="stat-card"><span className="stat-icon amber">⌂</span><div><small>DANH MỤC</small><strong>{data.categories.length}</strong><span>nhóm sản phẩm</span></div></div>
            <div className="stat-card"><span className="stat-icon rose">!</span><div><small>SẮP HẾT HÀNG</small><strong>{data.lowStock.length}</strong><span>sản phẩm cần chú ý</span></div></div>
            <div className="stat-card"><span className="stat-icon blue">◇</span><div><small>VOUCHER</small><strong>{data.vouchers.filter((voucher) => voucher.is_active).length}</strong><span>đang kích hoạt</span></div></div>
          </div>
          {activeTab === "categories" && <CategoryManager categories={data.categories} products={data.products} notify={notify} reload={reload} token={token} />}
          {activeTab === "products" && <ProductManager categories={data.categories} products={data.products} notify={notify} reload={reload} token={token} />}
          {activeTab === "inventory" && <InventoryManager products={data.products} movements={data.movements} lowStock={data.lowStock} notify={notify} reload={reload} token={token} />}
          {activeTab === "vouchers" && <VoucherManager vouchers={data.vouchers} notify={notify} reload={reload} token={token} />}
        </section>
        <footer className="footer">Xe Đạp VN · Quản trị cửa hàng <span>{loading ? "Đang đồng bộ dữ liệu…" : "Dữ liệu đã đồng bộ"}</span></footer>
      </main>
    </div>
  );
}

export default App;
