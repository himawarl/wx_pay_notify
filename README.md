# wx_pay_notify

微信支付通知采集与消息查看工具。

目标能力：

- 监听微信 PC 会话消息
- 支持专听模式和混合模式
- 读取文本消息和支付卡片消息
- 对支付卡片截图并 OCR 解析收款信息
- 使用 SQLite 持久化聊天对象和消息
- 提供 Web 页面按聊天对象分类查看消息
- 支持关键字搜索、日期过滤、消息类型过滤和推送状态过滤
- 将支付消息推送到后端接口


## 适配说明
- windows PC 的  `微信4.1.8` 
- 需要启动讲述人,点击聊天列表,直到讲述人念出所选列表名称,不然会读取不到微信ui.改注册表有时候会失效.



## 启动方式


只启动 Web 页面：

```powershell
.\.venv\Scripts\python.exe scripts\run_web.py
```

只启动微信监听：

```powershell
.\.venv\Scripts\python.exe scripts\run_listener.py
```

同时启动微信监听和 Web 页面：

```powershell
.\.venv\Scripts\python.exe scripts\run_all.py
```

Web 页面地址：

```text
http://127.0.0.1:8899/messages
```

## 监听模式

专听模式只监听 `WX_NOTIFY_LISTEN_CHAT` 指定的聊天对象：

```powershell
$env:WX_NOTIFY_LISTEN_MODE="dedicated"
$env:WX_NOTIFY_LISTEN_CHAT="微信支付"
.\.venv\Scripts\python.exe scripts\run_listener.py
```

混合模式会扫描微信左侧会话列表前 N 个，发现未读消息就切换聊天对象并读取未读消息。默认扫描前 8 个：

```powershell
$env:WX_NOTIFY_LISTEN_MODE="mixed"
$env:WX_NOTIFY_MIXED_SCAN_LIMIT="8"
.\.venv\Scripts\python.exe scripts\run_listener.py
```

配置项也可以写到 `.env` 或系统环境变量里，参考 `.env.example`。

示例：

```powershell
Copy-Item .env.example .env
```

然后修改 `.env`：

```text
WX_NOTIFY_LISTEN_MODE=mixed
WX_NOTIFY_MIXED_SCAN_LIMIT=8
```
