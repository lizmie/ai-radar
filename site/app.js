"use strict";

const categories = {
  image: "图片处理", speech: "语音转文字", video: "视频剪辑",
  notes: "笔记整理", local: "本机运行 AI", code: "写代码"
};
const byId = id => document.getElementById(id);
const query = byId("query");
const sort = byId("sort");
const filters = byId("filters");
const number = new Intl.NumberFormat("zh-CN");
let active = "all";

function element(tag, className, text) {
  const node = document.createElement(tag);
  node.className = className;
  if (text != null) node.textContent = text;
  return node;
}

function icon(name) {
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  const use = document.createElementNS(ns, "use");
  svg.setAttribute("class", "icon");
  svg.setAttribute("aria-hidden", "true");
  use.setAttribute("href", "#i-" + name);
  svg.append(use);
  return svg;
}

function picture(category) {
  const badge = element("span", "picture " + category);
  badge.setAttribute("aria-hidden", "true");
  return badge;
}

function stat(kind, label, value) {
  const node = element("span", "stat " + kind);
  node.title = label;
  node.append(icon(kind), element("span", "sr-only", label), document.createTextNode(value));
  return node;
}

function card(tool) {
  const link = element("a", "card");
  const [owner, repo] = tool.repo.split("/");
  link.href = "https://github.com/" + encodeURIComponent(owner) + "/" + encodeURIComponent(repo);
  link.target = "_blank";
  link.rel = "noopener noreferrer";
  link.title = "在 GitHub 打开 " + tool.repo;

  const top = element("div", "top");
  const identity = element("div", "identity");
  const name = names[tool.repo] || repo;
  const title = element("h3", name.length >= 16 ? "long" : "");
  title.append(element("bdi", "", name));
  if (tool.new) title.append(element("span", "new", "新"));
  identity.append(title, element("span", "category", categories[tool.category]));
  top.append(picture(tool.category), identity, icon("arrow"));

  const desc = element("p", "description");
  const zh = translations[tool.repo];
  if (!zh) desc.append(element("span", "untranslated", "还没翻译"));
  desc.append(element("bdi", "", zh || tool.description));

  const stats = element("div", "stats");
  const stars = stat("star", "GitHub 收藏数", number.format(tool.stars));
  const change = tool.delta;
  const delta = element("span", "delta", change == null ? "—" :
    (change >= 0 ? "+" : "") + number.format(change));
  delta.title = change == null ? "上次没有收录，暂无收藏数对比" : "比上次增加的收藏数";
  delta.setAttribute("aria-label", delta.title + (change == null ? "" : delta.textContent));
  if (change > 0) delta.classList.add("positive");
  if (change < 0) delta.classList.add("negative");
  stars.append(delta);
  stats.append(stars, stat("date", "最近推送日期（北京时间）", tool.updated),
    stat("license", "许可证", tool.license || "没写许可证"));
  link.append(top, desc, stats);
  return link;
}

// 默认按各类第 1 名、第 2 名……轮流展示，第一屏就能看到不同用途。
const groups = Object.keys(categories).map(key => radarData.tools.filter(t => t.category === key));
const tools = groups[0].flatMap((_, rank) => groups.map(group => group[rank]));
const comparisons = {
  stars: (a, b) => b.stars - a.stars,
  delta: (a, b) => (b.delta ?? -Infinity) - (a.delta ?? -Infinity),
  updated: (a, b) => b.updated.localeCompare(a.updated)
};

function render() {
  for (const button of filters.children) {
    button.setAttribute("aria-pressed", String(active === button.value));
  }
  const terms = query.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
  const matches = tools.filter(t => {
    if (active !== "all" && active !== t.category) return false;
    const text = [t.repo, names[t.repo], categories[t.category], translations[t.repo],
      t.description, t.license].join(" ").toLowerCase();
    return terms.every(term => text.includes(term));
  });
  if (comparisons[sort.value]) matches.sort(comparisons[sort.value]);
  byId("section-title").textContent = terms.length ? "搜索结果" : categories[active] || "全部工具";
  byId("count").textContent = matches.length;
  byId("grid").replaceChildren(...matches.map(card));
  byId("empty").hidden = matches.length > 0;
}

for (const [key, label] of Object.entries({ all: "全部", ...categories })) {
  const button = element("button", "filter");
  button.type = "button";
  button.value = key;
  button.append(key === "all" ? icon("all") : picture(key), label);
  button.addEventListener("click", () => { active = key; render(); });
  filters.append(button);
}

const updated = byId("updated");
updated.dateTime = radarData.updatedAt;
updated.textContent = new Intl.DateTimeFormat("sv-SE", {
  timeZone: "Asia/Shanghai", year: "numeric", month: "2-digit", day: "2-digit",
  hour: "2-digit", minute: "2-digit", hourCycle: "h23"
}).format(new Date(radarData.updatedAt));
query.addEventListener("input", render);
sort.addEventListener("change", render);
document.addEventListener("keydown", event => {
  if (event.key === "/" && !event.ctrlKey && !event.metaKey && !event.altKey
      && !event.isComposing && document.activeElement !== query) {
    event.preventDefault();
    query.focus();
  }
});
byId("reset").addEventListener("click", () => {
  active = "all";
  query.value = "";
  sort.value = "default";
  render();
  query.focus();
});
render();
