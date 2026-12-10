# Development

The Windows app uses PySide6. The **Archetypes** Start menu shortcut opens the windowed `Archetypes.exe` directly. The graphical installer is a C# Windows Forms executable with an embedded per-user Windows Installer package. The setup EXE extracts its payload to a temporary directory and calls Windows Installer for upgrade and uninstall registration.

| Directory | Contents |
| --- | --- |
| `src/archetypes/` | Desktop windows, online model catalog, hardware checks and local model service |
| `resources/` | App icon and translated strings used by the app and its installer |
| `packaging/` | Version source, installer source and build scripts |
| `tools/` | Installed file verification |
| `docs/` | User guides, screenshots and distribution notes |
| `licenses/` | Third-party notices bundled with the app |
| `.github/workflows/` | Windows build and artifact verification |

## Run from source

Use Windows x64 and Python 3.13. In PowerShell, open the repository root and run:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\pythonw.exe src/archetypes/desktop.py
```

The source checkout keeps its default data in `Downloads/`. Installed builds use `%LOCALAPPDATA%\Archetypes\Data`. On first launch, Archetypes imports previous settings and uses the old data directory when present. Existing databases and earlier chat backups remain readable. English strings live in the source; the Simplified Chinese catalog is in `resources/locales/`.

## Version and runtime inputs

`packaging/VERSION` is the only manually maintained product version. The build generates the PyInstaller version file, setup manifest and C# assembly version from it. A tag named `vX.Y.Z` must match that file. Do not change the MSI upgrade code or the existing component GUID namespace when changing the version.

New Ollama runtime downloads are pinned to `v0.40.21` and its SHA-256 in `src/archetypes/engine.py`. Existing runtimes are reused without an automatic upgrade. When changing either value, repeat deployment, reply, cancellation, deletion and process-cleanup checks with the new runtime.

## Build a Windows installer

Use the x64 .NET Framework compiler supplied with Windows. Make Windows x64 Python 3.12 available as `python3.12.exe` for the MSI packaging step, or pass its full path through `-MsiPython`.

```powershell
.\.venv\Scripts\python.exe -m pip install pyinstaller==6.22.3 pyinstaller-hooks-contrib==2026.10
.\packaging\build.ps1
```

The build reads `packaging/VERSION` and writes the setup EXE, an intermediate MSI and `SHA256SUMS.txt` to `dist/`. Generated version files are placed in `build/generated/`. Upload only the exact setup EXE named by that version and its checksum file; `dist/` may contain older releases.

## Verify

Compile Python and validate translations without writing bytecode:

```powershell
@'
from pathlib import Path
import json
import string

for path in [*Path('src/archetypes').glob('*.py'), Path('packaging/build_msi.py')]:
    compile(path.read_bytes(), str(path), 'exec')

catalog = json.loads(Path('resources/locales/zh-CN.json').read_bytes())
def fields(text):
    return sorted(name for _, name, _, _ in string.Formatter().parse(text) if name is not None)
for source, translated in catalog.items():
    assert fields(source) == fields(translated), source
print('Compile and translations OK')
'@ | .\.venv\Scripts\python.exe -B -
```

After a build, verify the packaged payload and file versions:

```powershell
.\tools\verify_install.ps1 -InstallDirectory "$PWD\build\payload\Archetypes"
```

After installation or upgrade, run the same script without `-InstallDirectory`, or pass the selected installation path. The setup program accepts `--quiet --install-dir "D:\Applications\Archetypes"`.

Tagged builds publish an unsigned Windows release. Set `packaging/VERSION` and add matching `packaging/release-notes/vX.Y.Z.md`. Update the bilingual README and the installer examples in `docs/windows-download.md`. The app reads the same VERSION file in source and packaged builds.

The workflow verifies file versions and hashes. Record installation or runtime checks when performed. See [third-party notices](distribution.md) for component sources and [optional signing](signing.md) for signed builds.

The 1.x series starts with v1.0.0 as the fallback build. v1.1.0 adds update notices and catalog diagnostics. Within this series, add a minor version for user-facing features and a patch version for compatible fixes. Git tags preserve the source history of the 0.x previews.
