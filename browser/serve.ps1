# Start the standalone data viewers (falkordb / rqlite / qdrant / redis)
# plus the portal entry page on :19786 - PowerShell port of serve.sh.
#
#   .\serve.ps1         sync deps if needed, then start portal + configured viewers
#
# The portal always starts; a viewer starts only when its data store is
# present in browser/.env. Ctrl+C reaps everything this script started.
#
# The viewers are an independent unit (own pyproject.toml / .env), like
# server/ - nothing here reads the desktop app's root .env.
param()

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot   # browser/ - its own uv project

$Head = git rev-parse HEAD 2>$null
if (-not $Head) { $Head = "no-git" }
$Stamp = ".venv/.sync-head"

if (-not (Test-Path .venv) -or ((Get-Content $Stamp -ErrorAction SilentlyContinue) -ne $Head)) {
    Write-Host ">> syncing viewer dependencies (HEAD=$Head)..."
    uv sync
    Set-Content $Stamp $Head
} else {
    Write-Host ">> venv is up to date (HEAD=$Head), skipping sync."
}

# Ask this unit's own config which viewers have a data store to browse.
# Third column is the viewer's own port - serve.ps1 frees it before spawn.
# NOTE: keep this script pure-ASCII - Windows PowerShell 5.1 on zh-CN
# reads BOM-less files as GBK and chokes on UTF-8 symbols.
$ProbeScript = @'
from config import SERVICES
for name, script in (('falkordb', 'falkordb_viewer.py'),
                     ('rqlite', 'rqlite_viewer.py'),
                     ('qdrant', 'qdrant_viewer.py'),
                     ('redis', 'redis_viewer.py'),
                     ('admin', 'admin.py')):
    if SERVICES.configured(name):
        port = getattr(SERVICES, f'{name}_viewer_port')
        print(name, script, port)
'@
$Configured = uv run python -c $ProbeScript

if (-not $Configured) {
    Write-Warning "no data store configured in browser/.env - starting the portal only."
    Write-Host "  Copy browser/.env.example to browser/.env and fill in the stores."
}

# Free exactly the ports this run will bind - the portal (always started)
# plus each configured viewer's port, all from config. Leftovers from an
# orphaned previous run would otherwise make uvicorn bail with EADDRINUSE.
# Unconfigured viewers are never touched.
$StartPorts = @((uv run python -c "from config import SERVICES; print(SERVICES.portal_port)"))
foreach ($line in @($Configured)) {
    if (-not ("$line".Trim())) { continue }
    $StartPorts += ("$line".Trim() -split '\s+')[2]
}
foreach ($port in $StartPorts) {
    $conns = Get-NetTCPConnection -LocalPort ([int]$port) -State Listen -ErrorAction SilentlyContinue
    if ($conns) {
        Write-Host ">> freeing port $port"
        $conns | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue }
    }
}

$Python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
$Procs = @()
try {
    Write-Host ">> starting portal (portal.py)"
    $Procs += Start-Process -FilePath $Python -ArgumentList "portal.py" `
                -WorkingDirectory $PSScriptRoot -NoNewWindow -PassThru

    foreach ($line in @($Configured)) {
        if (-not ("$line".Trim())) { continue }
        $name, $script, $port = ("$line".Trim() -split '\s+')
        Write-Host ">> starting $name viewer ($script)"
        $Procs += Start-Process -FilePath $Python -ArgumentList $script `
                    -WorkingDirectory $PSScriptRoot -NoNewWindow -PassThru
    }
    $PortalUrl = uv run python -c "from config import SERVICES, VIEWER_HOST; print(f'http://{VIEWER_HOST}:{SERVICES.portal_port}')"

    # Wait until the portal accepts connections, then open it in the default
    # browser. Give up silently after ~10s; the URL below still works by hand.
    $PortalHost, $PortalPort = (uv run python -c "from config import SERVICES, VIEWER_HOST; print(VIEWER_HOST, SERVICES.portal_port)") -split '\s+'
    for ($i = 0; $i -lt 100; $i++) {
        try {
            $Client = New-Object Net.Sockets.TcpClient
            $Client.Connect($PortalHost, [int]$PortalPort)
            $Client.Close()
            Start-Process $PortalUrl
            break
        } catch {
            Start-Sleep -Milliseconds 100
        }
    }

    Write-Host "[ok] portal at $PortalUrl - Ctrl+C stops everything."
    Wait-Process -InputObject $Procs
} finally {
    # Reap whatever survived a Ctrl+C / terminal close so nothing orphans.
    foreach ($p in $Procs) {
        if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue }
    }
}
