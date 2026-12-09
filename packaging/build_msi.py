"""Build a per-user MSI with Windows Python 3.12 x64."""
import msilib as m
from msilib import schema, sequence
from pathlib import Path
import re
import uuid

version = Path(__file__).with_name("VERSION").read_text(encoding="ascii").strip()
if not re.fullmatch(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)", version):
    raise RuntimeError("Invalid product version")
parts = [int(part) for part in version.split(".")]
if parts[0] > 255 or parts[1] > 255 or parts[2] > 65535:
    raise RuntimeError("Version exceeds MSI limits")
product = "Archetypes"
output = Path("dist")
payload = Path("build/payload/Archetypes").resolve()
namespace = uuid.UUID("273498e3-02ea-44c3-b794-62dd074db72b")


def guid(name):
    return "{" + str(uuid.uuid5(namespace,name)).upper() + "}"


if not m.AMD64 or not (payload/"Archetypes.exe").is_file():
    raise RuntimeError("Expected a Windows x64 build")
output.mkdir(exist_ok=True)
upgrade = guid("upgrade")
db = m.init_database(str(output/f"{product}-{version}-x64.msi"),schema,
                     product,guid(version),version,"ArcadiaE")
info = db.GetSummaryInformation(1)
info.SetProperty(m.PID_WORDCOUNT,10)
info.Persist()
order = {"LaunchConditions":300,"RemoveExistingProducts":1501}
for rows in (sequence.InstallUISequence,sequence.InstallExecuteSequence):
    rows[:] = [(a,c,order.get(a,n)) for a,c,n in rows if n>0]
m.add_tables(db,sequence)
m.add_data(db,"CustomAction",[("RememberDirectory",51,"ARPINSTALLLOCATION","[INSTALLDIR]")])
m.add_data(db,"InstallExecuteSequence",[("RememberDirectory",None,1100)])
# All files belong to this private application directory. Copy them even if
# costing saw the same DLL in the old product before its removal.
m.add_data(db,"Property",[("UpgradeCode",upgrade),("REINSTALLMODE","amus"),
                          ("SecureCustomProperties","OLDER;NEWER;INSTALLDIR")])
m.add_data(db,"Upgrade",[(upgrade,None,version,None,0,None,"OLDER"),
                         (upgrade,version,None,None,2,None,"NEWER")])
m.add_data(db,"LaunchCondition",[("Installed OR NOT NEWER","A newer version is installed.")])
cab = m.CAB("payload.cab")
m.Feature(db,"Main",product,None,1).set_current()
root = m.Directory(db,cab,None,str(payload),"TARGETDIR","SourceDir")
local = m.Directory(db,cab,root,".","LocalAppDataFolder",".")
programs = m.Directory(db,cab,local,".","Programs","Programs")
app = m.Directory(db,cab,programs,".","INSTALLDIR",product)
m.Directory(db,cab,root,".","ProgramMenuFolder",".")


def collect(directory,path):
    for child in sorted(path.iterdir()):
        if (child.is_symlink() or child.is_junction() or child.name.lower() in
                {"downloads","ollamamodels","ollamahome",".env","settings.ini"}
                or child.suffix.lower() in {".db",".gguf",".archetypes",".modisle",".localai",".part",".safetensors",".log"}
                or ".sqlite" in child.name.lower()):
            raise ValueError(child)
        rel = child.relative_to(payload).as_posix()
        ident = "F"+uuid.uuid5(namespace,rel).hex
        if child.is_dir():
            collect(m.Directory(db,cab,directory,child.name,ident,child.name),child)
        else:
            directory.start_component(ident,flags=0,keyfile=child.name,uuid=guid("ModIsle/" + rel))
            directory.add_file(child.name)
            if rel == "Archetypes.exe":
                m.add_data(db,"Shortcut",[("Start","ProgramMenuFolder",product,ident,
                    "[INSTALLDIR]Archetypes.exe",None,None,None,None,None,1,"INSTALLDIR")])


collect(app,payload)
cab.commit(db)
print(version,guid(version),cab.index)
