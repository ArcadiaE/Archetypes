$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot)
.venv/Scripts/python -m PyInstaller --noconfirm --clean --icon "$PWD/resources/app.ico" --windowed --version-file "$PWD/packaging/app-version.txt" --onedir --name Archetypes --specpath build --distpath build/payload --workpath build/work --log-level WARN --add-data "$PWD/resources;resources" src/archetypes/desktop.py
if ($LASTEXITCODE) { throw 'PyInstaller failed' }
$base = .venv/Scripts/python -c "import sys; print(sys.base_prefix)"
Copy-Item "$base/LICENSE.txt" build/payload/Archetypes/Python.txt
Copy-Item .venv/Lib/site-packages/psutil-*.dist-info/LICENSE build/payload/Archetypes/psutil.txt
Copy-Item .venv/Lib/site-packages/pyinstaller-*.dist-info/licenses/COPYING.txt build/payload/Archetypes/PyInstaller.txt
Copy-Item .venv/Lib/site-packages/packaging-*.dist-info/licenses/LICENSE.APACHE build/payload/Archetypes/Apache-2.0.txt
Copy-Item licenses/NOTICES.txt build/payload/Archetypes/
Copy-Item licenses/gpl.txt,licenses/lgpl.txt build/payload/Archetypes/
$root = (Resolve-Path build/payload/Archetypes).Path
$files = Get-ChildItem $root -File -Recurse | Sort-Object FullName
$files | ForEach-Object {
    (Get-FileHash -LiteralPath $_.FullName).Hash + '  ' + $_.FullName.Substring($root.Length + 1)
} | Set-Content "$root/files.sha256" -Encoding ascii
python3.12 packaging/build_msi.py
if ($LASTEXITCODE) { throw 'MSI build failed' }
$compiler = Join-Path $env:WINDIR 'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
& $compiler /nologo /target:winexe /platform:x64 /optimize+ /win32manifest:packaging\setup.manifest /win32icon:resources\app.ico /reference:System.Windows.Forms.dll /reference:System.Drawing.dll /reference:System.Web.Extensions.dll /resource:dist\Archetypes-0.3.2-x64.msi,installer.msi /resource:resources\locales\setup-zh-CN.json,setup.zh.json /out:dist\Archetypes-Setup-0.3.2-x64.exe packaging\Setup.cs
if ($LASTEXITCODE) { throw 'EXE setup build failed' }
Get-Item dist/Archetypes-Setup-0.3.2-x64.exe | ForEach-Object {
    (Get-FileHash -LiteralPath $_.FullName).Hash + '  ' + $_.Name
} | Set-Content dist/SHA256SUMS.txt -Encoding ascii
