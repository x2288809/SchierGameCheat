# -*- coding: utf-8 -*-
"""X.Keepers 图集解锁工具 — 按角色列表解锁。"""
from __future__ import annotations

import sys
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

import keepers_save as ks

APP_TITLE = "X.Keepers 图集解锁 v1.2"


class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("760x500")
        self.minsize(680, 440)

        self.steam_var = tk.StringVar()
        self.status_var = tk.StringVar(value="")
        self.unlock_images_var = tk.BooleanVar(value=True)
        self.unlock_videos_var = tk.BooleanVar(value=True)
        self.unlock_gallery_var = tk.BooleanVar(value=True)
        self._char_rows: list[dict] = []

        root = ttk.Frame(self, padding=12)
        root.pack(fill="both", expand=True)

        ttk.Label(root, text="存档目录").pack(anchor="w")
        row = ttk.Frame(root)
        row.pack(fill="x", pady=(4, 8))
        self.combo = ttk.Combobox(row, textvariable=self.steam_var, state="readonly")
        self.combo.pack(side="left", fill="x", expand=True)
        ttk.Button(row, text="刷新", width=8, command=self.refresh_dirs).pack(side="left", padx=(8, 0))

        opts = ttk.Frame(root)
        opts.pack(fill="x", pady=(0, 8))
        ttk.Checkbutton(opts, text="图片（50）", variable=self.unlock_images_var).pack(side="left")
        ttk.Checkbutton(opts, text="视频（15）", variable=self.unlock_videos_var).pack(side="left", padx=(12, 0))
        ttk.Checkbutton(opts, text="相册照片", variable=self.unlock_gallery_var).pack(side="left", padx=(12, 0))

        columns = ("name", "images", "videos", "photos", "state")
        tree_wrap = ttk.Frame(root)
        tree_wrap.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(
            tree_wrap,
            columns=columns,
            show="headings",
            selectmode="extended",
            height=12,
        )
        self.tree.heading("name", text="角色")
        self.tree.heading("images", text="图片")
        self.tree.heading("videos", text="视频")
        self.tree.heading("photos", text="相册")
        self.tree.heading("state", text="状态")
        self.tree.column("name", width=160, anchor="w")
        self.tree.column("images", width=100, anchor="center")
        self.tree.column("videos", width=100, anchor="center")
        self.tree.column("photos", width=90, anchor="center")
        self.tree.column("state", width=120, anchor="w")
        scroll = ttk.Scrollbar(tree_wrap, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        btns = ttk.Frame(root)
        btns.pack(fill="x", pady=(10, 0))
        ttk.Button(btns, text="解锁选中角色", command=self.unlock_selected).pack(side="left")
        ttk.Button(btns, text="解锁全部角色", command=self.unlock_all_characters).pack(side="left", padx=(8, 0))
        ttk.Button(btns, text="全选", command=self.select_all).pack(side="left", padx=(8, 0))
        ttk.Button(btns, text="重新读取", command=self.reload_list).pack(side="left", padx=(8, 0))

        ttk.Label(
            root,
            text="每角色图集：图片 50（5阶×10）/ 视频 15（5阶×3）。请先完全退出游戏再改存档。",
            foreground="#555",
        ).pack(anchor="w", pady=(8, 0))
        ttk.Label(root, textvariable=self.status_var, foreground="#555").pack(anchor="w", pady=(4, 0))

        self.combo.bind("<<ComboboxSelected>>", lambda _e: self.reload_list())
        self.refresh_dirs()

    def _current_dir(self) -> Path | None:
        value = self.steam_var.get().strip()
        return Path(value) if value else None

    def refresh_dirs(self) -> None:
        labels = [str(p) for p in ks.find_steam_dirs()]
        self.combo["values"] = labels
        if labels:
            self.steam_var.set(labels[0])
            self.reload_list()
        else:
            self.steam_var.set("")
            self.tree.delete(*self.tree.get_children())
            self.status_var.set(f"未找到存档：{ks.DEFAULT_USERDATA}\\steam_*")

    def reload_list(self) -> None:
        steam_dir = self._current_dir()
        self.tree.delete(*self.tree.get_children())
        self._char_rows = []
        if steam_dir is None:
            return
        if not ks.collection_path(steam_dir).exists():
            self.status_var.set(f"尚无 collection.sav：{ks.collection_path(steam_dir)}")
            return
        try:
            rows = ks.list_character_status(steam_dir)
        except Exception as exc:
            messagebox.showerror(APP_TITLE, f"读取失败：\n{exc}")
            return
        for row in rows:
            if row["images_done"] and row["videos_done"]:
                state = "已完成"
            elif row["images_done"]:
                state = "缺视频"
            elif row["videos_done"]:
                state = "缺图片"
            else:
                state = "未完成"
            photos = (
                f"{row['gallery_done']}/{row['gallery_total']}"
                if row["gallery_total"]
                else "-"
            )
            item_id = self.tree.insert(
                "",
                "end",
                iid=row["id"],
                values=(
                    row["name"],
                    f"{row['images_unlocked']}/{row['images_total']}",
                    f"{row['videos_unlocked']}/{row['videos_total']}",
                    photos,
                    state,
                ),
            )
            self._char_rows.append({"iid": item_id, **row})
        done = sum(1 for row in rows if row["images_done"] and row["videos_done"])
        self.status_var.set(f"已读取 {len(rows)} 名角色，完成 {done}/{len(rows)}")

    def select_all(self) -> None:
        self.tree.selection_set(self.tree.get_children())

    def _selected_ids(self) -> list[str]:
        return list(self.tree.selection())

    def _options(self) -> tuple[bool, bool, bool] | None:
        images = self.unlock_images_var.get()
        videos = self.unlock_videos_var.get()
        gallery = self.unlock_gallery_var.get()
        if not (images or videos or gallery):
            messagebox.showwarning(APP_TITLE, "请至少勾选：图片 / 视频 / 相册照片")
            return None
        return images, videos, gallery

    def unlock_selected(self) -> None:
        ids = self._selected_ids()
        if not ids:
            messagebox.showwarning(APP_TITLE, "请先在列表中选中角色（可多选）")
            return
        self._run_unlock(ids)

    def unlock_all_characters(self) -> None:
        ids = [row["id"] for row in self._char_rows]
        if not ids:
            messagebox.showwarning(APP_TITLE, "列表为空")
            return
        self._run_unlock(ids)

    def _run_unlock(self, character_ids: list[str]) -> None:
        steam_dir = self._current_dir()
        if steam_dir is None:
            messagebox.showwarning(APP_TITLE, "未找到存档目录")
            return
        options = self._options()
        if options is None:
            return
        images, videos, gallery = options
        names = []
        catalog = ks.load_catalog()
        for character_id in character_ids:
            try:
                names.append(ks.character_by_id(character_id, catalog)["name"])
            except KeyError:
                names.append(character_id)
        preview = "、".join(names[:6]) + ("…" if len(names) > 6 else "")
        parts = []
        if images:
            parts.append("图片")
        if videos:
            parts.append("视频")
        if gallery:
            parts.append("相册")
        if not messagebox.askyesno(
            APP_TITLE,
            f"将解锁 {len(character_ids)} 名角色的{'/'.join(parts)}：\n{preview}\n\n"
            "请先完全退出游戏。继续？",
        ):
            return
        try:
            ks.unlock_characters(
                steam_dir,
                character_ids,
                unlock_images=images,
                unlock_videos=videos,
                unlock_gallery_photos=gallery,
                backup=True,
            )
        except Exception as exc:
            messagebox.showerror(APP_TITLE, f"写入失败：\n{exc}")
            return
        self.reload_list()
        self.status_var.set(f"已解锁：{preview}")
        messagebox.showinfo(APP_TITLE, f"完成：已处理 {len(character_ids)} 名角色。\n请重新打开游戏查看图集。")


def main() -> int:
    app = App()
    app.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
