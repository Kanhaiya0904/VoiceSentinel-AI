# Use a dedicated synthetic-demo bot. Send it /start before running this helper.
$ErrorActionPreference='Stop'
$secret=Read-Host 'Telegram bot token' -AsSecureString
$ptr=[Runtime.InteropServices.Marshal]::SecureStringToBSTR($secret)
try {
    $token=[Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr)
    if ($token -notmatch '^\d+:[A-Za-z0-9_-]+$') { throw 'Invalid bot token format.' }
    try { $updates=Invoke-RestMethod -Uri "https://api.telegram.org/bot$token/getUpdates" -TimeoutSec 10 }
    catch { throw 'Telegram request failed. Check your bot token, internet access and webhook configuration.' }
    $ids=@($updates.result | ForEach-Object { if ($_.message.chat.id) { $_.message.chat.id } } | Sort-Object -Unique)
    if ($ids.Count -eq 0) { Write-Host 'No message updates found. Send /start to your bot and try again.' }
    else { Write-Host 'Chat IDs from recent message updates (choose your own private chat):'; $ids | ForEach-Object { Write-Host $_ } }
} finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr); $token=$null; $secret=$null }
