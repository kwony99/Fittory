"""Pinned REHAB24-6 downloads; kept separate from locally collected clips."""
import hashlib
import json
import ssl
import time
import urllib.request
import io
import re
import struct
import zipfile
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import certifi

RECORD = '13305826'
API = f'https://zenodo.org/api/records/{RECORD}'
FILES = {
    'Segmentation.csv': ('90b8fbd7445dd050bf27b17126c78fbe', 53290),
    'Segmentation.txt': ('5f2a5b886c6f794f03e1a8f642738c86', 1729),
    'videos.zip': ('ed183a245a1b171638e422f7a288e5a8', 2651613914),
}


def urlopen(url, **kwargs):
    return urllib.request.urlopen(url, context=ssl.create_default_context(cafile=certifi.where()),
                                  timeout=60, **kwargs)


def file_hash(path, algorithm='sha256'):
    h = hashlib.new(algorithm)
    with Path(path).open('rb') as f:
        for block in iter(lambda: f.read(4*1024*1024), b''):
            h.update(block)
    return h.hexdigest()


def byte_range(url, start, end):
    req = urllib.request.Request(url, headers={'Range': f'bytes={start}-{end}'})
    for attempt in range(3):
        try:
            with urlopen(req) as response:
                expected = f'bytes {start}-{end}/'
                if response.status != 206 or not response.headers.get('Content-Range', '').startswith(expected):
                    raise ValueError('Server does not honor exact byte range')
                value = response.read(end-start+2)
                if len(value) != end-start+1: raise OSError('Truncated range')
                return value
        except (OSError, TimeoutError):
            if attempt == 2: raise
            time.sleep(2)


def unpack_member(header, compressed, info):
    if len(header) != 30 or header[:4] != b'PK\x03\x04':
        raise ValueError('Invalid ZIP local header')
    values = struct.unpack('<4s5H3I2H', header)
    if values[2] & 1 or values[3] != info.compress_type:
        raise ValueError('Encrypted/inconsistent ZIP entry')
    if info.file_size > 200_000_000 or info.compress_size > 200_000_000:
        raise ValueError('Unexpectedly large ZIP member')
    if info.compress_type == zipfile.ZIP_DEFLATED:
        decoder = zlib.decompressobj(-15)
        data = decoder.decompress(compressed, info.file_size+1)
        if not decoder.eof or decoder.unconsumed_tail or decoder.unused_data:
            raise ValueError('Invalid compressed member')
    elif info.compress_type == zipfile.ZIP_STORED:
        data = compressed
    else:
        raise ValueError('Unsupported ZIP compression')
    if len(data) != info.file_size or zlib.crc32(data) & 0xffffffff != info.CRC:
        raise ValueError('ZIP member size/CRC mismatch')
    return data


def download_squat_videos(root, url):
    size = FILES['videos.zip'][1]
    tail_start = size-131072
    tail = byte_range(url, tail_start, size-1)
    with zipfile.ZipFile(io.BytesIO(tail)) as archive:
        members = [i for i in archive.infolist() if re.fullmatch(r'Ex6/PM_\d+-Camera(?:17|18)-30fps(?:-transposed)?\.mp4', i.filename)]
    if not members: raise ValueError('No squat videos in archive')
    folder = root/'squat_videos'
    folder.mkdir(exist_ok=True)
    print(f'Selective download: {len(members)} squat videos, {sum(i.compress_size for i in members)/1e6:.1f} MB', flush=True)
    def fetch(info):
        target = folder/Path(info.filename).name
        if target.exists():
            with target.open('rb') as f:
                crc = 0
                for block in iter(lambda: f.read(1024*1024), b''): crc = zlib.crc32(block, crc)
            if target.stat().st_size != info.file_size or crc & 0xffffffff != info.CRC:
                raise ValueError(f'Existing member CRC mismatch: {target}')
        else:
            start = info.header_offset+tail_start
            header = byte_range(url, start, start+29)
            values = struct.unpack('<4s5H3I2H', header)
            data_start = start+30+values[-2]+values[-1]
            data = byte_range(url, data_start, data_start+info.compress_size-1)
            decoded = unpack_member(header, data, info)
            temp = target.with_suffix('.mp4.part')
            temp.write_bytes(decoded); temp.replace(target)
        print(f'Verified squat video: {target.name}', flush=True)
        return {'archive_member': info.filename, 'path': target.name, 'bytes': info.file_size,
                'zip_crc32': f'{info.CRC:08x}', 'sha256': file_hash(target)}
    with ThreadPoolExecutor(max_workers=4) as pool:
        files = list(pool.map(fetch, members))
    manifest = {'record': RECORD, 'source_url': url, 'selection': 'Ex6 only; both cameras',
                'archive_expected_md5': FILES['videos.zip'][0], 'full_archive_md5_verified': False,
                'verification': 'HTTPS central directory + per-member ZIP CRC32; SHA256 recorded locally',
                'central_tail_sha256': hashlib.sha256(tail).hexdigest(), 'files': files}
    (root/'video_manifest.json').write_text(json.dumps(manifest, indent=2))


def download(root, full_archive=False):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    with urlopen(API) as response:
        record = json.load(response)
    listed = {f['key']: f for f in record['files']}
    for name, (md5, size) in FILES.items():
        item = listed[name]
        if item['checksum'] != 'md5:'+md5 or item['size'] != size:
            raise ValueError(f'Published {name} changed; review source version before use')
    (root/'zenodo_record.json').write_text(json.dumps(record, ensure_ascii=False, indent=2))
    (root/'SOURCE.txt').write_text(
        'REHAB24-6, DOI 10.5281/zenodo.13305826, version v1 (2024-08-28).\n'
        'Creators: Andrej Cernek, Jan Sedmidubsky, Petra Budikova and collaborators.\n'
        'Original record: https://zenodo.org/records/13305826\n'
        'Record API license: CC-BY-NC-4.0. Description restricts use to academic / non-profit non-commercial research.\n'
        'Cite: Cernek, Sedmidubsky, Budikova. REHAB24-6: Physical Therapy Dataset for Analyzing Pose Estimation Methods. SISAP 2024.\n'
        'Original files retained; local MediaPipe extraction and quality models are derived research artifacts.\n')
    for name, (md5, size) in FILES.items():
        if name == 'videos.zip' and not full_archive:
            download_squat_videos(root, listed[name]['links']['self'])
            continue
        target = root/name
        if target.exists():
            if target.stat().st_size != size or file_hash(target, 'md5') != md5:
                raise ValueError(f'Existing file failed checksum: {target}')
            print(f'Verified existing {name}', flush=True)
            continue
        partial = root/(name+'.part')
        for attempt in range(3):
            try:
                offset = partial.stat().st_size if partial.exists() else 0
                if offset > size:
                    raise ValueError('Partial file larger than published file')
                if offset < size:
                    request = urllib.request.Request(listed[name]['links']['self'],
                        headers={'Range': f'bytes={offset}-'} if offset else {})
                    with urlopen(request) as response:
                        resumed = offset > 0 and response.status == 206
                        if response.status == 206 and not response.headers.get('Content-Range', '').startswith(f'bytes {offset}-'):
                            raise ValueError('Invalid download range')
                        if not resumed: offset = 0
                        with partial.open('ab' if resumed else 'wb') as dst:
                            last = 0.
                            for block in iter(lambda: response.read(1024*1024), b''):
                                dst.write(block); offset += len(block)
                                if offset > size: raise ValueError('Download exceeds published size')
                                if time.monotonic()-last > 20:
                                    print(f'{name}: {offset/1e6:.1f}/{size/1e6:.1f} MB', flush=True)
                                    last = time.monotonic()
                if partial.stat().st_size != size or file_hash(partial, 'md5') != md5:
                    raise ValueError(f'Checksum/size mismatch: {partial}; retained for inspection')
                partial.replace(target)
                print(f'Verified {name}', flush=True)
                break
            except (OSError, TimeoutError) as exc:
                if attempt == 2: raise
                print(f'Download retry {attempt+1}: {exc}', flush=True)
                time.sleep(2)
    return root


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', default='data_external/rehab24_6/raw')
    parser.add_argument('--full-archive', action='store_true')
    args = parser.parse_args()
    download(args.root, args.full_archive)
