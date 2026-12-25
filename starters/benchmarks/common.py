"""Read pinned inputs without extracting archives to disk or executing upstream code."""
import hashlib
import io
import json
from pathlib import Path
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
INPUTS = json.loads((HERE / "inputs.json").read_text(encoding="utf-8"))


def require(valid, message):
    if not valid:
        raise ValueError(message)


def checked_bytes(stream, spec):
    size = spec["bytes"]
    data = stream.read(size + 1)
    require(len(data) == size and hashlib.sha256(data).hexdigest() == spec["sha256"],
            "输入长度或 SHA-256 与 inputs.json 不符，拒绝计算")
    return data


def requires_download(key):
    return any("url" in spec and "extract" not in spec for spec in INPUTS.get(key, {}).values())


def load_inputs(key, folder=None, download=False):
    specs = INPUTS.get(key, {})
    remote = sum("url" in spec for spec in specs.values())
    requested = download or folder is not None
    if requested:
        require(remote, "该题无需下载或外部文件")
    else:
        require(not requires_download(key), "该题需要 --download 或 --input 目录")
    loaded = {}
    for name, spec in specs.items():
        if not requested and "extract" in spec:
            spec = spec["extract"]
            name = Path(spec["path"]).name
        if "path" in spec:
            path = (ROOT / spec["path"]).resolve()
            require(path.is_relative_to(ROOT) and path.name == name, "无效的本地输入路径")
        elif download:
            require(spec["url"].startswith("https://"), "需要 HTTPS 公开下载地址")
            with urlopen(spec["url"], timeout=60) as response:
                loaded[name] = checked_bytes(response, spec)
            continue
        else:
            path = Path(folder)
            if path.is_dir():
                path = path / name
            else:
                require(remote == 1, "该题有多个输入文件，请传入目录")
        with path.open("rb") as stream:
            loaded[name] = checked_bytes(stream, spec)
    return loaded


def file_buffer(inputs):
    require(len(inputs) == 1, "需要恰好一个输入")
    return io.BytesIO(next(iter(inputs.values())))
