# Saves your PostgreSQL password to %APPDATA%\postgresql\pgpass.conf so psql/psycopg
# can connect without prompting. The password is typed here and never printed.
$p = Read-Host "Enter your PostgreSQL 'postgres' user password (typing is hidden)" -AsSecureString
$plain = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($p))
$plain = $plain.Replace('\', '\\').Replace(':', '\:')
New-Item -ItemType Directory -Force "$env:APPDATA\postgresql" | Out-Null
"*:*:*:postgres:$plain" | Set-Content -Encoding ascii "$env:APPDATA\postgresql\pgpass.conf"
$plain = $null

$psql = Get-ChildItem 'C:\Program Files\PostgreSQL\*\bin\psql.exe' | Select-Object -First 1
& $psql.FullName -U postgres -h localhost -w -d postgres -c "select 'Connected OK' as status;"
if ($LASTEXITCODE -eq 0) {
    Write-Host "`nSaved and working! Go back to the chat and say done." -ForegroundColor Green
} else {
    Write-Host "`nThat password did not work. Run this script again: & .\scripts\save_pgpass.ps1" -ForegroundColor Red
}
