const state = {
  chatId: "",
  selectedMessageId: "",
};

const els = {
  chatList: document.querySelector("#chatList"),
  wechatSessionList: document.querySelector("#wechatSessionList"),
  allCount: document.querySelector("#allCount"),
  refreshChats: document.querySelector("#refreshChats"),
  loadWechatSessions: document.querySelector("#loadWechatSessions"),
  listenMode: document.querySelector("#listenMode"),
  listenChat: document.querySelector("#listenChat"),
  mixedScanLimit: document.querySelector("#mixedScanLimit"),
  saveListenConfig: document.querySelector("#saveListenConfig"),
  sendChatName: document.querySelector("#sendChatName"),
  sendContent: document.querySelector("#sendContent"),
  sendWechatMessage: document.querySelector("#sendWechatMessage"),
  keywordInput: document.querySelector("#keywordInput"),
  dateFrom: document.querySelector("#dateFrom"),
  dateTo: document.querySelector("#dateTo"),
  messageType: document.querySelector("#messageType"),
  notifyStatus: document.querySelector("#notifyStatus"),
  applyFilters: document.querySelector("#applyFilters"),
  retryFailed: document.querySelector("#retryFailed"),
  actionNotice: document.querySelector("#actionNotice"),
  messageRows: document.querySelector("#messageRows"),
  detailStatus: document.querySelector("#detailStatus"),
  detailList: document.querySelector("#detailList"),
};

function qs(params) {
  const search = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== "") {
      search.set(key, value);
    }
  });
  return search.toString();
}

async function loadChats() {
  const response = await fetch("/api/chats");
  const data = await response.json();
  const total = data.items.reduce((sum, item) => sum + Number(item.message_count || 0), 0);
  els.allCount.textContent = total;
  els.chatList.innerHTML = data.items.map((chat) => `
    <button class="chat-item ${String(chat.id) === String(state.chatId) ? "is-active" : ""}" data-chat-id="${chat.id}" data-chat-name="${escapeAttr(chat.name)}" type="button">
      <span>${escapeHtml(chat.name)}</span>
      <strong>${chat.message_count || 0}</strong>
    </button>
  `).join("");
}

async function loadListenConfig() {
  const response = await fetch("/api/wechat/listen-config");
  const data = await response.json();
  els.listenMode.value = data.mode || "dedicated";
  els.listenChat.value = data.target_chat || "";
  els.mixedScanLimit.value = data.mixed_scan_limit || 8;
  if (!els.sendChatName.value && data.target_chat) {
    els.sendChatName.value = data.target_chat;
  }
}

async function saveListenConfig() {
  const payload = {
    mode: els.listenMode.value,
    target_chat: els.listenChat.value.trim(),
    mixed_scan_limit: Number(els.mixedScanLimit.value || 8),
  };
  setBusy(els.saveListenConfig, true, "保存中");
  try {
    const result = await postJson("/api/wechat/listen-config", payload);
    showNotice(result.live_updated ? "监听配置已实时生效。" : "监听配置已保存，下次启动监听时生效。");
    if (result.mode === "mixed") {
      await loadWechatSessions();
    }
  } finally {
    setBusy(els.saveListenConfig, false, "保存监听");
  }
}

async function loadWechatSessions() {
  setBusy(els.loadWechatSessions, true, "加载中");
  try {
    const response = await fetch("/api/wechat/sessions?limit=20");
    const data = await response.json();
    const items = data.items || [];
    renderWechatSessions(items);
    showNotice(`已加载 ${items.length} 个微信会话。`);
  } finally {
    setBusy(els.loadWechatSessions, false, "加载微信会话");
  }
}

function renderWechatSessions(items) {
  if (!items.length) {
    els.wechatSessionList.innerHTML = `<div class="empty-small">没有读取到微信会话</div>`;
    return;
  }
  els.wechatSessionList.innerHTML = items.map((item) => `
    <button class="chat-item wechat-session-item" data-chat-name="${escapeAttr(item.name)}" type="button">
      <span>${escapeHtml(item.name)}</span>
      <strong>微信</strong>
    </button>
  `).join("");
}

async function sendWechatMessage() {
  const payload = {
    chat_name: els.sendChatName.value.trim(),
    content: els.sendContent.value.trim(),
  };
  if (!payload.chat_name || !payload.content) {
    showNotice("请选择发送对象并填写消息内容。");
    return;
  }

  setBusy(els.sendWechatMessage, true, "发送中");
  try {
    await postJson("/api/wechat/send", payload);
    showNotice(`消息已发送到 ${payload.chat_name}。`);
    els.sendContent.value = "";
  } finally {
    setBusy(els.sendWechatMessage, false, "发送");
  }
}

async function loadMessages() {
  const params = {
    chat_id: state.chatId,
    keyword: els.keywordInput.value.trim(),
    date_from: els.dateFrom.value,
    date_to: els.dateTo.value,
    message_type: els.messageType.value,
    notify_status: els.notifyStatus.value,
  };
  els.messageRows.innerHTML = `<tr><td colspan="7" class="empty">正在加载消息</td></tr>`;
  const response = await fetch(`/api/messages?${qs(params)}`);
  const data = await response.json();
  renderMessages(data.items);
}

function renderMessages(items) {
  if (!items.length) {
    els.messageRows.innerHTML = `<tr><td colspan="7" class="empty">没有匹配的消息</td></tr>`;
    return;
  }
  els.messageRows.innerHTML = items.map((item) => `
    <tr>
      <td><button class="row-button" data-message-id="${item.id}" type="button">${item.id}</button></td>
      <td>${escapeHtml(item.message_time || "")}</td>
      <td>${escapeHtml(item.chat_name || "")}</td>
      <td>${typePill(item.message_type)}</td>
      <td class="content-cell">
        <button class="row-button" data-message-id="${item.id}" type="button">${escapeHtml(item.content || "")}</button>
      </td>
      <td>${formatAmount(item.amount)}</td>
      <td>${notifyCell(item)}</td>
    </tr>
  `).join("");
}

function notifyCell(item) {
  const retryButton = item.notify_status === "failed"
    ? `<button class="mini-button" data-retry-message-id="${item.id}" type="button">推送</button>`
    : "";
  return `<div class="notify-cell">${statusPill(item.notify_status)}${retryButton}</div>`;
}

async function loadDetail(messageId) {
  state.selectedMessageId = messageId;
  const response = await fetch(`/api/messages/${messageId}`);
  const item = await response.json();
  els.detailStatus.className = `status-pill status-${item.notify_status || "pending"}`;
  els.detailStatus.textContent = statusText(item.notify_status);
  const payload = item.payload ? JSON.stringify(item.payload, null, 2) : "暂无解析 payload";
  els.detailList.innerHTML = `
    <dt>ID</dt><dd>${item.id}</dd>
    <dt>聊天对象</dt><dd>${escapeHtml(item.chat_name || "")}</dd>
    <dt>消息编号</dt><dd>${escapeHtml(item.message_no || "")}</dd>
    <dt>时间</dt><dd>${escapeHtml(item.message_time || "")}</dd>
    <dt>类型</dt><dd>${escapeHtml(typeText(item.message_type))}</dd>
    <dt>金额</dt><dd>${formatAmount(item.amount)}</dd>
    <dt>备注</dt><dd>${escapeHtml(item.remark || "")}</dd>
    <dt>截图</dt><dd>${escapeHtml(item.screenshot_path || "")}</dd>
    <dt>内容</dt><dd>${escapeHtml(item.content || "")}</dd>
    <dt>推送响应</dt><dd>${escapeHtml(item.notify_response || item.error_message || "")}</dd>
    <dt>Payload</dt><dd></dd>
    <pre class="detail-json">${escapeHtml(payload)}</pre>
  `;
}

async function retryAllFailed() {
  setBusy(els.retryFailed, true, "推送中");
  showNotice("正在推送全部失败消息...");
  try {
    const result = await postJson("/api/messages/retry-failed");
    showNotice(`推送完成：共 ${result.total} 条，成功 ${result.success} 条，失败 ${result.failed} 条，跳过 ${result.skipped} 条。`);
    await loadMessages();
    if (state.selectedMessageId) {
      await loadDetail(state.selectedMessageId);
    }
  } finally {
    setBusy(els.retryFailed, false, "推送失败消息");
  }
}

async function retryOne(messageId, button) {
  setBusy(button, true, "推送中");
  showNotice(`正在推送消息 #${messageId}...`);
  try {
    const result = await postJson(`/api/messages/${messageId}/retry`);
    showNotice(result.status === "success" ? `消息 #${messageId} 推送成功。` : `消息 #${messageId} 未推送成功：${result.reason || result.status}`);
    await loadMessages();
    await loadDetail(messageId);
  } finally {
    setBusy(button, false, "推送");
  }
}

async function postJson(url, body) {
  const response = await fetch(url, {
    method: "POST",
    headers: body ? { "Content-Type": "application/json" } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!response.ok) {
    const text = await response.text();
    throw new Error(text || `HTTP ${response.status}`);
  }
  return response.json();
}

function setBusy(button, busy, text) {
  if (!button) {
    return;
  }
  button.disabled = busy;
  button.textContent = text;
}

function showNotice(message) {
  els.actionNotice.textContent = message;
}

function typePill(value) {
  return `<span class="type-pill">${escapeHtml(typeText(value))}</span>`;
}

function typeText(value) {
  return {
    text: "文本",
    money: "支付",
    unknown: "未知",
  }[value] || value || "未知";
}

function statusPill(value) {
  return `<span class="status-pill status-${value || "pending"}">${escapeHtml(statusText(value))}</span>`;
}

function statusText(value) {
  return {
    pending: "未推送",
    success: "成功",
    failed: "失败",
    skipped: "跳过",
  }[value] || "未推送";
}

function formatAmount(value) {
  if (value === null || value === undefined || value === "") {
    return "";
  }
  return `￥${Number(value).toFixed(2)}`;
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function escapeAttr(value) {
  return escapeHtml(value).replaceAll("`", "&#096;");
}

document.addEventListener("click", (event) => {
  const retryButton = event.target.closest("[data-retry-message-id]");
  if (retryButton) {
    event.stopPropagation();
    retryOne(retryButton.dataset.retryMessageId, retryButton).catch((error) => {
      showNotice(`推送失败：${error.message}`);
      setBusy(retryButton, false, "推送");
    });
    return;
  }

  const chatButton = event.target.closest(".chat-item");
  if (chatButton) {
    document.querySelectorAll(".chat-item").forEach((item) => item.classList.remove("is-active"));
    chatButton.classList.add("is-active");
    state.chatId = chatButton.dataset.chatId || "";
    const chatName = chatButton.dataset.chatName || "";
    if (chatName) {
      els.sendChatName.value = chatName;
      if (els.listenMode.value === "dedicated") {
        els.listenChat.value = chatName;
      }
    }
    loadMessages();
  }

  const rowButton = event.target.closest("[data-message-id]");
  if (rowButton) {
    loadDetail(rowButton.dataset.messageId);
  }
});

els.applyFilters.addEventListener("click", loadMessages);
els.saveListenConfig.addEventListener("click", () => {
  saveListenConfig().catch((error) => showNotice(`保存监听失败：${error.message}`));
});
els.loadWechatSessions.addEventListener("click", () => {
  loadWechatSessions().catch((error) => showNotice(`加载微信会话失败：${error.message}`));
});
els.sendWechatMessage.addEventListener("click", () => {
  sendWechatMessage().catch((error) => showNotice(`发送失败：${error.message}`));
});
els.retryFailed.addEventListener("click", () => {
  retryAllFailed().catch((error) => showNotice(`批量推送失败：${error.message}`));
});
els.refreshChats.addEventListener("click", async () => {
  await loadChats();
  await loadMessages();
});
els.keywordInput.addEventListener("keydown", (event) => {
  if (event.key === "Enter") {
    loadMessages();
  }
});

loadListenConfig()
  .then(loadChats)
  .then(loadMessages);
