# smoke_api.ps1
# Smoke test for AquaGuardian API.

$ErrorActionPreference = "Stop"

$BaseUrl = $env:API_BASE_URL
if ([string]::IsNullOrWhiteSpace($BaseUrl)) {
    $BaseUrl = "https://aquaguardian-api-cz91.onrender.com"
}
$BaseUrl = $BaseUrl.TrimEnd("/")

$script:PassCount = 0
$script:FailCount = 0
$script:Token = $null

function Ok {
    param([string]$Label)
    Write-Host "  OK   $Label" -ForegroundColor Green
    $script:PassCount = $script:PassCount + 1
}

function Fail {
    param(
        [string]$Label,
        [string]$Reason
    )
    Write-Host "  FAIL $Label - $Reason" -ForegroundColor Red
    $script:FailCount = $script:FailCount + 1
}

function Get-ErrorMessage {
    param($Err)

    try {
        if ($Err.Exception.Response -and $Err.Exception.Response.StatusCode) {
            $code = [int]$Err.Exception.Response.StatusCode
            return "HTTP $code"
        }
    }
    catch {
        return $Err.Exception.Message
    }

    return $Err.Exception.Message
}

function Invoke-ApiGet {
    param(
        [string]$Label,
        [string]$Path,
        [hashtable]$Headers = $null
    )

    try {
        if ($Headers) {
            $response = Invoke-RestMethod -Method Get -Uri "$BaseUrl$Path" -Headers $Headers
        }
        else {
            $response = Invoke-RestMethod -Method Get -Uri "$BaseUrl$Path"
        }

        Ok $Label
        return $response
    }
    catch {
        Fail $Label (Get-ErrorMessage $_)
        return $null
    }
}

function Invoke-ApiPost {
    param(
        [string]$Label,
        [string]$Path,
        [string]$Body,
        [hashtable]$Headers = $null
    )

    try {
        if ($Headers) {
            $response = Invoke-RestMethod -Method Post -Uri "$BaseUrl$Path" -Headers $Headers -ContentType "application/json" -Body $Body
        }
        else {
            $response = Invoke-RestMethod -Method Post -Uri "$BaseUrl$Path" -ContentType "application/json" -Body $Body
        }

        Ok $Label
        return $response
    }
    catch {
        Fail $Label (Get-ErrorMessage $_)
        return $null
    }
}

Write-Host ""
Write-Host "=== AquaGuardian API Smoke Test ===" -ForegroundColor Cyan
Write-Host "Target: $BaseUrl"
Write-Host ""

Write-Host "Public endpoints:" -ForegroundColor Yellow

Invoke-ApiGet "GET /health" "/health" | Out-Null
Invoke-ApiGet "GET /ready" "/ready" | Out-Null
Invoke-ApiGet "GET /version" "/version" | Out-Null
Invoke-ApiGet "GET /ml/status" "/ml/status" | Out-Null
Invoke-ApiGet "GET /metrics/simple" "/metrics/simple" | Out-Null

Write-Host ""
Write-Host "Authentication:" -ForegroundColor Yellow

$loginBody = '{"email":"admin@aquaguardian.com","password":"aquaguardian123"}'
$login = Invoke-ApiPost "POST /auth/login admin" "/auth/login" $loginBody

if ($login -and $login.auth -and $login.auth.access_token) {
    $script:Token = $login.auth.access_token

    $prefixLength = [Math]::Min(12, $script:Token.Length)
    $maskedToken = $script:Token.Substring(0, $prefixLength) + "..."
    Write-Host "  INFO Token received: $maskedToken" -ForegroundColor DarkGray

    $headers = @{
        Authorization = "Bearer $script:Token"
    }

    Invoke-ApiGet "GET /auth/me" "/auth/me" $headers | Out-Null
    Invoke-ApiGet "GET /ponds" "/ponds" $headers | Out-Null
    Invoke-ApiGet "GET /alerts" "/alerts" $headers | Out-Null
}
else {
    Fail "Auth-dependent checks" "Login did not return access_token"
}

Write-Host ""

if ($script:FailCount -eq 0) {
    Write-Host "=== Results: $script:PassCount passed, 0 failed ===" -ForegroundColor Green
    exit 0
}
else {
    Write-Host "=== Results: $script:PassCount passed, $script:FailCount failed ===" -ForegroundColor Red
    exit 1
}
