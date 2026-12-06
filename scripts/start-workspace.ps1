param([ValidateSet('sqlite','postgresql')][string]$Storage='sqlite', [switch]$Ollama, [switch]$Telegram, [switch]$AutoAlerts)
$ErrorActionPreference='Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
$python=Join-Path $PWD '.venv\Scripts\python.exe'
if (!(Test-Path $python)) { throw 'Create the project virtual environment first.' }
function Read-Private([string]$Prompt) {
    $value=Read-Host $Prompt -AsSecureString
    $ptr=[Runtime.InteropServices.Marshal]::SecureStringToBSTR($value)
    try { [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr) }
    finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr) }
}
$keyFile=Join-Path $PWD '.env.workspace-key'
if (!(Test-Path $keyFile)) {
    # Do not delete or regenerate this file while retaining the ledger.
    $key=& $python -c 'import secrets; print(secrets.token_urlsafe(48))'
    if ($LASTEXITCODE -ne 0) { throw 'Key generation failed.' }
    Set-Content -LiteralPath $keyFile -Value $key -Encoding ascii
}
$env:VOICESENTINEL_JWT_SECRET=(Get-Content -LiteralPath $keyFile -Raw).Trim()
try {
    $env:VOICESENTINEL_ADMIN_PASSWORD=Read-Private 'Choose administrator password (at least 12 characters)'
    $env:VOICESENTINEL_ANALYST_PASSWORD=Read-Private 'Choose a different analyst password (at least 12 characters)'
    if ($Storage -eq 'postgresql') {
        $port=Read-Host 'PostgreSQL port [5432]'; if (!$port) {$port='5432'}
        if ($port -notmatch '^\d{1,5}$' -or [int]$port -lt 1 -or [int]$port -gt 65535) {throw 'Invalid port'}
        $pgPassword=Read-Private 'Password for PostgreSQL role voicesentinel_app'
        $escaped=[uri]::EscapeDataString($pgPassword)
        $env:VOICESENTINEL_DATABASE="postgresql://voicesentinel_app:${escaped}@127.0.0.1:${port}/voicesentinel_ai"
        $pgPassword=$null; $escaped=$null
    } else {$env:VOICESENTINEL_DATABASE='data/workspace.sqlite3'}
    if ($Telegram) {
        $env:VOICESENTINEL_TELEGRAM_TOKEN=Read-Private 'Telegram bot token'
        $env:VOICESENTINEL_TELEGRAM_CHAT_ID=Read-Host 'Telegram numeric chat ID'
        $env:VOICESENTINEL_TELEGRAM_AUTO=if ($AutoAlerts) {'1'} else {'0'}
    }
    $env:VOICESENTINEL_WORKSPACE='1'
    $env:VOICESENTINEL_OLLAMA=if ($Ollama) {'1'} else {'0'}
    & $python -m uvicorn src.main:app --host 127.0.0.1 --port 8001 --ws-max-size 4096
    if ($LASTEXITCODE -ne 0) {throw 'Backend exited with an error.'}
} finally {
    foreach ($n in @('VOICESENTINEL_JWT_SECRET','VOICESENTINEL_ADMIN_PASSWORD','VOICESENTINEL_ANALYST_PASSWORD','VOICESENTINEL_DATABASE','VOICESENTINEL_WORKSPACE','VOICESENTINEL_OLLAMA','VOICESENTINEL_TELEGRAM_TOKEN','VOICESENTINEL_TELEGRAM_CHAT_ID','VOICESENTINEL_TELEGRAM_AUTO')) {Remove-Item "Env:$n" -ErrorAction SilentlyContinue}
}
