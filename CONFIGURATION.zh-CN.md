# 参数修改说明

本文集中说明 Codex Watch Notifier 中可以自行调整的参数、参数优先级，以及修改后的验证方法。

## 1. 最常用的修改流程

首次配置时，先从模板创建本地配置文件：

```bash
cp example.env .env
```

Windows PowerShell：

```powershell
Copy-Item example.env .env
```

然后编辑 `.env`。最小 Bark 配置如下：

```env
NOTIFICATION_PROVIDERS=bark
BARK_SERVER_URL=https://api.day.app
BARK_DEVICE_KEY=替换成你的设备Key
BARK_LEVEL=timeSensitive
BARK_SOUND=bell
BARK_ICON=https://raw.githubusercontent.com/JinzhongYe/JinzhongYe-codex-watch-notifier/main/assets/codex-watch-icon.png
BARK_GROUP=Codex Watch
CODEX_WATCH_TITLE=Codex Watch
```

修改后先检查配置，再发送一条真实测试通知：

```bash
PYTHONPATH=src python3 -m codex_watch.main --env-file .env check --provider bark

python3 scripts/codex_notify.py --env-file .env --provider bark \
  '{"type":"agent-turn-complete","cwd":"/tmp/demo-project","last-assistant-message":"参数修改测试成功"}'
```

如果修改了 `~/.codex/config.toml` 或 `~/.codex/hooks.json`，还需要重启 Codex。

## 2. `.env` 参数总表

| 参数 | 默认值 | 何时需要修改 | 说明 |
| --- | --- | --- | --- |
| `NOTIFICATION_PROVIDERS` | `desktop` | 选择通知渠道时 | 可填 `bark`、`ntfy`、`desktop`、`telegram`；多个渠道用英文逗号分隔，例如 `bark,desktop`。重复值会自动去除。 |
| `BARK_SERVER_URL` | `https://api.day.app` | 使用自建 Bark Server 时 | 只填服务器根地址，不要追加 `/push`；末尾 `/` 会自动去除。 |
| `BARK_DEVICE_KEY` | 空 | 启用 Bark 时必填 | Bark App 测试 URL 中服务器地址之后的设备 Key。它属于敏感信息，不要提交到 Git。 |
| `BARK_LEVEL` | `active` | 调整 iOS 通知级别时 | 只能是 `critical`、`active`、`timeSensitive`、`passive`，大小写必须一致。Apple Watch 提醒通常可用 `timeSensitive`。 |
| `BARK_SOUND` | 空 | 需要指定 Bark 提示音时 | 例如 `bell`；留空则不在请求中指定声音，由 Bark/iOS 使用默认行为。 |
| `BARK_ICON` | 空 | 需要自定义 Bark 通知图标时 | 填写可公开访问的 HTTPS 图片 URL。项目自带图标位于 `assets/codex-watch-icon.png`，模板已配置其 GitHub Raw 地址。 |
| `BARK_GROUP` | `Codex Watch` | 修改 Bark 通知分组时 | 相同 group 的消息会在 Bark 中归组。 |
| `NTFY_SERVER_URL` | `https://ntfy.sh` | 使用自建 ntfy 时 | ntfy 服务器根地址，末尾 `/` 会自动去除。 |
| `NTFY_TOPIC` | 空 | 启用 ntfy 时必填 | 建议使用难以猜测的随机主题；主题会成为请求 URL 的一部分。 |
| `NTFY_TOKEN` | 空 | ntfy 主题要求鉴权时 | 发送时作为 Bearer Token；公开主题可留空。 |
| `NTFY_PRIORITY` | `default` | 调整 ntfy 优先级时 | 本项目会原样写入 `X-Priority`，具体可用值由所使用的 ntfy 服务器决定。 |
| `TELEGRAM_BOT_TOKEN` | 空 | 启用 Telegram 时必填 | Telegram Bot Token，属于敏感信息。 |
| `TELEGRAM_CHAT_ID` | 空 | 启用 Telegram 时必填 | 接收消息的用户、群组或频道 Chat ID。 |
| `CODEX_COMMAND` | `codex` | `codex` 不在 PATH 或需指定其他可执行文件时 | 仅影响 `codex-watch run` 包装运行方式，不影响原生 `notify` 脚本。可填绝对路径。 |
| `CODEX_ARGS` | `exec` | 修改 Codex 的默认启动参数时 | 按 shell 风格拆分，例如 `exec --full-auto`。包含空格的单个参数需要加引号。 |
| `CODEX_WATCH_TITLE` | `Codex Watch` | 修改通用或原生完成通知标题时 | 用于 `codex-watch notify`、`codex-watch run` 和 `scripts/codex_notify.py`。生命周期 Hook 的标题是代码常量，见第 7 节。 |

### 各渠道最小配置

Bark：

```env
NOTIFICATION_PROVIDERS=bark
BARK_DEVICE_KEY=你的设备Key
```

ntfy：

```env
NOTIFICATION_PROVIDERS=ntfy
NTFY_TOPIC=你的私有主题
```

Telegram：

```env
NOTIFICATION_PROVIDERS=telegram
TELEGRAM_BOT_TOKEN=你的BotToken
TELEGRAM_CHAT_ID=你的ChatId
```

桌面通知不需要额外凭据：

```env
NOTIFICATION_PROVIDERS=desktop
```

也可以同时发送到多个渠道：

```env
NOTIFICATION_PROVIDERS=bark,desktop,ntfy
BARK_DEVICE_KEY=你的设备Key
NTFY_TOPIC=你的私有主题
```

启用了某个渠道，就必须同时填写该渠道的必填参数，否则配置检查会失败。一个渠道发送失败不会阻止其他渠道继续发送，也不会改变 Codex 任务本身的退出结果。

## 3. 参数优先级

参数按以下规则生效：

1. 当前进程中已经存在的系统环境变量优先级最高。
2. `.env` 只补充尚不存在的环境变量，不会覆盖系统环境变量。
3. 命令行 `--provider` 会覆盖 `NOTIFICATION_PROVIDERS` 的渠道选择。
4. `codex-watch run --codex-command ...` 会覆盖 `CODEX_COMMAND`。
5. `codex-watch notify --title ...` 会覆盖 `CODEX_WATCH_TITLE`。

例如系统中已经执行过：

```bash
export BARK_GROUP=SystemGroup
```

那么即使 `.env` 中写了 `BARK_GROUP=EnvFileGroup`，实际仍会使用 `SystemGroup`。排查“改了 `.env` 但没生效”时，应先检查系统环境变量：

```bash
env | grep -E '^(NOTIFICATION_|BARK_|NTFY_|TELEGRAM_|CODEX_)'
```

PowerShell：

```powershell
Get-ChildItem Env: | Where-Object Name -Match '^(NOTIFICATION_|BARK_|NTFY_|TELEGRAM_|CODEX_)'
```

## 4. `.env` 文件格式

支持以下写法：

```env
KEY=value
KEY="value with spaces"
KEY='value with spaces'
export KEY=value
```

注意：

- 空行和以 `#` 开头的整行注释会被忽略。
- 不支持行尾注释；`KEY=value # comment` 中的注释文字会被当成值的一部分。
- 不会展开 `$HOME`、`${VAR}` 或 `%USERPROFILE%` 等变量，请直接填写实际值。
- 引号只有在包住整个值时才会被去除。
- `.env` 含有设备 Key、Token 等凭据，不应提交到版本库或贴到公开 Issue。

## 5. 修改 Codex 原生通知参数（推荐的 macOS 完成通知方式）

用户级配置文件是 `~/.codex/config.toml`。项目内的 `.codex/config.toml` 不适用于这个 `notify` 设置。

```toml
notify = [
  "/opt/homebrew/bin/python3",
  "/绝对路径/codex-watch-notifier/scripts/codex_notify.py",
  "--env-file",
  "/绝对路径/codex-watch-notifier/.env",
  "--provider",
  "bark",
]
```

数组中的参数含义：

| 位置 | 内容 | 修改场景 |
| --- | --- | --- |
| 第 1 项 | Python 可执行文件的绝对路径 | 用 `command -v python3` 查找；虚拟环境也可使用其 Python。 |
| 第 2 项 | `scripts/codex_notify.py` 的绝对路径 | 仓库移动或换机器后必须修改。 |
| `--env-file` 后一项 | `.env` 的绝对路径 | 配置文件改名或放到其他目录时修改。 |
| `--provider` 后一项 | 本次使用的渠道 | 会覆盖 `.env` 中的 `NOTIFICATION_PROVIDERS`。删除这两项即可使用 `.env` 的渠道配置。 |

Codex 会自动在命令末尾追加事件 JSON，不要在数组中手动添加占位符。修改后重启 Codex CLI。

## 6. 修改生命周期 Hook 参数

Hook 配置放在 `~/.codex/hooks.json`，可从以下模板复制：

- macOS/Linux：`examples/hooks.posix.json`
- Windows：`examples/hooks.windows.json`

每个 Hook 命令中通常需要修改：

- Python 的命令或绝对路径；
- `scripts/codex_complete.py` 的绝对路径；
- `--env-file` 后的 `.env` 绝对路径；
- `--provider` 后的渠道名；若希望使用 `.env`，可以删除 `--provider 渠道名`；
- `timeout`：`UserPromptSubmit` 只写入本地上下文，模板为 5 秒；发送通知的 Hook 模板为 15 秒；
- `statusMessage`：只是在 Codex 界面中显示的执行提示，可自由修改，不会成为手机通知内容。

三个事件的作用：

| Hook | 作用 | 是否发送通知 |
| --- | --- | --- |
| `UserPromptSubmit` | 暂存当前任务原始提示词，供后续权限通知使用 | 否 |
| `PermissionRequest` | 在 Codex 等待授权时提醒，并带上任务、工具及安全过滤后的操作摘要 | 是 |
| `Stop` | 主任务停止时发送完成提醒并清理暂存上下文 | 是 |

如果同时配置了原生 `notify` 和 `Stop` Hook，一次完成事件可能收到两条提醒。一般可按需求选择：

- 只需要可靠的完成通知：使用原生 `notify`，不配置 `Stop` Hook。
- 还需要权限请求提醒：配置 `UserPromptSubmit` 与 `PermissionRequest`；是否保留 `Stop` 取决于是否接受重复完成提醒。
- 当前客户端不支持原生 `notify`：使用完整的三个生命周期 Hook。

## 7. 修改通知文案与长度

无需改代码即可调整的标题：

```env
CODEX_WATCH_TITLE=我的 Codex
```

这会影响直接通知、`codex-watch run` 和原生 `agent-turn-complete` 通知。生命周期 Hook 使用以下代码常量：

```python
# src/codex_watch/hook.py
NOTIFICATION_TITLE = "✅ Codex 任务完成"
APPROVAL_NOTIFICATION_TITLE = "⚠️ Codex 需要确认"
COMPLETION_MESSAGE = "Codex 任务已完成"
APPROVAL_MESSAGE = "Codex task awaiting approval"
MAX_TASK_LENGTH = 300
MAX_ACTION_LENGTH = 180
MAX_TOOL_LENGTH = 80
```

可以直接修改这些值：

- `NOTIFICATION_TITLE`：生命周期完成通知标题；
- `APPROVAL_NOTIFICATION_TITLE`：权限请求通知标题；
- `COMPLETION_MESSAGE`：事件没有最终回复时的完成兜底文案；
- `APPROVAL_MESSAGE`：没有取得原始任务时的权限提醒兜底文案；
- 三个 `MAX_*_LENGTH`：任务结果、待批准操作和工具名的最大字符数。

文本在发送前会折叠多余空白、截断过长内容，并过滤常见 Token、密码、环境变量赋值和 URL 凭据。不要为了显示完整命令而移除安全过滤，尤其是在推送到第三方服务时。

修改 Python 代码后运行完整测试：

```bash
pytest
```

## 8. 命令行临时覆盖

安装项目后可以使用 `codex-watch` 命令。

检查某一渠道，不发送通知：

```bash
codex-watch --env-file .env check --provider bark
```

只打印最终内容，不发送：

```bash
codex-watch --env-file .env notify --provider bark --dry-run \
  --title "测试标题" --message "测试正文" --status success
```

发送真实通知：

```bash
codex-watch --env-file .env notify --provider bark \
  --title "测试标题" --message "测试正文" --status info
```

`--status` 可选 `success`、`failure`、`info`、`attention`。目前状态主要作为内部语义使用，Bark、ntfy、Telegram 和桌面渠道不会根据它自动改变声音或图标。

临时指定多个渠道时，可重复参数，也可使用逗号：

```bash
codex-watch --env-file .env check --provider bark --provider desktop
codex-watch --env-file .env check --provider bark,desktop
```

通过包装器运行 Codex：

```bash
codex-watch --env-file .env run --provider bark "修复测试" -- --full-auto
```

这里 `--` 之后的参数会放在提示词之后传给 Codex；`CODEX_ARGS` 中的参数则放在提示词之前。完整调用顺序是：

```text
CODEX_COMMAND + CODEX_ARGS + prompt + -- 后的额外参数
```

## 9. Windows 旧版脚本说明

仓库根目录的 `codex-notify.ps1` 是一套独立的 Bark Hook 实现，其中包含硬编码参数：

- `$Root`：仓库路径；
- `$EnvFile`：`.env` 路径；
- `$LogFile`：调试日志路径；
- 权限通知与完成通知的标题、声音和级别。

该脚本发送时传入的 `Level`、`Sound` 会覆盖其函数默认值，而且不会读取 `.env` 中的 `BARK_LEVEL` 与 `BARK_SOUND`。`codex-notify.cmd` 也硬编码了 Python、脚本和 `.env` 的 Windows 路径。

新配置建议优先使用 `scripts/codex_complete.py` 和 `examples/hooks.windows.json`，这样所有平台共用同一套 Python 参数解析与安全过滤逻辑。如果继续使用根目录旧版脚本，需要同时检查并修改其中的绝对路径。

## 10. 常见问题

### 修改 `.env` 后没有生效

先检查是否被系统环境变量覆盖，再确认 `--env-file` 指向的是刚刚修改的文件。原生通知和 Hook 配置建议全部使用绝对路径。

### 配置检查成功，但手机没收到

`check` 只验证必填项，不联网。请继续发送一条真实测试通知，并查看终端中的服务端错误。Bark 用户还应确认 iPhone 网络、系统通知权限和 Bark App 设置。

### `--provider` 改了但仍使用旧渠道

检查 `~/.codex/config.toml` 或 `~/.codex/hooks.json` 的命令中是否写死了另一个 `--provider`。命令行渠道会覆盖 `.env`。

### 收到两条完成通知

通常是原生 `notify` 与 `Stop` Hook 同时启用。删除其中一个完成通知入口即可。

### 想恢复模板默认值

对照 `example.env` 恢复 `.env`；对照 `examples/config.macos.toml` 或相应 `examples/hooks.*.json` 恢复 Codex 配置。凭据需要保留自己的值，不要复制模板中的占位符。
