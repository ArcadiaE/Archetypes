$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
.venv/Scripts/python -m PyInstaller --noconfirm --clean --windowed --onedir --name LocalAI --specpath build --distpath build/payload --workpath build/work --log-level WARN app.pyw
if ($LASTEXITCODE) { throw 'PyInstaller failed' }
$base = .venv/Scripts/python -c "import sys; print(sys.base_prefix)"
Copy-Item "$base/LICENSE.txt" build/payload/LocalAI/Python.txt
Copy-Item .venv/Lib/site-packages/psutil-*.dist-info/LICENSE build/payload/LocalAI/psutil.txt
Copy-Item .venv/Lib/site-packages/pyinstaller-*.dist-info/licenses/COPYING.txt build/payload/LocalAI/PyInstaller.txt
Copy-Item .venv/Lib/site-packages/packaging-*.dist-info/licenses/LICENSE.APACHE build/payload/LocalAI/Apache-2.0.txt
Copy-Item NOTICES.txt build/payload/LocalAI/
foreach ($license in 'gpl','lgpl') {
    Invoke-WebRequest "https://www.gnu.org/licenses/$license-3.0.txt" -OutFile "build/payload/LocalAI/$license.txt"
}
$root = (Resolve-Path build/payload/LocalAI).Path
$files = Get-ChildItem $root -File -Recurse | Sort-Object FullName
$files | ForEach-Object {
    (Get-FileHash -LiteralPath $_.FullName).Hash + '  ' + $_.FullName.Substring($root.Length + 1)
} | Set-Content "$root/files.sha256" -Encoding ascii
python3.12 build_msi.py
if ($LASTEXITCODE) { throw 'MSI build failed' }
Get-ChildItem dist/*.msi | ForEach-Object {
    (Get-FileHash -LiteralPath $_.FullName).Hash + '  ' + $_.Name
} | Set-Content dist/SHA256SUMS.txt -Encoding ascii
