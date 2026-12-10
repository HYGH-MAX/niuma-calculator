# 重新打包成单文件 exe（需要 Python 3 + pyinstaller + pywebview + pystray）
# 用法：在本目录执行  .\build.ps1
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

Copy-Item "牛马计算器.html" "app_ui.html" -Force

# 有赞助码图片就注入到构建产物（源码里只留占位符，不进仓库）
if (Test-Path "assets\sponsor.png") { py inject_qr.py "app_ui.html" "assets\sponsor.png" }

py -m PyInstaller --noconfirm --clean --onefile --windowed `
  --name "牛马计算器" `
  --icon "assets\app.ico" `
  --add-data "app_ui.html;ui" `
  --add-data "assets\app.ico;ui" `
  --collect-all webview `
  --collect-all pythonnet `
  --collect-all pystray `
  --hidden-import webview.platforms.edgechromium `
  --hidden-import pystray._win32 `
  --hidden-import six `
  --hidden-import PIL.Image `
  --hidden-import PIL.ImageDraw `
  --hidden-import PIL.ImageFont `
  app.py

Write-Output "产物：$PSScriptRoot\dist\牛马计算器.exe"
