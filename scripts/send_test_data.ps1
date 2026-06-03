<#
.SYNOPSIS
    Envia una medicion de prueba de calidad de agua al backend de AquaGuardian v2.

.DESCRIPTION
    Hace POST de una medicion valida a /measurements (o a su alias /data) usando un
    token JWT. Pensado para smoke tests manuales y demos.

    Autenticacion (en orden de prioridad):
      1) Parametro -Token.
      2) Variable de entorno $env:AQUAGUARDIAN_TOKEN.
      3) Login con -Email / -Password (o $env:AQUAGUARDIAN_EMAIL /
         $env:AQUAGUARDIAN_PASSWORD). Las credenciales demo estan documentadas en
         ENTREGABLES.md; este script NO las trae hardcodeadas.

    Si no hay forma de autenticar, el script explica como obtener un token y termina
    sin enviar nada.

.PARAMETER ApiBaseUrl
    URL base de la API. Default: produccion en Render.
    Tambien se puede setear con $env:AQUAGUARDIAN_API_URL.

.PARAMETER Token
    Token JWT (sin el prefijo "Bearer"). Si se omite, se usa
    $env:AQUAGUARDIAN_TOKEN o se intenta login con email/password.

.PARAMETER Email
    Email para login demo (solo si no hay token). Opcional.

.PARAMETER Password
    Password para login demo (solo si no hay token). Opcional.

.PARAMETER PondId
    Id del estanque destino. Default: pond-001.

.PARAMETER Path
    Endpoint a usar: /measurements (default) o /data.

.EXAMPLE
    # Con token explicito contra produccion
    .\scripts\send_test_data.ps1 -Token "eyJhbGci..."

.EXAMPLE
    # Contra backend local, autenticando con credenciales demo
    .\scripts\send_test_data.ps1 -ApiBaseUrl "http://localhost:8000" `
        -Email "admin@aquaguardian.com" -Password "aquaguardian123" -PondId "pond-001"
#>

[CmdletBinding()]
param(
    [string]$ApiBaseUrl = $(if ($env:AQUAGUARDIAN_API_URL) { $env:AQUAGUARDIAN_API_URL } else { "https://aquaguardian-api-cz91.onrender.com" }),
    [string]$Token      = $env:AQUAGUARDIAN_TOKEN,
    [string]$Email      = $env:AQUAGUARDIAN_EMAIL,
    [string]$Password   = $env:AQUAGUARDIAN_PASSWORD,
    [string]$PondId     = "pond-001",
    [ValidateSet("/measurements", "/data")]
    [string]$Path       = "/measurements"
)

$ErrorActionPreference = "Stop"
$BaseUrl = $ApiBaseUrl.TrimEnd("/")

# ── 1. Resolver token ─────────────────────────────────────────────────────────
# Si no llego token, intentamos login con email/password (demo o real).
if ([string]::IsNullOrWhiteSpace($Token)) {
    if (-not [string]::IsNullOrWhiteSpace($Email) -and -not [string]::IsNullOrWhiteSpace($Password)) {
        Write-Host "No se recibio token. Intentando login como $Email ..." -ForegroundColor Yellow
        $loginBody = @{ email = $Email; password = $Password } | ConvertTo-Json
        try {
            $login = Invoke-RestMethod -Method Post -Uri "$BaseUrl/auth/login" `
                -ContentType "application/json" -Body $loginBody
            $Token = $login.auth.access_token
        }
        catch {
            Write-Host "Login fallido: $($_.Exception.Message)" -ForegroundColor Red
            exit 1
        }
        if ([string]::IsNullOrWhiteSpace($Token)) {
            Write-Host "El login no devolvio access_token." -ForegroundColor Red
            exit 1
        }
        Write-Host "Login OK, token obtenido." -ForegroundColor Green
    }
    else {
        Write-Host "No hay token disponible." -ForegroundColor Red
        Write-Host ""
        Write-Host "Como obtener uno:" -ForegroundColor Cyan
        Write-Host "  - Pasa -Token <jwt>, o setea `$env:AQUAGUARDIAN_TOKEN."
        Write-Host "  - O pasa -Email / -Password (credenciales demo en ENTREGABLES.md)."
        Write-Host ""
        Write-Host "Ejemplo:" -ForegroundColor Cyan
        Write-Host '  .\scripts\send_test_data.ps1 -Email "admin@aquaguardian.com" -Password "<demo>"'
        exit 1
    }
}

# ── 2. Construir una medicion valida ──────────────────────────────────────────
# Rangos alineados con el schema MeasurementCreate del backend
# (temperature -5..45, ph 0..14, turbidity >= 0, etc.). Se randomiza levemente
# para que ejecuciones repetidas no sean identicas.
$measurement = @{
    pond_id          = $PondId
    temperature      = [math]::Round((Get-Random -Minimum 24.0 -Maximum 29.0), 2)
    ph               = [math]::Round((Get-Random -Minimum 6.8 -Maximum 7.8), 2)
    oxygen           = [math]::Round((Get-Random -Minimum 5.5 -Maximum 8.0), 2)
    dissolved_oxygen = [math]::Round((Get-Random -Minimum 5.5 -Maximum 8.0), 2)
    turbidity        = [math]::Round((Get-Random -Minimum 1.0 -Maximum 6.0), 2)
    nitrite          = [math]::Round((Get-Random -Minimum 0.0 -Maximum 0.4), 3)
    ammonia          = [math]::Round((Get-Random -Minimum 0.0 -Maximum 0.4), 3)
}
$body = $measurement | ConvertTo-Json

$headers = @{ Authorization = "Bearer $Token" }

Write-Host ""
Write-Host "POST $BaseUrl$Path" -ForegroundColor Cyan
Write-Host "Pond: $PondId" -ForegroundColor DarkGray
Write-Host "Payload:" -ForegroundColor DarkGray
Write-Host $body

# ── 3. Enviar y mostrar respuesta ─────────────────────────────────────────────
try {
    $response = Invoke-RestMethod -Method Post -Uri "$BaseUrl$Path" `
        -Headers $headers -ContentType "application/json" -Body $body
    Write-Host ""
    Write-Host "OK - medicion aceptada." -ForegroundColor Green
    $response | ConvertTo-Json -Depth 6
    exit 0
}
catch {
    Write-Host ""
    Write-Host "FALLO al enviar la medicion." -ForegroundColor Red
    # Intentar extraer el codigo y cuerpo de la respuesta para diagnostico
    $resp = $_.Exception.Response
    if ($resp -and $resp.StatusCode) {
        Write-Host "  HTTP $([int]$resp.StatusCode) $($resp.StatusCode)" -ForegroundColor Red
    }
    Write-Host "  $($_.Exception.Message)" -ForegroundColor Red
    if ($_.ErrorDetails -and $_.ErrorDetails.Message) {
        Write-Host "  Detalle: $($_.ErrorDetails.Message)" -ForegroundColor DarkYellow
    }
    Write-Host ""
    Write-Host "Pistas: token expirado/invalido (401), sin permiso de escritura (403)," -ForegroundColor DarkGray
    Write-Host "estanque inexistente (404) o payload invalido (422)." -ForegroundColor DarkGray
    exit 1
}
