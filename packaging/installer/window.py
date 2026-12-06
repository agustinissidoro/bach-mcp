"""
window.py
---------
The installer's window: Tk, in the Python the app carries (standard library only). It shows what installer.py
decides and does: the checks, a Recommended or a Custom choice, the steps as they run, the models, the result.

What the person ticks lives in Tk variables made once, so changing a choice (ticking "A local model", going
from Custom to Recommended and back) hides or shows the lists but never unticks anything.
"""

from __future__ import annotations

import os
import threading
import tkinter as tk
from tkinter import messagebox, ttk
from typing import Any, Dict, List, Optional

import installer

WIDTH, HEIGHT = 640, 820
POLL_MS = 120
SYMBOLS = {"wait": "•", "start": "…", "done": "✓", "failed": "✕"}


class Scrolled(ttk.Frame):
    """A frame that scrolls: the model lists are longer than the window."""

    def __init__(self, parent: tk.Misc, height: int) -> None:
        super().__init__(parent)
        self.canvas = tk.Canvas(self, height=height, highlightthickness=0, borderwidth=0)
        bar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.inner = ttk.Frame(self.canvas)
        self.inner.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.window = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self.window, width=e.width))
        self.canvas.configure(yscrollcommand=bar.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        bar.pack(side="right", fill="y")
        for widget in (self.canvas, self.inner):
            widget.bind("<Enter>", lambda e: self.canvas.bind_all("<MouseWheel>", self.wheel))
            widget.bind("<Leave>", lambda e: self.canvas.unbind_all("<MouseWheel>"))

    def wheel(self, event: tk.Event) -> None:
        self.canvas.yview_scroll(-1 if event.delta > 0 else 1, "units")


class Window:
    def __init__(self, root: tk.Tk, payload: str, python: str) -> None:
        self.root, self.payload, self.python = root, payload, python
        self.run: Optional[installer.Run] = None
        self.sent = 0
        self.opts: Dict[str, Any] = {}
        root.title("bachmcp Installer")
        root.geometry(f"{WIDTH}x{HEIGHT}")
        root.minsize(520, 560)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.body = ttk.Frame(root, padding=(22, 18, 22, 18))
        self.body.pack(fill="both", expand=True)
        self.preflight = installer.preflight()
        if self.preflight["problem"]:
            self.problem(self.preflight["problem"])
        else:
            self.models = installer.catalog_models(payload)
            self.recommended = installer.recommended(payload)
            self.make_vars()
            self.choose()

    def make_vars(self) -> None:
        """Every variable is made once, from the recommended choice, and kept: Custom starts from it, and going
        to another screen and back unticks nothing."""
        rec = self.recommended
        self.mode = tk.StringVar(value="recommended")
        self.v_claude = tk.BooleanVar(value=rec["claude"])
        self.v_login = tk.BooleanVar(value=rec["login"])
        self.v_local = tk.BooleanVar(value=rec["local"])
        self.v_model = {m["name"]: tk.BooleanVar(value=m["name"] in rec["models"]) for m in self.models}
        self.v_keep_settings = tk.BooleanVar(value=True)
        self.v_keep_models = tk.BooleanVar(value=True)
        self.total = tk.StringVar()

    # ── helpers ─────────────────────────────────────────────────────────────────────────────── #

    def clear(self) -> None:
        for child in self.body.winfo_children():
            child.destroy()

    def title(self, text: str, sub: str = "") -> None:
        ttk.Label(self.body, text=text, font=("", 20, "bold")).pack(anchor="w")
        if sub:
            ttk.Label(self.body, text=sub, wraplength=WIDTH - 60, foreground="gray50").pack(anchor="w", pady=(2, 12))

    def note(self, parent: tk.Misc, text: str, indent: int = 24) -> None:
        ttk.Label(parent, text=text, wraplength=WIDTH - 110 - indent, foreground="gray50",
                  font=("", 11)).pack(anchor="w", padx=(indent, 0))

    def close(self) -> None:
        if self.run is not None and not self.run.finished:
            if not messagebox.askyesno("bachmcp Installer", "The installation is still running. Stop it and quit?"):
                return
            self.run.cancel()
        self.root.destroy()

    # ── the checks failed ───────────────────────────────────────────────────────────────────── #

    def problem(self, text: str) -> None:
        self.clear()
        self.title("bachmcp", "Cannot install")
        ttk.Label(self.body, text=text, wraplength=WIDTH - 60, foreground="#dc2626").pack(anchor="w", pady=8)
        ttk.Button(self.body, text="Quit", command=self.root.destroy).pack(anchor="w", pady=14)

    # ── the choice ──────────────────────────────────────────────────────────────────────────── #

    def choose(self) -> None:
        self.clear()
        rec = self.recommended
        self.title("bachmcp", "Sets up bachmcp for Max on this Mac: the package, its Python environment, Claude, "
                              "and the models you pick.")
        self.notice = ttk.Frame(self.body)  # Claude Code missing: said here, shown by refresh() while Claude is chosen
        ttk.Label(self.notice, text="Claude needs the Claude Code command-line tool (the `claude` command). The Claude "
                                    "app alone is not enough: it does not install it. Install it first, in Terminal:",
                  wraplength=WIDTH - 60, foreground="#b45309").pack(anchor="w")
        command = tk.Entry(self.notice, font=("Menlo", 11), readonlybackground="white")
        command.insert(0, installer.CLAUDE_CODE_COMMAND)
        command.configure(state="readonly")
        command.pack(fill="x", pady=(6, 0))
        ttk.Label(self.notice, text="Then click Check again. Install stays off until it is found, or untick Claude (Custom).",
                  wraplength=WIDTH - 60, foreground="gray50", font=("", 11)).pack(anchor="w", pady=(4, 0))
        nbuttons = ttk.Frame(self.notice)
        nbuttons.pack(anchor="w", pady=(6, 0))
        ttk.Button(nbuttons, text="Copy command", command=self.copy_command).pack(side="left")
        ttk.Button(nbuttons, text="Open Terminal", command=lambda: installer.open_thing("terminal")).pack(side="left", padx=6)
        ttk.Button(nbuttons, text="Setup guide", command=lambda: installer.open_thing("claude-code")).pack(side="left")
        ttk.Button(nbuttons, text="Check again", command=self.check_again).pack(side="left", padx=6)
        self.existing_card()
        self.mode_first = ttk.Radiobutton(self.body, text="Recommended", value="recommended", variable=self.mode,
                                          command=self.show_mode)
        self.mode_first.pack(anchor="w")
        self.note(self.body, self.recommended_text())
        ttk.Radiobutton(self.body, text="Custom", value="custom", variable=self.mode,
                        command=self.show_mode).pack(anchor="w", pady=(10, 0))
        self.note(self.body, "Choose what to install and which models to download.")

        self.custom = ttk.Frame(self.body)
        self.build_custom(self.custom)

        bottom = ttk.Frame(self.body)
        bottom.pack(side="bottom", fill="x", pady=(10, 0))
        ttk.Label(bottom, textvariable=self.total, foreground="gray50").pack(side="left")
        self.install_button = ttk.Button(bottom, text="Replace and install" if self.found()["state"] != "none" else "Install",
                                         command=self.start, default="active")
        self.install_button.pack(side="right")
        ttk.Label(self.body, text="Models can also be downloaded later from Max.", foreground="gray50",
                  font=("", 11)).pack(side="bottom", anchor="w")
        self.show_mode()

    def found(self) -> Dict[str, Any]:
        return self.preflight["install"]

    def keep_boxes(self, parent: tk.Misc) -> None:
        info = self.found()
        if info["state"] == "link":
            return
        names = ", ".join(os.path.basename(p) for p in info["settings"])
        ttk.Checkbutton(parent, text="Keep my settings and keys" + (f" ({names})" if names else ""),
                        variable=self.v_keep_settings).pack(anchor="w", padx=(12, 0))
        ttk.Checkbutton(parent, text="Keep my downloaded models" + (f" ({info['models_gb']} GB)" if info.get("models") else ""),
                        variable=self.v_keep_models).pack(anchor="w", padx=(12, 0))

    def existing_card(self) -> None:
        """An install is already there: say so and what Install will do with it. Not an error."""
        info = self.found()
        if info["state"] == "none":
            return
        card = ttk.Frame(self.body, relief="solid", borderwidth=1, padding=10)
        card.pack(fill="x", pady=(0, 12))
        if info["state"] == "link":
            what = (f"bachmcp is already there, as a link to {info['points_to']}. Replacing removes the link only; "
                    "the folder it points to is not touched.")
        else:
            what = (f"A {'complete' if info['state'] == 'complete' else 'partial'} bachmcp install ({info['size_gb']} GB) "
                    f"is already there. Installing replaces it completely.")
        if info["interrupted"]:
            what += f" Left over from an interrupted run: {', '.join(info['interrupted'])}."
        ttk.Label(card, text=what, wraplength=WIDTH - 90).pack(anchor="w")
        self.keep_boxes(card)
        ttk.Button(card, text="Uninstall…", command=self.uninstall_screen).pack(anchor="w", pady=(8, 0))

    def uninstall_screen(self) -> None:
        plan = installer.uninstall_plan()
        info = plan["install"]
        self.clear()
        self.title("Uninstall bachmcp", "This removes what the installer put on this Mac, and nothing else. "
                                        "Max, the bach package, Claude Desktop and Claude Code stay.")
        lines = []
        if info["state"] == "link":
            lines.append(f"The link {info['path']} (the folder it points to, {info['points_to']}, is not touched)")
        elif info["state"] in ("complete", "partial"):
            lines.append(f"The folder {info['path']} ({info['size_gb']} GB)")
        if plan["desktop"]:
            lines.append("bachmcp's entry in Claude Desktop's configuration")
        if plan["code"]:
            lines.append("bachmcp's entry in Claude Code's configuration (~/.claude.json)")
        if plan["cache"]:
            lines.append(f"Its cache, ~/Library/Caches/bach-mcp ({plan['cache_gb']} GB)")
        ttk.Label(self.body, text="Will be removed:", font=("", 13, "bold")).pack(anchor="w", pady=(6, 2))
        for line in lines or ["Nothing: there is no bachmcp install here."]:
            ttk.Label(self.body, text="• " + line, wraplength=WIDTH - 70, justify="left").pack(anchor="w", padx=(10, 0))
        if info["state"] in ("complete", "partial"):
            ttk.Label(self.body, text="Kept, if ticked:", font=("", 13, "bold")).pack(anchor="w", pady=(14, 2))
            self.keep_boxes(self.body)
        bottom = ttk.Frame(self.body)
        bottom.pack(side="bottom", fill="x", pady=(10, 0))
        ttk.Button(bottom, text="Back", command=self.choose).pack(side="left")
        go = ttk.Button(bottom, text="Uninstall", command=self.start_uninstall)
        go.pack(side="right")
        if not lines:
            go.state(["disabled"])

    def start_uninstall(self) -> None:
        info = self.found()
        keep = info["state"] in ("complete", "partial")
        if not messagebox.askyesno("bachmcp Installer", "Remove bachmcp from this Mac now?\n\nWhat is listed is deleted"
                                   + (" except what you kept" if keep else "") + ". This cannot be undone."):
            return
        self.opts = {"action": "uninstall", "keep_settings": self.v_keep_settings.get(), "keep_models": self.v_keep_models.get()}
        self.begin("Uninstalling", installer.UNINSTALL_STEPS)

    def recommended_text(self) -> str:
        rec = self.recommended
        lines = ["Claude (through Claude Code; you log in)"]
        if rec["local"]:
            lines.append("A local model: " + ", ".join(n for n in rec["models"] if self.kind(n) not in installer.AUDIO_KEYS))
        sound = [n for n in rec["models"] if self.kind(n) in installer.AUDIO_KEYS]
        if sound:
            lines.append("Sound models: " + ", ".join(sound))
        lines.append(f"About {rec['size_gb']} GB to download.")
        return "\n".join(lines)

    def kind(self, name: str) -> str:
        return next((m["kind"] for m in self.models if m["name"] == name), "")

    def build_custom(self, frame: ttk.Frame) -> None:
        box = ttk.Frame(frame)
        box.pack(fill="x", pady=(12, 4))
        ttk.Checkbutton(box, text="Claude", variable=self.v_claude, command=self.refresh).pack(anchor="w")
        self.note(box, "Prompt from Max through your Claude account (Claude Code), and write to Bach from Claude Desktop.")
        self.claude_opts = ttk.Frame(box)
        ttk.Checkbutton(self.claude_opts, text="Log in to Claude Code", variable=self.v_login).pack(anchor="w", padx=(24, 0))
        self.note(self.claude_opts, "Opens your browser. Bach never sees your password.", 48)
        ttk.Checkbutton(box, text="A local model", variable=self.v_local, command=self.refresh).pack(anchor="w", pady=(8, 0))
        self.note(box, "Runs on this Mac, no account. Pick the language model below.")

        self.list = Scrolled(frame, height=300)
        self.list.pack(fill="both", expand=True, pady=(6, 0))
        self.language_frame = ttk.Frame(self.list.inner)
        self.sound_frame = ttk.Frame(self.list.inner)
        for frame_, label, wanted in ((self.language_frame, "Language models (local)", False),
                                      (self.sound_frame, "Sound models (describe sounds for buffer instances)", True)):
            ttk.Label(frame_, text=label, foreground="gray50").pack(anchor="w", pady=(8, 2))
            for m in self.models:
                if (m["kind"] in installer.AUDIO_KEYS) != wanted:
                    continue
                ttk.Checkbutton(frame_, text=f"{m['name']}   {m['kind']}, {m['size_gb']} GB", variable=self.v_model[m["name"]],
                                command=self.refresh).pack(anchor="w")
                if m["description"]:
                    self.note(frame_, m["description"])
        self.box = box

    def copy_command(self) -> None:
        self.root.clipboard_clear()
        self.root.clipboard_append(installer.CLAUDE_CODE_COMMAND)

    def check_again(self) -> None:
        self.preflight["claude_code_found"] = installer.claude_code_found()
        self.refresh()

    def wants_claude(self) -> bool:
        return self.mode.get() == "recommended" or self.v_claude.get()

    def show_mode(self) -> None:
        if self.mode.get() == "custom":
            self.custom.pack(fill="both", expand=True)
        else:
            self.custom.pack_forget()
        self.refresh()

    def refresh(self) -> None:
        """Show or hide the lists the choices ask for. Nothing is unticked: the variables are kept."""
        self.notice.pack_forget()
        blocked = self.wants_claude() and not self.preflight["claude_code_found"]
        self.install_button.state(["disabled"] if blocked else ["!disabled"])  # Claude needs Claude Code first
        if blocked:
            self.notice.pack(fill="x", pady=(0, 10), before=self.mode_first)
        self.claude_opts.pack_forget()
        if self.v_claude.get():
            self.claude_opts.pack(after=self.box.winfo_children()[1], anchor="w")
        self.language_frame.pack_forget()
        self.sound_frame.pack_forget()
        if self.v_local.get():
            self.language_frame.pack(fill="x", anchor="w")
        self.sound_frame.pack(fill="x", anchor="w")
        self.total.set(f"{self.selected_gb():.1f} GB selected" if self.selected_gb() else "")

    def selection(self) -> Dict[str, Any]:
        """What to install. Recommended is the preset; Custom is the ticks, where a language model counts only
        with 'A local model' ticked (it stays ticked underneath)."""
        if self.mode.get() == "recommended":
            rec = dict(self.recommended)
            return self.with_replace(rec)
        local, claude = self.v_local.get(), self.v_claude.get()
        models = [m["name"] for m in self.models if self.v_model[m["name"]].get()
                  and (local or m["kind"] in installer.AUDIO_KEYS)]
        return self.with_replace({"claude": claude, "local": local, "models": models,
                                  "install_claude_code": False, "login": claude and self.v_login.get()})

    def with_replace(self, opts: Dict[str, Any]) -> Dict[str, Any]:
        """An install already there is replaced completely, less what the person keeps."""
        opts["replace"] = self.found()["state"] != "none"
        opts["keep_settings"] = self.v_keep_settings.get()
        opts["keep_models"] = self.v_keep_models.get()
        return opts

    def selected_gb(self) -> float:
        names = self.selection()["models"]
        return sum(m["size_gb"] for m in self.models if m["name"] in names)

    # ── the installation ────────────────────────────────────────────────────────────────────── #

    def start(self) -> None:
        self.opts = self.selection()
        if not (self.opts["claude"] or self.opts["local"]):
            messagebox.showinfo("bachmcp Installer", "Choose Claude, a local model, or both.")
            return
        self.begin("Installing", installer.all_steps(self.payload, self.opts["replace"]))

    def begin(self, title: str, step_list: List[List[str]]) -> None:
        self.clear()
        self.title(title)
        steps = self.steps_frame = ttk.Frame(self.body)
        steps.pack(fill="x")
        self.rows: Dict[str, Dict[str, ttk.Label]] = {}
        for name, label in step_list:
            row = ttk.Frame(steps)
            row.pack(fill="x", pady=2)
            dot = ttk.Label(row, text=SYMBOLS["wait"], width=2, foreground="gray50")
            dot.pack(side="left")
            text = ttk.Label(row, text=label)
            text.pack(side="left")
            detail = ttk.Label(row, text="", foreground="gray50", font=("", 11))
            detail.pack(side="left", padx=(8, 0))
            self.rows[name] = {"dot": dot, "text": text, "detail": detail}
        self.model_rows: Dict[str, ttk.Label] = {}
        self.model_box = ttk.Frame(self.body)
        self.result = ttk.Label(self.body, text="", wraplength=WIDTH - 60, justify="left")
        self.result.pack(anchor="w", pady=(12, 0))
        self.buttons = ttk.Frame(self.body)
        self.buttons.pack(side="bottom", fill="x", pady=(10, 0))
        log = ttk.Frame(self.body)
        log.pack(side="bottom", fill="both", expand=True, pady=(12, 0))
        ttk.Label(log, text="Log", foreground="gray50").pack(anchor="w")
        self.log = tk.Text(log, height=9, wrap="word", font=("Menlo", 10), borderwidth=1, relief="solid")
        self.log.pack(fill="both", expand=True)
        self.log.configure(state="disabled")
        self.run = installer.Run(self.payload, self.python)
        threading.Thread(target=self.run.go, args=(self.opts,), daemon=True).start()
        self.sent = 0
        self.poll()

    def poll(self) -> None:
        run = self.run
        assert run is not None
        with run.cond:
            batch, finished = run.events[self.sent:], run.finished
        self.sent += len(batch)
        for event in batch:
            self.handle(event)
        if not (finished and not batch):
            self.root.after(POLL_MS, self.poll)

    def handle(self, ev: Dict[str, Any]) -> None:
        kind = ev["kind"]
        if kind == "step":
            row = self.rows.get(ev["step"])
            if row:
                row["dot"].configure(text=SYMBOLS.get(ev["state"], "•"),
                                     foreground={"done": "#16a34a", "failed": "#dc2626", "start": "#2563eb"}.get(ev["state"], "gray50"))
                row["detail"].configure(text=("— " + ev["detail"]) if ev.get("detail") else "")
        elif kind == "log":
            self.log.configure(state="normal")
            self.log.insert("end", ev["text"] + "\n")
            self.log.see("end")
            self.log.configure(state="disabled")
        elif kind == "model":
            if not self.model_rows:
                self.model_box.pack(fill="x", pady=(8, 0), after=self.steps_frame)
            label = self.model_rows.get(ev["name"])
            if label is None:
                label = self.model_rows[ev["name"]] = ttk.Label(self.model_box, text="", font=("", 11))
                label.pack(anchor="w", padx=(24, 0))
            label.configure(text=f"{ev['name']}: " + {"start": "downloading…", "done": "done", "failed": "failed"}[ev["state"]])
        elif kind == "done":
            self.finish(True, "", ev.get("todo") or [])
        elif kind == "error":
            self.finish(False, ev["text"], [])

    def finish(self, ok: bool, text: str, todo: List[str]) -> None:
        uninstalling = self.opts.get("action") == "uninstall"
        if ok:
            if uninstalling:
                msg = "bachmcp was removed."
            elif self.opts["claude"] and self.opts["local"]:
                msg = "Done. Open a new Max patcher and create [bachmcp.server claude] or [bachmcp.server local]."
            else:
                msg = f"Done. Open a new Max patcher and create [bachmcp.server {'claude' if self.opts['claude'] else 'local'}]."
            if todo:
                msg += "\n\nStill to do:\n" + "\n".join("• " + t for t in todo)
            self.result.configure(text=msg)
        else:
            self.result.configure(text="Stopped. " + text, foreground="#dc2626")
        if not uninstalling:
            ttk.Button(self.buttons, text="Open Max", command=lambda: installer.open_thing("max"),
                       default="active").pack(side="left")
        if ok and not uninstalling and self.opts["claude"]:
            ttk.Button(self.buttons, text="Install the Claude Desktop extension",
                       command=lambda: installer.open_thing("extension")).pack(side="left", padx=8)
        ttk.Button(self.buttons, text="Quit", command=self.root.destroy).pack(side="right")


def run(payload: str, python: str) -> int:
    root = tk.Tk()
    Window(root, payload, python)
    root.lift()
    root.attributes("-topmost", True)  # in front when it opens (a script is launched behind), then like any window
    root.after(400, lambda: root.attributes("-topmost", False))
    root.mainloop()
    return 0
