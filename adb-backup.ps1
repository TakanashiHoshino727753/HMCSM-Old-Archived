$root = "/storage/emulated/0"
$dest = "D:\Users\Administrator\Desktop\pad-backup"
$log = "D:\Users\Administrator\Desktop\pad-backup-failed.txt"

New-Item -ItemType Directory -Force $dest | Out-Null
"备份失败清单 $(Get-Date)" | Set-Content -LiteralPath $log -Encoding UTF8

$queue = New-Object System.Collections.Queue
$dirsDone = 0
$filesDone = 0
$failed = 0

# 将手机路径转换成电脑备份路径
function Convert-ToLocal {
    param([string]$Remote)

    $relative = $Remote.Substring($root.Length + 1).Replace('/', '\')
    Join-Path $dest $relative
}

# 获取指定目录的直接子目录或直接文件，不递归
function Get-Children {
    param(
        [string]$Remote,
        [string]$Type
    )

    $quoted = "'" + $Remote + "'"
    $lines = & adb shell find $quoted -mindepth 1 -maxdepth 1 -type $Type 2>$null

    @($lines | ForEach-Object {
        $path = $_.ToString().TrimEnd("`r")
        if ($path.StartsWith("$Remote/")) {
            $path
        }
    })
}

# D：备份整个目录；F：备份单个文件
function Invoke-Pull {
    param(
        [string]$Remote,
        [string]$Local,
        [string]$Kind
    )

    $parent = Split-Path $Local -Parent
    New-Item -ItemType Directory -Force -LiteralPath $parent | Out-Null

    if ($Kind -eq "D") {
        # 目标设为父目录，ADB 会在其中创建对应文件夹
        $output = @(& adb pull "$Remote" "$parent" 2>&1)
    }
    else {
        $output = @(& adb pull "$Remote" "$Local" 2>&1)
    }

    $exitCode = $LASTEXITCODE
    $text = $output | Out-String

    [pscustomobject]@{
        Success = ($exitCode -eq 0 -and $text -notmatch "adb:\s*error:")
        Output  = $text
    }
}

function Test-ConnectionLost {
    param([string]$Text)

    $Text -match "device offline|device unauthorized|no devices/emulators found|device .* not found"
}

Write-Host "正在读取内部存储顶层目录..." -ForegroundColor Cyan
$rootDirs = @(Get-Children $root "d")
$rootFiles = @(Get-Children $root "f")

if (($rootDirs.Count + $rootFiles.Count) -eq 0) {
    Write-Host "没有读取到目录或文件，备份未开始。" -ForegroundColor Red
    exit 1
}

# 先把顶层目录和文件全部放入队列
foreach ($remote in $rootDirs) {
    $queue.Enqueue([pscustomobject]@{
        Kind = "D"
        Remote = $remote
    })
}

foreach ($remote in $rootFiles) {
    $queue.Enqueue([pscustomobject]@{
        Kind = "F"
        Remote = $remote
    })
}

Write-Host "发现 $($rootDirs.Count) 个顶层目录、$($rootFiles.Count) 个顶层文件，开始备份。" -ForegroundColor Cyan

while ($queue.Count -gt 0) {
    $item = $queue.Dequeue()
    $remote = $item.Remote
    $local = Convert-ToLocal $remote

    if ($item.Kind -eq "D") {
        Write-Host "`n[尝试目录] $remote" -ForegroundColor Cyan
        $result = Invoke-Pull $remote $local "D"

        if (Test-ConnectionLost ($result.Output)) {
            Write-Host "设备连接中断，请重新连接后再运行脚本。" -ForegroundColor Red
            break
        }

        if ($result.Success) {
            $dirsDone++
            Write-Host "[目录完成] $remote" -ForegroundColor Green
            continue
        }

        Write-Host "[目录报错，稍后逐级拆分] $remote" -ForegroundColor Yellow

        # 目录失败后，把下一级目录和文件加入队列末尾
        # 其他同级目录会先继续备份
        $subDirs = @(Get-Children $remote "d")
        $subFiles = @(Get-Children $remote "f")

        if (($subDirs.Count + $subFiles.Count) -eq 0) {
            $failed++
            "FAILED DIRECTORY: $remote" | Add-Content -LiteralPath $log -Encoding UTF8
            $result.Output | Add-Content -LiteralPath $log -Encoding UTF8
            Write-Host "[无法拆分，已记录] $remote" -ForegroundColor Red
            continue
        }

        foreach ($child in $subDirs) {
            $queue.Enqueue([pscustomobject]@{
                Kind = "D"
                Remote = $child
            })
        }

        foreach ($child in $subFiles) {
            $queue.Enqueue([pscustomobject]@{
                Kind = "F"
                Remote = $child
            })
        }
    }
    else {
        $result = Invoke-Pull $remote $local "F"

        if (Test-ConnectionLost ($result.Output)) {
            Write-Host "设备连接中断，请重新连接后再运行脚本。" -ForegroundColor Red
            break
        }

        if ($result.Success) {
            $filesDone++
        }
        else {
            $failed++
            "FAILED FILE: $remote" | Add-Content -LiteralPath $log -Encoding UTF8
            $result.Output | Add-Content -LiteralPath $log -Encoding UTF8
            Write-Host "[跳过问题文件] $remote" -ForegroundColor Yellow
        }
    }

    Write-Host "队列剩余 $($queue.Count) 项；已完成目录 $dirsDone 个、单独文件 $filesDone 个。"
}

Write-Host ""
Write-Host "处理结束：完整备份目录 $dirsDone 个，单独备份文件 $filesDone 个，失败 $failed 项。" -ForegroundColor Green
Write-Host "备份目录：$dest"
Write-Host "失败清单：$log"
