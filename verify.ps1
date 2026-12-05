# One-command verification on Windows (no make / Git Bash required).
# POSIX equivalent: make verify
# A parse error in the inner script (e.g. a lost UTF-8 BOM under Windows
# PowerShell 5.1) never sets $LASTEXITCODE, so "exit $LASTEXITCODE" alone would
# report success. Treat "no exit code" and any thrown error as failure.
$global:LASTEXITCODE = $null
try {
    & "$PSScriptRoot\scripts\award-verify.ps1" @args
} catch {
    Write-Error $_
    exit 1
}
if ($null -eq $LASTEXITCODE) {
    Write-Error "verify: scripts\award-verify.ps1 did not run any step (parse error?)"
    exit 1
}
exit $LASTEXITCODE
