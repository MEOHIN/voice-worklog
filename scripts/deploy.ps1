# 배포에 쓰는 함수. start-server.ps1이 불러온다.
# 부르는 쪽이 정해 두는 값: $root(개발 폴더) $live(배포 폴더) $remote $slug $data $logs $login $apiPort $webPort
#
# $live\repo.git          GitHub 사본
# $live\releases\<커밋>   준비가 끝난 버전. 지금 쓰는 것과 바로 전 것만 남긴다
# $live\current.txt       지금 쓰는 커밋
# $live\failed.txt        켜 보니 응답하지 않은 커밋. 지우면 다시 시도한다

function Write-Log($message) {
    Add-Content "$logs\deploy.log" "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') $message" -Encoding UTF8
}

function Invoke-Step($dir, $command, $okCodes = @(0)) {
    Add-Content "$logs\deploy-steps.log" "$(Get-Date -Format 'HH:mm:ss') > $command" -Encoding UTF8
    $p = Start-Process cmd.exe "/d /s /c `"$command >> `"$logs\deploy-steps.log`" 2>&1`"" `
        -WorkingDirectory $dir -WindowStyle Hidden -PassThru
    $null = $p.Handle  # 이것을 먼저 읽어 두어야 끝난 뒤 ExitCode가 남는다
    if (-not $p.WaitForExit(600000)) {
        Stop-Tree $p
        throw "10분 안에 끝나지 않음: $command"
    }
    if ($p.ExitCode -notin $okCodes) { throw "실패(코드 $($p.ExitCode)): $command" }
    $p.ExitCode
}

function Stop-Tree($process) {
    # venv의 python.exe는 진짜 python을 자식으로 켜므로 함께 끈다
    if ($process -and -not $process.HasExited) {
        Start-Process taskkill.exe "/PID $($process.Id) /T /F" -WindowStyle Hidden -Wait
        $null = $process.WaitForExit(10000)
    }
}

function Get-Text($path) {
    if (Test-Path $path) { (Get-Content $path -Raw).Trim() } else { '' }
}

function Get-Release($sha) { Join-Path "$live\releases" $sha.Substring(0, 12) }

# --- 서버 켜고 끄기 ---
$script:running = @{}

function Start-Servers($sha) {
    $release = Get-Release $sha
    # 127.0.0.1에만 연다: 밖에서는 계정을 확인해 주는 tailscale serve로만 들어온다
    $servers = @(
        @{ Name = 'backend'; Dir = "$release\backend"; Exe = "$release\backend\.venv\Scripts\python.exe"
           Args = "-m uvicorn worklog.main:create_app --factory --host 127.0.0.1 --port $apiPort" }
        @{ Name = 'frontend'; Dir = "$release\frontend"; Exe = (Get-Command node.exe).Source
           Args = "node_modules/next/dist/bin/next start -H 127.0.0.1 -p $webPort" }
    )
    foreach ($s in $servers) {
        $old = $script:running[$s.Name]
        if ($old -and -not $old.HasExited) { continue }
        $log = Join-Path $logs "$($s.Name)-$(Get-Date -Format 'yyyyMMdd-HHmmss')"
        $script:running[$s.Name] = Start-Process $s.Exe $s.Args -WorkingDirectory $s.Dir -WindowStyle Hidden `
            -PassThru -RedirectStandardOutput "$log.out.log" -RedirectStandardError "$log.err.log"
    }
}

function Stop-Servers {
    foreach ($p in @($script:running.Values)) { Stop-Tree $p }
    $script:running = @{}
}

function Test-Healthy {
    # 화면이 열리고, API가 DB까지 읽는지 본다
    $deadline = (Get-Date).AddSeconds(60)
    do {
        Start-Sleep -Seconds 1
        if (@($script:running.Values | Where-Object HasExited).Count) { return $false }
        try {
            $null = Invoke-WebRequest "http://127.0.0.1:$webPort/today" -UseBasicParsing -TimeoutSec 5
            $null = Invoke-WebRequest "http://127.0.0.1:$apiPort/api/journals?size=1" -UseBasicParsing `
                -TimeoutSec 5 -Headers @{ 'Tailscale-User-Login' = $login }
            return $true
        } catch { }
    } while ((Get-Date) -lt $deadline)
    $false
}

# --- 새 버전 ---
function Test-CiPassed($sha) {
    $url = "https://api.github.com/repos/$slug/actions/workflows/ci.yml/runs?head_sha=$sha&event=push"
    $runs = (Invoke-RestMethod $url -TimeoutSec 15).workflow_runs
    @($runs | Where-Object { $_.conclusion -eq 'success' }).Count -gt 0
}

function New-Release($sha) {
    $release = Get-Release $sha
    if (Test-Path "$release\.ready") { return }
    if (Test-Path $release) { Remove-Release $release }  # 준비하다 끊긴 것
    $null = Invoke-Step $live "git -C repo.git worktree add --force --detach `"$release`" $sha"
    $null = Invoke-Step "$release\backend" 'uv sync --locked --no-dev'
    $null = Invoke-Step "$release\backend" '.venv\Scripts\python.exe -m playwright install chromium --only-shell'
    # 빈 값: 화면과 API가 같은 주소(tailscale serve)에 있다
    [IO.File]::WriteAllText("$release\frontend\.env.production.local", "NEXT_PUBLIC_API_BASE_URL=`n")
    $null = Invoke-Step "$release\frontend" 'npm.cmd ci --no-audit --no-fund'
    $null = Invoke-Step "$release\frontend" 'npm.cmd run build'
    $null = New-Item -ItemType File "$release\.ready"
}

function Remove-Release($release) {
    try { $null = Invoke-Step $live "git -C repo.git worktree remove --force --force `"$release`"" }
    catch { Write-Log "오래된 버전을 지우지 못함: $release" }
}

function Update-Database($sha) {
    # 구조가 바뀔 때만 백업하고 올린다. 백업 경로를 돌려준다
    $backend = "$(Get-Release $sha)\backend"
    $python = '.venv\Scripts\python.exe'
    $backup = ''
    Push-Location $backend
    try { $state = (& $python -m alembic current | Out-String) } finally { Pop-Location }
    if ($state -notmatch '\(head\)') {
        if (Test-Path "$data\worklog.db") {
            $backup = "$data\backups\worklog-$(Get-Date -Format 'yyyyMMdd-HHmmss').db"
            $null = Invoke-Step $backend "$python `"$PSScriptRoot\db.py`" copy `"$data\worklog.db`" `"$backup`""
            Write-Log "DB 백업: $backup"
        }
        try { $null = Invoke-Step $backend "$python -m alembic upgrade head" }
        catch { Restore-Database $backend $backup; throw }
    }
    $null = Invoke-Step $backend "$python scripts/seed_templates.py"
    $backup
}

function Restore-Database($backend, $backup) {
    if (-not $backup) { return }
    $python = '.venv\Scripts\python.exe'
    # 되돌리기 전의 DB도 남겨, 그 사이에 적힌 것을 잃지 않는다
    $null = Invoke-Step $backend "$python `"$PSScriptRoot\db.py`" copy `"$data\worklog.db`" `"$($backup -replace '\.db$', '-failed.db')`""
    $null = Invoke-Step $backend "$python `"$PSScriptRoot\db.py`" copy `"$backup`" `"$data\worklog.db`""
    Write-Log 'DB를 배포 전으로 되돌림'
}

$script:notReady = @{ Sha = ''; RetryAt = Get-Date }

function Update-Live {
    # main의 새 커밋이 CI를 통과했으면 준비하고, 녹음을 처리하지 않을 때 바꿔 끼운다
    if (-not (Test-Path "$live\repo.git")) {
        $null = New-Item -ItemType Directory -Force "$live\releases"
        $null = Invoke-Step $live "git clone --bare --quiet `"$remote`" repo.git"
        $null = Invoke-Step $live 'git -C repo.git config core.longpaths true'
    }
    $null = Invoke-Step $live 'git -C repo.git fetch --quiet origin main'
    $sha = (& git -C "$live\repo.git" rev-parse FETCH_HEAD).Trim()
    $current = Get-Text "$live\current.txt"
    if ($sha -eq $current -or $sha -eq (Get-Text "$live\failed.txt")) { return }
    if ($sha -eq $script:notReady.Sha -and (Get-Date) -lt $script:notReady.RetryAt) { return }
    if ($current) {
        # 문서만 바뀐 커밋은 서버를 다시 켜지 않는다
        $changed = Invoke-Step $live "git -C repo.git diff --quiet $current $sha -- backend frontend" @(0, 1)
        if ($changed -eq 0) { return }
    }
    if (-not (Test-CiPassed $sha)) { return }

    $short = $sha.Substring(0, 7)
    try {
        if (-not (Test-Path "$(Get-Release $sha)\.ready")) { Write-Log "$short 준비 시작" }
        New-Release $sha
    } catch {
        # 인터넷이 잠깐 끊긴 것일 수 있어 나중에 다시 한다. 쓰던 서버는 그대로 돈다
        $script:notReady = @{ Sha = $sha; RetryAt = (Get-Date).AddMinutes(30) }
        Write-Log "$short 준비 실패, 30분 뒤 다시 시도: $($_.Exception.Message)"
        return
    }
    try {
        $backend = "$(Get-Release $sha)\backend"
        if (Test-Path "$data\worklog.db") {
            $busy = Invoke-Step $backend ".venv\Scripts\python.exe `"$PSScriptRoot\db.py`" busy `"$data\worklog.db`"" @(0, 3)
            if ($busy -eq 3) { Write-Log "$short 대기: 녹음을 처리하는 중"; return }
        }
        Stop-Servers
        $backup = Update-Database $sha
        Start-Servers $sha
        if (-not (Test-Healthy)) {
            Stop-Servers
            Restore-Database $backend $backup
            throw '새 버전이 응답하지 않음'
        }
    } catch {
        Set-Content "$live\failed.txt" $sha
        Write-Log "$short 반영 실패: $($_.Exception.Message)"
        if ($current) { Start-Servers $current; Write-Log "$($current.Substring(0, 7)) 그대로 사용" }
        return
    }
    Set-Content "$live\current.txt" $sha
    Write-Log "$short 반영 완료"
    $keep = @($sha, $current) | Where-Object { $_ } | ForEach-Object { Get-Release $_ }
    Get-ChildItem "$live\releases" -Directory | Where-Object { $_.FullName -notin $keep } |
        ForEach-Object { Remove-Release $_.FullName }
}
