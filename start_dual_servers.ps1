# Script PowerShell per avviare il server MCP Salesforce e l'API Flask in parallelo
# Uso: .\start_dual_servers.ps1

Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 59) -ForegroundColor Cyan
Write-Host "🎯 AVVIO SISTEMA MULTI-AGENTE CON SALESFORCE MCP" -ForegroundColor Green
Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 59) -ForegroundColor Cyan
Write-Host ""

# Controlla se siamo nell'ambiente virtuale
if (-not $env:VIRTUAL_ENV) {
    Write-Host "⚠️  Ambiente virtuale non attivo!" -ForegroundColor Yellow
    Write-Host "Attivo l'ambiente virtuale..." -ForegroundColor Yellow

    if (Test-Path ".\.venv\Scripts\Activate.ps1") {
        & ".\.venv\Scripts\Activate.ps1"
    } elseif (Test-Path ".\venv\Scripts\Activate.ps1") {
        & ".\venv\Scripts\Activate.ps1"
    } else {
        Write-Host "❌ Ambiente virtuale non trovato!" -ForegroundColor Red
        Write-Host "Crea un ambiente virtuale con: python -m venv .venv" -ForegroundColor Red
        exit 1
    }
}

Write-Host "📦 Ambiente virtuale: $env:VIRTUAL_ENV" -ForegroundColor Cyan
Write-Host ""

# Funzione per avviare un processo in una nuova finestra PowerShell
function Start-ServerInNewWindow {
    param(
        [string]$Title,
        [string]$Command
    )

    $activateScript = if ($env:VIRTUAL_ENV) {
        "$env:VIRTUAL_ENV\Scripts\Activate.ps1"
    } else {
        ".\.venv\Scripts\Activate.ps1"
    }

    Start-Process powershell -ArgumentList @(
        "-NoExit",
        "-Command",
        "& { `$host.UI.RawUI.WindowTitle = '$Title'; & '$activateScript'; $Command }"
    )
}

Write-Host "🚀 Avvio Server MCP Salesforce (porta 8000)..." -ForegroundColor Green
Start-ServerInNewWindow -Title "MCP Salesforce Server" -Command "python app\servers\salesforce_mcp_server.py"

Write-Host "⏳ Attendo 5 secondi per il server MCP..." -ForegroundColor Yellow
Start-Sleep -Seconds 5

Write-Host "🌐 Avvio Server Flask API (porta 5000)..." -ForegroundColor Green
Start-ServerInNewWindow -Title "Flask API Server" -Command "python app\api.py"

Write-Host ""
Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 59) -ForegroundColor Cyan
Write-Host "✅ ENTRAMBI I SERVER AVVIATI!" -ForegroundColor Green
Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 59) -ForegroundColor Cyan
Write-Host ""
Write-Host "📡 Server MCP Salesforce: http://localhost:8000" -ForegroundColor Cyan
Write-Host "🌐 Server Flask API:      http://localhost:5000" -ForegroundColor Cyan
Write-Host ""
Write-Host "💡 I server girano in finestre separate." -ForegroundColor Yellow
Write-Host "   Per fermarli, chiudi le rispettive finestre o premi Ctrl+C in ognuna." -ForegroundColor Yellow
Write-Host ""

