const grid = document.querySelector("#systemGrid");
const tabs = document.querySelector("#categoryTabs");
const statePanel = document.querySelector("#statePanel");
const searchInput = document.querySelector("#searchInput");
const currentTitle = document.querySelector("#currentTitle");
const currentMeta = document.querySelector("#currentMeta");
const siteTitle = document.querySelector("#siteTitle");
const siteIcon = document.querySelector("#siteIcon");

let systems = [];
let configuredCategories = [];
let selectedCategory = "全部";

function renderIcons() {
  NavIcons.renderIcons();
}

function normalize(value) {
  return String(value || "").trim().toLowerCase();
}

function escapeHtml(value) {
  return String(value || "").replace(/[&<>"']/g, (char) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;",
  })[char]);
}

function categories() {
  const configured = configuredCategories.map((item) => item.name);
  const fromSystems = systems.map((item) => item.category || "未分组");
  return ["全部", ...new Set([...configured, ...fromSystems])];
}

function visibleSystems() {
  const keyword = normalize(searchInput.value);
  return systems
    .filter((item) => {
      const inCategory = selectedCategory === "全部" || item.category === selectedCategory;
      const haystack = normalize(`${item.name} ${item.category} ${item.description} ${item.tag}`);
      return inCategory && (!keyword || haystack.includes(keyword));
    })
    .sort((left, right) => {
      const sortDiff = Number(left.sort_order || 100) - Number(right.sort_order || 100);
      if (sortDiff !== 0) return sortDiff;
      return String(left.name || "").localeCompare(String(right.name || ""), "zh-Hans-CN");
    });
}

function showState(message, detail = "", isError = false) {
  grid.innerHTML = "";
  statePanel.hidden = false;
  statePanel.innerHTML = isError
    ? `<strong>${message}</strong><span>${detail}</span>`
    : `<span>${message}</span>`;
}

function renderTabs() {
  tabs.innerHTML = categories()
    .map((category) => {
      const count = category === "全部"
        ? systems.length
        : systems.filter((item) => item.category === category).length;
      return `<button type="button" aria-selected="${category === selectedCategory}" data-category="${escapeHtml(category)}">${escapeHtml(category)} · ${count}</button>`;
    })
    .join("");
}

function renderGrid() {
  const items = visibleSystems();
  const keyword = searchInput.value.trim();
  currentTitle.textContent = selectedCategory === "全部" ? "全部入口" : selectedCategory;
  currentMeta.textContent = keyword
    ? `匹配到 ${items.length} 个入口`
    : `共 ${items.length} 个可用入口`;

  if (items.length === 0) {
    showState(keyword ? "没有匹配的系统入口" : "当前分组暂无系统入口");
    return;
  }

  statePanel.hidden = true;
  grid.innerHTML = items
    .map((item) => {
      const icon = item.icon || NavIcons.fallback;
      const description = item.description || "点击进入子系统";
      const category = item.category || "未分组";
      const tag = item.tag || category;
      return `
        <a class="system-card" href="${escapeHtml(item.url)}" target="_blank" rel="noopener noreferrer">
          <div class="card-top">
            <span class="icon-box" data-icon="${escapeHtml(icon)}"></span>
            <span class="external-icon" data-icon="arrow-up-right"></span>
          </div>
          <h3>${escapeHtml(item.name)}</h3>
          <p>${escapeHtml(description)}</p>
          <span class="tag">${escapeHtml(tag)}</span>
        </a>
      `;
    })
    .join("");
  renderIcons();
}

async function loadSystems() {
  currentMeta.textContent = "正在读取配置...";
  try {
    const [configResponse, systemsResponse] = await Promise.all([
      fetch("/api/config", { cache: "no-store" }),
      fetch("/api/systems", { cache: "no-store" }),
    ]);
    const config = await configResponse.json();
    const data = await systemsResponse.json();
    if (!configResponse.ok) {
      throw new Error(config.error || "配置接口返回异常");
    }
    if (!systemsResponse.ok) {
      throw new Error(data.error || "系统接口返回异常");
    }
    const title = config.site_title || "系统导航";
    const icon = config.site_icon || "layout-dashboard";
    document.title = title;
    siteTitle.textContent = title;
    siteIcon.dataset.icon = icon;
    configuredCategories = config.categories || [];
    systems = data.systems || [];
    if (!categories().includes(selectedCategory)) {
      selectedCategory = "全部";
    }
    renderTabs();
    renderGrid();
  } catch (error) {
    currentMeta.textContent = "读取失败";
    tabs.innerHTML = "";
    showState("配置读取失败", error.message, true);
  } finally {
    renderIcons();
  }
}

tabs.addEventListener("click", (event) => {
  const button = event.target.closest("button[data-category]");
  if (!button) return;
  selectedCategory = button.dataset.category;
  renderTabs();
  renderGrid();
});

searchInput.addEventListener("input", renderGrid);

loadSystems();
