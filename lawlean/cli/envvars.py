# SPDX-License-Identifier: Apache-2.0
"""Every environment variable that lawlean reads, as data: the ``env`` list of ``lawlean-cli schema --json`` and the
``lawlean-cli env`` table.

One entry per variable::

    name          the variable
    summary       what it does (English)             summary_ko        the same in Korean
    type          string | path | integer | number | boolean | json | enum
    allowed       the values of an enum (else null)
    default       the value used when the variable is unset, or null
    when_unset    what happens then (English)        when_unset_ko     the same in Korean
    secret        true for keys: no value, no default is ever shown or written to the docs
    scope         user (a person sets it on purpose) | system (the OS or terminal sets it, lawlean only reads it) |
                  internal (set by lawlean for the processes it starts) | dev (read only by tests and dev tools)
    commands      ids of the commands that read it ("group.command"); empty for entry points that are no command

``readers`` resolves a selector list against the schema: ``*`` every command, ``class:llm`` commands that call a model,
``secrets`` commands that declare the variable as a secret, a glob such as ``lean.*``, or a command id.
The test ``tests/cli/test_env.py`` scans the code for environment reads and fails when a name is missing here.
"""
from __future__ import annotations

import fnmatch
import os
from dataclasses import dataclass, field, replace

LLM = ("class:llm", "group:llm")


@dataclass(frozen=True)
class Env:
    name: str
    summary: str
    summary_ko: str
    type: str = "string"
    default: str | None = None
    when_unset: str = ""
    when_unset_ko: str = ""
    allowed: tuple = ()
    secret: bool = False
    scope: str = "user"
    select: tuple = ()

    def doc(self, readers: list[str]) -> dict:
        return {"name": self.name, "summary": self.summary, "summary_ko": self.summary_ko, "type": self.type,
                "allowed": list(self.allowed) or None, "default": None if self.secret else self.default,
                "when_unset": self.when_unset, "when_unset_ko": self.when_unset_ko, "secret": self.secret,
                "scope": self.scope, "commands": readers}


def E(name, summary, summary_ko, when_unset, when_unset_ko, *, type="string", default=None, allowed=(), secret=False,
      scope="user", select=("*",)) -> Env:
    return Env(name, summary, summary_ko, type, default, when_unset, when_unset_ko, tuple(allowed), secret, scope,
               tuple(select))


ENV: list[Env] = [
    # ---- where things are
    E("LAWLEAN_WORKSPACE", "Workspace directory (the folder that holds data/, out/ and the repositories).",
      "작업 공간 디렉터리 (data/, out/과 저장소들이 있는 폴더).",
      "The first directory from the current one upwards that holds data/legalize-kr.",
      "현재 위치에서 위로 올라가며 처음 만나는, data/legalize-kr이 있는 디렉터리를 씁니다.", type="path"),
    E("LAWLEAN_OUT", "Directory for run outputs.", "실행 산출물을 두는 디렉터리.",
      "<workspace>/out is used (or the path in lawlean.toml).", "<작업 공간>/out을 씁니다 (또는 lawlean.toml의 경로).",
      type="path"),
    E("LAWLEAN_DATA", "Directory that holds the corpora (legalize-kr, admrule-kr, ordinance-kr).",
      "말뭉치(legalize-kr, admrule-kr, ordinance-kr)가 있는 디렉터리.",
      "<workspace>/data is used (or the path in lawlean.toml).", "<작업 공간>/data를 씁니다 (또는 lawlean.toml의 경로).",
      type="path"),
    E("LAWLEAN_PRIVACY_DENYLIST", "Comma- or newline-separated host or account names that the interpretation export replaces by a host placeholder.",
      "해석 내보내기가 호스트 자리표시자로 바꿀 호스트나 계정 이름(쉼표나 줄바꿈으로 구분).",
      "Only the names given by option, by file and this machine's own host and user name are replaced.",
      "옵션과 파일로 준 이름, 이 컴퓨터의 호스트 이름과 사용자 이름만 바꿉니다.", select=("export.interp-*",)),
    E("LAWLEAN_PRIVACY_DENYLIST_FILE", "File with one host or account name per line (# comments) for the interpretation export.",
      "해석 내보내기에 쓸, 한 줄에 호스트나 계정 이름 하나를 적은 파일(`#`은 주석).",
      "A privacy-denylist.local.txt in a directory above the workspace is used when there is one.",
      "작업 공간 위쪽 디렉터리에 privacy-denylist.local.txt가 있으면 그것을 씁니다.", type="path", select=("export.interp-*",)),
    E("LAWLEAN_REPO", "Root of the lawlean checkout that jobs run from.", "작업을 실행할 lawlean 체크아웃의 루트.",
      "The directory of the installed package.", "설치된 패키지가 있는 디렉터리를 씁니다.", type="path"),
    E("LAWLEAN_USER_CONFIG", "Path of the user configuration file.", "사용자 설정 파일 경로.",
      "The file config.toml in the user configuration directory: %APPDATA%/lawlean/config.toml on Windows, "
      "~/Library/Application Support/lawlean/config.toml on macOS, $XDG_CONFIG_HOME/lawlean/config.toml or "
      "~/.config/lawlean/config.toml elsewhere (the older form; see LAWLEAN_SETTINGS_FILE).",
      "사용자 설정 디렉터리의 config.toml을 씁니다. Windows는 %APPDATA%/lawlean/config.toml, macOS는 "
      "~/Library/Application Support/lawlean/config.toml, 그 밖에는 $XDG_CONFIG_HOME/lawlean/config.toml 또는 "
      "~/.config/lawlean/config.toml입니다 (이전 형식. LAWLEAN_SETTINGS_FILE 참고).", type="path"),
    E("LAWLEAN_SETTINGS_FILE", "Path of the user settings file (paths, corpus, backends, presets, defaults, pool, hosts).",
      "사용자 설정 파일(경로, 말뭉치, 백엔드, 프리셋, 기본값, 풀, 호스트) 경로.",
      "~/.lawlean/settings.json is used when it exists.", "~/.lawlean/settings.json이 있으면 그 파일을 씁니다.",
      type="path", default="~/.lawlean/settings.json"),
    E("XDG_CONFIG_HOME", "Base of the user configuration directory (not on Windows).",
      "사용자 설정 디렉터리의 기준 위치 (Windows 제외).", "~/.config is used.", "~/.config를 씁니다.", type="path"),
    E("APPDATA", "Base of the user configuration directory on Windows.", "Windows에서 사용자 설정 디렉터리의 기준 위치.",
      "The configuration is looked up in the home directory instead.", "대신 홈 디렉터리에서 설정을 찾습니다.",
      type="path"),
    E("LAWLEAN_SECRETS_FILE", "Path of the JSON file that holds API keys (a variable of the same name as a key wins).",
      "API 키를 담은 JSON 파일 경로 (키와 같은 이름의 환경 변수가 있으면 그쪽이 우선합니다).",
      "~/.lawlean/secrets.json is used.", "~/.lawlean/secrets.json을 씁니다.", type="path",
      default="~/.lawlean/secrets.json", select=("secrets", *LLM)),
    E("LAWLEAN_ML_PATH", "Directory of the lawlean-ml checkout (the optional ml package).",
      "lawlean-ml 체크아웃(선택 설치 ml 패키지) 디렉터리.",
      "A lawlean-ml folder next to the checkout is used when there is one.",
      "체크아웃 옆에 lawlean-ml 폴더가 있으면 그것을 씁니다.", type="path", select=("ml.*",)),
    E("PYTHONPATH", "Python module search path; lawlean puts the checkout (and lawlean-ml for ml commands) in front.",
      "파이썬 모듈 검색 경로. lawlean은 체크아웃(ml 명령에서는 lawlean-ml도)을 앞에 둡니다.",
      "Only the paths lawlean adds are used.", "lawlean이 더하는 경로만 씁니다.", type="path", select=("ml.*",)),
    E("LAWLEAN_PYTHON", "Python interpreter for the check script and the docs build.",
      "점검 스크립트와 문서 빌드가 쓸 파이썬 해석기.", "The .venv of the checkout is used.", "체크아웃의 .venv를 씁니다.",
      type="path", scope="dev", select=()),
    # ---- keys
    E("ANTHROPIC_API_KEY", "API key of the Anthropic backend (or sign in with `ant auth login`).",
      "Anthropic 백엔드의 API 키 (또는 `ant auth login`으로 로그인).", "The sign-in of `ant auth login` is used.",
      "`ant auth login`의 로그인을 씁니다.", secret=True, select=LLM),
    E("OPENAI_API_KEY", "API key of an OpenAI-compatible server, if it asks for one.",
      "OpenAI 호환 서버가 키를 요구할 때 쓰는 API 키.", "No key is sent.", "키를 보내지 않습니다.", secret=True,
      select=LLM),
    E("OPENROUTER_API_KEY", "API key of OpenRouter.", "OpenRouter의 API 키.", "The openrouter backend refuses to start.",
      "openrouter 백엔드가 시작되지 않습니다.", secret=True, select=LLM),
    E("NVIDIA_API_KEY", "API key of the NVIDIA API (OpenAI-compatible), for pool entries that name it in api_key_env.",
      "NVIDIA API(OpenAI 호환)의 API 키. api_key_env로 이 이름을 지정한 pool 항목이 씁니다.",
      "Pool entries that name it refuse to start.", "이 이름을 지정한 pool 항목이 시작되지 않습니다.", secret=True,
      select=LLM),
    E("LAWGO_OC", "OC key of the law.go.kr Open API.", "law.go.kr 공개 API의 OC 키.",
      "Commands that call the Open API stop with a message.", "공개 API를 호출하는 명령은 안내 문구와 함께 멈춥니다.",
      secret=True, select=("secrets",)),
    # ---- model calls
    E("LAWLEAN_BACKEND", "Model backend.", "모델 백엔드.", "ollama is used.", "ollama를 씁니다.", type="enum",
      allowed=("ollama", "openai", "openrouter", "anthropic"), default="ollama", select=LLM),
    E("LAWLEAN_BACKENDS", "Backend pool configuration file (several endpoints with their own limits).",
      "백엔드 풀 설정 파일 (한도가 각각 다른 여러 접속 지점).", "A single backend is used.", "백엔드 하나를 씁니다.",
      type="path", select=LLM),
    E("LAWLEAN_MODEL", "Model name.", "모델 이름.", "qwen4:latest for ollama, claude-haiku-5-5 for anthropic.",
      "ollama는 qwen4:latest, anthropic은 claude-haiku-5-5를 씁니다.", select=LLM),
    E("LAWLEAN_MAX_TOKENS", "Largest number of tokens in one model answer.", "모델 답변 하나의 최대 토큰 수.",
      "The room left in the context (ollama) or 16000 (anthropic).", "컨텍스트에 남은 만큼(ollama) 또는 16000(anthropic)을 씁니다.",
      type="integer", select=LLM),
    E("LAWLEAN_TIMEOUT", "Seconds before one model request is given up.", "모델 요청 하나를 포기하기까지의 시간(초).",
      "600 is used.", "600을 씁니다.", type="number", default="600", select=LLM),
    E("LAWLEAN_EFFORT", "Reasoning effort of the Anthropic backend.", "Anthropic 백엔드의 추론 강도.",
      "The model default is used.", "모델의 기본값을 씁니다.", select=LLM),
    E("LAWLEAN_NUM_CTX", "Context window in tokens (ollama).", "컨텍스트 창 크기(토큰, ollama).", "16384 is used.",
      "16384를 씁니다.", type="integer", default="16384", select=LLM),
    E("LAWLEAN_NUM_CTX_MIN", "Smallest context bucket; larger needs double it step by step (ollama).",
      "가장 작은 컨텍스트 구간. 더 크게 필요하면 두 배씩 키웁니다 (ollama).", "16384 is used.", "16384를 씁니다.",
      type="integer", default="16384", select=LLM),
    E("LAWLEAN_NUM_CTX_MAX", "Largest context for one document of the per-article stage.",
      "조문별 단계에서 문서 하나에 쓰는 컨텍스트의 상한.", "65536 is used.", "65536을 씁니다.", type="integer",
      default="65536", select=("llm.batch", "pipeline.llm")),
    E("LAWLEAN_NUM_CTX_FIXED", "Context window kept for a whole symbolic-IR run (no reloads of the model).",
      "심볼릭 IR 실행 내내 고정해 두는 컨텍스트 창 (모델을 다시 올리지 않게 함).", "32768 is used.", "32768을 씁니다.",
      type="integer", default="32768", select=("llm.sym-run",)),
    E("LAWLEAN_OUT_RESERVE", "Tokens kept free for the answer.", "답변을 위해 비워 두는 토큰 수.",
      "8192 with thinking, 3072 without.", "사고(thinking)를 켜면 8192, 끄면 3072를 씁니다.", type="integer",
      select=LLM),
    E("LAWLEAN_KEEP_ALIVE", "How long ollama keeps the model loaded.", "ollama가 모델을 메모리에 두는 시간.",
      "30m is used.", "30m을 씁니다.", default="30m", select=LLM),
    E("LAWLEAN_LANG_RETRY", "How many times an answer in the wrong language is asked again.",
      "엉뚱한 언어로 온 답을 다시 묻는 횟수.", "1 is used.", "1을 씁니다.", type="integer", default="1", select=LLM),
    E("LAWLEAN_LOGPROBS", "Set to 1 to ask ollama for log probabilities (label confidence).",
      "1이면 ollama에 로그 확률(라벨 신뢰도)을 요청합니다.", "Not requested.", "요청하지 않습니다.", type="boolean",
      select=LLM),
    E("LAWLEAN_SEED", "Seed of the model's sampling.", "모델 표집의 시드.", "42 is used.", "42를 씁니다.",
      type="integer", default="42", select=LLM),
    E("LAWLEAN_OPENROUTER_PROVIDER", "Provider routing for OpenRouter, as a JSON object.",
      "OpenRouter의 제공자 라우팅 (JSON 객체).", "OpenRouter chooses.", "OpenRouter가 정합니다.", type="json", select=LLM),
    E("LAWLEAN_PIN_SLOTS", "How the slots of an ir answer are fixed by the schema.",
      "ir 답변의 슬롯을 스키마로 고정하는 방식.", "tuple is used.", "tuple을 씁니다.", type="enum",
      allowed=("tuple", "count", "0"), default="tuple", select=("llm.batch", "pipeline.llm")),
    E("LAWLEAN_POOL_USAGE", "File in which a backend pool keeps its daily usage counts.",
      "백엔드 풀이 일일 사용량을 기록하는 파일.", "~/.cache/lawlean/pool_usage.json is used.",
      "~/.cache/lawlean/pool_usage.json을 씁니다.", type="path", select=LLM),
    E("OLLAMA_HOST", "Address of the ollama or OpenAI-compatible server.", "ollama 또는 OpenAI 호환 서버의 주소.",
      "The local server on port 11434 (ollama) or 8000 (openai).",
      "이 컴퓨터의 서버를 씁니다 (ollama는 11434번, openai는 8000번 포트).", select=LLM),
    E("OPENROUTER_HOST", "Address of the OpenRouter API.", "OpenRouter API의 주소.", "https://openrouter.ai/api is used.",
      "https://openrouter.ai/api를 씁니다.", default="https://openrouter.ai/api", select=LLM),
    # ---- input files
    E("LAWLEAN_LAWS", "laws.jsonl that gives the law names of the Lean header.",
      "Lean 머리말에 쓰는 법령 이름이 든 laws.jsonl.", "The nearest out/ of the checkout or workspace is searched.",
      "체크아웃이나 작업 공간에서 가장 가까운 out/을 찾아 씁니다.", type="path",
      select=("lean.*", "export.*", "analysis.quantities")),
    E("LAWLEAN_CC_STATUS", "cc_status.jsonl whose Constitutional Court notes add `-- court:` lines to the Lean header.",
      "Lean 머리말에 `-- court:` 줄로 넣을 헌법재판소 결정 표시가 든 cc_status.jsonl.", "No court lines are written.",
      "court 줄을 쓰지 않습니다.", type="path", select=("lean.*", "export.*")),
    E("LAWLEAN_UNITS", "units.jsonl for the back-translation of Lean.", "Lean 역번역에 쓰는 units.jsonl.",
      "The command stops with a message.", "명령이 안내 문구와 함께 멈춥니다.", type="path", select=("lean.backtranslate", "lean.to-korean")),
    # ---- screen
    E("LAWLEAN_TUI", "Set to 0 to print plain lines instead of the full-screen dashboard.",
      "0이면 전체 화면 대시보드 대신 일반 줄로 출력합니다.", "The dashboard is shown on a terminal.",
      "터미널에서는 대시보드를 보여 줍니다.", type="boolean", default="1"),
    E("LAWLEAN_LANG", "Language of the terminal UI dashboard: ko or en.", "터미널 UI 대시보드의 언어: ko 또는 en.",
      "The locale (LC_ALL, LC_MESSAGES, LANG) decides: Korean gives ko, anything else en.",
      "로케일(LC_ALL, LC_MESSAGES, LANG)로 정합니다. 한국어면 ko, 아니면 en.", type="enum", allowed=("ko", "en"), select=()),
    E("LAWLEAN_WORKERS_MAX", "Most workers a running job may be given with the + key or the daemon control. By default the "
      "largest of 16, the backend pool capacity and the workers the job runs now.",
      "실행 중인 작업에 + 키나 데몬 제어로 줄 수 있는 작업자의 최대 수. 기본값은 16, 백엔드 풀 용량, 작업이 지금 쓰는 작업자 수 중 가장 큰 값입니다.",
      "The cap is computed per job.", "작업마다 계산합니다.", type="integer"),
    E("LAWLEAN_VERBOSE", "Level of detail of the log lines (0 quiet, 1 normal, 2 and more detailed).",
      "로그 줄의 자세한 정도 (0 조용히, 1 보통, 2 이상 더 자세히).", "1 is used.", "1을 씁니다.", type="integer",
      default="1"),
    E("NO_COLOR", "Any non-empty value turns colours off.", "비어 있지 않은 값이면 색을 끕니다.", "Colours are used.",
      "색을 씁니다.", type="boolean"),
    E("TERM", "Terminal type; dumb turns the dashboard off.", "터미널 종류. dumb이면 대시보드를 끕니다.",
      "The dashboard is allowed.", "대시보드를 허용합니다."),
    E("WT_SESSION", "Set by Windows Terminal; picks Unicode glyphs.", "Windows Terminal이 설정합니다. 유니코드 글리프를 고릅니다.",
      "The console code page decides.", "콘솔 코드 페이지로 정합니다."),
    E("TERM_PROGRAM", "Set by many terminals; picks Unicode glyphs.", "여러 터미널이 설정합니다. 유니코드 글리프를 고릅니다.",
      "The console code page decides.", "콘솔 코드 페이지로 정합니다."),
    E("ConEmuANSI", "ON when ConEmu understands ANSI; picks Unicode glyphs.",
      "ConEmu가 ANSI를 이해하면 ON입니다. 유니코드 글리프를 고릅니다.", "The console code page decides.",
      "콘솔 코드 페이지로 정합니다."),
    E("LAWLEAN_PROGRESS", "Directory in which a job writes its progress files; set by the executor for every job.",
      "작업이 진행 상황 파일을 쓰는 디렉터리. 실행기가 작업마다 설정합니다.", "No progress files are written.",
      "진행 상황 파일을 쓰지 않습니다.", type="path", scope="internal"),
    E("LAWLEAN_PROGRESS_PHASE", "Phase name passed to the processes of a job; set by lawlean.",
      "작업의 하위 프로세스에 넘기는 단계 이름. lawlean이 설정합니다.", "The phase is not named.", "단계 이름을 쓰지 않습니다.",
      scope="internal"),
    E("LAWLEAN_READ_LOG", "File in which a tool command notes the files of runs it read; set by the executor, which records "
      "those runs in the manifest.", "도구 명령이 읽은 실행의 파일을 적는 곳. 실행기가 설정하고, 그 실행들을 매니페스트에 기록합니다.",
      "Nothing is noted.", "적지 않습니다.", type="path", scope="internal", select=()),
    # ---- the GUI
    E("LAWLEAN_GUI_BIN", "Executable of a packaged desktop build for lawlean-gui.", "lawlean-gui가 쓸 패키지된 데스크톱 빌드 실행 파일.",
      "An installed build or the viewer checkout is used.", "설치된 빌드나 뷰어 체크아웃을 씁니다.", type="path", select=()),
    E("LAWLEAN_DESKTOP", "Checkout of lawlean-desktop that lawlean-gui starts.", "lawlean-gui가 시작할 lawlean-desktop 체크아웃.",
      "The lawlean-desktop next to the checkout is used.", "체크아웃 옆의 lawlean-desktop을 씁니다.", type="path", select=()),
    E("LAWLEAN_VIEWER", "Former layout: lawlean-viewer checkout whose desktop/ folder holds the shell.", "이전 구성: desktop/ 폴더에 셸이 있는 lawlean-viewer 체크아웃.",
      "lawlean-desktop is looked for first.", "lawlean-desktop을 먼저 찾습니다.", type="path", select=()),
    E("LOCALAPPDATA", "Where Windows keeps per-user programs; lawlean-gui looks for an installed build there.",
      "Windows가 사용자별 프로그램을 두는 곳. lawlean-gui가 설치된 빌드를 여기서 찾습니다.",
      "No installed build is searched for.", "설치된 빌드를 찾지 않습니다.", type="path", select=()),
    # ---- remote host
    E("LAWLEAN_HOST", "Alias of a remote host (hosts.local.toml): daemon-backed commands go to the daemon of that host over SSH. "
      "`local` means this computer.", "원격 호스트의 별칭(hosts.local.toml). 데몬을 쓰는 명령이 SSH로 그 호스트의 데몬에 갑니다. "
      "`local`은 이 컴퓨터입니다.", "This computer's daemon is used.", "이 컴퓨터의 데몬을 씁니다.", select=()),
    E("LAWLEAN_SSH", "The ssh program and its fixed leading arguments (a JSON list or a command line) used for remote hosts.",
      "원격 호스트에 쓰는 ssh 프로그램과 앞쪽에 고정하는 인자(JSON 목록이나 명령줄).", "`ssh` from the PATH is used.",
      "PATH의 `ssh`를 씁니다.", select=()),
    E("LAWLEAN_LIVE_HOST", "Alias of a real host for the opt-in live test of the remote transport.",
      "원격 전송을 실제로 확인하는 선택 시험에 쓸 호스트 별칭.", "The live test is skipped.", "그 시험을 건너뜁니다.", scope="dev",
      select=()),
    # ---- tests
    E("LAWLEAN_LAWGO_BASE", "Address of a mock law.go.kr server; only a local address is accepted.",
      "모의 law.go.kr 서버 주소. 이 컴퓨터의 주소만 받습니다.", "The real law.go.kr address is used.",
      "실제 law.go.kr 주소를 씁니다.", scope="dev", select=()),
]

# Who sets a variable decides its scope (everything not listed here is `user`: a person sets it on purpose).
#   system    the OS or the terminal sets it; lawlean only reads it
#   internal  lawlean sets it for the processes it starts
#   dev       only tests and developer tools read it
SCOPE_OF = {
    "APPDATA": "system",            # Windows sets the per-user data folder
    "LOCALAPPDATA": "system",       # Windows sets the per-user program folder
    "XDG_CONFIG_HOME": "system",    # the desktop session sets it; a person rarely does
    "TERM": "system",               # the terminal sets its own type
    "WT_SESSION": "system",         # Windows Terminal sets it
    "TERM_PROGRAM": "system",       # the terminal program sets it
    "ConEmuANSI": "system",         # ConEmu sets it
    "PYTHONPATH": "internal",       # the executor and the daemon put the checkout (and lawlean-ml) in front for children
    "LAWLEAN_PROGRESS": "internal",         # the executor gives every job its progress directory
    "LAWLEAN_PROGRESS_PHASE": "internal",   # a job tells its child processes the phase name
    "LAWLEAN_READ_LOG": "internal",         # the executor gives a tool stage the file for the runs it read
    # kept `user` on purpose: NO_COLOR and LAWLEAN_TUI are opt-in switches a person sets (the executor also sets
    # LAWLEAN_TUI=0 for jobs); LAWLEAN_WORKSPACE, _OUT, _DATA and _REPO are set by hand and handed on to jobs.
}
ENV = [replace(e, scope=SCOPE_OF.get(e.name, e.scope)) for e in ENV]

BY_NAME = {e.name: e for e in ENV}
assert len(BY_NAME) == len(ENV), "duplicate environment variable"
SCOPES = ("user", "system", "internal", "dev")


def readers(env: Env, commands) -> list[str]:
    out = []
    for c in commands:
        for sel in env.select:
            if (sel == "*" or sel == c.id or (sel == "class:llm" and c.resource_class == "llm")
                    or (sel == "group:llm" and c.group == "llm") or (sel == "secrets" and env.name in c.secrets)
                    or ("*" in sel and not sel.startswith(("class:", "group:")) and fnmatch.fnmatch(c.id, sel))):
                out.append(c.id)
                break
    return out


def document(commands) -> list[dict]:
    return [e.doc(readers(e, commands)) for e in sorted(ENV, key=lambda e: (e.scope != "user", e.name))]


def for_command(cmd, commands=None) -> list[str]:
    return sorted(e.name for e in ENV if cmd.id in readers(e, [cmd]))


def masked(env: Env) -> str:
    """The current value for the table: secrets only say whether they are set."""
    v = os.environ.get(env.name)
    if env.secret:
        return "set (hidden)" if v else "unset"
    return v if v is not None else "unset"
