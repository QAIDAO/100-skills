"""Produce the numerical views used in the offline pack. Do not execute author code."""
from io import BytesIO
import json
import re
from zipfile import ZipFile

import numpy as np
from scipy.sparse import load_npz

from common import require


def project(key, name, data):
    if key == "B04":
        array = np.load(BytesIO(data), allow_pickle=False)
        if array.ndim == 2:
            return {"one": array.tolist()}
        from pyscf import ao2mo
        compressed = ao2mo.restore(8, array, 20)
        require(np.max(abs(ao2mo.restore(1, compressed, 20)-array)) < 1e-12, "积分八重对称性失败")
        return {"s8": compressed.tolist()}
    if key == "B10":
        terms = []
        for cell in json.loads(data)["cells"]:
            for record in cell.get("outputs", []):
                text = "".join(record.get("text", record.get("data", {}).get("text/plain", [])))
                terms.extend(re.findall(r"(?m)^([+-]?)\s*([0-9.]+)\s*\*\s*([IZ]{9})\s*$", text))
        return {"terms": [[int(p.replace("I", "0").replace("Z", "1"), 2), float(s+v)]
                          for s, v, p in terms]}
    if key == "B11":
        array = load_npz(BytesIO(data)).toarray()
        if name.endswith("_A.npz"):
            require(array.shape == (24, 24), "邻接矩阵维度错误")
            return {"edges": np.argwhere(np.triu(array, 1)).tolist()}
        require(array.shape == (50_000, 24), "样本维度错误")
        return {"test_masks": (np.not_equal(array[10_000:], 0).astype(int) @ (1 << np.arange(24))).tolist()}
    if key == "B20":
        # Only this exact checked byte block can enter. No pickle deserialisation.
        require(data[142:147] == b"B\x88\x9d\x00\x00", "Q71 数据段位置错误")
        q = np.frombuffer(data, dtype="<f8", count=71**2, offset=147)
        return {"nonzero": [[int(i), float(q[i])] for i in np.flatnonzero(q)]}
    if key == "C13":
        model = json.loads(data)
        return {"times": [[[[r["machine"], r["processing"]] for r in op] for op in job]
                          for job in model["jobs"]], "machines": model["machines"]}
    if key == "F17":
        with ZipFile(BytesIO(data)) as archive:
            def integrals(filename):
                path, = [f for f in archive.namelist() if f.endswith("/data/" + filename)]
                for line in archive.read(path).decode("ascii").splitlines():
                    *indices, value = line.split()
                    yield tuple(int(i) - 1 for i in indices), float(value)
            h, g = np.zeros((6, 6)), np.zeros((6, 6, 6, 6))
            for (i, j), v in integrals("1el_ints"):
                h[i, j] = h[j, i] = v
            for (i, j, k, l), v in integrals("2el_ints"):
                for a, b in ((i, j), (j, i)):
                    for c, d in ((k, l), (l, k)):
                        g[a, b, c, d] = g[c, d, a, b] = v
        return {"one": h.tolist(), "two": g.tolist()}
    raise ValueError("此题不使用数值摘录")


def values(key, inputs):
    out = {}
    for name, data in inputs.items():
        if name == "input.json":
            continue
        if name.startswith(key+"-") and name.endswith(".json"):
            view = json.loads(data)
            require(view["problem"] == key, "数值摘录与题号不符")
            part = view["arrays"]
        else:
            part = project(key, name, data)
        require(not out.keys() & part.keys(), "重复的数值表")
        out.update(part)
    return out


def q71(inputs):
    q = np.zeros(71*71)
    for i, v in values("B20", inputs)["nonzero"]:
        q[i] = v
    require(np.isfinite(q).all(), "非有限系数")
    return q.reshape(71, 71)
