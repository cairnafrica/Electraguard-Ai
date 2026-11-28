# Runs the periodic scheduler (hourly snapshots, overdue-case clocks, surge alerts) for the demo.
. "$PSScriptRoot\env.ps1"
New-Item -ItemType Directory -Force $env:PRIVATE_MEDIA_ROOT | Out-Null
Set-Location (Join-Path $env:DEMO_ROOT "backend")
& $env:DEMO_PYTHON manage.py run_scheduler
