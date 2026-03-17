import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import re
import os
from datetime import datetime


# ─── Theme ───────────────────────────────────────────────────────────────────
BG        = "#0f0f11"
BG2       = "#161619"
BG3       = "#1e1e23"
BORDER    = "#2a2a32"
ACCENT    = "#7c6af7"
ACCENT2   = "#5b4fcf"
TEXT      = "#e8e8f0"
TEXT2     = "#8888a0"
TEXT3     = "#555568"
SUCCESS   = "#4ade80"
WARNING   = "#f59e0b"
FONT_MAIN = ("Segoe UI", 10)
FONT_HEAD = ("Segoe UI Semibold", 11)
FONT_MONO = ("Consolas", 10)
FONT_BIG  = ("Segoe UI Semibold", 13)


def slugify(text):
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_]+", "-", text)
    text = re.sub(r"-+", "-", text)
    return text


class MDGenerator(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("MD Generator — Noctis")
        self.geometry("920x780")
        self.minsize(800, 680)
        self.configure(bg=BG)
        self._auto_slug = True
        self._build_ui()
        self._center_window()

    def _center_window(self):
        self.update_idletasks()
        w, h = self.winfo_width(), self.winfo_height()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")

    # ── UI Builder ─────────────────────────────────────────────────────────────
    def _build_ui(self):
        # ── Top Bar ──
        bar = tk.Frame(self, bg=BG2, height=54)
        bar.pack(fill="x")
        bar.pack_propagate(False)
        tk.Label(bar, text="◈", bg=BG2, fg=ACCENT,
                 font=("Segoe UI", 18)).pack(side="left", padx=(18, 6), pady=10)
        tk.Label(bar, text="MD Generator", bg=BG2, fg=TEXT,
                 font=("Segoe UI Semibold", 14)).pack(side="left", pady=10)
        tk.Label(bar, text="frontmatter + content → .md file", bg=BG2, fg=TEXT3,
                 font=FONT_MAIN).pack(side="left", padx=(10, 0), pady=14)

        # ── Separator ──
        tk.Frame(self, bg=BORDER, height=1).pack(fill="x")

        # ── Scrollable Body ──
        canvas = tk.Canvas(self, bg=BG, bd=0, highlightthickness=0)
        vsb = tk.Scrollbar(self, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        canvas.pack(fill="both", expand=True)

        self._scroll_frame = tk.Frame(canvas, bg=BG)
        self._scroll_win = canvas.create_window((0, 0), window=self._scroll_frame,
                                                 anchor="nw")
        self._scroll_frame.bind("<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>",
            lambda e: canvas.itemconfig(self._scroll_win, width=e.width))
        self.bind_all("<MouseWheel>",
            lambda e: canvas.yview_scroll(-1*(e.delta//120), "units"))

        outer = self._scroll_frame
        pad = dict(padx=28)

        # ── Section: Frontmatter ──
        self._section_label(outer, "FRONTMATTER", pad)

        grid = tk.Frame(outer, bg=BG)
        grid.pack(fill="x", **pad, pady=(0, 6))
        grid.columnconfigure(0, weight=1)
        grid.columnconfigure(1, weight=1)

        # Row 0 — Title (full width)
        self.var_title    = tk.StringVar()
        self.var_slug     = tk.StringVar()
        self.var_category = tk.StringVar()
        self.var_date     = tk.StringVar(value=datetime.now().strftime("%d %b %Y"))
        self.var_readtime = tk.StringVar(value="5 min read")
        self.var_tags     = tk.StringVar()
        self.var_featured = tk.BooleanVar(value=True)

        self.var_title.trace_add("write", self._on_title_change)
        self.var_slug.trace_add("write", self._on_slug_edit)

        tf = self._field_block(grid, "Title *", self.var_title, span=2, col=0, row=0)

        # Row 1 — Slug (full width, monospace)
        sf = self._field_block(grid, "Slug  (auto-generated)", self.var_slug,
                               span=2, col=0, row=1, mono=True)

        # Row 2 — Category | Date
        self._field_block(grid, "Category *", self.var_category, span=1, col=0, row=2)
        self._field_block(grid, "Date", self.var_date, span=1, col=1, row=2)

        # Row 3 — Read Time | Featured
        self._field_block(grid, "Read Time", self.var_readtime, span=1, col=0, row=3)
        self._featured_block(grid, col=1, row=3)

        # Row 4 — Tags (full width)
        self._field_block(grid, "Tags  (comma separated → [tag1, tag2])",
                          self.var_tags, span=2, col=0, row=4)

        # Row 5 — Excerpt (multiline, full width)
        self._excerpt_block(grid, row=5)

        # ── Separator ──
        tk.Frame(outer, bg=BORDER, height=1).pack(fill="x", padx=28, pady=(8, 16))

        # ── Section: Content ──
        self._section_label(outer, "CONTENT  (markdown body)", pad)
        self._content_block(outer, pad)

        # ── Preview strip ──
        tk.Frame(outer, bg=BORDER, height=1).pack(fill="x", padx=28, pady=(16, 10))
        self._preview_label(outer, pad)

        # ── Bottom Actions ──
        tk.Frame(outer, bg=BORDER, height=1).pack(fill="x", padx=28, pady=(10, 0))
        self._action_bar(outer)

        tk.Frame(outer, bg=BG, height=24).pack()

    # ── Helpers ────────────────────────────────────────────────────────────────
    def _section_label(self, parent, text, pad):
        row = tk.Frame(parent, bg=BG)
        row.pack(fill="x", **pad, pady=(18, 8))
        tk.Label(row, text=text, bg=BG, fg=TEXT3,
                 font=("Segoe UI Semibold", 9)).pack(side="left")
        tk.Frame(row, bg=BORDER, height=1).pack(side="left", fill="x", expand=True, padx=(10, 0))

    def _field_block(self, parent, label, var, span, col, row, mono=False):
        f = tk.Frame(parent, bg=BG)
        cs, ce = col, col + span
        f.grid(row=row, column=col, columnspan=span, sticky="ew",
               padx=(0, 10 if col == 0 and span == 1 else 0), pady=(0, 10))

        tk.Label(f, text=label, bg=BG, fg=TEXT2,
                 font=("Segoe UI", 9)).pack(anchor="w", pady=(0, 4))

        entry_f = tk.Frame(f, bg=BORDER, bd=0)
        entry_f.pack(fill="x")
        inner = tk.Frame(entry_f, bg=BG3, bd=0)
        inner.pack(fill="x", padx=1, pady=1)

        font = FONT_MONO if mono else FONT_MAIN
        e = tk.Entry(inner, textvariable=var, bg=BG3, fg=TEXT,
                     insertbackground=ACCENT, relief="flat",
                     font=font, bd=0)
        e.pack(fill="x", padx=10, pady=8)

        def on_focus_in(ev):  entry_f.configure(bg=ACCENT)
        def on_focus_out(ev): entry_f.configure(bg=BORDER)
        e.bind("<FocusIn>",  on_focus_in)
        e.bind("<FocusOut>", on_focus_out)
        return f

    def _featured_block(self, parent, col, row):
        f = tk.Frame(parent, bg=BG)
        f.grid(row=row, column=col, sticky="ew", padx=(10, 0), pady=(0, 10))
        tk.Label(f, text="Featured", bg=BG, fg=TEXT2,
                 font=("Segoe UI", 9)).pack(anchor="w", pady=(0, 4))

        toggle_f = tk.Frame(f, bg=BG3, bd=0)
        toggle_f.pack(fill="x")

        self._toggle_true  = tk.Button(toggle_f, text="✓  true",
            bg=ACCENT, fg="white", relief="flat", font=FONT_MAIN,
            padx=18, pady=7, cursor="hand2",
            command=lambda: self._set_featured(True))
        self._toggle_false = tk.Button(toggle_f, text="✗  false",
            bg=BG3, fg=TEXT2, relief="flat", font=FONT_MAIN,
            padx=18, pady=7, cursor="hand2",
            command=lambda: self._set_featured(False))
        self._toggle_true.pack(side="left", fill="x", expand=True)
        self._toggle_false.pack(side="left", fill="x", expand=True)

    def _set_featured(self, val):
        self.var_featured.set(val)
        if val:
            self._toggle_true.configure(bg=ACCENT, fg="white")
            self._toggle_false.configure(bg=BG3, fg=TEXT2)
        else:
            self._toggle_true.configure(bg=BG3, fg=TEXT2)
            self._toggle_false.configure(bg=WARNING, fg="white")

    def _excerpt_block(self, parent, row):
        f = tk.Frame(parent, bg=BG)
        f.grid(row=row, column=0, columnspan=2, sticky="ew", pady=(0, 10))
        tk.Label(f, text="Excerpt *", bg=BG, fg=TEXT2,
                 font=("Segoe UI", 9)).pack(anchor="w", pady=(0, 4))

        border = tk.Frame(f, bg=BORDER)
        border.pack(fill="x")
        inner = tk.Frame(border, bg=BG3)
        inner.pack(fill="x", padx=1, pady=1)

        self.txt_excerpt = tk.Text(inner, bg=BG3, fg=TEXT, insertbackground=ACCENT,
                                   relief="flat", font=FONT_MAIN, bd=0,
                                   height=3, wrap="word")
        self.txt_excerpt.pack(fill="x", padx=10, pady=8)

        def fi(ev): border.configure(bg=ACCENT)
        def fo(ev): border.configure(bg=BORDER)
        self.txt_excerpt.bind("<FocusIn>",  fi)
        self.txt_excerpt.bind("<FocusOut>", fo)

    def _content_block(self, parent, pad):
        f = tk.Frame(parent, bg=BG)
        f.pack(fill="x", **pad)

        border = tk.Frame(f, bg=BORDER)
        border.pack(fill="x")
        inner = tk.Frame(border, bg=BG3)
        inner.pack(fill="x", padx=1, pady=1)

        self.txt_content = tk.Text(inner, bg=BG3, fg=TEXT, insertbackground=ACCENT,
                                   relief="flat", font=FONT_MONO, bd=0,
                                   height=18, wrap="word",
                                   tabs=("0.5c",))
        sb = tk.Scrollbar(inner, command=self.txt_content.yview, bg=BG3,
                          troughcolor=BG3, activebackground=ACCENT)
        self.txt_content.configure(yscrollcommand=sb.set)
        self.txt_content.pack(side="left", fill="both", expand=True, padx=10, pady=8)
        sb.pack(side="right", fill="y", padx=(0, 4))

        def fi(ev): border.configure(bg=ACCENT)
        def fo(ev): border.configure(bg=BORDER)
        self.txt_content.bind("<FocusIn>",  fi)
        self.txt_content.bind("<FocusOut>", fo)

    def _preview_label(self, parent, pad):
        f = tk.Frame(parent, bg=BG)
        f.pack(fill="x", **pad, pady=(0, 4))
        tk.Label(f, text="PREVIEW", bg=BG, fg=TEXT3,
                 font=("Segoe UI Semibold", 9)).pack(anchor="w", pady=(0, 6))

        self.lbl_preview = tk.Label(f, text="Fill in the fields above and click Generate.",
                                    bg=BG2, fg=TEXT2, font=FONT_MONO,
                                    justify="left", anchor="w", padx=14, pady=10,
                                    wraplength=800)
        self.lbl_preview.pack(fill="x")

    def _action_bar(self, parent):
        bar = tk.Frame(parent, bg=BG)
        bar.pack(fill="x", padx=28, pady=(14, 0))

        # Clear button
        btn_clear = tk.Button(bar, text="↺  Clear All", bg=BG3, fg=TEXT2,
                              relief="flat", font=FONT_MAIN,
                              padx=18, pady=10, cursor="hand2",
                              command=self._clear_all,
                              activebackground=BG2, activeforeground=TEXT)
        btn_clear.pack(side="left")

        # Char counter
        self.lbl_char = tk.Label(bar, text="", bg=BG, fg=TEXT3, font=("Segoe UI", 9))
        self.lbl_char.pack(side="left", padx=16)

        # Generate button
        btn_gen = tk.Button(bar, text="⬡  Generate .md",
                            bg=ACCENT, fg="white",
                            activebackground=ACCENT2, activeforeground="white",
                            relief="flat", font=("Segoe UI Semibold", 11),
                            padx=28, pady=11, cursor="hand2",
                            command=self._generate)
        btn_gen.pack(side="right")

        self.txt_content.bind("<KeyRelease>", self._update_counter)
        self.txt_excerpt.bind("<KeyRelease>", self._update_counter)

    # ── Logic ──────────────────────────────────────────────────────────────────
    def _on_title_change(self, *_):
        if self._auto_slug:
            self.var_slug.set(slugify(self.var_title.get()))

    def _on_slug_edit(self, *_):
        # If user manually edits slug, stop auto-generating
        expected = slugify(self.var_title.get())
        if self.var_slug.get() != expected:
            self._auto_slug = False

    def _update_counter(self, *_):
        chars = len(self.txt_content.get("1.0", "end-1c"))
        words = len(self.txt_content.get("1.0", "end-1c").split())
        self.lbl_char.configure(text=f"{words} words · {chars} chars")

    def _parse_tags(self, raw):
        tags = [t.strip() for t in raw.replace(";", ",").split(",") if t.strip()]
        return "[" + ", ".join(tags) + "]"

    def _build_frontmatter(self):
        title    = self.var_title.get().strip()
        slug     = self.var_slug.get().strip()
        category = self.var_category.get().strip()
        date     = self.var_date.get().strip()
        readtime = self.var_readtime.get().strip()
        tags_raw = self.var_tags.get().strip()
        excerpt  = self.txt_excerpt.get("1.0", "end-1c").strip()
        featured = str(self.var_featured.get()).lower()
        tags     = self._parse_tags(tags_raw)

        return (
            f"---\n"
            f"title: {title}\n"
            f"slug: {slug}\n"
            f"category: {category}\n"
            f"date: {date}\n"
            f"readTime: {readtime}\n"
            f"tags: {tags}\n"
            f"excerpt: {excerpt}\n"
            f"featured: {featured}\n"
            f"---"
        ), title, slug

    def _validate(self):
        errors = []
        if not self.var_title.get().strip():    errors.append("• Title")
        if not self.var_category.get().strip(): errors.append("• Category")
        if not self.txt_excerpt.get("1.0", "end-1c").strip(): errors.append("• Excerpt")
        return errors

    def _generate(self):
        errors = self._validate()
        if errors:
            messagebox.showwarning("Incomplete",
                "Kolom berikut wajib diisi:\n\n" + "\n".join(errors))
            return

        fm, title, slug = self._build_frontmatter()
        content = self.txt_content.get("1.0", "end-1c").strip()
        md = fm + ("\n\n" + content if content else "")

        # Update preview
        preview = fm[:500] + ("…" if len(fm) > 500 else "")
        self.lbl_preview.configure(text=preview, fg=TEXT)

        # Save dialog
        default_name = (slug or slugify(title) or "output") + ".md"
        path = filedialog.asksaveasfilename(
            defaultextension=".md",
            initialfile=default_name,
            filetypes=[("Markdown files", "*.md"), ("All files", "*.*")],
            title="Simpan file .md"
        )
        if not path:
            return

        with open(path, "w", encoding="utf-8") as f:
            f.write(md)

        fname = os.path.basename(path)
        messagebox.showinfo("✓ Berhasil",
            f"File berhasil disimpan!\n\n{fname}\n\n{path}")

    def _clear_all(self):
        if not messagebox.askyesno("Clear All", "Reset semua field?"):
            return
        self.var_title.set("")
        self.var_slug.set("")
        self.var_category.set("")
        self.var_date.set(datetime.now().strftime("%d %b %Y"))
        self.var_readtime.set("5 min read")
        self.var_tags.set("")
        self.var_featured.set(True)
        self._set_featured(True)
        self.txt_excerpt.delete("1.0", "end")
        self.txt_content.delete("1.0", "end")
        self.lbl_preview.configure(
            text="Fill in the fields above and click Generate.", fg=TEXT2)
        self.lbl_char.configure(text="")
        self._auto_slug = True


if __name__ == "__main__":
    app = MDGenerator()
    app.mainloop()
