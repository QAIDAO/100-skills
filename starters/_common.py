"""离线热身的输入与回归检查。联网核源是独立的可选操作。"""

from __future__ import annotations

import hashlib
import http.client
import json
import math
import os
import ssl
import tempfile
import urllib.error
import urllib.request
import zlib
from collections.abc import Sequence
from pathlib import Path

CACHE = Path(__file__).resolve().parent / ".cache"
USER_AGENT = "100-skills-starter/1.0"
SYSTEM_CA_BUNDLES = (
    "/opt/homebrew/etc/openssl@3/cert.pem",
    "/usr/local/etc/openssl@3/cert.pem",
    "/etc/ssl/certs/ca-certificates.crt",
    "/etc/ssl/cert.pem",
)


def problem_file(starter_dir: Path) -> Path:
    files = list((starter_dir.parent.parent / "problems").glob(f"*/{starter_dir.name}/problem.json"))
    if len(files) != 1:
        raise ValueError(f"{starter_dir.name} 应有且只有一份题面，找到 {len(files)} 份")
    return files[0]


def verified_bytes(path: Path, sha256: str) -> bytes:
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != sha256:
        raise ValueError(f"{path.name} 的 SHA-256 与冻结输入不符")
    return data


def question_input(starter_dir: Path, name: str) -> bytes:
    """只读取题面清单中有唯一校验值的本地输入，缺失或受损直接失败。"""
    path = problem_file(starter_dir)
    problem = json.loads(path.read_bytes())
    specs = [s for s in problem["research"]["inputs"] if s["file"] == name]
    if problem["id"] != starter_dir.name or len(specs) != 1 or Path(name).name != name:
        raise ValueError(f"{starter_dir.name} 的输入清单无法核实 {name}")
    return verified_bytes(path.parent / "inputs" / name, specs[0]["sha256"])


def offline_model(starter_dir: Path, name: str) -> dict:
    model = json.loads(question_input(starter_dir, name))
    source, = json.loads((starter_dir / "inputs.json").read_bytes())
    if model["id"] != starter_dir.name or any(
        model["source"][key] != source[key] for key in ("name", "url", "sha256")
    ):
        raise ValueError(f"{name} 与热身题的来源记录不一致")
    return model


def fetch_inputs(starter_dir: Path, *, cache_dir: Path | None = None) -> dict[str, Path]:
    """按 <starter>/inputs.json 下载全部公开输入，返回 名字 → 本地路径。"""
    specs = json.loads((starter_dir / "inputs.json").read_text(encoding="utf-8"))
    names = [s["name"] for s in specs]
    if not names or len(set(names)) != len(names) or any(
        not n or Path(n).name != n or n == ".." for n in names
    ):
        raise ValueError("原始来源清单缺失或文件名无效")
    return {
        s["name"]: fetch(
            s["url"],
            s["sha256"],
            s["name"],
            bytes_range=s.get("bytes_range"),
            mirror=s.get("mirror"),
            cache_dir=cache_dir,
        )
        for s in specs
    }


def _is_cert_verify_error(exc: BaseException) -> bool:
    reason = getattr(exc, "reason", exc)
    return isinstance(reason, ssl.SSLCertVerificationError) or "CERTIFICATE_VERIFY_FAILED" in str(exc)


def _download_bytes(
    url: str,
    bytes_range: tuple[int, int] | None = None,
    timeout: int = 120,
) -> bytes:
    headers = {"User-Agent": USER_AGENT}
    if bytes_range is not None:
        start, end = bytes_range
        headers["Range"] = f"bytes={start}-{end}"
    req = urllib.request.Request(url, headers=headers)

    def _read_from(context: ssl.SSLContext | None) -> bytes:
        with urllib.request.urlopen(req, timeout=timeout, context=context) as resp:
            status = getattr(resp, "status", None) or resp.getcode()
            if bytes_range is None:
                return resp.read()
            start, end = bytes_range
            if status == 206:
                if not resp.headers.get("Content-Range", "").startswith(f"bytes {start}-{end}/"):
                    raise ValueError("服务器返回的文件片段位置不符")
                return resp.read(end - start + 2)
            prefix = resp.read(end + 1)
            return prefix[start : end + 1]

    try:
        return _read_from(None)
    except (urllib.error.URLError, ssl.SSLError) as exc:
        if not _is_cert_verify_error(exc):
            raise
        for cafile in SYSTEM_CA_BUNDLES:
            if not Path(cafile).is_file():
                continue
            ctx = ssl.create_default_context(cafile=cafile)
            ctx.check_hostname = True
            ctx.verify_mode = ssl.CERT_REQUIRED
            try:
                return _read_from(ctx)
            except (urllib.error.URLError, ssl.SSLError) as retry_exc:
                if not _is_cert_verify_error(retry_exc):
                    raise
        raise


def _mirror_bytes(mirror: dict) -> bytes:
    """备份与主源共用最终 SHA-256。ZIP 仅读取已固定的 DEFLATE 数据片段。"""
    if "deflate_range" not in mirror:
        return _download_bytes(mirror["url"])
    start, end = mirror["deflate_range"]
    if not 0 <= start <= end < 100_000_000:
        raise ValueError("压缩片段偏移无效")
    block = _download_bytes(mirror["url"], (start, end))
    if len(block) != end - start + 1 or hashlib.sha256(block).hexdigest() != mirror["compressed_sha256"]:
        raise ValueError(f'{mirror["member"]} 的压缩片段哈希不符')
    return zlib.decompress(block, -zlib.MAX_WBITS)


def fetch(
    url: str,
    sha256: str,
    name: str,
    *,
    bytes_range: Sequence[int] | None = None,
    cache_dir: Path | None = None,
    mirror: dict | None = None,
) -> Path:
    """下载公开输入到 starters/.cache/，校验 SHA-256；已下载且哈希一致时直接复用。

    可选 bytes_range=(start, end)（闭区间字节偏移）优先发送 HTTP Range 请求，
    若服务器忽略 Range 返回 200 则流式截取对应区间，落盘前统一强制校验切片 SHA-256。
    """
    parsed_range: tuple[int, int] | None = None
    if bytes_range is not None:
        if len(bytes_range) != 2:
            raise ValueError(f"bytes_range 必须为长度为 2 的 [start, end]，实际收到：{bytes_range!r}")
        start, end = int(bytes_range[0]), int(bytes_range[1])
        if start < 0 or end < start:
            raise ValueError(f"bytes_range 必须满足 0 <= start <= end，实际收到：[{start}, {end}]")
        parsed_range = (start, end)

    target_dir = CACHE if cache_dir is None else Path(cache_dir)
    path = target_dir / name
    path.parent.mkdir(parents=True, exist_ok=True)
    expected_sha = sha256.lower()

    if path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == expected_sha:
        return path

    range_note = f" (bytes={parsed_range[0]}-{parsed_range[1]})" if parsed_range is not None else ""
    print(f"核对主源 {url}{range_note}", flush=True)
    try:
        data = _download_bytes(url, bytes_range=parsed_range, timeout=20 if mirror else 120)
    except (OSError, http.client.HTTPException) as exc:
        if not mirror:
            raise
        print(f'{name} 主源不可达（{exc}），核对备用来源 {mirror["source"]}', flush=True)
        data = _mirror_bytes(mirror)
    digest = hashlib.sha256(data).hexdigest()
    if digest != expected_sha:
        raise SystemExit(
            f"{name} 的 SHA-256 不符：期望 {expected_sha}，实际 {digest}。上游文件可能变了，请开 issue。"
        )

    fd, tmp_name = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
        os.replace(tmp_path, path)
    except BaseException:
        tmp_path.unlink(missing_ok=True)
        raise
    return path


def _finite(value: object) -> bool:
    # PySCF 的返回值可能是 numpy.float64。保留浮点子类，排除 bool 和超大整数。
    if isinstance(value, bool) or not isinstance(value, (float, int)):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def read_metrics(path: Path) -> dict:
    def unique(pairs: list) -> dict:
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError(f"{path.name} 出现重复字段")
        return result

    data = json.loads(path.read_bytes(), object_pairs_hook=unique)
    if not isinstance(data, dict):
        raise ValueError(f"{path.name} 必须是 JSON 对象")
    return data


def reference_specs(expected_path: Path, profile: str) -> dict:
    """拒绝拼错模式和损坏的参照，防止缺项被当成跳过。"""
    modes = ("quick", "full")
    if profile not in modes:
        raise ValueError(f"未知热身模式 {profile!r}")
    values = read_metrics(expected_path).get("values")
    if not isinstance(values, dict) or not values:
        raise ValueError("热身参照缺少指标")
    for key, spec in values.items():
        if not key or not isinstance(spec, dict) or not all(_finite(spec.get(k)) for k in ("value", "tol")):
            raise ValueError(f"{key} 的参照或容差不是有限数值")
        profiles = spec.get("profiles", list(modes))
        if (spec["tol"] < 0 or not isinstance(profiles, list) or not profiles
                or any(p not in modes for p in profiles) or len(set(profiles)) != len(profiles)):
            raise ValueError(f"{key} 的容差或模式无效")
    if not any(profile in spec.get("profiles", modes) for spec in values.values()):
        raise ValueError(f"{profile} 没有必需指标")
    return values


def metric_errors(results: dict, specs: dict, profile: str) -> dict[str, str]:
    """复核指定模式必需项，额外输出也不得包含非有限值。"""
    errors = {}
    for key, spec in specs.items():
        if profile in spec.get("profiles", ("quick", "full")) and key not in results:
            errors[key] = "缺少必需指标"
    for key, value in results.items():
        if not _finite(value):
            errors[key] = "不是有限实数"
        elif key in specs and abs(value - specs[key]["value"]) > specs[key]["tol"]:
            errors[key] = "超出容差"
    return errors


def check(results: dict, expected_path: Path, profile: str = "quick") -> bool:
    """单题运行时打印历史回归详情。批量入口只报告失败项的名字。"""
    try:
        specs = reference_specs(expected_path, profile)
    except (ValueError, OSError) as exc:
        print(f"热身参照无效：{exc}")
        return False
    if not isinstance(results, dict):
        print("热身结果必须是 JSON 对象")
        return False
    errors = metric_errors(results, specs, profile)
    print(f"\n历史热身回归（{profile}）")
    for key, spec in specs.items():
        if key not in results:
            if key not in errors:
                print(f"  ·  {key}：跳过（{spec.get('note', '其他模式才计算')}）")
            continue
        got, want, tol = results[key], spec["value"], spec["tol"]
        if _finite(got):
            mark = "✗" if key in errors else "✓"
            print(f"  {mark} {key} = {got:.10g}（参照 {want:.10g}，容差 {tol:g} {spec.get('unit', '')}）")
    for key, reason in errors.items():
        print(f"  ✗ {key}：{reason}")
    print("\n热身回归失败，请检查环境、输入与指标。" if errors else "\n历史热身回归通过。当前研究题仍需独立计算和复核。")
    return not errors
