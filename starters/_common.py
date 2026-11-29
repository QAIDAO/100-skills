"""入门轨道的共用小工具：下载并校验公开输入、对照 expected.json 打分。"""

from __future__ import annotations

import hashlib
import json
import math
import os
import ssl
import tempfile
import urllib.error
import urllib.request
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


def fetch_inputs(starter_dir: Path) -> dict[str, Path]:
    """按 <starter>/inputs.json 下载全部公开输入，返回 名字 → 本地路径。"""
    specs = json.loads((starter_dir / "inputs.json").read_text(encoding="utf-8"))
    return {
        s["name"]: fetch(
            s["url"],
            s["sha256"],
            s["name"],
            bytes_range=s.get("bytes_range"),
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
            if bytes_range is None or status == 206:
                return resp.read()
            start, end = bytes_range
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


def fetch(
    url: str,
    sha256: str,
    name: str,
    *,
    bytes_range: Sequence[int] | None = None,
    cache_dir: Path | None = None,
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
    print(f"下载 {url}{range_note}")
    data = _download_bytes(url, bytes_range=parsed_range)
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


def check(results: dict, expected_path: Path, profile: str = "quick") -> bool:
    """逐项对照 expected.json，全部必需指标在容差内才返回 True。

    每项的 profiles 列出它在哪些运行模式下必须出现（缺省为 quick 与 full）。
    当前模式必需的指标缺失、不是有限实数或超差都算失败；其他模式的指标只标为跳过。
    """
    expected = json.loads(expected_path.read_text(encoding="utf-8"))
    ok, checked = True, 0
    print(f"\n对照现有参照（{profile} 模式）：")
    for key, spec in expected["values"].items():
        required = profile in spec.get("profiles", ("quick", "full"))
        got, want, tol = results.get(key), spec["value"], spec["tol"]
        if got is None:
            if required:
                ok = False
                print(f"  ✗ {key}：缺失（{profile} 模式必需）")
            else:
                print(f"  ·  {key}：跳过（{spec.get('note', '其他模式才计算')}）")
            continue
        if isinstance(got, bool) or not isinstance(got, (int, float)) or not math.isfinite(got):
            ok = False
            print(f"  ✗ {key} = {got!r}：不是有限实数")
            continue
        good = abs(got - want) <= tol
        ok &= good
        checked += 1
        mark = "✓" if good else "✗"
        print(f"  {mark} {key} = {got:.10g}（参照 {want:.10g}，容差 {tol:g} {spec.get('unit', '')}）")
    if checked == 0:
        ok = False
    print("\n全部必需指标落在容差内：你已经复现了现有参照。" if ok else "\n有必需指标缺失或超出容差，先检查环境版本和输入哈希。")
    return ok
