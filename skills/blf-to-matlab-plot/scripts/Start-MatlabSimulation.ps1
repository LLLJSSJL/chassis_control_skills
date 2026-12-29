[CmdletBinding()]
param(
    [Parameter(Mandatory)][ValidateSet('2020b','2023b')][string]$Release,
    [Parameter(Mandatory)][string]$EntryScript,
    [Parameter(Mandatory)][string]$LogFile,
    [string]$WorkingDirectory = (Get-Location).Path,
    [string]$MatlabExe,
    [string]$ScratchDirectory,
    [switch]$UseSystemEnvironment
)
$ErrorActionPreference = 'Stop'
if (-not $MatlabExe) {
    $MatlabExe = Join-Path $env:ProgramFiles "MATLAB\R$Release\bin\matlab.exe"
    if (-not (Test-Path -LiteralPath $MatlabExe -PathType Leaf)) {
        throw "MATLAB R$Release was not found in Program Files. Specify -MatlabExe with the path to matlab.exe."
    }
}
$exe = (Get-Item -LiteralPath $MatlabExe).FullName
$entry = (Get-Item -LiteralPath $EntryScript).FullName
if ([IO.Path]::GetExtension($entry) -ne '.m') { throw 'EntryScript must be a reviewed .m script.' }
$wd = (Get-Item -LiteralPath $WorkingDirectory).FullName
$log = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($LogFile)
if (Test-Path -LiteralPath $log) { throw "Log already exists: $log" }
if (-not (Test-Path -LiteralPath (Split-Path -Parent $log) -PathType Container)) {
    throw 'Create the log parent directory before launching.'
}
$info = [System.Diagnostics.ProcessStartInfo]::new()
$info.FileName = $exe
$info.WorkingDirectory = $wd
$info.UseShellExecute = $false
$info.CreateNoWindow = $true
$info.WindowStyle = 'Hidden'
$child = $info.EnvironmentVariables
$child['MS_ENTRY_SCRIPT'] = $entry
if ($UseSystemEnvironment) {
    # Optional fallback for batch startup failures. Only the child is affected.
    $child['PATH'] = [Environment]::GetEnvironmentVariable('Path','Machine') + ';' +
                     [Environment]::GetEnvironmentVariable('Path','User')
    foreach ($key in 'LANG','LC_ALL','LC_CTYPE') { $child.Remove($key) }
}
if ($ScratchDirectory) {
    $scratch = Get-Item -LiteralPath $ScratchDirectory
    if (-not $scratch.PSIsContainer) { throw 'ScratchDirectory must be a directory.' }
    $child['TMP'] = $scratch.FullName
    $child['TEMP'] = $scratch.FullName
}
$batch = "assert(strcmp(version('-release'),'$Release')); disp(version); run(getenv('MS_ENTRY_SCRIPT'))"
$info.Arguments = '-wait -nosplash -sd "' + $wd.TrimEnd('\','/') + '\." -logfile "' + $log + '" -batch "' + $batch + '"'
$p = [System.Diagnostics.Process]::Start($info)
try {
    Write-Output "MATLAB launcher PID $($p.Id). Log $log"
    $p.WaitForExit()
    if ($p.ExitCode -ne 0) {
        if (Test-Path -LiteralPath $log) { Get-Content -LiteralPath $log -Tail 25 }
        throw "MATLAB failed with exit code $($p.ExitCode). Read $log."
    }
    if (Test-Path -LiteralPath $log) { Get-Content -LiteralPath $log -Tail 12 }
} finally {
    $p.Dispose()
}
