"""Build a source distribution from an explicit allowlist; never include user setup or secrets."""
from pathlib import Path
import zipfile

root = Path(__file__).resolve().parents[1]
# Include only the published user guides from docs/.
USER_DOCS = [
    'docs/MANUAL.md',
    'docs/OBSIDIAN.md',
    'docs/PREPARE.md',
    'docs/PUBLIC-SALES.md',
    'docs/README.md',
    'docs/SERVICES.md',
    'docs/START.md',
    'docs/WORLD.md',
    'docs/reference/OPERATIONS.md',
    'docs/reference/RADAR.md',
    'docs/reference/SKILLS.md',
]
files = [
    'README.md',
    'AGENTS.md',
    'CLAUDE.md',
    'AGENT-QUICKSTART.md',
    'LICENSE',
    'THIRD_PARTY_NOTICES.md',
    'outbound.py',
    'wizard.html',
    'setup.example.json',
    'Find.command',
    'Find.bat',
    '시작하기.command',
    '시작하기.bat',
    *USER_DOCS,
]
# Core modular source tree and helper scripts
for folder in ('src', 'scripts'):
    files.extend(
        str(p.relative_to(root)) for p in (root / folder).rglob('*')
        if p.is_file() and '__pycache__' not in p.parts and p.suffix != '.pyc'
    )
# pack/ is a curated skill & preset tree: ship every file (scripts, data, third-party LICENSE files).
files.extend(
    str(p.relative_to(root)) for p in (root / 'pack').rglob('*')
    if p.is_file() and '__pycache__' not in p.parts and p.suffix != '.pyc'
)
for folder in ('agent-skill', 'samples'):
    files.extend(
        str(p.relative_to(root)) for p in (root / folder).rglob('*')
        if p.is_file() and (p.suffix in ('.md', '.json', '.py', '.csv')
                            or (folder == 'samples' and p.suffix == '.html'))
        and 'archive' not in p.parts and 'assets' not in p.parts
        and '.build-v2' not in p.parts and 'output' not in p.parts
    )
target = root / 'dist/hermes-outbound-kit-0.1.zip'
target.parent.mkdir(exist_ok=True)
with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED) as archive:
    for name in sorted(set(files)):
        target_name = 'hermes-outbound-kit/' + name
        if name == 'README.md':
            # The audited text-only bundle links to screenshots on GitHub.
            readme = (root / name).read_text(encoding='utf-8')
            images = 'https://github.com/Wendy-Nam/hermes-outbound-kit/blob/main/docs/images/'
            lines = []
            for line in readme.splitlines(keepends=True):
                if line.startswith('![') and '](docs/images/' in line:
                    line = line[1:].replace('](docs/images/', '](' + images)
                lines.append(line)
            archive.writestr(target_name, ''.join(lines))
        else:
            archive.write(root / name, target_name)
print(target)
