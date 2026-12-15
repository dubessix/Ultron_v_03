"""Experimental Ultron/Zora mini window; use only with a trusted local backend."""

from __future__ import annotations

import argparse
import os
import queue
import threading
import tkinter as tk
import webbrowser
from tkinter import messagebox
from tkinter.scrolledtext import ScrolledText

from desktop.companion_client import CompanionClient


class CompanionApp:
    def __init__(self, root: tk.Tk, client: CompanionClient, ui_port: int = 5173):
        self.root, self.client, self.ui_port = root, client, ui_port
        self.queue = queue.Queue()
        self.busy = False
        root.title("Ultron / Zora — mini (experimental)")
        root.geometry("380x500")
        root.minsize(300, 320)
        root.configure(bg="#0a141b")
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.title = tk.StringVar(value="ULTRON  ·  MINI")
        self.status = tk.StringVar(value="Backend not checked")
        self.pinned = tk.BooleanVar(value=False)
        header = tk.Frame(root, bg="#0a141b")
        header.pack(fill="x", padx=12, pady=8)
        tk.Label(header, text="◉", fg="#55e8c3", bg="#0a141b", font=("Arial", 23)).pack(side="left")
        tk.Label(header, textvariable=self.title, fg="#d1f4ec", bg="#0a141b", font=("Arial", 11, "bold")).pack(
            side="left", padx=8
        )
        tk.Checkbutton(
            header,
            text="Pin",
            variable=self.pinned,
            command=self.pin,
            fg="#d1f4ec",
            bg="#0a141b",
            selectcolor="#16323a",
            activebackground="#0a141b",
        ).pack(side="right")
        tk.Label(root, textvariable=self.status, fg="#9cbbc1", bg="#0a141b", anchor="w", wraplength=350).pack(
            fill="x", padx=12
        )
        self.chatbox = ScrolledText(
            root, wrap="word", bg="#102129", fg="#dcefed", height=12, relief="flat", state="disabled"
        )
        self.chatbox.pack(fill="both", expand=True, padx=12, pady=8)
        form = tk.Frame(root, bg="#0a141b")
        form.pack(fill="x", padx=12)
        self.entry = tk.Entry(form, bg="#1a3038", fg="white", insertbackground="white", relief="flat")
        self.entry.pack(side="left", fill="x", expand=True, ipady=6)
        self.entry.bind("<Return>", self.send)
        self.send_button = tk.Button(form, text="Send", command=self.send)
        self.send_button.pack(side="right", padx=(5, 0))
        buttons = tk.Frame(root, bg="#0a141b")
        buttons.pack(fill="x", padx=12, pady=8)
        self.switch_button = tk.Button(buttons, text="Switch Ultron / Zora", command=self.switch)
        self.switch_button.pack(side="left")
        tk.Button(buttons, text="Open dashboard", command=self.open_dashboard).pack(side="right")
        self.append(
            "System",
            "Experimental, text only. Start Ultron normally first. Requests use the existing local backend and may trigger its tools. Approval-required actions are not approved here; ask again in the full dashboard.",
        )
        root.after(100, self.drain)
        self.run(lambda: ("health", self.client.health()))

    def append(self, name, text):
        self.chatbox.configure(state="normal")
        self.chatbox.insert("end", f"{name}: {text}\n\n")
        self.chatbox.configure(state="disabled")
        self.chatbox.see("end")

    def pin(self):
        try:
            self.root.attributes("-topmost", self.pinned.get())
        except tk.TclError:
            self.pinned.set(False)
            self.status.set("Pin unsupported by this desktop.")

    def set_busy(self, busy):
        self.busy = busy
        state = "disabled" if busy else "normal"
        self.entry.configure(state=state)
        self.send_button.configure(state=state)
        self.switch_button.configure(state=state)

    def run(self, work):
        if self.busy:
            return
        self.set_busy(True)
        self.status.set("Working…")

        def worker():
            try:
                self.queue.put(("result", work()))
            except Exception as error:
                self.queue.put(("error", str(error)))

        threading.Thread(target=worker, daemon=True).start()

    def send(self, _event=None):
        if self.busy:
            return
        text = self.entry.get().strip()
        if not text:
            return
        self.entry.delete(0, "end")
        self.append("You", text)
        self.run(lambda: ("chat", self.client.chat(text)))

    def switch(self):
        wanted = "zora" if self.client.personality == "ultron" else "ultron"
        self.run(lambda: ("personality", self.client.select_personality(wanted)))

    def drain(self):
        try:
            while True:
                kind, payload = self.queue.get_nowait()
                self.set_busy(False)
                if kind == "error":
                    self.status.set(
                        "Request failed or timed out. Outcome may be unknown; check the dashboard before retrying."
                    )
                    self.append(
                        "System",
                        "Backend unavailable or request failed. Start Ultron normally; do not assume an action failed or retry blindly.",
                    )
                else:
                    operation, value = payload
                    if operation == "health":
                        self.status.set(f"Local backend: {value}. Provider availability not verified.")
                    elif operation == "personality":
                        self.title.set(f"{value.upper()}  ·  MINI")
                        self.status.set(f"{value.title()} selected for this mini session.")
                    elif operation == "chat":
                        self.title.set(f"{self.client.personality.upper()}  ·  MINI")
                        self.append(self.client.personality.title(), value["content"])
                        approval = value.get("companion_approval")
                        if approval:
                            self.append(
                                "System",
                                "An approval was requested. This mini cannot approve it. "
                                + (
                                    "The pending request was cancelled."
                                    if approval == "cancelled"
                                    else "Cancellation could not be confirmed."
                                )
                                + " Earlier steps may have run. Review in the dashboard before retrying.",
                            )
                        self.status.set("Response received. Check results before acting again.")
        except queue.Empty:
            pass
        self.root.after(100, self.drain)

    def open_dashboard(self):
        webbrowser.open(f"http://127.0.0.1:{self.ui_port}")

    def close(self):
        if self.busy and not messagebox.askyesno(
            "Work may continue", "Closing this window does not cancel backend work. Close anyway?"
        ):
            return
        self.root.destroy()


def valid_port(value):
    number = int(value)
    if not 1 <= number <= 65535:
        raise argparse.ArgumentTypeError("Port must be 1–65535")
    return number


def main():
    parser = argparse.ArgumentParser(
        description="Experimental text-only Ultron mini window; backend must already be running."
    )
    parser.add_argument("--api-port", type=valid_port, default=8000)
    parser.add_argument("--ui-port", type=valid_port, default=5173)
    parser.add_argument(
        "--token",
        default=os.environ.get("ULTRON_LOCAL_TOKEN", ""),
        help="Local pairing token (optional). Falls back to ULTRON_LOCAL_TOKEN; never written to disk.",
    )
    args = parser.parse_args()
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        parser.exit(
            1, f"Cannot open a desktop window: {exc}\nUse a local Windows/Linux desktop session with Tk installed.\n"
        )
    root.withdraw()
    proceed = messagebox.askokcancel(
        "Experimental local connection",
        "This prototype talks to the existing unauthenticated localhost API. Only use it on a trusted machine with your trusted Ultron backend running. Chat can trigger existing tools. No approval is granted here. Continue?",
    )
    if not proceed:
        root.destroy()
        return
    root.deiconify()
    CompanionApp(root, CompanionClient(args.api_port, args.token), args.ui_port)
    root.mainloop()


if __name__ == "__main__":
    main()
