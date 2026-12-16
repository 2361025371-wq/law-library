"""Build independent code and optional dataset archives using an allowlist."""
import argparse
from pathlib import Path
import zipfile
from settings import BASE,VERSION

def package(destination,include_data=False,include_sources=False):
    destination=Path(destination).resolve();destination.mkdir(parents=True,exist_ok=True)
    code=destination/f'national-laws-mcp-{VERSION}-code.zip'
    files=[p for p in BASE.iterdir() if p.is_file() and (p.suffix in ('.py','.cmd','.ps1','.md') or p.name in ('config.json','requirements.txt','requirements-sdk.txt','docker-compose.yml','Dockerfile','.dockerignore','.gitignore','.env.example','metadata_overrides.json'))]
    for folder in ('web','docs','tests','deploy'):
        files.extend(p for p in (BASE/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix!='.pyc')
    with zipfile.ZipFile(code,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as archive:
        for path in sorted(files):archive.write(path,Path('law-search')/path.relative_to(BASE))
    result=[str(code)]
    if include_data or include_sources:
        from storage import DATA,CONFIG
        datazip=destination/f'national-laws-dataset-{VERSION}.zip'
        with zipfile.ZipFile(datazip,'w',zipfile.ZIP_DEFLATED,compresslevel=1) as archive:
            if include_data:
                for name in ('laws.sqlite3','data-manifest.json'):
                    path=DATA/name
                    if path.exists():archive.write(path,Path('law-search/data')/name)
            if include_sources:
                source=Path(CONFIG['source_root'])
                for path in source.rglob('*'):
                    if path.is_file():archive.write(path,Path('law-search/sources')/path.relative_to(source))
        result.append(str(datazip))
    return result

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',default=str(BASE/'dist'))
    parser.add_argument('--include-data',action='store_true');parser.add_argument('--include-sources',action='store_true')
    args=parser.parse_args()
    print('\n'.join(package(args.output,args.include_data,args.include_sources)))
