const form = document.querySelector("#systemForm");
const systemId = document.querySelector("#systemId");
const nameInput = document.querySelector("#nameInput");
const categoryInput = document.querySelector("#categoryInput");
const tagInput = document.querySelector("#tagInput");
const urlInput = document.querySelector("#urlInput");
const descriptionInput = document.querySelector("#descriptionInput");
const iconInput = document.querySelector("#iconInput");
const sortInput = document.querySelector("#sortInput");
const formTitle = document.querySelector("#formTitle");
const formHint = document.querySelector("#formHint");
const statusText = document.querySelector("#statusText");
const resetBtn = document.querySelector("#resetBtn");
const deleteBtn = document.querySelector("#deleteBtn");
const adminList = document.querySelector("#adminList");
const adminMeta = document.querySelector("#adminMeta");
const iconChooser = document.querySelector("#iconChooser");
const iconSearchInput = document.querySelector("#iconSearchInput");
const logoutBtn = document.querySelector("#logoutBtn");
const siteConfigForm = document.querySelector("#siteConfigForm");
const siteTitleInput = document.querySelector("#siteTitleInput");
const siteIconInput = document.querySelector("#siteIconInput");
const siteConfigStatus = document.querySelector("#siteConfigStatus");
const siteIconChooser = document.querySelector("#siteIconChooser");
const siteIconSearchInput = document.querySelector("#siteIconSearchInput");
const categoryForm = document.querySelector("#categoryForm");
const categoryId = document.querySelector("#categoryId");
const categoryNameInput = document.querySelector("#categoryNameInput");
const categorySortInput = document.querySelector("#categorySortInput");
const categoryResetBtn = document.querySelector("#categoryResetBtn");
const categoryList = document.querySelector("#categoryList");
const categoryMeta = document.querySelector("#categoryMeta");
const categoryStatus = document.querySelector("#categoryStatus");
const sideNavItems = document.querySelectorAll(".side-nav-item");
const sectionPanels = document.querySelectorAll(".admin-section");

let systems = [];
let categories = [];
let activeSection = "systems";

function escapeHtml(value) {
  return String(value || "").replace(/[&<>"']/g, (char) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;",
  })[char]);
}

function payloadFromForm() {
  return {
    name: nameInput.value,
    category: categoryInput.value,
    tag: tagInput.value,
    url: urlInput.value,
    description: descriptionInput.value,
    icon: iconInput.value,
    sort_order: Number(sortInput.value || 100),
  };
}

function setStatus(message, isError = false) {
  statusText.textContent = message;
  statusText.classList.toggle("is-error", isError);
}

function setCategoryStatus(message, isError = false) {
  categoryStatus.textContent = message;
  categoryStatus.classList.toggle("is-error", isError);
}

function setSiteStatus(message, isError = false) {
  siteConfigStatus.textContent = message;
  siteConfigStatus.classList.toggle("is-error", isError);
}

function setActiveSection(section) {
  activeSection = section;
  sideNavItems.forEach((item) => {
    item.setAttribute("aria-selected", String(item.dataset.section === activeSection));
  });
  sectionPanels.forEach((panel) => {
    panel.classList.toggle("is-active", panel.dataset.panel === activeSection);
  });
  NavIcons.renderIcons();
}

async function requestJson(url, options = {}) {
  const response = await fetch(url, {
    cache: "no-store",
    ...options,
  });
  if (response.status === 401) {
    window.location.href = "/login.html";
    return null;
  }

  const contentType = response.headers.get("Content-Type") || "";
  if (!contentType.includes("application/json")) {
    const text = await response.text();
    const isHtml = text.trim().startsWith("<");
    throw new Error(isHtml
      ? "后台接口没有返回 JSON，请重启服务后再刷新页面"
      : "后台接口返回格式异常");
  }

  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.error || "请求失败");
  }
  return data;
}

function resetForm() {
  form.reset();
  systemId.value = "";
  sortInput.value = "100";
  iconInput.value = "grid";
  if (categories[0]) {
    categoryInput.value = categories[0].name;
  }
  formTitle.textContent = "新增系统入口";
  formHint.textContent = "配置后会直接写入 SQLite 数据库";
  deleteBtn.hidden = true;
  setStatus("");
  renderIconChooser();
  renderList();
}

function editSystem(item) {
  systemId.value = item.id;
  nameInput.value = item.name || "";
  categoryInput.value = item.category || "";
  tagInput.value = item.tag || "";
  urlInput.value = item.url || "";
  descriptionInput.value = item.description || "";
  iconInput.value = item.icon || "grid";
  sortInput.value = item.sort_order ?? 100;
  formTitle.textContent = `编辑：${item.name}`;
  formHint.textContent = `ID ${item.id} · ${item.category || "未分组"}`;
  deleteBtn.hidden = false;
  setStatus("");
  renderIconChooser();
  renderList();
}

function renderCategories() {
  categoryInput.innerHTML = categories
    .map((category) => `<option value="${escapeHtml(category.name)}">${escapeHtml(category.name)}</option>`)
    .join("");
  if (!categoryInput.value && categories[0]) {
    categoryInput.value = categories[0].name;
  }
}

function resetCategoryForm() {
  categoryId.value = "";
  categoryNameInput.value = "";
  categorySortInput.value = "100";
  setCategoryStatus("");
}

function editCategory(item) {
  categoryId.value = item.id;
  categoryNameInput.value = item.name;
  categorySortInput.value = item.sort_order ?? 100;
  setCategoryStatus("");
}

function renderCategoryList() {
  categoryMeta.textContent = `共 ${categories.length} 个分组`;
  if (categories.length === 0) {
    categoryList.innerHTML = `<div class="state-panel">暂无分组，请先新增一个分组</div>`;
    return;
  }
  categoryList.innerHTML = categories
    .map((item) => {
      const count = systems.filter((system) => system.category === item.name).length;
      return `
        <button class="category-row" type="button" data-id="${item.id}">
          <span>${escapeHtml(item.name)}</span>
          <small>${count} 个入口 · 排序 ${item.sort_order}</small>
          <em data-delete-category="${item.id}">删除</em>
        </button>
      `;
    })
    .join("");
}

function renderIconChooser() {
  const keyword = iconSearchInput.value.trim().toLowerCase();
  const icons = NavIcons.names.filter((icon) => !keyword || icon.includes(keyword));
  iconChooser.innerHTML = icons
    .map((icon) => {
      const active = icon === iconInput.value.trim();
      return `
        <button type="button" class="${active ? "is-active" : ""}" data-icon-name="${icon}" title="${icon}">
          <span class="icon-choice-preview">${NavIcons.svg(icon)}</span>
          <span>${icon}</span>
        </button>
      `;
    })
    .join("");
}

function renderSiteIconChooser() {
  const keyword = siteIconSearchInput.value.trim().toLowerCase();
  const icons = NavIcons.names.filter((icon) => !keyword || icon.includes(keyword));
  siteIconChooser.innerHTML = icons
    .map((icon) => {
      const active = icon === siteIconInput.value.trim();
      return `
        <button type="button" class="${active ? "is-active" : ""}" data-site-icon-name="${icon}" title="${icon}">
          <span class="icon-choice-preview">${NavIcons.svg(icon)}</span>
          <span>${icon}</span>
        </button>
      `;
    })
    .join("");
}

function renderList() {
  adminMeta.textContent = `共 ${systems.length} 个入口`;
  if (systems.length === 0) {
    adminList.innerHTML = `<div class="state-panel">暂无系统入口</div>`;
    return;
  }
  adminList.innerHTML = systems
    .map((item) => `
      <button class="admin-row" type="button" data-id="${item.id}" aria-selected="${String(systemId.value) === String(item.id)}">
        <span>
          <strong>${escapeHtml(item.name)}</strong>
          <small>${escapeHtml(item.category || "未分组")} · ${escapeHtml(item.tag || "无标签")}</small>
        </span>
        <span class="row-meta">
          <em>${escapeHtml(item.icon || "grid")}</em>
        </span>
      </button>
    `)
    .join("");
}

async function loadSystems() {
  try {
    const data = await requestJson("/api/admin/systems");
    if (!data) return;
    systems = data.systems || [];
    renderCategories();
    renderList();
    renderCategoryList();
  } catch (error) {
    adminMeta.textContent = "读取失败";
    adminList.innerHTML = `<div class="state-panel"><strong>配置读取失败</strong><span>${escapeHtml(error.message)}</span></div>`;
  }
}

async function loadConfig() {
  try {
    const data = await requestJson("/api/admin/config");
    if (!data) return;
    siteTitleInput.value = data.site_title || "系统导航";
    siteIconInput.value = data.site_icon || "layout-dashboard";
    categories = data.categories || [];
    renderCategories();
    renderCategoryList();
    renderSiteIconChooser();
  } catch (error) {
    setSiteStatus(error.message || "读取配置失败", true);
  }
}

async function logout() {
  await fetch("/api/auth/logout", { method: "POST", cache: "no-store" });
  window.location.href = "/login.html";
}

async function saveSystem(event) {
  event.preventDefault();
  if (!categoryInput.value) {
    setStatus("请先配置分组 Tab 字典", true);
    return;
  }
  const id = systemId.value;
  try {
    const data = await requestJson(id ? `/api/systems/${id}` : "/api/systems", {
      method: id ? "PUT" : "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payloadFromForm()),
    });
    if (!data) return;
    setStatus("配置已保存");
    await loadSystems();
    editSystem(data);
  } catch (error) {
    setStatus(error.message || "保存失败", true);
  }
}

async function saveSiteConfig(event) {
  event.preventDefault();
  try {
    const data = await requestJson("/api/admin/config", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        site_title: siteTitleInput.value,
        site_icon: siteIconInput.value,
      }),
    });
    if (!data) return;
    setSiteStatus("前台设置已保存");
  } catch (error) {
    setSiteStatus(error.message || "保存失败", true);
  }
}

async function saveCategory(event) {
  event.preventDefault();
  const id = categoryId.value;
  try {
    const data = await requestJson(id ? `/api/admin/categories/${id}` : "/api/admin/categories", {
      method: id ? "PUT" : "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        name: categoryNameInput.value,
        sort_order: Number(categorySortInput.value || 100),
      }),
    });
    if (!data) return;
    setCategoryStatus("分组已保存");
    await loadConfig();
    await loadSystems();
    editCategory(data);
  } catch (error) {
    setCategoryStatus(error.message || "保存失败", true);
  }
}

async function deleteCategory(id) {
  const item = categories.find((candidate) => String(candidate.id) === String(id));
  if (!item) return;
  if (!window.confirm(`确定删除分组「${item.name}」吗？`)) return;
  try {
    const data = await requestJson(`/api/admin/categories/${id}`, { method: "DELETE" });
    if (!data) return;
    resetCategoryForm();
    setCategoryStatus("分组已删除");
    await loadConfig();
  } catch (error) {
    setCategoryStatus(error.message || "删除失败", true);
  }
}

async function deleteSystem() {
  const id = systemId.value;
  if (!id) return;
  const item = systems.find((candidate) => String(candidate.id) === String(id));
  if (!window.confirm(`确定删除「${item?.name || id}」吗？`)) return;
  try {
    const data = await requestJson(`/api/systems/${id}`, { method: "DELETE" });
    if (!data) return;
    resetForm();
    setStatus("入口已删除");
    await loadSystems();
  } catch (error) {
    setStatus(error.message || "删除失败", true);
  }
}

adminList.addEventListener("click", (event) => {
  const row = event.target.closest(".admin-row");
  if (!row) return;
  const item = systems.find((candidate) => String(candidate.id) === row.dataset.id);
  if (item) editSystem(item);
});

iconChooser.addEventListener("click", (event) => {
  const button = event.target.closest("button[data-icon-name]");
  if (!button) return;
  iconInput.value = button.dataset.iconName;
  renderIconChooser();
});

siteIconChooser.addEventListener("click", (event) => {
  const button = event.target.closest("button[data-site-icon-name]");
  if (!button) return;
  siteIconInput.value = button.dataset.siteIconName;
  renderSiteIconChooser();
});

categoryList.addEventListener("click", (event) => {
  const deleteTarget = event.target.closest("[data-delete-category]");
  if (deleteTarget) {
    deleteCategory(deleteTarget.dataset.deleteCategory);
    return;
  }
  const row = event.target.closest(".category-row");
  if (!row) return;
  const item = categories.find((candidate) => String(candidate.id) === row.dataset.id);
  if (item) editCategory(item);
});

sideNavItems.forEach((item) => {
  item.addEventListener("click", () => setActiveSection(item.dataset.section));
});

iconInput.addEventListener("input", renderIconChooser);
iconSearchInput.addEventListener("input", renderIconChooser);
siteIconInput.addEventListener("input", renderSiteIconChooser);
siteIconSearchInput.addEventListener("input", renderSiteIconChooser);
resetBtn.addEventListener("click", resetForm);
categoryResetBtn.addEventListener("click", resetCategoryForm);
deleteBtn.addEventListener("click", deleteSystem);
form.addEventListener("submit", saveSystem);
siteConfigForm.addEventListener("submit", saveSiteConfig);
categoryForm.addEventListener("submit", saveCategory);
logoutBtn.addEventListener("click", logout);

loadConfig().then(() => {
  setActiveSection("systems");
  resetForm();
  loadSystems();
  NavIcons.renderIcons();
});
