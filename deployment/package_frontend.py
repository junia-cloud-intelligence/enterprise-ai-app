"""Package only the public UI and proxy, without .env or backend code."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from sys import argv
ROOT = Path(__file__).resolve().parents[1]
output = Path(argv[1]) if len(argv) > 1 else ROOT / 'frontend-release.zip'
with ZipFile(output, 'w', compression=ZIP_DEFLATED) as z:
    for name in ('server.js', 'package.json'):
        z.write(ROOT/'deployment'/'frontend'/name, name)
    for name in ('index.html', 'app.js', 'style.css'):
        z.write(ROOT/'frontend'/name, 'frontend/'+name)
print(f'Created {output}')
