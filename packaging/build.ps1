param(
    [string]$MsiPython = "python3.12"
)

$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot)

$Version = (Get-Content -LiteralPath packaging/VERSION -Raw).Trim()
if ($Version -notmatch '^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$') {
    throw 'Invalid product version'
}
$Parts = $Version.Split('.') | ForEach-Object { [int]$_ }
if ($Parts[0] -gt 255 -or $Parts[1] -gt 255 -or $Parts[2] -gt 65535) {
    throw 'Version exceeds MSI limits'
}
$Version4 = "$Version.0"
$VersionTuple = ($Parts + @(0)) -join ', '
$Msi = "dist\Archetypes-$Version-x64.msi"
$Setup = "dist\Archetypes-Setup-$Version-x64.exe"
New-Item -ItemType Directory -Path build/generated -Force | Out-Null

function Write-ArchetypesTemplate {
    param([string]$Source, [string]$Destination)
    $text = Get-Content -LiteralPath $Source -Raw
    $text = $text.Replace('@VERSION@', $Version).Replace('@VERSION4@', $Version4)
    $text = $text.Replace('@VERSION_TUPLE@', $VersionTuple)
    [IO.File]::WriteAllText([IO.Path]::GetFullPath($Destination), $text, [Text.UTF8Encoding]::new($false))
}

Write-ArchetypesTemplate packaging/app-version.txt build/generated/app-version.txt
Write-ArchetypesTemplate packaging/setup.manifest build/generated/setup.manifest
@"
using System.Reflection;
[assembly: AssemblyVersion("$Version4")]
[assembly: AssemblyFileVersion("$Version4")]
"@ | Set-Content build/generated/Version.cs -Encoding ascii

.venv/Scripts/python -m PyInstaller --noconfirm --clean --icon "$PWD/resources/app.ico" --windowed --version-file "$PWD/build/generated/app-version.txt" --onedir --name Archetypes --specpath build --distpath build/payload --workpath build/work --log-level WARN --add-data "$PWD/resources;resources" --add-data "$PWD/packaging/VERSION;packaging" src/archetypes/desktop.py
if ($LASTEXITCODE) { throw 'PyInstaller failed' }
$base = .venv/Scripts/python -c "import sys; print(sys.base_prefix)"
Copy-Item "$base/LICENSE.txt" build/payload/Archetypes/Python.txt
Copy-Item .venv/Lib/site-packages/psutil-*.dist-info/LICENSE build/payload/Archetypes/psutil.txt
Copy-Item .venv/Lib/site-packages/pyinstaller-*.dist-info/licenses/COPYING.txt build/payload/Archetypes/PyInstaller.txt
Copy-Item .venv/Lib/site-packages/packaging-*.dist-info/licenses/LICENSE.APACHE build/payload/Archetypes/Apache-2.0.txt
Copy-Item -LiteralPath LICENSE -Destination build/payload/Archetypes/LICENSE.txt
Copy-Item licenses/NOTICES.txt build/payload/Archetypes/
Copy-Item licenses/gpl.txt,licenses/lgpl.txt build/payload/Archetypes/
$root = (Resolve-Path build/payload/Archetypes).Path
$files = Get-ChildItem $root -File -Recurse | Sort-Object FullName
$files | ForEach-Object {
    (Get-FileHash -LiteralPath $_.FullName).Hash + '  ' + $_.FullName.Substring($root.Length + 1)
} | Set-Content "$root/files.sha256" -Encoding ascii
& $MsiPython packaging/build_msi.py
if ($LASTEXITCODE) { throw 'MSI build failed' }
$compiler = Join-Path $env:WINDIR 'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
& $compiler /nologo /target:winexe /platform:x64 /optimize+ "/win32manifest:build\generated\setup.manifest" /win32icon:resources\app.ico /reference:System.Windows.Forms.dll /reference:System.Drawing.dll /reference:System.Web.Extensions.dll "/resource:$Msi,installer.msi" /resource:resources\locales\setup-zh-CN.json,setup.zh.json "/out:$Setup" packaging\Setup.cs build\generated\Version.cs
if ($LASTEXITCODE) { throw 'EXE setup build failed' }
$item = Get-Item -LiteralPath $Setup
$hash = (Get-FileHash -LiteralPath $item.FullName -Algorithm SHA256).Hash
"$hash  $($item.Name)" | Set-Content dist/SHA256SUMS.txt -Encoding ascii
