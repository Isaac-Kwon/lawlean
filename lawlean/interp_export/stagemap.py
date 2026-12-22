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

    def law_of_path(self, rel: str) -> str | None:
        for rx in self._law_rules:
            m = rx.search(rel)
            if m:
                return m.group("law")
        return None

    def laws_of_params(self, manifest: dict | None) -> list[str]:
        params = (manifest or {}).get("params") or {}
        slugs = self.doc["code_slugs"]
        vals = []
        for k in ("code", "codes"):
            v = params.get(k)
            vals += [v] if isinstance(v, str) else list(v or [])
        return sorted({slugs.get(v, v) for v in vals if isinstance(v, str)})
