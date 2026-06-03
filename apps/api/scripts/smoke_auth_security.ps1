param(
  [string]$BaseUrl = "http://localhost:8000"
)

$ErrorActionPreference = "Stop"

function Assert-Status {
  param(
    [string]$Path,
    [hashtable]$Headers = @{},
    [int]$ExpectedStatus = 401
  )

  try {
    Invoke-RestMethod -Method Get -Uri "$BaseUrl$Path" -Headers $Headers | Out-Null
    throw "Expected $ExpectedStatus for $Path but request succeeded"
  } catch {
    $status = $_.Exception.Response.StatusCode.value__
    if ($status -ne $ExpectedStatus) {
      throw "Expected $ExpectedStatus for $Path but got $status"
    }
    Write-Host "OK $Path returned $status"
  }
}

Write-Host "Auth security smoke against $BaseUrl"
Assert-Status -Path "/auth/me"
Assert-Status -Path "/auth/me" -Headers @{ Authorization = "Bearer invalid.token" }
Assert-Status -Path "/auth/me" -Headers @{ Authorization = "Bearer dev-token-dev-admin" }
Assert-Status -Path "/ponds"
Assert-Status -Path "/ponds" -Headers @{ Authorization = "Bearer invalid.token" }
Assert-Status -Path "/ponds" -Headers @{ Authorization = "Bearer dev-token-dev-admin" }
Write-Host "Auth security smoke passed"
