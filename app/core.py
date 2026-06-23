from __future__ import annotations

import struct
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


NPK_MAGIC = b"NeoplePack_Bill\x00"
IMG_MAGIC = b"Neople Img File\x00"
NPK_INDEX_ENTRY_SIZE = 264
NPK_HASH_SIZE = 32
MAX_ENTRY_NAME_BYTES = 255


@dataclass(frozen=True)
class NpkEntryInfo:
    name: str
    offset: int
    size: int


@dataclass(frozen=True)
class OperationResult:
    output_path: Path
    entry_count: int
    bytes_written: int


def _npk_xor_key() -> bytes:
    prefix = b"puchikon@neople dungeon and fighter "
    key = bytearray(256)
    key[: len(prefix)] = prefix
    marker = b"DNF"
    for index in range(len(prefix), 255):
        key[index] = marker[index % 3]
    return bytes(key)


_XOR_KEY = _npk_xor_key()


def _xor_name(raw_name: bytes) -> bytes:
    if len(raw_name) != 256:
        raise ValueError("NPK entry name buffer must be exactly 256 bytes")
    return bytes(byte ^ _XOR_KEY[index] for index, byte in enumerate(raw_name))


def _header_hash(header: bytes) -> bytes:
    import hashlib

    return hashlib.sha256(header[: len(header) // 17 * 17]).digest()


def _encode_entry_name(name: str) -> bytes:
    normalized = name.replace("\\", "/").strip("/")
    try:
        encoded = normalized.encode("euc-kr")
    except UnicodeEncodeError:
        encoded = normalized.encode("gbk", errors="replace")
    if len(encoded) > MAX_ENTRY_NAME_BYTES:
        raise ValueError(f"NPK entry name is too long: {name}")
    return encoded


def _decode_entry_name(raw: bytes) -> str:
    text = raw.split(b"\x00", 1)[0]
    for encoding in ("euc-kr", "cp949", "utf-8", "latin-1"):
        try:
            return text.decode(encoding)
        except UnicodeDecodeError:
            continue
    return text.decode("latin-1", errors="replace")


def _coerce_path(path: Path | str) -> Path:
    return Path(path)


def default_hidden_output_path(source_path: Path | str, output_root: Path | str) -> Path:
    source = _coerce_path(source_path)
    root = _coerce_path(output_root)
    return root / f"%{source.name}"


def build_minimal_transparent_img() -> bytes:
    images_size = 36
    header = bytearray()
    header += IMG_MAGIC
    header += struct.pack("<i", images_size)
    header += struct.pack("<i", 0)  # keep
    header += struct.pack("<i", 2)  # version
    header += struct.pack("<i", 1)  # frame count
    header += struct.pack("<i", 0x0E)  # ARGB1555
    header += struct.pack("<i", 0x05)  # no compression
    header += struct.pack("<i", 1)  # w
    header += struct.pack("<i", 1)  # h
    header += struct.pack("<i", 2)  # data size
    header += struct.pack("<i", 0)  # x
    header += struct.pack("<i", 0)  # y
    header += struct.pack("<i", 1)  # mw
    header += struct.pack("<i", 1)  # mh
    header += b"\x00\x00"  # transparent black in ARGB1555
    return bytes(header)


def create_same_name_transparent_npk(
    source_path: Path | str,
    output_path: Path | str,
    overwrite: bool = True,
) -> OperationResult:
    source = _coerce_path(source_path)
    output = _coerce_path(output_path)
    if source.resolve() == output.resolve():
        raise ValueError("Source NPK and output NPK must be different paths")
    entries = read_npk_entries(source)
    img_data = build_minimal_transparent_img()
    return write_npk_with_entries(
        output,
        ((entry.name, img_data) for entry in entries),
        overwrite=overwrite,
    )


def read_npk_entries(path: Path | str) -> list[NpkEntryInfo]:
    data = _coerce_path(path).read_bytes()
    if len(data) < 20 + NPK_HASH_SIZE or data[:16] != NPK_MAGIC:
        raise ValueError(f"Invalid NPK file: {path}")
    count = struct.unpack_from("<i", data, 16)[0]
    if count < 0 or count > 65535:
        raise ValueError(f"Invalid NPK entry count: {count}")
    header_size = 20 + count * NPK_INDEX_ENTRY_SIZE
    if len(data) < header_size + NPK_HASH_SIZE:
        raise ValueError(f"Truncated NPK index: {path}")

    expected_hash = _header_hash(data[:header_size])
    actual_hash = data[header_size : header_size + NPK_HASH_SIZE]
    if actual_hash != expected_hash:
        raise ValueError(f"Invalid NPK header hash: {path}")

    entries: list[NpkEntryInfo] = []
    for index in range(count):
        pos = 20 + index * NPK_INDEX_ENTRY_SIZE
        offset, size = struct.unpack_from("<ii", data, pos)
        name = _decode_entry_name(_xor_name(data[pos + 8 : pos + 264]))
        entries.append(NpkEntryInfo(name=name, offset=offset, size=size))
    return entries


def write_npk_with_entries(
    output_path: Path | str,
    entries: Iterable[tuple[str, bytes]],
    overwrite: bool = False,
) -> OperationResult:
    output = _coerce_path(output_path)
    if output.exists() and not overwrite:
        raise FileExistsError(output)
    items = list(entries)
    if len(items) > 65535:
        raise ValueError("Too many NPK entries")

    header_size = 20 + len(items) * NPK_INDEX_ENTRY_SIZE
    data_offset = header_size + NPK_HASH_SIZE
    header = bytearray()
    header += NPK_MAGIC
    header += struct.pack("<i", len(items))

    current_offset = data_offset
    payload = bytearray()
    for name, data in items:
        if not data:
            raise ValueError(f"NPK entry data cannot be empty: {name}")
        name_buf = bytearray(256)
        encoded_name = _encode_entry_name(name)
        name_buf[: len(encoded_name)] = encoded_name
        header += struct.pack("<ii", current_offset, len(data))
        header += _xor_name(bytes(name_buf))
        payload += data
        current_offset += len(data)

    output.parent.mkdir(parents=True, exist_ok=True)
    package = bytes(header) + _header_hash(bytes(header)) + bytes(payload)
    output.write_bytes(package)
    return OperationResult(output, len(items), len(package))
