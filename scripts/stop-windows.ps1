$ErrorActionPreference = "Stop"

$containerName = "pm-mvp-backend"

docker rm -f $containerName 2>$null | Out-Null

