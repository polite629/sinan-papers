# PyInstaller build for a no-install Windows package (also works on Linux and macOS).
#   pip install -r requirements.txt pyinstaller
#   pyinstaller sinan.spec
# The result is dist/Sinan/ with Sinan.exe (one folder: quicker to start than a single
# file, and less likely to trip antivirus heuristics).
from PyInstaller.utils.hooks import collect_all, collect_submodules

datas = [("static", "static")]
binaries = []
hiddenimports = collect_submodules("uvicorn") + ["server", "connection", "figures", "messages", "exporter"]
# pypdfium2 loads the PDFium library at run time; bring it along explicitly.
for package in ("pypdfium2", "pypdfium2_raw"):
    package_datas, package_binaries, package_imports = collect_all(package)
    datas += package_datas
    binaries += package_binaries
    hiddenimports += package_imports

a = Analysis(["launcher.py"], pathex=["."], binaries=binaries, datas=datas, hiddenimports=hiddenimports,
             excludes=["tkinter", "pytest"], noarchive=False)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="Sinan", console=True)
coll = COLLECT(exe, a.binaries, a.datas, name="Sinan")
