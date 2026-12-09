# Development

The Windows app uses PySide6. The **Archetypes** Start menu shortcut opens the windowed `Archetypes.exe` directly. The graphical installer is a C# Windows Forms executable with an embedded per-user Windows Installer package. The user downloads one EXE. It extracts its payload to a temporary directory and calls Windows Installer for upgrade and uninstall registration.

| Directory | Contents |
| --- | --- |
| `src/archetypes/` | Desktop windows, online model catalog, hardware checks and local model service |
| `resources/` | App icon and translated strings used by the app and its installer |
| `packaging/` | Windows installer source and build scripts |
| `tests/` | Chat history and backup regression tests |
| `tools/` | Installed file verification |
| `docs/` | User guides, screenshots and distribution notes |
| `licenses/` | Third-party notice bundled with the app |

## Run from source

Use Windows x64 and Python 3.13. In PowerShell, open the repository root and run the following commands.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\pythonw.exe src/archetypes/desktop.py
```

The source checkout keeps its default data in `Downloads/`. Installed builds use `%LOCALAPPDATA%\Archetypes\Data`. On first launch, Archetypes imports the previous settings and uses the old data directory when present. Existing databases and earlier chat backups remain readable. The English strings live in the source. The Simplified Chinese catalog is in `resources/locales/`.

## Build a Windows installer

Use the x64 .NET Framework compiler supplied with Windows. Make Windows x64 Python 3.12 available as `python3.12.exe` for the MSI packaging step. The GPL and LGPL texts included in the package are stored in licenses/.

```powershell
.\.venv\Scripts\python.exe -m pip install pyinstaller==6.22.3 pyinstaller-hooks-contrib==2026.10
.\packaging\build.ps1
```

The build writes the user-facing installer and SHA-256 checksum to `dist/`. The MSI in that folder is an intermediate payload.

## Verify

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
.\tools\verify_install.ps1
```

Run the second command after installation or upgrade. It verifies the installed file hashes. For an end-to-end deployment test, run the installed application with `--test-deploy` and then `--test-offline`. These tests use a separate data folder and real model inference. Check the logs in `%LOCALAPPDATA%\Archetypes-Acceptance`.

The setup program accepts an absolute local path through its folder selector or the unattended option `--quiet --install-dir "D:\Applications\Archetypes"`. The Windows Installer registration records the selected location.
