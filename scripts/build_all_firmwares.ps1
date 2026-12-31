$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$cli = "G:\Arduino IDE\resources\app\lib\backend\resources\arduino-cli.exe"
$fqbn = "esp32:esp32:esp32:PartitionScheme=min_spiffs"
$outDir = Join-Path $Root "artifacts\compiled_firmwares"
New-Item -ItemType Directory -Force -Path $outDir | Out-Null

function Build-Variants($sketchDir, $prefix) {
  $cfgPath = Join-Path $sketchDir "config.h"
  $orig = Get-Content $cfgPath -Raw
  $inoName = (Split-Path $sketchDir -Leaf) + ".ino.bin"
  $tmpBuild = Join-Path $env:TEMP ("build_" + $prefix)

  foreach ($v in @(
    @{ ver="1.0.0"; cnt=1; theme=1; blink=1000 },
    @{ ver="2.0.0"; cnt=2; theme=2; blink=500 },
    @{ ver="3.0.0"; cnt=3; theme=3; blink=250 }
  )) {
    Write-Host "`n[$prefix] Compiling v$($v.ver) (UI_THEME=$($v.theme))..." -ForegroundColor Cyan
    $patched = $orig `
      -replace '#define\s+FW_VERSION\s+"[^"]+"', ('#define FW_VERSION          "' + $v.ver + '"') `
      -replace '#define\s+SECURITY_COUNTER\s+\d+', ('#define SECURITY_COUNTER    ' + $v.cnt) `
      -replace '#define\s+UI_THEME\s+\d+', ('#define UI_THEME            ' + $v.theme) `
      -replace '#define\s+BLINK_MS\s+\d+', ('#define BLINK_MS            ' + $v.blink)
    Set-Content -Path $cfgPath -Value $patched -NoNewline
    & $cli compile --fqbn $fqbn --build-path $tmpBuild $sketchDir
    $dest = Join-Path $outDir "${prefix}_v$($v.ver)_ui$($v.theme).bin"
    Copy-Item -Force (Join-Path $tmpBuild $inoName) $dest
    Write-Host "Saved -> $dest" -ForegroundColor Green
  }

  # Restore config.h to v1.0.0 / cnt 1 / theme 1
  $v1 = $orig `
    -replace '#define\s+FW_VERSION\s+"[^"]+"', '#define FW_VERSION          "1.0.0"' `
    -replace '#define\s+SECURITY_COUNTER\s+\d+', '#define SECURITY_COUNTER    1' `
    -replace '#define\s+UI_THEME\s+\d+', '#define UI_THEME            1' `
    -replace '#define\s+BLINK_MS\s+\d+', '#define BLINK_MS            1000'
  Set-Content -Path $cfgPath -Value $v1 -NoNewline
}

Build-Variants (Join-Path $Root "src\esp32_bms_gyro") "BMS_01"
Build-Variants (Join-Path $Root "src\esp32_dash_13") "INV_01"

Write-Host "`nAll 6 firmwares ready in $outDir" -ForegroundColor Yellow
Get-ChildItem $outDir | Select-Object Name, Length
