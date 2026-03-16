$ErrorActionPreference = "Stop"

$imageName = "pm-mvp-backend"
$containerName = "pm-mvp-backend"

# Load .env from project root if present (does not override existing env vars)
$envFile = Join-Path $PSScriptRoot ".." ".env"
if (Test-Path $envFile) {
  Get-Content $envFile | ForEach-Object {
    if ($_ -match '^\s*([^#][^=]+)=(.*)$') {
      $key = $Matches[1].Trim()
      $val = $Matches[2].Trim()
      if (-not [System.Environment]::GetEnvironmentVariable($key)) {
        [System.Environment]::SetEnvironmentVariable($key, $val, "Process")
      }
    }
  }
}

$apiKey = if ($env:OPENROUTER_API_KEY) { $env:OPENROUTER_API_KEY } else { "" }

docker build -t $imageName --build-arg "OPENROUTER_API_KEY=$apiKey" .
docker rm -f $containerName 2>$null | Out-Null
docker run --name $containerName -p 8000:8000 -e "OPENROUTER_API_KEY=$apiKey" $imageName

