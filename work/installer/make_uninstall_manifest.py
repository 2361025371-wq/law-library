from pathlib import Path
import zipfile
root=Path(__file__).resolve().parent
with zipfile.ZipFile(root/'payload.zip') as zipped:
    names=[e.filename for e in zipped.infolist() if not e.is_dir()]
names += [p.relative_to(root/'dist'/'NationalLaws').as_posix() for p in (root/'dist'/'NationalLaws').rglob('*') if p.is_file()]
def quoted(name):
    return name.replace('$','$$').replace('/', '\\')
directories=set()
lines=[]
for name in names:
    lines.append('Delete "$INSTDIR\\'+quoted(name)+'"')
    directories.update(str(p).replace('\\','/') for p in Path(name).parents if str(p)!='.')
for directory in sorted(directories,key=lambda d:len(d.split('/')),reverse=True):
    lines.append('RMDir "$INSTDIR\\'+quoted(directory)+'"')
(root/'uninstall-files.nsh').write_text('\n'.join(lines)+'\n',encoding='utf-8-sig')
print(f'Generated {len(names)} explicit uninstall file paths')
