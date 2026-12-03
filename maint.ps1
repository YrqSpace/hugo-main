$src = "maint.js"
$dst = "layouts\partials\head\custom.html"

Write-Host "Maintenance switch"
Write-Host "  1 = ON  (visitors see maintenance page)"
Write-Host "  0 = OFF (everyone sees the real site)"
$c = Read-Host "Input 1 or 0"

$utf8 = New-Object System.Text.UTF8Encoding($false)

if ($c -eq "1") {
    if (-not (Test-Path $src)) { Write-Host "maint.js not found"; exit }
    $js = Get-Content -Path $src -Raw -Encoding UTF8
    $html = "<script>`n" + $js + "`n</script>"
    $dir = Split-Path $dst
    if (-not (Test-Path $dir)) { New-Item -ItemType Directory -Path $dir -Force | Out-Null }
    [IO.File]::WriteAllText((Join-Path (Get-Location) $dst), $html, $utf8)
    Write-Host "Maintenance ON"
} elseif ($c -eq "0") {
    if (Test-Path $dst) { [IO.File]::WriteAllText((Join-Path (Get-Location) $dst), "", $utf8) }
    Write-Host "Maintenance OFF"
} else {
    Write-Host "Invalid input, only 1 or 0"
    exit
}

git add -A
git diff --cached --quiet
if ($LASTEXITCODE -ne 0) {
    git commit -m "maint $c"
    git push
    Write-Host "Pushed. Wait for Actions."
} else {
    Write-Host "No change, nothing to push."
}
