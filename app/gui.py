from __future__ import annotations

import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from .core import create_same_name_transparent_npk, default_hidden_output_path


APP_TITLE = "一键隐藏 NPK"


class NpkHiderApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("760x520")
        self.minsize(680, 460)
        self.files: list[Path] = []
        self.output_dir = tk.StringVar(value="")
        self.overwrite = tk.BooleanVar(value=True)
        self.status = tk.StringVar(value="就绪")
        self._build_ui()

    def _build_ui(self) -> None:
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        toolbar = ttk.Frame(self, padding=(12, 12, 12, 6))
        toolbar.grid(row=0, column=0, sticky="ew")
        toolbar.columnconfigure(3, weight=1)

        ttk.Button(toolbar, text="添加 NPK", command=self._add_files).grid(row=0, column=0, padx=(0, 8))
        ttk.Button(toolbar, text="添加文件夹", command=self._add_folder).grid(row=0, column=1, padx=(0, 8))
        ttk.Button(toolbar, text="清空", command=self._clear_files).grid(row=0, column=2, padx=(0, 16))

        output_frame = ttk.Frame(toolbar)
        output_frame.grid(row=0, column=3, sticky="ew")
        output_frame.columnconfigure(1, weight=1)
        ttk.Label(output_frame, text="输出目录").grid(row=0, column=0, padx=(0, 8))
        ttk.Entry(output_frame, textvariable=self.output_dir).grid(row=0, column=1, sticky="ew")
        ttk.Button(output_frame, text="选择", command=self._select_output_dir).grid(row=0, column=2, padx=(8, 0))

        body = ttk.Frame(self, padding=(12, 6))
        body.grid(row=1, column=0, sticky="nsew")
        body.columnconfigure(0, weight=1)
        body.rowconfigure(0, weight=1)

        self.file_list = tk.Listbox(body, activestyle="dotbox", selectmode=tk.EXTENDED)
        self.file_list.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(body, orient="vertical", command=self.file_list.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.file_list.configure(yscrollcommand=scrollbar.set)

        actions = ttk.Frame(self, padding=(12, 6, 12, 12))
        actions.grid(row=2, column=0, sticky="ew")
        actions.columnconfigure(0, weight=1)

        ttk.Checkbutton(actions, text="覆盖已有输出", variable=self.overwrite).grid(row=0, column=0, sticky="w")
        ttk.Button(actions, text="一键隐藏 NPK", command=self._run_hidden).grid(row=0, column=1, padx=(8, 0))

        status_bar = ttk.Label(self, textvariable=self.status, anchor="w", padding=(12, 4))
        status_bar.grid(row=3, column=0, sticky="ew")

    def _add_files(self) -> None:
        paths = filedialog.askopenfilenames(
            title="选择 NPK 文件",
            filetypes=[("NPK files", "*.npk"), ("All files", "*.*")],
        )
        self._add_paths(Path(path) for path in paths)

    def _add_folder(self) -> None:
        folder = filedialog.askdirectory(title="选择包含 NPK 的文件夹")
        if not folder:
            return
        self._add_paths(sorted(Path(folder).rglob("*.npk")))

    def _add_paths(self, paths) -> None:
        existing = {path.resolve() for path in self.files}
        added = 0
        for path in paths:
            candidate = Path(path)
            if not candidate.is_file() or candidate.suffix.lower() != ".npk":
                continue
            resolved = candidate.resolve()
            if resolved in existing:
                continue
            self.files.append(candidate)
            existing.add(resolved)
            self.file_list.insert(tk.END, str(candidate))
            added += 1
        if added and not self.output_dir.get():
            self.output_dir.set(str(self.files[0].parent / "npk_hider_output"))
        self.status.set(f"已添加 {added} 个 NPK，共 {len(self.files)} 个")

    def _clear_files(self) -> None:
        self.files.clear()
        self.file_list.delete(0, tk.END)
        self.status.set("已清空")

    def _select_output_dir(self) -> None:
        folder = filedialog.askdirectory(title="选择输出目录")
        if folder:
            self.output_dir.set(folder)

    def _run_hidden(self) -> None:
        if not self.files:
            messagebox.showwarning(APP_TITLE, "请先添加 NPK 文件。")
            return
        output_root = Path(self.output_dir.get().strip()) if self.output_dir.get().strip() else self.files[0].parent / "npk_hider_output"
        files = list(self.files)
        overwrite = bool(self.overwrite.get())
        self.status.set("处理中...")

        thread = threading.Thread(
            target=self._worker,
            args=(files, output_root, overwrite),
            daemon=True,
        )
        thread.start()

    def _worker(self, files: list[Path], output_root: Path, overwrite: bool) -> None:
        success = 0
        errors: list[str] = []
        for source in files:
            try:
                output = default_hidden_output_path(source, output_root)
                create_same_name_transparent_npk(source, output, overwrite=overwrite)
                success += 1
                self.after(0, self.status.set, f"已完成 {success}/{len(files)}")
            except Exception as exc:
                errors.append(f"{source.name}: {exc}")
        self.after(0, self._finish_batch, success, errors, output_root)

    def _finish_batch(self, success: int, errors: list[str], output_root: Path) -> None:
        if errors:
            self.status.set(f"完成 {success} 个，失败 {len(errors)} 个")
            messagebox.showerror(APP_TITLE, "\n".join(errors[:12]))
            return
        self.status.set(f"完成 {success} 个，输出到 {output_root}")
        messagebox.showinfo(APP_TITLE, f"已完成 {success} 个 NPK。")


def launch() -> None:
    app = NpkHiderApp()
    app.mainloop()
