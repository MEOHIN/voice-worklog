# 폰에서 쓸 서버 두 개를 켜 두고, 꺼지면 다시 켠다. 화면을 고친 뒤에는 frontend에서 npm run build를 먼저 한다.
$root = Split-Path $PSScriptRoot
$logs = Join-Path $root 'data\logs'
New-Item -ItemType Directory -Force $logs | Out-Null

# 두 번 실행해도 하나만 돈다
$mutex = New-Object System.Threading.Mutex($false, 'voice-worklog-server')
if (-not $mutex.WaitOne(0)) { exit }

# 개발 서버(3000·8000)는 로그인 확인 없이 쓰고, 폰용 서버에만 계정을 건다. 계정이 없으면 켜지 않는다
$login = Select-String -Path "$root\backend\.env" -Pattern '^PHONE_LOGIN=(\S+)' | Select-Object -First 1
if (-not $login) { throw 'backend/.env에 PHONE_LOGIN을 입력해 주세요.' }
$env:ALLOWED_LOGIN = $login.Matches[0].Groups[1].Value

# 127.0.0.1에만 연다: 밖에서는 계정을 확인해 주는 tailscale serve로만 들어온다
$servers = @(
    @{ Name = 'backend'; Dir = "$root\backend"; Exe = "$root\backend\.venv\Scripts\python.exe"
       Args = '-m uvicorn worklog.main:create_app --factory --host 127.0.0.1 --port 8100' }
    @{ Name = 'frontend'; Dir = "$root\frontend"; Exe = (Get-Command node).Source
       Args = 'node_modules/next/dist/bin/next start -H 127.0.0.1 -p 3100' }
)

while ($true) {
    foreach ($s in $servers) {
        if ($s.Process -and -not $s.Process.HasExited) { continue }
        $log = Join-Path $logs "$($s.Name)-$(Get-Date -Format 'yyyyMMdd-HHmmss')"
        $s.Process = Start-Process $s.Exe $s.Args -WorkingDirectory $s.Dir -WindowStyle Hidden -PassThru `
            -RedirectStandardOutput "$log.out.log" -RedirectStandardError "$log.err.log"
    }
    Start-Sleep -Seconds 10
}
