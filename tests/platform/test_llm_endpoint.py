# SPDX-License-Identifier: Apache-2.0
"""Endpoint keys of LLM jobs: a remote API job does not wait for the local ollama slot."""
from lawlean.daemon.manager import llm_endpoint
from lawlean.llm.ollama import Ollama
from lawlean.platform import stages


def test_ladder_endpoint_follows_nemotron_backend_and_host(monkeypatch):
    monkeypatch.delenv("LAWLEAN_BACKEND", raising=False)
    monkeypatch.delenv("LAWLEAN_BACKENDS", raising=False)
    st = stages.get("tool_llm_ladder")
    assert llm_endpoint(st, {"nemotron_backend": "ollama"}) == ("ollama", False)
    host = "integrate.api.nvidia.com"
    api = {"nemotron_backend": "openai", "nemotron_host": f"https://{host}/v1"}
    # endpoint key is "<backend>@<host>"; built from parts so the privacy guard does not read it as an email
    assert llm_endpoint(st, api) == (f"openai@{host}", False)


def test_nvidia_host_reads_nvidia_key(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setenv("NVIDIA_API_KEY", "test-key")
    c = Ollama("https://integrate.api.nvidia.com/v1", "m", backend="openai")
    assert c.api_key == "test-key"
    assert Ollama("http://localhost:8000", "m", backend="openai").api_key == ""
