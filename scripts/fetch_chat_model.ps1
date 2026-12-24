param(
    [string]$Destination = ""
)

$ErrorActionPreference = "Stop"
$repo = Split-Path -Parent $PSScriptRoot
if (-not $Destination) {
    $Destination = Join-Path $repo "slm\models\qwen3.5-0.8b-q4_k_m.gguf"
}
$Destination = [IO.Path]::GetFullPath($Destination)
$url = "https://huggingface.co/ayaayaa/chatbot-kesehatan-qwen3.5-0.8b-multiturn/resolve/main/gguf/qwen3.5-0.8b-q4_k_m.gguf?download=true"
# Hugging Face LFS SHA-256 (not the HTTP ETag from a HEAD request).
$expected = "7c495d2225537a77fa2eb76966b869ec5c2c3c968c62e7c49705e77b6fca2d65"

New-Item -ItemType Directory -Force -Path (Split-Path -Parent $Destination) | Out-Null

if (Test-Path -LiteralPath $Destination) {
    $existing = (Get-FileHash -LiteralPath $Destination -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($existing -eq $expected) {
        Write-Host "Model already present and verified: $Destination"
        exit 0
    }
    Write-Host "Existing file has the wrong checksum; downloading a fresh copy."
    Remove-Item -LiteralPath $Destination -Force
}

Write-Host "Downloading the Qwen3.5-0.8B Q4_K_M GGUF (~510 MiB)..."
if (Get-Command curl.exe -ErrorAction SilentlyContinue) {
    & curl.exe -L --fail --retry 3 --output $Destination $url
} else {
    Invoke-WebRequest -Uri $url -OutFile $Destination
}

$actual = (Get-FileHash -LiteralPath $Destination -Algorithm SHA256).Hash.ToLowerInvariant()
if ($actual -ne $expected) {
    Remove-Item -LiteralPath $Destination -Force
    throw "Checksum mismatch. Expected $expected, got $actual."
}
Write-Host "Saved and verified: $Destination"