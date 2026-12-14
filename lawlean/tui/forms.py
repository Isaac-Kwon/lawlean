# SPDX-License-Identifier: Apache-2.0
"""Run forms of the TUI, built from the command schema (lawlean.cli.schema): no per-script code.

Every option of a command is a row: its name and help, a field, and for options that have a choice provider a
Pick button that lists every valid value (run catalog, laws, corpora, profiles, models, batches, ...). The field
can also be typed into; list options take comma-separated values or ``@file``.
"""
from __future__ import annotations

from textual import on
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen, Screen
from textual.widgets import Button, Checkbox, Footer, Header, Input, Label, OptionList, SelectionList, Static
from textual.widgets.option_list import Option as ListOption

from lawlean.cli import groups, schema

SHOWN = 1500          # most rows a picker draws; the filter narrows the rest


def shown(cmd: schema.Command) -> list:
    """The options a form shows: all but the choice of the host, which is the host picker of the header."""
    return [o for o in cmd.options if o.provider != "hosts" and o.name != "allow_commit_mismatch"]


class FormError(ValueError):
    pass


def field_id(name: str) -> str:
    return "opt-" + name.replace("_", "-")


def split_list(text: str) -> list[str]:
    return [x.strip() for x in text.replace("\n", ",").split(",") if x.strip()]


def collect(cmd: schema.Command, texts: dict) -> dict:
    """Typed values from the form's raw texts (str, or bool for a switch). Raises FormError on a bad entry."""
    out: dict = {}
    for o in cmd.options:
        raw = texts.get(o.name)
        if o.type == "boolean":
            if raw:
                out[o.name] = True
            continue
        raw = (raw or "").strip()
        if not raw:
            if o.required:
                raise FormError(f"{o.name} is required")
            continue
        try:
            val = split_list(raw) if o.multiple else raw
            conv = {"integer": int, "number": float}.get(o.type)
            if conv:
                val = [conv(x) for x in val] if o.multiple else conv(val)
        except ValueError:
            raise FormError(f"{o.name}: {raw!r} is not a {o.type}") from None
        if o.choices and not o.multiple and val not in o.choices:
            raise FormError(f"{o.name}: choose one of {', '.join(map(str, o.choices))}")
        out[o.name] = val
    return out


class PickScreen(Screen[list[str] | None]):
    """Every valid value of one option, with a filter. Enter or Done returns the marked values."""
    BINDINGS = [Binding("escape", "cancel", "Cancel")]

    def __init__(self, cfg, cmd: schema.Command, option: schema.Option, choices=None):
        """``choices(cmd, option, got)`` calls ``got(items)``, now or later (a remote host); default: this computer."""
        super().__init__()
        self.cfg, self.cmd, self.option, self.choices = cfg, cmd, option, choices
        self.items: list[dict] = []
        self.loaded = False
        self.marked: set[str] = set()

    def compose(self) -> ComposeResult:
        yield Header()
        yield Label(f"{self.cmd.id} --{self.option.name}: {self.option.provider_where}", markup=False)
        yield Input(placeholder="filter (value or description)", id="pick-filter")
        yield SelectionList(id="pick-list")
        yield Static("", id="pick-count", markup=False)
        with Horizontal():
            yield Button("Cancel", id="pick-cancel")
            yield Button("Done", id="pick-done", variant="primary")
        yield Footer()

    def on_mount(self) -> None:
        self.query_one("#pick-filter", Input).focus()
        if self.choices:
            self.query_one("#pick-count", Static).update("loading...")
            self.choices(self.cmd, self.option, self.got)
        else:
            self.got(groups.resolve_choices(self.cfg, self.cmd.group, self.cmd.name, self.option.name)["items"])

    def got(self, items: list[dict]) -> None:
        self.items, self.loaded = items, True
        if self.query("#pick-list"):
            self.refill()

    def refill(self) -> None:
        text = self.query_one("#pick-filter", Input).value.lower()
        shown = [i for i in self.items if text in i["value"].lower() or text in i["label"].lower()]
        lst = self.query_one("#pick-list", SelectionList)
        lst.clear_options()
        for i in shown[:SHOWN]:
            label = i["value"] if i["label"] == i["value"] else f"{i['value']}   {i['label']}"
            lst.add_option((label, i["value"], i["value"] in self.marked))
        more = f", {len(shown) - SHOWN} more: narrow the filter" if len(shown) > SHOWN else ""
        self.query_one("#pick-count", Static).update(f"{len(shown)} of {len(self.items)} values{more}; "
                                                     "space marks, Done returns")

    @on(Input.Changed, "#pick-filter")
    def filtered(self) -> None:
        if self.loaded:
            self.refill()

    @on(SelectionList.SelectedChanged)
    def changed(self, event: SelectionList.SelectedChanged) -> None:
        lst = event.selection_list
        shown = {lst.get_option_at_index(i).value for i in range(lst.option_count)}
        self.marked = (self.marked - shown) | set(lst.selected)

    @on(Button.Pressed)
    def pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "pick-done":
            chosen = [i["value"] for i in self.items if i["value"] in self.marked]
            self.dismiss(chosen if self.option.multiple else chosen[:1])
        else:
            self.dismiss(None)

    def action_cancel(self) -> None:
        self.dismiss(None)


class CommandForm(Screen[dict | None]):
    """The run form of one command. Dismisses with {command, values, preset_name} or None."""
    BINDINGS = [Binding("escape", "cancel", "Back")]

    def __init__(self, cfg, cmd: schema.Command, initial: dict | None = None, choices=None):
        super().__init__()
        self.cfg, self.cmd, self.initial, self.choices = cfg, cmd, initial or {}, choices

    def compose(self) -> ComposeResult:
        c = self.cmd
        yield Header()
        with VerticalScroll(id="form"):
            yield Label(f"{c.id}  [{c.kind}, {c.resource_class}]", markup=False, classes="form-title")
            yield Static(c.description, markup=False)
            for o in shown(c):
                yield Label(f"{' '.join(o.flags) if o.flags and not o.positional else o.name}"
                            f"{' (required)' if o.required else ''}  -  {o.help}", markup=False, classes="opt-label")
                if o.type == "boolean":
                    yield Checkbox(o.name, value=bool(self.initial.get(o.name)), id=field_id(o.name))
                    continue
                hint = ("list; comma separated or @file" if o.accepts_file else "list; comma separated" if o.multiple
                        else o.free_text_kind if o.free_text else ", ".join(map(str, (o.choices or [])[:6])) or o.type)
                init = self.initial.get(o.name, "")
                with Horizontal(classes="opt-row"):
                    yield Input(value=",".join(map(str, init)) if isinstance(init, list) else str(init),
                                placeholder=hint, id=field_id(o.name))
                    if o.provider and o.provider != "boolean":
                        yield Button("Pick", id="pick-" + field_id(o.name), classes="pick")
            yield Label("Save these values as a preset (name, optional)")
            yield Input(id="preset-name")
            yield Static("", id="problem", markup=False)
            with Horizontal():
                yield Button("Cancel", id="cancel")
                yield Button("Submit", id="submit", variant="primary")
        yield Footer()

    def texts(self) -> dict:
        out = {}
        for o in shown(self.cmd):
            w = self.query_one("#" + field_id(o.name))
            out[o.name] = w.value
        return out

    @on(Button.Pressed)
    def pressed(self, event: Button.Pressed) -> None:
        bid = event.button.id or ""
        if bid == "cancel":
            return self.dismiss(None)
        if bid.startswith("pick-opt-"):
            name = next(o.name for o in self.cmd.options if "pick-" + field_id(o.name) == bid)
            opt = self.cmd.option(name)

            def got(values):
                if values:
                    box = self.query_one("#" + field_id(name), Input)
                    box.value = ",".join([*([box.value] if opt.multiple and box.value else []), *values]) \
                        if opt.multiple else values[0]

            return self.app.push_screen(PickScreen(self.cfg, self.cmd, opt, self.choices), got)
        try:
            values = collect(self.cmd, self.texts())
        except FormError as e:
            return self.query_one("#problem", Static).update(str(e))
        self.dismiss({"command": self.cmd, "values": values,
                      "preset_name": self.query_one("#preset-name", Input).value.strip()})

    def action_cancel(self) -> None:
        self.dismiss(None)
