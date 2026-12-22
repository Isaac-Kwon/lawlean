# SPDX-License-Identifier: Apache-2.0
"""Placement of runs into producer tracks, from `stage_map.json` and the run manifest (stage, model fields).

A run is `in` (exported), `out` (referenced by run id and sha256 only) or `unplaced` (the map cannot decide; reported).
"""
from __future__ import annotations

import fnmatch
import hashlib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

MAP_FILE = Path(__file__).with_name("stage_map.json")
_DIRNAME = re.compile(r"^\d{8}-\d{6}-(?P<stage>.+)-[0-9a-f]{4}$")


@dataclass
class Placement:
    scope: str                    # in | study | out | unplaced | skipped
    producer: str | None = None   # track name (scope in) or study producer (scope study)
    reason: str = ""
    stage: str = ""
    stage_source: str = ""        # manifest | dirname | none
    model: str = ""


@dataclass
class StageMap:
    doc: dict
    _model_rules: list = field(default_factory=list)
    _study_rules: list = field(default_factory=list)
    override_sha256: str | None = None
    _law_rules: list = field(default_factory=list)

    @classmethod
    def load(cls, path: Path | None = None, override: Path | None = None) -> "StageMap":
        """`override`: a JSON file {"stages": {stage: entry}, "runs": {run_id: entry}, "model_rules": [...],
        "study_model_rules": [...]} applied over the map, so a host can fix placements without code changes."""
        doc = json.loads((path or MAP_FILE).read_text(encoding="utf-8"))
        sha = None
        if override:
            raw = override.read_bytes()
            sha = hashlib.sha256(raw).hexdigest()
            ov = json.loads(raw.decode("utf-8"))
            doc["stages"] = {**doc["stages"], **ov.get("stages", {})}
            doc["run_overrides"] = ov.get("runs", {})
            doc["model_rules"] = list(ov.get("model_rules", [])) + doc["model_rules"]
            doc["study_model_rules"] = list(ov.get("study_model_rules", [])) + doc.get("study_model_rules", [])
        m = cls(doc, override_sha256=sha)
        m._model_rules = [(re.compile(r["pattern"]), r["producer"], r["id"]) for r in doc["model_rules"]]
        m._study_rules = [(re.compile(r["pattern"]), r["producer"], r["id"]) for r in doc.get("study_model_rules", [])]
        m._law_rules = [re.compile(p) for p in doc["law_path_rules"]]
        return m

    @property
    def tracks(self) -> list[str]:
        return list(self.doc["tracks"])

    @property
    def split_threshold(self) -> int:
        return int(self.doc["split_threshold_bytes"])

    @property
    def github_limit(self) -> int:
        return int(self.doc["github_limit_bytes"])

    # --- manifest fields
    @staticmethod
    def stage_of(manifest: dict | None, dirname: str) -> tuple[str, str]:
        m = manifest or {}
        for key in ("stage_id", "stage"):
            v = m.get(key)
            if isinstance(v, dict):
                v = v.get("id")
            if isinstance(v, str) and v:
                return v, "manifest"
        d = _DIRNAME.match(dirname)
        return (d.group("stage"), "dirname") if d else ("", "none")

    @staticmethod
    def model_text(manifest: dict | None) -> str:
        mod = (manifest or {}).get("model")
        if not mod:
            return ""
        if isinstance(mod, str):
            return mod
        if isinstance(mod, dict):
            return " ".join(str(mod.get(k, "")) for k in ("backend", "name", "id", "provider")).strip()
        return str(mod)

    def place(self, manifest: dict | None, dirname: str) -> Placement:
        stage, src = self.stage_of(manifest, dirname)
        model = self.model_text(manifest)
        p = Placement("unplaced", stage=stage, stage_source=src, model=model)
        if not stage:
            p.reason = "no stage in manifest or directory name" if manifest else "no manifest and no stage in the directory name"
            return p
        entry = self.doc.get("run_overrides", {}).get(dirname) or self.doc["stages"].get(stage)
        if entry is None:
            p.reason = "stage not in stage_map.json"
            return p
        if entry["scope"] == "out":
            p.scope, p.reason = "out", entry.get("reason", "")
            return p
        scope = entry["scope"]
        rules = (self._study_rules + self._model_rules) if scope == "study" else self._model_rules
        for rx, producer, rid in rules:
            if model and rx.search(model):
                p.scope, p.producer, p.reason = scope, producer, f"model rule {rid}"
                return p
        if entry.get("producer"):
            p.scope, p.producer, p.reason = scope, entry["producer"], f"stage {stage}"
            return p
        p.reason = "stage has no default producer and no model rule matched"
        return p

    # --- files
    def excluded(self, rel: str) -> bool:
        base = rel.rsplit("/", 1)[-1]
        for g in self.doc["exclude_globs"]:
            if fnmatch.fnmatch(rel, g) or fnmatch.fnmatch(base, g):
                return True
            if g.endswith("/**"):
                d = g[:-3].removeprefix("**/")
                if rel.startswith(d + "/") or f"/{d}/" in f"/{rel}":
                    return True
        return False

    @property
    def shared_max_laws(self) -> int:
        """A run that covers more laws than this keeps its run-level files in one `_run` entry instead of listing them under every law."""
        return int(self.doc.get("shared_max_laws", 8))

    def canon(self, key: str, uid_slug: dict[str, str] | None = None) -> str:
        """The one key of a law: the slug when the corpus gives one for the uid (`uid_slug`), else the key itself."""
        return (uid_slug or {}).get(key, key)

    def law_of_path(self, rel: str, uid_slug: dict[str, str] | None = None) -> str | None:
        for rx in self._law_rules:
            m = rx.search(rel)
            if m:
                return self.canon(m.group("law"), uid_slug)
        return None

    def laws_of_params(self, manifest: dict | None, uid_slug: dict[str, str] | None = None) -> list[str]:
        """Laws a run names in its manifest: `params.code(s)` (Korean code names or slugs), any string of the manifest
        (outputs excluded) that is a pinned corpus file of a code (`code_files`) or that a path rule attributes to a law
        (`units_<law>.jsonl` ...), a manifest string that is a law uid (`uid_regex`) and the params `law_uid(s)` / `law_id(s)`; every
        law as its slug when `uid_slug` {law uid: slug} knows the uid (one key per law), else as given."""
        m = manifest or {}
        params = m.get("params") or {}
        slugs = self.doc["code_slugs"]
        vals = []
        for k in ("code", "codes"):
            v = params.get(k)
            vals += [v] if isinstance(v, str) else [x for x in v if isinstance(x, str)] if isinstance(v, list) else []
        uid_rx = re.compile((self.doc.get("unit_id_sniff") or {}).get("uid_regex") or r"L\d{6}")
        found = {self.canon(slugs.get(v, v), uid_slug) for v in vals if isinstance(v, str)}
        for k in ("law_uid", "law_uids", "law_id", "law_ids"):
            v = params.get(k)
            for x in [v] if isinstance(v, str) else v if isinstance(v, list) else []:
                if isinstance(x, str) and uid_rx.fullmatch(x):
                    found.add(self.canon(x, uid_slug))
        files = self.doc.get("code_files", {})
        for s in _strings({k: v for k, v in m.items() if k not in ("outputs",)}):
            s = s.replace("\\", "/")
            if len(s) > 400:
                continue
            for suffix, slug in files.items():
                if s == suffix or s.endswith("/" + suffix):
                    found.add(self.canon(slug, uid_slug))
            law = self.law_of_path(s, uid_slug)
            if law:
                found.add(law)
            elif uid_rx.fullmatch(s):       # a manifest string that is a law uid
                found.add(self.canon(s, uid_slug))
        return sorted(found)

    def laws_of_text(self, data: bytes, uid_slug: dict[str, str] | None = None) -> list[str]:
        """Laws whose unit ids (`L001444.A12...`) are the content of `data`: the one with at least `dominant_share` of
        all ids, else those with at least `min_share` of them (else the commonest), each as its slug when `uid_slug` knows the uid, else as the uid."""
        cfg = self.doc.get("unit_id_sniff")
        if not cfg:
            return []
        if not hasattr(self, "_sniff"):
            self._sniff = re.compile(cfg["regex"].encode("ascii"))
        counts: dict[str, int] = {}
        for hit in self._sniff.findall(data):
            uid = hit.decode("ascii").split(".")[0]
            counts[uid] = counts.get(uid, 0) + 1
        if not counts:
            return []
        total = sum(counts.values())
        ranked = sorted(counts, key=lambda u: (-counts[u], u))
        if counts[ranked[0]] > total * float(cfg.get("dominant_share", 0.5)):
            keep = ranked[:1]
        else:       # references to other laws are noise: keep the laws with a real share, else the commonest
            keep = [u for u in ranked if counts[u] >= total * float(cfg.get("min_share", 0.25))] or ranked[:1]
        return sorted({self.canon(u, uid_slug) for u in keep})


def _strings(o):
    if isinstance(o, str):
        yield o
    elif isinstance(o, dict):
        for v in o.values():
            yield from _strings(v)
    elif isinstance(o, list):
        for v in o:
            yield from _strings(v)
