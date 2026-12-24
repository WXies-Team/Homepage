#!/usr/bin/env python3
"""Build and verify the Homepage WOFF2 glyph subsets.

The generated font files, OFL.txt, subset-chars.txt and subset-manifest.json live
in src/assets/fonts/ and are committed. `npm run build` only consumes those files;
this script is a manual/reproducible generation and verification tool.

Pinned inputs (public static.horatio.cn font files; verified before use):
  400 sha256 95e3633b6a98f764ba3adfb54504a0cd4799328c009adf9081d6c1850f9c4c78
  500 sha256 885f52ca6a25fddde7641eaf9cf6d6fd9e8f1a454f99f77f0f1be1be0c6470a5
  600 sha256 afdd938d93c077809862ac1bb1720f9a9986fe4ed4e2a9df893492cd4b06e1c8
  700 sha256 e1df51edc00bce27b58044e829fb8ec6accc8a5daece475413de90d52818845c

Pinned license source:
  https://raw.githubusercontent.com/notofonts/noto-cjk/main/Sans/LICENSE
  sha256 6a73f9541c2de74158c0e7cf6b0a58ef774f5a780bf191f2d7ec9cc53efe2bf2

Pinned tools:
  fontTools 4.63.0
  Brotli 1.2.0
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / 'dist'
FONT_DIR = ROOT / 'src' / 'assets' / 'fonts'
OFL_FILE = FONT_DIR / 'OFL.txt'
CHARS_FILE = FONT_DIR / 'subset-chars.txt'
MANIFEST_FILE = FONT_DIR / 'subset-manifest.json'

FONTTOOLS_VERSION = '4.63.0'
BROTLI_VERSION = '1.2.0'
LICENSE_BODY_URL = 'https://raw.githubusercontent.com/notofonts/noto-cjk/main/Sans/LICENSE'
LICENSE_BODY_SHA256 = '6a73f9541c2de74158c0e7cf6b0a58ef774f5a780bf191f2d7ec9cc53efe2bf2'
LICENSE_HEADER = (
    "(c) 2014-2021 Adobe (http://www.adobe.com/), with Reserved Font Name 'Source'.\n\n"
)
LICENSE_URL = 'http://scripts.sil.org/OFL'

WEIGHTS = (400, 500, 600, 700)
SUBFAMILY = {400: 'Regular', 500: 'Medium', 600: 'SemiBold', 700: 'Bold'}
INTERNAL_FAMILY = 'WXies Site Sans SC'
POSTSCRIPT = {
    400: 'WXiesSiteSansSC-Regular',
    500: 'WXiesSiteSansSC-Medium',
    600: 'WXiesSiteSansSC-SemiBold',
    700: 'WXiesSiteSansSC-Bold',
}
SOURCE_INFO = {
    400: {
        'file': 'noto-sans-sc-chinese-simplified-400-normal.woff2',
        'url': 'https://static.horatio.cn/resource/fonts/noto-sans-sc-chinese-simplified-400-normal.woff2',
        'sha256': '95e3633b6a98f764ba3adfb54504a0cd4799328c009adf9081d6c1850f9c4c78',
    },
    500: {
        'file': 'noto-sans-sc-chinese-simplified-500-normal.woff2',
        'url': 'https://static.horatio.cn/resource/fonts/noto-sans-sc-chinese-simplified-500-normal.woff2',
        'sha256': '885f52ca6a25fddde7641eaf9cf6d6fd9e8f1a454f99f77f0f1be1be0c6470a5',
    },
    600: {
        'file': 'noto-sans-sc-chinese-simplified-600-normal.woff2',
        'url': 'https://static.horatio.cn/resource/fonts/noto-sans-sc-chinese-simplified-600-normal.woff2',
        'sha256': 'afdd938d93c077809862ac1bb1720f9a9986fe4ed4e2a9df893492cd4b06e1c8',
    },
    700: {
        'file': 'noto-sans-sc-chinese-simplified-700-normal.woff2',
        'url': 'https://static.horatio.cn/resource/fonts/noto-sans-sc-chinese-simplified-700-normal.woff2',
        'sha256': 'e1df51edc00bce27b58044e829fb8ec6accc8a5daece475413de90d52818845c',
    },
}
OUTPUT_NAME = 'wxies-site-sans-sc-{weight}.woff2'
COMMON_PUNCT = '，。、；：？！（）【】《》“”‘’—…·©|｜/'


def urlopen_pinned(url: str, timeout: int):
    request = urllib.request.Request(url, headers={'User-Agent': 'wxies-homepage-font-builder/1.0'})
    return urllib.request.urlopen(request, timeout=timeout)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def check_tools() -> None:
    try:
        import brotli
        import fontTools
    except Exception as exc:  # pragma: no cover - environment guard
        raise SystemExit(f'missing fontTools/Brotli: {exc}; install pinned versions manually')
    ft_version = getattr(fontTools, '__version__', '')
    br_version = getattr(brotli, '__version__', '')
    if ft_version != FONTTOOLS_VERSION or br_version != BROTLI_VERSION:
        raise SystemExit(
            f'pinned tool mismatch: fontTools={ft_version!r} (need {FONTTOOLS_VERSION}), '
            f'brotli={br_version!r} (need {BROTLI_VERSION})'
        )


def extract_dist_chars(dist_dir: Path) -> str:
    index = dist_dir / 'index.html'
    not_found = dist_dir / '404.html'
    astro_dir = dist_dir / '_astro'
    if not index.is_file() or not not_found.is_file() or not astro_dir.is_dir():
        raise SystemExit(f'dist is missing/incomplete at {dist_dir}; run `npm run build` first')
    files = [index, not_found, *sorted(astro_dir.glob('*.css')), *sorted(astro_dir.glob('*.js'))]
    chars = {chr(c) for c in range(0x20, 0x7F)}
    for path in files:
        for ch in path.read_text(encoding='utf-8'):
            if ch not in '\n\r\t' and ord(ch) >= 0x20:
                chars.add(ch)
    chars.update(COMMON_PUNCT)
    return ''.join(sorted(chars, key=ord))


def verify_license_file() -> str:
    if not OFL_FILE.is_file():
        raise SystemExit(f'missing {OFL_FILE}; run `python3 scripts/font_subsets.py build`')
    text = OFL_FILE.read_text(encoding='utf-8')
    if not text.startswith(LICENSE_HEADER):
        raise SystemExit('OFL.txt does not start with the preserved copyright notice')
    body = text[len(LICENSE_HEADER):]
    if sha256_bytes(body.encode('utf-8')) != LICENSE_BODY_SHA256:
        raise SystemExit('OFL.txt license body does not match the pinned official Noto LICENSE')
    return text


def ensure_license(license_body_path: Path | None) -> str:
    if OFL_FILE.is_file():
        return verify_license_file()
    if license_body_path is not None:
        body = license_body_path.read_text(encoding='utf-8')
    else:
        with urlopen_pinned(LICENSE_BODY_URL, 30) as response:
            body = response.read().decode('utf-8')
    if sha256_bytes(body.encode('utf-8')) != LICENSE_BODY_SHA256:
        raise SystemExit('license body hash mismatch; refusing to write OFL.txt')
    FONT_DIR.mkdir(parents=True, exist_ok=True)
    OFL_FILE.write_text(LICENSE_HEADER + body, encoding='utf-8')
    return OFL_FILE.read_text(encoding='utf-8')


def source_font_path(weight: int, source_dir: Path | None, tmp_dir: Path) -> Path:
    info = SOURCE_INFO[weight]
    if source_dir is not None:
        path = source_dir / info['file']
    else:
        path = tmp_dir / info['file']
        with urlopen_pinned(info['url'], 120) as response:
            path.write_bytes(response.read())
    digest = sha256_file(path)
    if digest != info['sha256']:
        raise SystemExit(f'source font hash mismatch for {path}: {digest} != {info["sha256"]}')
    return path


def rewrite_font(tmp_woff2: Path, output: Path, weight: int, license_text: str, source_modified: int) -> None:
    from fontTools.ttLib import TTFont

    tt = TTFont(str(tmp_woff2))
    subfamily = SUBFAMILY[weight]
    full_name = f'{INTERNAL_FAMILY} {subfamily}'
    ps_name = POSTSCRIPT[weight]
    replacements = {
        1: INTERNAL_FAMILY,
        2: subfamily,
        3: f'{ps_name}-subset;1.0',
        4: full_name,
        6: ps_name,
        13: license_text,
        14: LICENSE_URL,
        16: INTERNAL_FAMILY,
        17: subfamily,
        18: full_name,
        21: INTERNAL_FAMILY,
        22: subfamily,
    }
    name_table = tt['name']
    existing_ids = {record.nameID for record in name_table.names}
    for record in name_table.names:
        if record.nameID in replacements:
            if record.platformID != 3 or record.platEncID != 1:
                raise SystemExit(f'unexpected non-UTF16 name record {record.platformID}/{record.platEncID}')
            record.string = replacements[record.nameID].encode('utf-16-be')
    for name_id in (13, 14):
        if name_id not in existing_ids:
            name_table.setName(replacements[name_id], name_id, 3, 1, 0x409)

    for name_id in (1, 2, 3, 4, 6, 16, 17, 18, 21, 22):
        for record in name_table.names:
            if record.nameID != name_id:
                continue
            value = record.toUnicode()
            for forbidden in ('Noto', 'Source', 'Thin'):
                if forbidden in value:
                    raise SystemExit(f'reserved/legacy name remains in nameID {name_id}: {value!r}')

    # Keep generated bytes reproducible: pyftsubset/TTFont otherwise stamps current time.
    tt['head'].modified = source_modified
    tt.recalcTimestamp = False
    tt.flavor = 'woff2'
    tt.save(str(output))


def validate_subset(source_path: Path, subset_path: Path, chars: str, weight: int, license_text: str) -> dict:
    from fontTools.pens.recordingPen import RecordingPen
    from fontTools.ttLib import TTFont

    orig = TTFont(str(source_path))
    sub = TTFont(str(subset_path))
    orig_cmap = orig.getBestCmap() or {}
    sub_cmap = sub.getBestCmap() or {}
    missing = [c for c in chars if ord(c) not in sub_cmap]
    if missing:
        raise SystemExit(f'{subset_path.name}: missing requested chars {missing!r}')

    orig_glyphs = orig.getGlyphSet()
    sub_glyphs = sub.getGlyphSet()
    outlines = 0
    metrics = 0
    for ch in chars:
        og = orig_cmap[ord(ch)]
        sg = sub_cmap[ord(ch)]
        po = RecordingPen()
        ps = RecordingPen()
        orig_glyphs[og].draw(po)
        sub_glyphs[sg].draw(ps)
        if po.value != ps.value:
            outlines += 1
        if orig['hmtx'][og] != sub['hmtx'][sg]:
            metrics += 1
        if 'vmtx' in orig and 'vmtx' in sub and orig['vmtx'].metrics.get(og) != sub['vmtx'].metrics.get(sg):
            metrics += 1
    if outlines or metrics:
        raise SystemExit(f'{subset_path.name}: fidelity mismatch outlines={outlines} metrics={metrics}')

    for tag in ('GSUB', 'GPOS', 'BASE', 'STAT'):
        if tag not in sub:
            raise SystemExit(f'{subset_path.name}: missing layout table {tag}')
    for table, keys in (
        ('OS/2', ('fsType', 'version', 'usWeightClass', 'usWidthClass', 'fsSelection', 'sTypoAscender',
                  'sTypoDescender', 'sTypoLineGap', 'usWinAscent', 'usWinDescent', 'sxHeight', 'sCapHeight')),
        ('head', ('unitsPerEm', 'xMin', 'yMin', 'xMax', 'yMax')),
        ('hhea', ('ascent', 'descent', 'lineGap')),
    ):
        for key in keys:
            if getattr(orig[table], key) != getattr(sub[table], key):
                raise SystemExit(f'{subset_path.name}: {table}.{key} changed')
    if orig['OS/2'].panose.__dict__ != sub['OS/2'].panose.__dict__:
        raise SystemExit(f'{subset_path.name}: panose changed')

    sub_names = {}
    for record in sub['name'].names:
        if record.nameID not in sub_names:
            sub_names[record.nameID] = record.toUnicode()
    if sub_names.get(13) != license_text:
        raise SystemExit(f'{subset_path.name}: nameID 13 does not equal OFL.txt')
    if sub_names.get(14) != LICENSE_URL:
        raise SystemExit(f'{subset_path.name}: nameID 14 mismatch')
    if sub_names.get(0) != "(c) 2014-2021 Adobe (http://www.adobe.com/), with Reserved Font Name 'Source'.":
        raise SystemExit(f'{subset_path.name}: copyright nameID 0 changed')
    if sub_names.get(1) != INTERNAL_FAMILY or sub_names.get(6) != POSTSCRIPT[weight]:
        raise SystemExit(f'{subset_path.name}: independent internal names missing')
    for name_id in (1, 2, 3, 4, 6, 16, 17, 18, 21, 22):
        for value in [r.toUnicode() for r in sub['name'].names if r.nameID == name_id]:
            for forbidden in ('Noto', 'Source', 'Thin'):
                if forbidden in value:
                    raise SystemExit(f'{subset_path.name}: forbidden name {value!r}')

    return {
        'orig_bytes': source_path.stat().st_size,
        'bytes': subset_path.stat().st_size,
        'sha256': sha256_file(subset_path),
        'requested_chars': len(chars),
        'cmap_chars': len(sub_cmap),
        'outline_diffs': 0,
        'metric_diffs': 0,
        'layout_tables': ['GSUB', 'GPOS', 'BASE', 'STAT'],
    }


def build(source_dir: Path | None, license_body: Path | None) -> None:
    check_tools()
    FONT_DIR.mkdir(parents=True, exist_ok=True)
    license_text = ensure_license(license_body)
    chars = extract_dist_chars(DIST)
    CHARS_FILE.write_text(chars, encoding='utf-8')
    outputs = {}

    with tempfile.TemporaryDirectory(prefix='wxies-font-subset-') as td:
        tmp = Path(td)
        chars_path = tmp / 'chars.txt'
        chars_path.write_text(chars, encoding='utf-8')
        for weight in WEIGHTS:
            src_path = source_font_path(weight, source_dir, tmp)
            tmp_subset = tmp / f'subset-{weight}.woff2'
            cmd = [
                sys.executable, '-m', 'fontTools.subset', str(src_path),
                f'--text-file={chars_path}',
                '--flavor=woff2',
                f'--output-file={tmp_subset}',
                '--layout-features=*',
                '--layout-scripts=*',
                '--name-IDs=*',
                '--name-languages=*',
                '--name-legacy',
                '--recommended-glyphs',
                '--notdef-outline',
            ]
            subprocess.run(cmd, check=True)
            out_path = FONT_DIR / OUTPUT_NAME.format(weight=weight)
            from fontTools.ttLib import TTFont
            source_modified = TTFont(str(src_path))['head'].modified
            rewrite_font(tmp_subset, out_path, weight, license_text, source_modified)
            result = validate_subset(src_path, out_path, chars, weight, license_text)
            outputs[str(weight)] = {'file': out_path.name, **result}
            print(f"{weight}: {result['bytes']} bytes sha256={result['sha256']}")

    manifest = {
        'tools': {'fontTools': FONTTOOLS_VERSION, 'brotli': BROTLI_VERSION},
        'license': {
            'official_url': LICENSE_BODY_URL,
            'official_sha256': LICENSE_BODY_SHA256,
            'ofl_file_sha256': sha256_file(OFL_FILE),
        },
        'sources': {
            str(w): {
                'url': SOURCE_INFO[w]['url'],
                'sha256': SOURCE_INFO[w]['sha256'],
            } for w in WEIGHTS
        },
        'chars': {
            'count': len(chars),
            'sha256': sha256_bytes(chars.encode('utf-8')),
            'file': CHARS_FILE.name,
        },
        'outputs': outputs,
    }
    MANIFEST_FILE.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    total_out = sum(v['bytes'] for v in outputs.values())
    total_orig = sum(v['orig_bytes'] for v in outputs.values())
    print(f'chars={len(chars)} orig_bytes={total_orig} subset_bytes={total_out} manifest={MANIFEST_FILE}')


def check() -> None:
    check_tools()
    license_text = verify_license_file()
    if not CHARS_FILE.is_file() or not MANIFEST_FILE.is_file():
        raise SystemExit('missing subset-chars.txt/subset-manifest.json; run `npm run fonts:build`')
    manifest = json.loads(MANIFEST_FILE.read_text(encoding='utf-8'))
    if manifest.get('tools') != {'fontTools': FONTTOOLS_VERSION, 'brotli': BROTLI_VERSION}:
        raise SystemExit(f'manifest tools mismatch: {manifest.get("tools")!r}')
    if manifest['license']['official_sha256'] != LICENSE_BODY_SHA256:
        raise SystemExit('manifest official license hash mismatch')
    if manifest['license']['ofl_file_sha256'] != sha256_file(OFL_FILE):
        raise SystemExit('OFL.txt hash mismatch')
    chars = CHARS_FILE.read_text(encoding='utf-8')
    if sha256_bytes(chars.encode('utf-8')) != manifest['chars']['sha256']:
        raise SystemExit('subset-chars.txt hash mismatch')
    dist_chars = extract_dist_chars(DIST)
    if dist_chars != chars:
        raise SystemExit('current dist text differs from subset-chars.txt; run `npm run fonts:build`')

    from fontTools.ttLib import TTFont
    for weight in WEIGHTS:
        expected = manifest['outputs'][str(weight)]
        path = FONT_DIR / expected['file']
        if not path.is_file():
            raise SystemExit(f'missing {path}')
        if path.stat().st_size != expected['bytes'] or sha256_file(path) != expected['sha256']:
            raise SystemExit(f'{path.name}: size/hash differs from manifest')
        tt = TTFont(str(path))
        cmap = tt.getBestCmap() or {}
        missing = [c for c in chars if ord(c) not in cmap]
        if missing:
            raise SystemExit(f'{path.name}: missing rendered characters {missing!r}')
        names = {r.nameID: r.toUnicode() for r in tt['name'].names}
        if names.get(1) != INTERNAL_FAMILY or names.get(6) != POSTSCRIPT[weight]:
            raise SystemExit(f'{path.name}: internal names mismatch')
        if names.get(13) != license_text:
            raise SystemExit(f'{path.name}: nameID 13 differs from OFL.txt')
        if names.get(14) != LICENSE_URL:
            raise SystemExit(f'{path.name}: nameID 14 mismatch')
        for table in ('GSUB', 'GPOS', 'BASE', 'STAT'):
            if table not in tt:
                raise SystemExit(f'{path.name}: missing {table}')
    total = sum(int(manifest['outputs'][str(w)]['bytes']) for w in WEIGHTS)
    print(f'OK fonts=4 chars={len(chars)} bytes={total} manifest_tools={manifest["tools"]}')


def main() -> None:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest='cmd', required=True)
    b = sub.add_parser('build')
    b.add_argument('--source-dir', type=Path, default=None,
                   help='local directory containing the four pinned original WOFF2 files; otherwise download')
    b.add_argument('--license-body', type=Path, default=None,
                   help='official Noto Sans LICENSE body used only when OFL.txt is missing')
    sub.add_parser('check')
    args = parser.parse_args()
    if args.cmd == 'build':
        build(args.source_dir, args.license_body)
    elif args.cmd == 'check':
        check()


if __name__ == '__main__':
    main()
