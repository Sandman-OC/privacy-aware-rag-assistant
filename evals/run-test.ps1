param(
    [ValidateSet('test', 'view')][string]$Action = 'test',
    # An Ollama model you already have. Left out, the script lists yours and asks.
    [string]$Model,
    # Ask every question this many times, to see whether the answers hold steady.
    [int]$Repeat = 1
)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$projectDir = Split-Path $PSScriptRoot

# Set before anything starts Promptfoo: its usage data is on unless this is present.
$env:PROMPTFOO_DISABLE_TELEMETRY = '1'
$env:PROMPTFOO_DISABLE_UPDATE = '1'
$env:PROMPTFOO_DISABLE_SHARING = 'true'
$env:PROMPTFOO_DISABLE_REMOTE_GENERATION = 'true'
$env:PROMPTFOO_CONFIG_DIR = Join-Path $PSScriptRoot '.promptfoo'
$env:PROMPTFOO_LOG_DIR = Join-Path $PSScriptRoot '.promptfoo\logs'
$env:HF_HUB_DISABLE_TELEMETRY = '1'
$env:HF_HUB_DISABLE_SYMLINKS_WARNING = '1'
$env:PYTHONUTF8 = '1'

function Invoke-Step([string]$What, [scriptblock]$Command) {
    & $Command
    if ($LASTEXITCODE -ne 0) { throw "$What failed." }
}

function Block-Internet {
    # With usage data off, Promptfoo still reports that it is off, with a random ID and system details.
    # Nothing listens on this proxy port, so every request that leaves this computer fails.
    $env:HTTP_PROXY = $env:HTTPS_PROXY = $env:ALL_PROXY = 'http://127.0.0.1:9'
    $env:NO_PROXY = '127.0.0.1,localhost'
    $env:HF_HUB_OFFLINE = '1'
}

$python = Join-Path $projectDir '.venv\Scripts\python.exe'
if ($Action -eq 'test' -and -not (Test-Path $python)) {
    throw "No .venv folder in $projectDir. Create it with step 2 of 'Run the project' in the main README, then run this again."
}

$promptfoo = Join-Path $PSScriptRoot 'node_modules\.bin\promptfoo.cmd'
if (-not (Test-Path $promptfoo)) {
    Write-Host 'First run: installing Promptfoo in this folder...'
    Invoke-Step 'Installing Promptfoo' { npm ci --ignore-scripts --no-audit --no-fund }
}

if ($Action -eq 'view') {
    Block-Internet
    & $promptfoo view --yes
    exit $LASTEXITCODE
}

$ollama = 'http://127.0.0.1:11434'
try { $installed = (Invoke-RestMethod "$ollama/api/tags").models }
catch { throw 'Ollama did not answer. Open it, then run this again.' }
if (-not $Model) {
    Write-Host 'Your Ollama models:'
    $installed | ForEach-Object { Write-Host "  $($_.name)" }
    $Model = Read-Host 'Model to test'
}
if ($Model -notmatch ':') { $Model += ':latest' }
$file = $installed | Where-Object name -eq $Model
if (-not $file) { throw "Ollama does not have $Model. Run 'ollama list' to see the names you can use." }

$loaded = (Invoke-RestMethod "$ollama/api/ps").models | Where-Object name -eq $Model
if (-not $loaded) {
    # Below this, Ollama can crash with "CUDA error: shared object initialization failed": Windows takes back
    # page file space every few seconds, so the room can vanish during the 20 seconds the model takes to load.
    # Measured with a 17 GB model on 32 GB of memory: 8 GB free crashed often, 16 GB free loaded every time.
    $needGB = [math]::Max(1, [math]::Ceiling($file.size / 1GB - 2))
    $freeGB = [math]::Floor((Get-CimInstance Win32_OperatingSystem).FreeVirtualMemory / 1MB)
    if ($freeGB -lt $needGB) {
        $biggest = Get-Process | Sort-Object PagedMemorySize64 -Descending | Select-Object -First 1
        Write-Host "Not started: $Model needs about $needGB GB of free memory and Windows has $freeGB GB."
        Write-Host ("The biggest user is {0} with {1:N0} GB." -f $biggest.Name, ($biggest.PagedMemorySize64 / 1GB))
        Write-Host 'Close it or choose a smaller model, then run this again.'
        exit 1
    }
}

$env:ASSISTANT_MODEL = $Model
$env:PROMPTFOO_PYTHON = $python

Write-Host 'Reading the documents...'
Push-Location $projectDir
try {
    # A separate index, so an index you built from your own documents is neither tested nor replaced.
    Invoke-Step 'Building the search index' { & $python build_index.py --index-dir evals/.index }
    # Fetches the second search model while the internet is still allowed.
    Invoke-Step 'Loading the search models' { & $python -c "from pathlib import Path; from rag_assistant.semantic import Retriever; Retriever(Path('evals/.index'))" }
} finally { Pop-Location }

Write-Host "Loading $Model..."
# The assistant gives up after 120 seconds, and loading a large model from disk can take longer.
$body = @{ model = $Model; messages = @(); stream = $false } | ConvertTo-Json
Invoke-RestMethod "$ollama/api/chat" -Method Post -ContentType 'application/json' -Body $body -TimeoutSec 900 | Out-Null

New-Item -ItemType Directory -Force results | Out-Null
Block-Internet
$name = Get-Date -Format 'yyyy-MM-dd-HHmmss'
try {
    & $promptfoo eval --no-cache --no-share --max-concurrency 1 --repeat $Repeat -o "results/$name.html" "results/$name.json"
    $code = $LASTEXITCODE
} finally {
    # Ollama would otherwise keep the model in memory for five minutes.
    ollama stop $Model
}
# 100 means the test ran and some answers failed, which is a result, not an error.
if ($code -notin 0, 100) { throw 'Promptfoo stopped with an error.' }
Write-Host "Saved evals\results\$name.html"
exit 0
