"""Sign the assembled Sceneit macOS bundle with a maintainer's Developer ID."""
import argparse
from pathlib import Path
import subprocess

# Thin Mach-O and universal binaries, in both byte orders.
MACH_O = {bytes.fromhex(value) for value in (
    'cffaedfe', 'feedfacf', 'cefaedfe', 'feedface',
    'cafebabe', 'bebafeca', 'cafebabf', 'bfbafeca',
)}


def signing_targets(app):
    app = app.resolve(strict=True)
    launcher = app / 'Contents/MacOS/Sceneit'
    framework = app / 'Contents/Resources/server/_internal/Python.framework'
    python = (framework / 'Python').resolve(strict=True)
    if not launcher.is_file():
        raise ValueError('Expected the Sceneit application bundle')

    # Sign bundle entry points by signing their containing framework or app last.
    for path in sorted(app.rglob('*')):
        if path.is_symlink() or not path.is_file() or path in (launcher, python):
            continue
        with path.open('rb') as stream:
            if stream.read(4) in MACH_O:
                yield path
    yield framework
    yield app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('app', type=Path, help='a disposable copy of Sceneit.app')
    parser.add_argument('identity', help='Developer ID Application identity name or SHA-1')
    args = parser.parse_args()
    app = args.app
    for target in signing_targets(app):
        subprocess.run(['codesign', '--force', '--sign', args.identity, '--options',
                        'runtime', '--timestamp', str(target)], check=True)
    subprocess.run(['codesign', '--verify', '--deep', '--strict', str(app)], check=True)


if __name__ == '__main__':
    main()
