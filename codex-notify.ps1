$ErrorActionPreference = "Stop"

[Console]::InputEncoding = [System.Text.UTF8Encoding]::new($false)
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$OutputEncoding = [System.Text.UTF8Encoding]::new($false)

$Root = "D:\apple_watch\codex-watch-notifier"
$EnvFile = Join-Path $Root ".env"
$LogFile = Join-Path $Root "hook-debug.log"

function Write-HookLog {
    param([string]$Message)

    try {
        Add-Content -Path $LogFile -Value $Message -Encoding UTF8 -ErrorAction SilentlyContinue
    }
    catch {
    }
}

function Get-EnvConfig {
    param([string]$Path)

    if (-not (Test-Path $Path)) {
        throw "配置文件不存在：$Path"
    }

    $config = @{}

    foreach ($rawLine in Get-Content $Path -Encoding UTF8) {
        $line = $rawLine.Trim()

        if ([string]::IsNullOrWhiteSpace($line)) {
            continue
        }

        if ($line.StartsWith("#")) {
            continue
        }

        if (-not $line.Contains("=")) {
            continue
        }

        $parts = $line.Split("=", 2)
        $key = $parts[0].Trim()
        $value = $parts[1].Trim()

        if ($value.Length -ge 2) {
            $doubleQuoted = $value.StartsWith('"') -and $value.EndsWith('"')
            $singleQuoted = $value.StartsWith("'") -and $value.EndsWith("'")

            if ($doubleQuoted -or $singleQuoted) {
                $value = $value.Substring(1, $value.Length - 2)
            }
        }

        if (-not [string]::IsNullOrWhiteSpace($key)) {
            $config[$key] = $value
        }
    }

    return $config
}

function Send-BarkNotification {
    param(
        [string]$Title,
        [string]$Message,
        [string]$Level = "timeSensitive",
        [string]$Sound = "bell"
    )

    $config = Get-EnvConfig -Path $EnvFile

    $serverUrl = [string]$config["BARK_SERVER_URL"]
    $deviceKey = [string]$config["BARK_DEVICE_KEY"]
    $group = [string]$config["BARK_GROUP"]

    if ([string]::IsNullOrWhiteSpace($serverUrl)) {
        throw ".env 缺少 BARK_SERVER_URL"
    }

    if ([string]::IsNullOrWhiteSpace($deviceKey)) {
        throw ".env 缺少 BARK_DEVICE_KEY"
    }

    if ([string]::IsNullOrWhiteSpace($group)) {
        $group = "Codex"
    }

    $payload = @{
        device_key = $deviceKey
        title      = $Title
        body       = $Message
        group      = $group
        sound      = $Sound
        level      = $Level
    }

    $json = $payload | ConvertTo-Json -Compress
    $url = "$($serverUrl.TrimEnd('/'))/push"

    $response = Invoke-RestMethod `
        -Uri $url `
        -Method Post `
        -ContentType "application/json; charset=utf-8" `
        -Body ([System.Text.Encoding]::UTF8.GetBytes($json)) `
        -TimeoutSec 15

    if ($null -ne $response.code -and [int]$response.code -ne 200) {
        throw "Bark 返回失败：$($response | ConvertTo-Json -Compress)"
    }

    Write-HookLog @"
Bark 发送成功
标题：$Title
内容：
$Message
"@
}

try {
    $stdin = [Console]::OpenStandardInput()
    $reader = New-Object System.IO.StreamReader(
        $stdin,
        [System.Text.UTF8Encoding]::new($false),
        $true
    )

    try {
        $inputJson = $reader.ReadToEnd()
    }
    finally {
        $reader.Dispose()
    }

    if ([string]::IsNullOrWhiteSpace($inputJson)) {
        throw "Codex Hook 没有传入事件数据"
    }

    $eventData = $inputJson | ConvertFrom-Json
    $eventName = [string]$eventData.hook_event_name

    Write-HookLog @"

==============================
时间：$(Get-Date -Format "yyyy-MM-dd HH:mm:ss")
事件：$eventName
输入：
$inputJson
"@

    if ($eventName -eq "PermissionRequest") {
        $cwd = [string]$eventData.cwd
        $projectName = ""

        if (-not [string]::IsNullOrWhiteSpace($cwd)) {
            $projectName = Split-Path $cwd -Leaf
        }

        $lines = @(
            "Codex 正在等待权限确认"
        )

        if (-not [string]::IsNullOrWhiteSpace($projectName)) {
            $lines += "项目：$projectName"
        }

        if (-not [string]::IsNullOrWhiteSpace($cwd)) {
            $lines += "目录：$cwd"
        }

        Send-BarkNotification `
            -Title "需要确认" `
            -Message ($lines -join "`n") `
            -Level "timeSensitive" `
            -Sound "alarm"
    }

    if ($eventName -eq "Stop" -and $eventData.stop_hook_active -ne $true) {
        $assistantMessage = [string]$eventData.last_assistant_message

        if ([string]::IsNullOrWhiteSpace($assistantMessage)) {
            $assistantMessage = "Codex 任务已完成"
        }

        $cwd = [string]$eventData.cwd
        $projectName = ""

        if (-not [string]::IsNullOrWhiteSpace($cwd)) {
            $projectName = Split-Path $cwd -Leaf
        }

        $lines = @(
            "结果：$assistantMessage"
        )

        if (-not [string]::IsNullOrWhiteSpace($projectName)) {
            $lines += ""
            $lines += "项目：$projectName"
        }

        if (-not [string]::IsNullOrWhiteSpace($cwd)) {
            $lines += "目录：$cwd"
        }

        Send-BarkNotification `
            -Title "任务完成" `
            -Message ($lines -join "`n") `
            -Level "timeSensitive" `
            -Sound "bell"
    }
}
catch {
    Write-HookLog @"
Bark Hook 执行失败
错误：$($_.Exception.Message)
堆栈：
$($_.ScriptStackTrace)
"@
}

Write-Output '{"continue":true,"suppressOutput":true}'
exit 0
