const DATA_URL = "./data/latest.json";

const state = {
  data: null,
  tab: "news",
  query: "",
};

const elements = {
  updatedAt: document.getElementById("updatedAt"),
  stats: document.getElementById("stats"),
  tabs: Array.from(document.querySelectorAll("[data-tab]")),
  search: document.getElementById("search"),
  panel: document.getElementById("panel"),
};

function safeHttpUrl(value) {
  try {
    const url = new URL(String(value), window.location.href);
    return url.protocol === "http:" || url.protocol === "https:" ? url.href : "";
  } catch (error) {
    return "";
  }
}

function formatTime(value) {
  if (!value) return "";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return String(value);
  return new Intl.DateTimeFormat("zh-CN", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  }).format(date);
}

function make(tagName, className, text) {
  const element = document.createElement(tagName);
  if (className) element.className = className;
  if (text !== undefined) element.textContent = text;
  return element;
}

function itemsForTab() {
  if (!state.data) return [];
  const section = state.tab === "hotsearch" ? state.data.hotsearch : state.data.news;
  return Array.isArray(section?.items) ? section.items : [];
}

function itemMatches(item) {
  const query = state.query.trim().toLowerCase();
  if (!query) return true;
  return [item.title, item.source, item.channel, item.metric].some((value) =>
    String(value ?? "").toLowerCase().includes(query)
  );
}

function renderMessage(message) {
  elements.panel.replaceChildren(make("div", "empty", message));
}

function renderSummary() {
  if (!state.data) return;
  const newsCount = state.data.news?.items?.length ?? 0;
  const hotCount = state.data.hotsearch?.items?.length ?? 0;
  const generatedAt = state.data.generated_at ? formatTime(state.data.generated_at) : "未知";
  elements.updatedAt.textContent = `数据更新时间：${generatedAt}`;
  elements.stats.textContent = `新闻 ${newsCount} 条 · 热搜 ${hotCount} 条`;
}

function render() {
  if (!state.data) {
    renderMessage("正在加载数据…");
    return;
  }

  const items = itemsForTab().filter(itemMatches);
  if (items.length === 0) {
    renderMessage(state.query.trim() ? "没有匹配的条目。" : "暂时没有数据。");
    return;
  }

  const list = make("div", "item-list");
  items.forEach((item, index) => {
    const href = safeHttpUrl(item.url);
    const card = make(href ? "a" : "div", "item");
    if (href) {
      card.href = href;
      card.target = "_blank";
      card.rel = "noopener noreferrer";
    }

    const position =
      state.tab === "hotsearch" && Number.isInteger(item.rank) ? String(item.rank) : String(index + 1);
    const body = make("div", "item-body");
    body.append(make("div", "item-title", item.title || "(无标题)"));

    const meta = make("div", "item-meta");
    if (item.source) meta.append(make("span", "badge", item.source));
    if (item.channel) meta.append(make("span", "tag", item.channel));
    if (state.tab === "hotsearch" && item.metric) {
      meta.append(make("span", "metric", item.metric));
    }
    if (item.published_at) meta.append(make("span", "time", formatTime(item.published_at)));
    if (meta.childNodes.length > 0) body.append(meta);

    card.append(make("span", "item-index", position), body);
    list.append(card);
  });
  elements.panel.replaceChildren(list);
}

function setTab(tabName) {
  state.tab = tabName === "hotsearch" ? "hotsearch" : "news";
  elements.tabs.forEach((button) => {
    const active = button.dataset.tab === state.tab;
    button.classList.toggle("is-active", active);
    button.setAttribute("aria-selected", String(active));
  });
  render();
}

async function loadData() {
  renderMessage("正在加载数据…");
  try {
    const response = await fetch(`${DATA_URL}?v=${Date.now()}`, { cache: "no-store" });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const data = await response.json();
    if (!data || typeof data !== "object") throw new Error("数据格式不正确");
    state.data = data;
    renderSummary();
    render();
  } catch (error) {
    console.error(error);
    elements.updatedAt.textContent = "加载失败";
    elements.stats.textContent = "";
    renderMessage("数据加载失败。请稍后刷新，或检查 docs/data/latest.json 是否已生成。");
  }
}

elements.tabs.forEach((button) => {
  button.addEventListener("click", () => setTab(button.dataset.tab));
});

elements.search.addEventListener("input", () => {
  state.query = elements.search.value;
  render();
});

loadData();
