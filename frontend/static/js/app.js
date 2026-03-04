/**
 * Multi-Channel Listing Generator -- SPA Client
 *
 * Hash-based routing:
 *   #/            Dashboard
 *   #/products    Product list
 *   #/product/:id Product detail / edit form
 *   #/generate    Channel selector + generation + preview
 *   #/listings    All generated listings
 */

(function () {
    "use strict";

    const API = "/api";

    /* ── Utilities ────────────────────────────────────────────────── */

    async function apiFetch(path, opts = {}) {
        const url = API + path;
        const defaults = { headers: { "Content-Type": "application/json" } };
        const res = await fetch(url, { ...defaults, ...opts });
        if (!res.ok) {
            const err = await res.json().catch(() => ({}));
            throw new Error(err.detail || res.statusText);
        }
        if (res.status === 204) return null;
        return res.json();
    }

    function showToast(message, type = "info") {
        const container = document.getElementById("toast-container");
        const toast = document.createElement("div");
        toast.className = `toast ${type}`;
        toast.textContent = message;
        container.appendChild(toast);
        setTimeout(() => toast.remove(), 4000);
    }

    function showLoading(show) {
        const el = document.getElementById("loading-overlay");
        el.classList.toggle("hidden", !show);
    }

    function qualityClass(score) {
        if (score >= 75) return "high";
        if (score >= 50) return "medium";
        return "low";
    }

    function channelColor(slug) {
        const map = {
            amazon: "amazon", ebay: "ebay", shopify: "shopify",
            etsy: "etsy", google_shopping: "google_shopping"
        };
        return map[slug] || "";
    }

    function channelIcon(slug) {
        const map = {
            amazon: "fa-shopping-cart", ebay: "fa-tag",
            shopify: "fa-shopping-bag", etsy: "fa-heart",
            google_shopping: "fa-search"
        };
        return map[slug] || "fa-store";
    }

    function escapeHtml(str) {
        const d = document.createElement("div");
        d.textContent = str;
        return d.innerHTML;
    }

    /* ── Router ───────────────────────────────────────────────────── */

    const routes = {
        "/": renderDashboard,
        "/products": renderProducts,
        "/product/:id": renderProductDetail,
        "/generate": renderGenerate,
        "/listings": renderListings,
    };

    function navigate() {
        const hash = location.hash.slice(1) || "/";
        const content = document.getElementById("page-content");

        // Update active nav link
        document.querySelectorAll(".nav-link").forEach(link => {
            const route = link.getAttribute("data-route");
            link.classList.toggle("active", hash === route || hash.startsWith(route + "/"));
        });

        // Match route
        for (const [pattern, handler] of Object.entries(routes)) {
            const regex = new RegExp("^" + pattern.replace(/:([^/]+)/g, "([^/]+)") + "$");
            const match = hash.match(regex);
            if (match) {
                handler(content, ...match.slice(1));
                return;
            }
        }
        content.innerHTML = '<div class="empty-state"><h3>Page not found</h3></div>';
    }

    window.addEventListener("hashchange", navigate);

    /* ── Dashboard ────────────────────────────────────────────────── */

    async function renderDashboard(el) {
        el.innerHTML = '<div class="card"><p>Loading dashboard...</p></div>';
        try {
            const stats = await apiFetch("/stats");
            const channelCards = Object.entries(stats.listings_by_channel || {}).map(([slug, count]) => `
                <div class="stat-card">
                    <div class="stat-icon channels"><i class="fas ${channelIcon(slug)}"></i></div>
                    <div class="stat-info">
                        <h3>${count}</h3>
                        <p>${slug.replace("_", " ")} listings</p>
                    </div>
                </div>
            `).join("");

            el.innerHTML = `
                <h1 style="margin-bottom:1.5rem;font-size:1.5rem;">Dashboard</h1>
                <div class="stats-grid">
                    <div class="stat-card">
                        <div class="stat-icon products"><i class="fas fa-box"></i></div>
                        <div class="stat-info"><h3>${stats.total_products}</h3><p>Products</p></div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-icon listings"><i class="fas fa-list-alt"></i></div>
                        <div class="stat-info"><h3>${stats.total_listings}</h3><p>Listings</p></div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-icon quality"><i class="fas fa-star"></i></div>
                        <div class="stat-info"><h3>${stats.average_quality_score}</h3><p>Avg Quality</p></div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-icon channels"><i class="fas fa-store"></i></div>
                        <div class="stat-info"><h3>${stats.supported_channels.length}</h3><p>Channels</p></div>
                    </div>
                </div>
                <h2 style="margin-bottom:1rem;font-size:1.2rem;">Listings by Channel</h2>
                <div class="stats-grid">${channelCards}</div>
                <div class="card">
                    <div class="card-header"><h2>Quick Actions</h2></div>
                    <div class="btn-group">
                        <a href="#/products" class="btn btn-primary"><i class="fas fa-box"></i> View Products</a>
                        <a href="#/generate" class="btn btn-success"><i class="fas fa-magic"></i> Generate Listings</a>
                        <a href="#/listings" class="btn btn-secondary"><i class="fas fa-list-alt"></i> View Listings</a>
                    </div>
                </div>
            `;
        } catch (err) {
            el.innerHTML = `<div class="card"><p style="color:var(--danger)">Error: ${escapeHtml(err.message)}</p></div>`;
        }
    }

    /* ── Products ─────────────────────────────────────────────────── */

    async function renderProducts(el) {
        el.innerHTML = '<div class="card"><p>Loading products...</p></div>';
        try {
            const products = await apiFetch("/products?limit=100");

            let rows = "";
            if (products.length === 0) {
                rows = `<tr><td colspan="7" class="empty-state">
                    <i class="fas fa-box-open"></i>
                    <h3>No products yet</h3>
                    <p>Add a product to get started</p>
                </td></tr>`;
            } else {
                rows = products.map(p => `
                    <tr>
                        <td>${p.id}</td>
                        <td><a href="#/product/${p.id}" style="color:var(--primary);font-weight:600;">${escapeHtml(p.name)}</a></td>
                        <td>${escapeHtml(p.brand)}</td>
                        <td>${escapeHtml(p.category)}</td>
                        <td>$${p.price.toFixed(2)}</td>
                        <td>${escapeHtml(p.keywords).split(",").slice(0,3).map(k => `<span class="tag">${k.trim()}</span>`).join(" ")}</td>
                        <td>
                            <div class="btn-group">
                                <a href="#/product/${p.id}" class="btn btn-sm btn-secondary"><i class="fas fa-edit"></i></a>
                                <button class="btn btn-sm btn-danger" onclick="window.__deleteProduct(${p.id})"><i class="fas fa-trash"></i></button>
                            </div>
                        </td>
                    </tr>
                `).join("");
            }

            el.innerHTML = `
                <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:1.5rem;">
                    <h1 style="font-size:1.5rem;">Products</h1>
                    <button class="btn btn-primary" id="btn-add-product"><i class="fas fa-plus"></i> Add Product</button>
                </div>
                <div class="card">
                    <div class="table-container">
                        <table>
                            <thead><tr>
                                <th>ID</th><th>Name</th><th>Brand</th><th>Category</th><th>Price</th><th>Keywords</th><th>Actions</th>
                            </tr></thead>
                            <tbody>${rows}</tbody>
                        </table>
                    </div>
                </div>
                <!-- Add product form modal -->
                <div id="product-form-container" style="display:none;">
                    ${productFormHTML()}
                </div>
            `;

            document.getElementById("btn-add-product").addEventListener("click", () => {
                const formContainer = document.getElementById("product-form-container");
                formContainer.style.display = formContainer.style.display === "none" ? "block" : "none";
            });

            const form = document.getElementById("product-form");
            if (form) {
                form.addEventListener("submit", async (e) => {
                    e.preventDefault();
                    const data = Object.fromEntries(new FormData(form));
                    data.price = parseFloat(data.price) || 0;
                    try {
                        await apiFetch("/products", { method: "POST", body: JSON.stringify(data) });
                        showToast("Product created!", "success");
                        renderProducts(el);
                    } catch (err) {
                        showToast("Error: " + err.message, "error");
                    }
                });
            }

            window.__deleteProduct = async (id) => {
                if (!confirm("Delete this product and all its listings?")) return;
                try {
                    await apiFetch(`/products/${id}`, { method: "DELETE" });
                    showToast("Product deleted", "success");
                    renderProducts(el);
                } catch (err) {
                    showToast("Error: " + err.message, "error");
                }
            };
        } catch (err) {
            el.innerHTML = `<div class="card"><p style="color:var(--danger)">Error: ${escapeHtml(err.message)}</p></div>`;
        }
    }

    function productFormHTML() {
        return `
            <div class="card">
                <div class="card-header"><h2>Add New Product</h2></div>
                <form id="product-form">
                    <div class="form-row">
                        <div class="form-group">
                            <label for="name">Product Name *</label>
                            <input type="text" name="name" id="name" class="form-control" required>
                        </div>
                        <div class="form-group">
                            <label for="brand">Brand</label>
                            <input type="text" name="brand" id="brand" class="form-control">
                        </div>
                    </div>
                    <div class="form-row">
                        <div class="form-group">
                            <label for="category">Category</label>
                            <input type="text" name="category" id="category" class="form-control">
                        </div>
                        <div class="form-group">
                            <label for="price">Price</label>
                            <input type="number" name="price" id="price" class="form-control" step="0.01" value="0">
                        </div>
                    </div>
                    <div class="form-group">
                        <label for="raw_description">Description</label>
                        <textarea name="raw_description" id="raw_description" class="form-control"></textarea>
                    </div>
                    <div class="form-group">
                        <label for="features">Features (comma-separated)</label>
                        <textarea name="features" id="features" class="form-control" placeholder="Feature 1, Feature 2, ..."></textarea>
                    </div>
                    <div class="form-group">
                        <label for="keywords">Keywords (comma-separated)</label>
                        <textarea name="keywords" id="keywords" class="form-control" placeholder="keyword1, keyword2, ..."></textarea>
                    </div>
                    <div class="form-row">
                        <div class="form-group">
                            <label for="material">Material</label>
                            <input type="text" name="material" id="material" class="form-control">
                        </div>
                        <div class="form-group">
                            <label for="color">Color</label>
                            <input type="text" name="color" id="color" class="form-control">
                        </div>
                    </div>
                    <div class="form-row">
                        <div class="form-group">
                            <label for="sku">SKU</label>
                            <input type="text" name="sku" id="sku" class="form-control">
                        </div>
                        <div class="form-group">
                            <label for="upc">UPC / GTIN</label>
                            <input type="text" name="upc" id="upc" class="form-control">
                        </div>
                    </div>
                    <button type="submit" class="btn btn-primary"><i class="fas fa-save"></i> Save Product</button>
                </form>
            </div>
        `;
    }

    /* ── Product detail ──────────────────────────────────────────── */

    async function renderProductDetail(el, id) {
        el.innerHTML = '<div class="card"><p>Loading product...</p></div>';
        try {
            const product = await apiFetch(`/products/${id}`);
            const listings = await apiFetch(`/listings?product_id=${id}&limit=50`);

            let listingRows = "";
            if (listings.length > 0) {
                listingRows = listings.map(l => `
                    <tr>
                        <td><span class="channel-badge ${channelColor(l.channel_slug)}">${l.channel_slug}</span></td>
                        <td>${escapeHtml(l.title).substring(0, 60)}...</td>
                        <td>${l.title_char_count}</td>
                        <td><span class="quality-score ${qualityClass(l.quality_score)}">${l.quality_score}</span></td>
                        <td>${l.status}</td>
                    </tr>
                `).join("");
            } else {
                listingRows = '<tr><td colspan="5" style="text-align:center;color:var(--gray-400);">No listings yet</td></tr>';
            }

            el.innerHTML = `
                <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:1.5rem;">
                    <h1 style="font-size:1.5rem;">${escapeHtml(product.name)}</h1>
                    <a href="#/generate" class="btn btn-success" onclick="sessionStorage.setItem('generateProductId','${id}')">
                        <i class="fas fa-magic"></i> Generate Listings
                    </a>
                </div>
                <div class="card">
                    <div class="card-header"><h2>Product Details</h2></div>
                    <div class="form-row">
                        <div class="preview-field">
                            <div class="preview-field-label">Brand</div>
                            <div class="preview-field-value">${escapeHtml(product.brand) || "-"}</div>
                        </div>
                        <div class="preview-field">
                            <div class="preview-field-label">Category</div>
                            <div class="preview-field-value">${escapeHtml(product.category) || "-"}</div>
                        </div>
                    </div>
                    <div class="form-row">
                        <div class="preview-field">
                            <div class="preview-field-label">Price</div>
                            <div class="preview-field-value">$${product.price.toFixed(2)} ${product.currency}</div>
                        </div>
                        <div class="preview-field">
                            <div class="preview-field-label">SKU</div>
                            <div class="preview-field-value">${escapeHtml(product.sku) || "-"}</div>
                        </div>
                    </div>
                    <div class="preview-field">
                        <div class="preview-field-label">Description</div>
                        <div class="preview-field-value">${escapeHtml(product.raw_description) || "-"}</div>
                    </div>
                    <div class="preview-field">
                        <div class="preview-field-label">Features</div>
                        <div class="preview-field-value">${escapeHtml(product.features) || "-"}</div>
                    </div>
                    <div class="preview-field">
                        <div class="preview-field-label">Keywords</div>
                        <div class="tag-list">${(product.keywords || "").split(",").filter(k => k.trim()).map(k => `<span class="tag">${escapeHtml(k.trim())}</span>`).join("")}</div>
                    </div>
                </div>
                <div class="card">
                    <div class="card-header"><h2>Generated Listings (${listings.length})</h2></div>
                    <div class="table-container">
                        <table>
                            <thead><tr><th>Channel</th><th>Title</th><th>Chars</th><th>Quality</th><th>Status</th></tr></thead>
                            <tbody>${listingRows}</tbody>
                        </table>
                    </div>
                </div>
            `;
        } catch (err) {
            el.innerHTML = `<div class="card"><p style="color:var(--danger)">Error: ${escapeHtml(err.message)}</p></div>`;
        }
    }

    /* ── Generate ─────────────────────────────────────────────────── */

    async function renderGenerate(el) {
        el.innerHTML = '<div class="card"><p>Loading...</p></div>';
        try {
            const products = await apiFetch("/products?limit=100");
            const channels = await apiFetch("/channels");
            const preselected = sessionStorage.getItem("generateProductId") || "";
            sessionStorage.removeItem("generateProductId");

            if (products.length === 0) {
                el.innerHTML = `
                    <div class="empty-state">
                        <i class="fas fa-box-open"></i>
                        <h3>No products available</h3>
                        <p>Add a product first before generating listings.</p>
                        <a href="#/products" class="btn btn-primary">Add Product</a>
                    </div>
                `;
                return;
            }

            const productOptions = products.map(p =>
                `<option value="${p.id}" ${p.id == preselected ? "selected" : ""}>${escapeHtml(p.name)} (${escapeHtml(p.brand)})</option>`
            ).join("");

            const channelOptions = channels.map(ch => `
                <div class="channel-option selected" data-channel="${ch.slug}">
                    <i class="fas ${channelIcon(ch.slug)}" style="font-size:1.5rem;color:var(--primary);"></i>
                    <div class="channel-name">${escapeHtml(ch.name)}</div>
                    <div class="channel-desc">Max title: ${ch.title_max_chars} chars</div>
                </div>
            `).join("");

            el.innerHTML = `
                <h1 style="margin-bottom:1.5rem;font-size:1.5rem;">Generate Listings</h1>
                <div class="card">
                    <div class="card-header"><h2>1. Select Product</h2></div>
                    <div class="form-group">
                        <select id="gen-product" class="form-control">${productOptions}</select>
                    </div>
                </div>
                <div class="card">
                    <div class="card-header"><h2>2. Select Channels</h2></div>
                    <div class="channel-selector">${channelOptions}</div>
                </div>
                <div style="text-align:center;margin:1.5rem 0;">
                    <button class="btn btn-success" id="btn-generate" style="padding:0.875rem 2rem;font-size:1rem;">
                        <i class="fas fa-magic"></i> Generate Listings
                    </button>
                </div>
                <div id="preview-results"></div>
            `;

            // Toggle channel selection
            el.querySelectorAll(".channel-option").forEach(opt => {
                opt.addEventListener("click", () => opt.classList.toggle("selected"));
            });

            // Generate button
            document.getElementById("btn-generate").addEventListener("click", async () => {
                const productId = document.getElementById("gen-product").value;
                const selected = Array.from(el.querySelectorAll(".channel-option.selected"))
                    .map(o => o.dataset.channel);

                if (selected.length === 0) {
                    showToast("Select at least one channel", "error");
                    return;
                }

                showLoading(true);
                try {
                    const result = await apiFetch(`/generate/${productId}`, {
                        method: "POST",
                        body: JSON.stringify({ channels: selected })
                    });
                    showLoading(false);
                    showToast(`Generated ${result.channels_generated.length} listings!`, "success");
                    renderPreviewResults(document.getElementById("preview-results"), result);
                } catch (err) {
                    showLoading(false);
                    showToast("Error: " + err.message, "error");
                }
            });
        } catch (err) {
            el.innerHTML = `<div class="card"><p style="color:var(--danger)">Error: ${escapeHtml(err.message)}</p></div>`;
        }
    }

    function renderPreviewResults(el, result) {
        const panels = result.listings.map(listing => {
            const bulletHtml = listing.bullet_points.length > 0
                ? `<ul class="bullet-list">${listing.bullet_points.map(b => `<li>${escapeHtml(b)}</li>`).join("")}</ul>`
                : "";

            const tagsHtml = listing.tags.length > 0
                ? `<div class="tag-list">${listing.tags.map(t => `<span class="tag">${escapeHtml(t)}</span>`).join("")}</div>`
                : "";

            const warningsHtml = listing.warnings.filter(w => w).length > 0
                ? `<ul class="warning-list">${listing.warnings.filter(w => w).map(w => `<li class="warning-item"><i class="fas fa-exclamation-triangle"></i> ${escapeHtml(w)}</li>`).join("")}</ul>`
                : '<p style="color:var(--success);font-size:0.85rem;"><i class="fas fa-check-circle"></i> No warnings</p>';

            const titleCountClass = listing.title_over_limit ? "over-limit" : (listing.title_char_count > listing.title_max_chars * 0.9 ? "near-limit" : "");
            const descCountClass = listing.description_over_limit ? "over-limit" : "";

            return `
                <div class="preview-panel">
                    <div class="preview-panel-header ${channelColor(listing.channel)}">
                        <i class="fas ${channelIcon(listing.channel)}"></i>
                        ${escapeHtml(listing.channel_name)}
                        <span class="quality-score ${qualityClass(listing.quality_score)}" style="margin-left:auto;">${listing.quality_score}</span>
                    </div>
                    <div class="preview-panel-body">
                        <div class="preview-field">
                            <div class="preview-field-label">Title</div>
                            <div class="preview-field-value">${escapeHtml(listing.title)}</div>
                            <div class="char-count ${titleCountClass}">${listing.title_char_count} / ${listing.title_max_chars} chars</div>
                        </div>
                        ${listing.meta_title ? `
                        <div class="preview-field">
                            <div class="preview-field-label">SEO Title</div>
                            <div class="preview-field-value">${escapeHtml(listing.meta_title)}</div>
                        </div>` : ""}
                        ${listing.meta_description ? `
                        <div class="preview-field">
                            <div class="preview-field-label">Meta Description</div>
                            <div class="preview-field-value">${escapeHtml(listing.meta_description)}</div>
                        </div>` : ""}
                        ${listing.handle ? `
                        <div class="preview-field">
                            <div class="preview-field-label">Handle</div>
                            <div class="preview-field-value" style="font-family:monospace;">${escapeHtml(listing.handle)}</div>
                        </div>` : ""}
                        <div class="preview-field">
                            <div class="preview-field-label">Description</div>
                            <div class="preview-field-value" style="max-height:150px;overflow-y:auto;">${escapeHtml(listing.description).substring(0, 300)}${listing.description.length > 300 ? "..." : ""}</div>
                            <div class="char-count ${descCountClass}">${listing.description_char_count} / ${listing.description_max_chars} chars</div>
                        </div>
                        ${bulletHtml ? `
                        <div class="preview-field">
                            <div class="preview-field-label">Bullet Points</div>
                            ${bulletHtml}
                        </div>` : ""}
                        ${listing.backend_keywords ? `
                        <div class="preview-field">
                            <div class="preview-field-label">Backend Keywords</div>
                            <div class="preview-field-value" style="font-family:monospace;font-size:0.8rem;">${escapeHtml(listing.backend_keywords)}</div>
                        </div>` : ""}
                        ${tagsHtml ? `
                        <div class="preview-field">
                            <div class="preview-field-label">Tags</div>
                            ${tagsHtml}
                        </div>` : ""}
                        <div class="preview-field">
                            <div class="preview-field-label">Keywords Used</div>
                            <div class="tag-list">${listing.keywords_used.filter(k => k).map(k => `<span class="tag">${escapeHtml(k)}</span>`).join("")}</div>
                        </div>
                        <div class="preview-field">
                            <div class="preview-field-label">Warnings</div>
                            ${warningsHtml}
                        </div>
                    </div>
                </div>
            `;
        }).join("");

        el.innerHTML = `
            <div class="card" style="margin-top:1.5rem;">
                <div class="card-header">
                    <h2>Generation Results: ${escapeHtml(result.product_name)}</h2>
                    <span class="quality-score ${qualityClass(result.average_quality_score)}">
                        Avg: ${result.average_quality_score}
                    </span>
                </div>
                <p style="color:var(--gray-500);font-size:0.9rem;margin-bottom:1rem;">
                    Generated ${result.channels_generated.length} listings | ${result.total_warnings} warnings | Job #${result.job_id}
                </p>
            </div>
            <div class="preview-grid">${panels}</div>
        `;
    }

    /* ── Listings ──────────────────────────────────────────────────── */

    async function renderListings(el) {
        el.innerHTML = '<div class="card"><p>Loading listings...</p></div>';
        try {
            const listings = await apiFetch("/listings?limit=100");

            if (listings.length === 0) {
                el.innerHTML = `
                    <div class="empty-state">
                        <i class="fas fa-list-alt"></i>
                        <h3>No listings yet</h3>
                        <p>Generate listings from the Generate page.</p>
                        <a href="#/generate" class="btn btn-success">Generate Listings</a>
                    </div>
                `;
                return;
            }

            const rows = listings.map(l => `
                <tr>
                    <td>${l.id}</td>
                    <td><span class="channel-badge ${channelColor(l.channel_slug)}">${l.channel_slug.replace("_", " ")}</span></td>
                    <td style="max-width:300px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">${escapeHtml(l.title)}</td>
                    <td>${l.title_char_count}</td>
                    <td><span class="quality-score ${qualityClass(l.quality_score)}">${l.quality_score}</span></td>
                    <td>${l.status}</td>
                    <td>
                        <button class="btn btn-sm btn-danger" onclick="window.__deleteListing(${l.id})">
                            <i class="fas fa-trash"></i>
                        </button>
                    </td>
                </tr>
            `).join("");

            el.innerHTML = `
                <h1 style="margin-bottom:1.5rem;font-size:1.5rem;">All Listings (${listings.length})</h1>
                <div class="card">
                    <div class="table-container">
                        <table>
                            <thead><tr>
                                <th>ID</th><th>Channel</th><th>Title</th><th>Chars</th><th>Quality</th><th>Status</th><th>Actions</th>
                            </tr></thead>
                            <tbody>${rows}</tbody>
                        </table>
                    </div>
                </div>
            `;

            window.__deleteListing = async (id) => {
                if (!confirm("Delete this listing?")) return;
                try {
                    await apiFetch(`/listings/${id}`, { method: "DELETE" });
                    showToast("Listing deleted", "success");
                    renderListings(el);
                } catch (err) {
                    showToast("Error: " + err.message, "error");
                }
            };
        } catch (err) {
            el.innerHTML = `<div class="card"><p style="color:var(--danger)">Error: ${escapeHtml(err.message)}</p></div>`;
        }
    }

    /* ── Init ──────────────────────────────────────────────────────── */

    document.addEventListener("DOMContentLoaded", navigate);
    if (!location.hash) location.hash = "#/";
    navigate();

})();
