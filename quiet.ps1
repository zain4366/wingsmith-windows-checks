# quiet.ps1 <log name> <command line>: runs the line in src, keeps its output in src\results\ci_logs\<job>\<log name>.log and prints only the exit code,
# the time and the lines that name a stage. The log goes into the encrypted records.
param([Parameter(Mandatory = $true)][string]$Name, [Parameter(Mandatory = $true)][string]$Line)
$ErrorActionPreference = 'Continue'
$src = Join-Path $env:GITHUB_WORKSPACE 'src'; $dir = Join-Path $src "results\ci_logs\$env:WHERE"
New-Item -ItemType Directory -Force -Path $dir | Out-Null
$log = Join-Path $dir "$Name.log"; $sw = [Diagnostics.Stopwatch]::StartNew()
Push-Location $src
& cmd.exe /d /s /c "( $Line ) > $log 2>&1"      # brackets: every part of a && b goes into the log
$code = $LASTEXITCODE
Pop-Location
Get-Content -Encoding UTF8 $log | Where-Object { $_ -match '^\d\d:\d\d:\d\d stage \w+: (exit|skipped)' } | ForEach-Object { Write-Host "  $_" }
Write-Host ("{0}: exit {1}, {2:N0} s" -f $Name, $code, $sw.Elapsed.TotalSeconds)
exit $code
