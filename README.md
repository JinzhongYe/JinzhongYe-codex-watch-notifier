# ⌚ Codex Watch Notifier

<p align="center">
  <img src="assets/codex-watch-icon.png" alt="Codex Watch Notifier icon" width="160">
</p>

> Get notified on your phone and Apple Watch when Codex CLI finishes a task.  
> 当 Codex CLI 完成任务时，在手机和 Apple Watch 上收到提醒。

## Introduction | 项目简介

Codex Watch Notifier is a lightweight notification tool for Codex CLI. On macOS it uses Codex CLI's native `notify` command and forwards completed turns to Bark, including the final result and project context.

Codex Watch Notifier 是一个面向 Codex CLI 的轻量级通知工具。在 macOS 上，它使用 Codex CLI 原生 `notify` 命令接收任务完成事件，再通过 Bark 推送包含最终结果与项目上下文的通知。

需要自行调整通知渠道、声音、级别、标题、Hook 超时或通知文案时，请参阅 [参数修改说明](CONFIGURATION.zh-CN.md)。

## Features | 功能

- Native Codex CLI `notify` integration on macOS｜支持 macOS Codex CLI 原生 `notify`
- Bark V2 `POST /push` delivery｜通过 Bark Server 推送
- Optional lifecycle hook integration｜可选生命周期 Hook 集成
- Final assistant result in completion alerts｜完成通知显示最终结果
- Original task prompt in approval alerts｜权限通知显示用户原始任务
- Project name and directory context｜显示项目名称和工作目录
- Bark, ntfy, desktop and Telegram providers｜支持 Bark、ntfy、桌面通知和 Telegram
- iPhone and Apple Watch notifications｜支持 iPhone 和 Apple Watch
- Fail-open behavior｜通知失败不会影响 Codex 正常完成任务

Example notification｜通知示例：

```text
✅ Codex 任务完成

Implemented the notification change and ran tests.
Project: codex-watch-notifier
Directory: C:\Projects\codex-watch-notifier
```

## How It Works | 工作原理

The recommended macOS path uses Codex CLI's `agent-turn-complete` event:

```text
Codex CLI → agent-turn-complete → scripts/codex_notify.py
          → Bark Server /push → iPhone → Apple Watch
```

Codex appends one JSON argument containing fields such as `input-messages`, `last-assistant-message`, and `cwd`. The notifier formats those fields and sends the result to Bark. Delivery is fail-open, so a notification error never changes the completed Codex turn's result.

Codex 会追加一个 JSON 参数，其中包含 `input-messages`、`last-assistant-message` 和 `cwd` 等字段。通知脚本格式化这些字段并发送到 Bark；推送失败不会影响已完成的 Codex 任务。

## Installation | 安装

### 1. Clone the repository | 克隆仓库

```bash
git clone https://github.com/H1234L1/codex-watch-notifier.git
cd codex-watch-notifier
```

### 2. Install the package | 安装项目

```bash
pip install -e .
```

### 3. Configure Bark | 配置 Bark

Copy `example.env` to `.env`:

```bash
cp example.env .env
```

Windows PowerShell:

```powershell
Copy-Item example.env .env
```

Edit `.env`:

```env
NOTIFICATION_PROVIDERS=bark
BARK_SERVER_URL=https://api.day.app
BARK_DEVICE_KEY=your_device_key_here
BARK_LEVEL=timeSensitive
BARK_SOUND=bell
BARK_ICON=https://raw.githubusercontent.com/JinzhongYe/JinzhongYe-codex-watch-notifier/main/assets/codex-watch-icon.png
BARK_GROUP=Codex Watch
```

Install Bark on the iPhone and copy the device key from its test URL. For example, if the URL is `https://api.day.app/abc123`, use `BARK_DEVICE_KEY=abc123`. A self-hosted Bark Server can be set with `BARK_SERVER_URL`.

在 iPhone 上安装 Bark，并从测试 URL 中复制设备 Key。例如测试地址为 `https://api.day.app/abc123` 时，填写 `BARK_DEVICE_KEY=abc123`。自建 Bark Server 可通过 `BARK_SERVER_URL` 配置。

### 4. Configure Codex CLI on macOS | 配置 macOS Codex CLI

Find Python's absolute path:

```bash
command -v python3
```

Add this top-level setting to `~/.codex/config.toml`, replacing the paths if the repository is elsewhere:

```toml
notify = [
  "/opt/homebrew/bin/python3",
  "/absolute/path/to/codex-watch-notifier/scripts/codex_notify.py",
  "--env-file",
  "/absolute/path/to/codex-watch-notifier/.env",
  "--provider",
  "bark",
]
```

The same template is available in `examples/config.macos.toml`. `notify` must be in the user-level config, not a project-local `.codex/config.toml`. Restart Codex CLI after changing it.

See the [official Codex notification documentation](https://learn.chatgpt.com/docs/config-file/config-advanced#notifications) for the event contract.

同一模板位于 `examples/config.macos.toml`。`notify` 必须放在用户级配置中，不能放在项目内的 `.codex/config.toml`。修改后需要重启 Codex CLI。

### 5. Optional lifecycle hooks | 可选生命周期 Hook

Example files are included:

```text
examples/hooks.windows.json
examples/hooks.posix.json
```

Copy the appropriate configuration to:

```text
~/.codex/hooks.json
```

Replace the script and `.env` paths with absolute paths to your local repository.

Windows command example:

```json
{
  "description": "Capture the current Codex prompt and notify when the turn stops.",
  "hooks": {
    "UserPromptSubmit": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "python \"C:\\path\\to\\codex-watch-notifier\\scripts\\codex_complete.py\" --env-file \"C:\\path\\to\\codex-watch-notifier\\.env\" --provider ntfy",
            "timeout": 5
          }
        ]
      }
    ],
    "PermissionRequest": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "python \"C:\\absolute\\path\\to\\codex-watch-notifier\\scripts\\codex_complete.py\" --env-file \"C:\\absolute\\path\\to\\codex-watch-notifier\\.env\" --provider ntfy",
            "timeout": 15,
            "statusMessage": "Sending Codex approval notification"
          }
        ]
      }
    ],
    "Stop": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "python \"C:\\path\\to\\codex-watch-notifier\\scripts\\codex_complete.py\" --env-file \"C:\\path\\to\\codex-watch-notifier\\.env\" --provider ntfy",
            "timeout": 15
          }
        ]
      }
    ]
  }
}
```

For clients that support these lifecycle hooks, restart Codex, run `/hooks`, and trust both hooks:

```text
UserPromptSubmit
Stop
```

Both should show `Installed: 1` and `Active: 1`.

## Testing | 测试

Run the automated tests:

```bash
pytest
```

Current result:

```text
32 tests passed
```

Validate the Bark configuration without sending:

```bash
PYTHONPATH=src python3 -m codex_watch.main --env-file .env check --provider bark
```

Send a real Bark test:

```bash
python3 scripts/codex_notify.py --env-file .env --provider bark \
  '{"type":"agent-turn-complete","cwd":"/tmp/example-project","last-assistant-message":"Implemented and tested the macOS completion push."}'
```

Then run a real Codex task and confirm that the completion notification appears on your phone or Apple Watch.

## Apple Watch Notes | Apple Watch 说明

Notifications are delivered through the Internet:

```text
Codex → Bark Server → Bark on iPhone → Apple Watch
```

There is no direct distance limit between the computer and Apple Watch. However, the iPhone or Apple Watch must have an available network connection.

电脑与 Apple Watch 之间没有直接距离限制，但 iPhone 或 Apple Watch 需要保持联网。

When the iPhone is unlocked and being used, iOS may display the notification only on the phone. Locking the iPhone makes Apple Watch vibration more reliable.

当 iPhone 正在解锁使用时，通知可能只显示在手机上；锁定 iPhone 后，Apple Watch 通常会更稳定地收到震动提醒。

## Project Structure | 项目结构

```text
codex-watch-notifier/
├── examples/
│   ├── hooks.posix.json
│   ├── hooks.windows.json
│   └── config.macos.toml
├── scripts/
│   ├── codex_complete.py
│   └── codex_notify.py
├── src/
│   └── codex_watch/
│       ├── config.py
│       ├── codex_notify.py
│       ├── hook.py
│       ├── main.py
│       └── notifier/
│           ├── base.py
│           ├── bark.py
│           ├── ntfy.py
│           └── telegram.py
├── tests/
│   ├── test_config.py
│   ├── test_codex_notify.py
│   ├── test_hook.py
│   └── test_notifiers.py
├── example.env
├── pyproject.toml
└── README.md
```

## License | 开源协议

This project is licensed under the MIT License.

本项目使用 MIT License。
