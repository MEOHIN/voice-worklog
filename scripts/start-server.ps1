# 폰에서 쓸 서버 두 개를 켜 두고, 꺼지면 다시 켠다.
# 2분마다 DEPLOY_REPO의 main을 보고, CI를 통과한 새 버전이 있으면 바꿔 끼운다(deploy.ps1).
# 이 두 파일은 개발 폴더의 것이 쓰인다. 고치면 이 스크립트를 다시 켜야 적용된다.
$root = Split-Path $PSScriptRoot
$live = Join-Path (Split-Path $root) 'voice-worklog-live'
$data = Join-Path $root 'data'  # 일지와 녹음은 개발 폴더에 그대로 둔다
$logs = Join-Path $data 'logs'
$apiPort = 8100
$webPort = 3100
New-Item -ItemType Directory -Force $logs, $live | Out-Null

# 두 번 실행해도 하나만 돈다
$mutex = New-Object System.Threading.Mutex($false, 'voice-worklog-server')
if (-not $mutex.WaitOne(0)) { exit }

# 개발 서버(3000·8000)는 로그인 확인 없이 쓰고, 폰용 서버에만 계정을 건다. 계정이 없으면 켜지 않는다
$envFile = "$root\backend\.env"
function Get-Setting($name) {
    $found = Select-String -Path $envFile -Pattern "^$name=(\S+)" | Select-Object -First 1
    if (-not $found) { throw "backend/.env에 ${name}을(를) 입력해 주세요." }
    $found.Matches[0].Groups[1].Value
}
$login = Get-Setting 'PHONE_LOGIN'
# 이 저장소의 코드가 이 PC에서 저절로 실행된다. 기본값을 두지 않고 직접 적은 것만 쓴다
$slug = Get-Setting 'DEPLOY_REPO'
$remote = "https://github.com/$slug.git"
$env:ALLOWED_LOGIN = $login
$env:ENV_FILE = $envFile
$env:DATA_DIR = $data
$env:GIT_TERMINAL_PROMPT = '0'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

. "$PSScriptRoot\deploy.ps1"

$nextCheck = Get-Date
while ($true) {
    try {
        $current = Get-Text "$live\current.txt"
        if ($current) { Start-Servers $current }
        if ((Get-Date) -ge $nextCheck) {
            $nextCheck = (Get-Date).AddMinutes(2)
            Update-Live
        }
    } catch {
        Write-Log "확인 실패: $($_.Exception.Message)"  # 인터넷이 끊겨도 서버는 계속 돌본다
    }
    Start-Sleep -Seconds 10
}
