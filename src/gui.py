"""
Tidy Downloads - Tkinter GUI

Simple desktop interface for:
- Selecting folders
- Running organize once
- Starting/stopping watch mode
- Opening and editing config JSON
"""

from __future__ import annotations

import json
import queue
import sys
import threading
import time
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, scrolledtext

from organizer import (
    DEFAULT_CONFIG_PATH,
    DEFAULT_DOWNLOADS_PATH,
    get_watch_paths_from_config,
    load_config,
    organize_existing,
    watch_paths,
)
from tray import SystemTrayManager


class TidyDownloadsApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Tidy Downloads")
        self.root.geometry("760x520")

        self.config_path = DEFAULT_CONFIG_PATH
        self.selected_paths: list[Path] = []
        self.watch_thread: threading.Thread | None = None
        self.stop_requested = False
        self.output_queue: queue.Queue[str] = queue.Queue()

        self.tray_manager = SystemTrayManager(
            on_open=lambda: self.root.after(0, self.show_window),
            on_quit=lambda: self.root.after(0, self.quit_app),
        )

        self._build_ui()
        self._load_default_paths()
        self._poll_output()

        self.root.protocol("WM_DELETE_WINDOW", self.hide_window)
        # We no longer hide the window on startup
        self.tray_manager.start()

    def _build_ui(self) -> None:
        title = tk.Label(self.root, text="Tidy Downloads", font=("Segoe UI", 18, "bold"))
        title.pack(pady=(12, 4))

        subtitle = tk.Label(
            self.root,
            text="Organize files automatically by extension and filename keywords.",
            font=("Segoe UI", 10),
        )
        subtitle.pack(pady=(0, 12))

        path_frame = tk.LabelFrame(self.root, text="Watched Folders")
        path_frame.pack(fill="x", padx=16, pady=8)

        self.path_listbox = tk.Listbox(path_frame, height=5)
        self.path_listbox.pack(side="left", fill="both", expand=True, padx=(8, 4), pady=8)

        path_buttons = tk.Frame(path_frame)
        path_buttons.pack(side="right", fill="y", padx=(4, 8), pady=8)

        tk.Button(path_buttons, text="Add Folder", command=self.add_folder).pack(fill="x", pady=2)
        tk.Button(path_buttons, text="Remove Selected", command=self.remove_selected_folder).pack(fill="x", pady=2)
        tk.Button(path_buttons, text="Reload Config Paths", command=self._load_default_paths).pack(fill="x", pady=2)

        action_frame = tk.Frame(self.root)
        action_frame.pack(fill="x", padx=16, pady=8)

        tk.Button(action_frame, text="Organize Once", command=self.organize_once).pack(side="left", padx=4)
        tk.Button(action_frame, text="Start Watch Mode", command=self.start_watch_mode).pack(side="left", padx=4)
        tk.Button(action_frame, text="Stop Watch Mode", command=self.stop_watch_mode).pack(side="left", padx=4)
        tk.Button(action_frame, text="Open Config Editor", command=self.open_config_editor).pack(side="left", padx=4)
        tk.Button(action_frame, text="Open Downloads", command=self.open_downloads).pack(side="left", padx=4)

        output_frame = tk.LabelFrame(self.root, text="Output")
        output_frame.pack(fill="both", expand=True, padx=16, pady=(8, 16))

        self.output = scrolledtext.ScrolledText(output_frame, wrap="word", height=14)
        self.output.pack(fill="both", expand=True, padx=8, pady=8)

    def _load_default_paths(self) -> None:
        try:
            config = load_config(self.config_path)
            paths = get_watch_paths_from_config(config, fallback_path=DEFAULT_DOWNLOADS_PATH)
        except Exception:
            paths = [DEFAULT_DOWNLOADS_PATH]

        self.selected_paths = list(paths)
        self.refresh_path_listbox()
        self.log("Loaded folder paths.")

    def refresh_path_listbox(self) -> None:
        self.path_listbox.delete(0, tk.END)
        for path in self.selected_paths:
            self.path_listbox.insert(tk.END, str(path))

    def log(self, message: str) -> None:
        self.output.insert(tk.END, f"{message}\n")
        self.output.see(tk.END)

    def add_folder(self) -> None:
        folder = filedialog.askdirectory(title="Select folder to organize")
        if not folder:
            return

        path = Path(folder).resolve()
        if path not in self.selected_paths:
            self.selected_paths.append(path)
            self.refresh_path_listbox()
            self.log(f"Added folder: {path}")

    def remove_selected_folder(self) -> None:
        selection = self.path_listbox.curselection()
        if not selection:
            return

        index = selection[0]
        removed = self.selected_paths.pop(index)
        self.refresh_path_listbox()
        self.log(f"Removed folder: {removed}")

    def open_downloads(self) -> None:
        folder = DEFAULT_DOWNLOADS_PATH
        folder.mkdir(parents=True, exist_ok=True)

        try:
            import os
            os.startfile(folder)  # type: ignore[attr-defined]
        except Exception as exc:
            messagebox.showerror("Error", f"Failed to open Downloads folder:\n{exc}")

    def organize_once(self) -> None:
        try:
            config = load_config(self.config_path)
        except Exception as exc:
            messagebox.showerror("Config Error", str(exc))
            return

        self.log("Organizing selected folders...")

        for path in self.selected_paths:
            try:
                count = organize_existing(path, config)
                self.log(f"Finished {path}: processed {count} file(s).")
            except Exception as exc:
                self.log(f"Failed {path}: {exc}")

    def start_watch_mode(self) -> None:
        if self.watch_thread and self.watch_thread.is_alive():
            messagebox.showinfo("Already Running", "Watch mode is already running.")
            return

        try:
            config = load_config(self.config_path)
        except Exception as exc:
            messagebox.showerror("Config Error", str(exc))
            return

        paths = list(self.selected_paths)
        self.stop_requested = False

        self.log("Starting watch mode...")
        self.log("Note: GUI watch mode uses a simple background thread. Close the app to stop completely.")

        def worker() -> None:
            seen_files = {
                path: {item.resolve() for item in path.iterdir() if item.is_file()}
                for path in paths
                if path.exists()
            }

            for path in paths:
                try:
                    organize_existing(path, config)
                    self.output_queue.put(f"Initial organize complete: {path}")
                except Exception as exc:
                    self.output_queue.put(f"Failed initial organize {path}: {exc}")

            while not self.stop_requested:
                for path in paths:
                    if not path.exists():
                        continue

                    current_files = {item.resolve() for item in path.iterdir() if item.is_file()}
                    new_files = current_files - seen_files.get(path, set())

                    for file_resolved in new_files:
                        try:
                            from organizer import organize_file
                            organize_file(Path(file_resolved), path, config)
                            self.output_queue.put(f"Organized: {Path(file_resolved).name}")
                        except Exception as exc:
                            self.output_queue.put(f"Failed: {Path(file_resolved).name} | {exc}")

                    seen_files[path] = {item.resolve() for item in path.iterdir() if item.is_file()}

                time.sleep(3)

            self.output_queue.put("Watch mode stopped.")

        self.watch_thread = threading.Thread(target=worker, daemon=True)
        self.watch_thread.start()

    def stop_watch_mode(self) -> None:
        self.stop_requested = True
        self.log("Stop requested.")

    def _poll_output(self) -> None:
        while not self.output_queue.empty():
            self.log(self.output_queue.get())

        self.root.after(500, self._poll_output)

    def open_config_editor(self) -> None:
        editor = tk.Toplevel(self.root)
        editor.title("Config Editor - rules.json")
        editor.geometry("820x620")

        text_area = scrolledtext.ScrolledText(editor, wrap="none")
        text_area.pack(fill="both", expand=True, padx=8, pady=8)

        try:
            content = self.config_path.read_text(encoding="utf-8")
        except Exception as exc:
            messagebox.showerror("Error", f"Failed to read config:\n{exc}")
            editor.destroy()
            return

        text_area.insert("1.0", content)

        button_frame = tk.Frame(editor)
        button_frame.pack(fill="x", padx=8, pady=(0, 8))

        def save_config() -> None:
            raw = text_area.get("1.0", tk.END).strip()

            try:
                parsed = json.loads(raw)
            except json.JSONDecodeError as exc:
                messagebox.showerror("Invalid JSON", str(exc))
                return

            try:
                self.config_path.write_text(json.dumps(parsed, indent=2, ensure_ascii=False), encoding="utf-8")
                messagebox.showinfo("Saved", "Config saved successfully.")
                self._load_default_paths()
            except Exception as exc:
                messagebox.showerror("Error", f"Failed to save config:\n{exc}")

        tk.Button(button_frame, text="Save Config", command=save_config).pack(side="left", padx=4)
        tk.Button(button_frame, text="Close", command=editor.destroy).pack(side="left", padx=4)

    def show_window(self) -> None:
        self.root.deiconify()

    def hide_window(self) -> None:
        self.root.withdraw()

    def quit_app(self) -> None:
        self.tray_manager.stop()
        self.stop_watch_mode()
        self.root.destroy()
        sys.exit(0)


def main() -> None:
    root = tk.Tk()
    app = TidyDownloadsApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
