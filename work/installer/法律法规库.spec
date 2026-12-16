from pathlib import Path
root = Path(SPECPATH)
a = Analysis([str(root/'app'/'desktop_entry.py')], pathex=[str(root/'app')], binaries=[], datas=[], hiddenimports=[], hookspath=[], hooksconfig={}, runtime_hooks=[], excludes=['tkinter','numpy','pandas','matplotlib','scipy','PIL','IPython','pytest','setuptools','pip'], noarchive=False)
pyz = PYZ(a.pure)
backend = EXE(pyz,a.scripts,[],exclude_binaries=True,name='law-mcp',debug=False,bootloader_ignore_signals=False,strip=False,upx=False,console=True,icon=str(root/'app-icon.ico'))
desktop = EXE(pyz,a.scripts,[],exclude_binaries=True,name='law-library',debug=False,bootloader_ignore_signals=False,strip=False,upx=False,console=False,icon=str(root/'app-icon.ico'))
coll = COLLECT(backend,desktop,a.binaries,a.datas,strip=False,upx=False,name='NationalLaws')
