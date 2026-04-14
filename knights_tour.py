"""
Knight's Tour - Interactive Visualizer
Run with: python knights_tour.py
Requires: Python 3 (tkinter is built-in, no installs needed)

Controls:
  - Click any square to pick a starting position
  - Animate / Pause / Reset buttons
  - Speed slider to control animation speed
  - Show All to instantly reveal the full path
  - Toggle Numbers to hide/show step counts
"""

import tkinter as tk
from tkinter import ttk
import time


N = 8
CELL = 70          # pixels per cell
MARGIN = 40        # board margin for labels
ANIM_MIN = 20      # ms minimum delay
ANIM_MAX = 500     # ms maximum delay

MOVE_X = [2,  1, -1, -2, -2, -1,  1,  2]
MOVE_Y = [1,  2,  2,  1, -1, -2, -2, -1]

FILES = list("ABCDEFGH")
RANKS = list("87654321")

# ── Colors ─────────────────────────────────────────────────────────────────────
BG          = "#0d0d14"
LIGHT_SQ    = "#e8d5a3"
DARK_SQ     = "#8a6030"
GOLD        = "#d4a843"
GOLD_DIM    = "#8a6820"
LABEL_COL   = "#6a5f40"
TEXT_DARK   = "#1a1208"
TEXT_LIGHT  = "#fff8e8"
BTN_GREEN   = "#3a6030"
BTN_RED     = "#7a3030"
BTN_BLUE    = "#303860"
BTN_PURPLE  = "#402050"
BTN_BROWN   = "#3a3020"
STATUS_COL  = "#8a7a5a"
PANEL_BG    = "#13131e"
PATH_COL    = "#4488cc"

# ── Algorithm ──────────────────────────────────────────────────────────────────
def is_valid(x, y, board):
    return 0 <= x < N and 0 <= y < N and board[x][y] == -1

def get_degree(x, y, board):
    return sum(1 for i in range(8) if is_valid(x + MOVE_X[i], y + MOVE_Y[i], board))

def solve(start_x, start_y):
    """Warnsdorff's heuristic. Returns (board, path) or None."""
    board = [[-1] * N for _ in range(N)]
    cx, cy = start_x, start_y
    board[cx][cy] = 0
    path = [(cx, cy)]

    for step in range(1, N * N):
        best_deg, best_i = 9, -1
        for i in range(8):
            nx, ny = cx + MOVE_X[i], cy + MOVE_Y[i]
            if is_valid(nx, ny, board):
                d = get_degree(nx, ny, board)
                if d < best_deg:
                    best_deg, best_i = d, i
        if best_i == -1:
            return None
        cx += MOVE_X[best_i]
        cy += MOVE_Y[best_i]
        board[cx][cy] = step
        path.append((cx, cy))

    return board, path

# ── Color helpers ──────────────────────────────────────────────────────────────
def lerp_color(t, c1, c2):
    """Linearly interpolate between two hex colors."""
    r1, g1, b1 = int(c1[1:3],16), int(c1[3:5],16), int(c1[5:7],16)
    r2, g2, b2 = int(c2[1:3],16), int(c2[3:5],16), int(c2[5:7],16)
    r = int(r1 + t * (r2 - r1))
    g = int(g1 + t * (g2 - g1))
    b = int(b1 + t * (b2 - b1))
    return f"#{r:02x}{g:02x}{b:02x}"

STEP_COLOR_START = "#2040a0"   # deep blue
STEP_COLOR_END   = "#c88020"   # gold

def step_color(step, total=N*N-1):
    t = step / max(total, 1)
    return lerp_color(t, STEP_COLOR_START, STEP_COLOR_END)

# ── Main App ───────────────────────────────────────────────────────────────────
class KnightsTourApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Knight's Tour")
        self.root.configure(bg=BG)
        self.root.resizable(False, False)

        self.start = (0, 0)
        self.solution = None        # (board, path)
        self.revealed = -1          # steps shown (-1 = all)
        self.animating = False
        self.show_nums = True
        self._anim_id = None

        self._build_ui()
        self._do_solve(0, 0)
        self._draw()

    # ── UI Construction ────────────────────────────────────────────────────────
    def _build_ui(self):
        # Title
        title = tk.Label(self.root, text="♞  KNIGHT'S TOUR",
                         bg=BG, fg=GOLD,
                         font=("Georgia", 22, "bold"),
                         pady=12)
        title.pack()

        subtitle = tk.Label(self.root,
                            text="Click any square to choose a starting position",
                            bg=BG, fg=LABEL_COL,
                            font=("Georgia", 11, "italic"))
        subtitle.pack()

        # Canvas
        canvas_size = N * CELL + MARGIN * 2
        self.canvas = tk.Canvas(self.root,
                                width=canvas_size, height=canvas_size,
                                bg=BG, highlightthickness=0)
        self.canvas.pack(padx=20, pady=(10, 0))
        self.canvas.bind("<Button-1>", self._on_click)
        self.canvas.bind("<Motion>", self._on_hover)
        self.canvas.bind("<Leave>", self._on_leave)
        self.hover_cell = None

        # Control panel
        panel = tk.Frame(self.root, bg=PANEL_BG, pady=14, padx=20)
        panel.pack(fill="x", padx=0, pady=0)

        btn_row = tk.Frame(panel, bg=PANEL_BG)
        btn_row.pack()

        self.anim_btn = self._btn(btn_row, "▶  ANIMATE", BTN_GREEN, self._toggle_anim)
        self.anim_btn.pack(side="left", padx=6)

        self._btn(btn_row, "↺  RESET",    BTN_BROWN,  self._reset).pack(side="left", padx=6)
        self._btn(btn_row, "⚡  SHOW ALL", BTN_BLUE,   self._show_all).pack(side="left", padx=6)

        self.num_btn = self._btn(btn_row, "🔢  HIDE NUMS", BTN_PURPLE, self._toggle_nums)
        self.num_btn.pack(side="left", padx=6)

        # Speed slider
        speed_row = tk.Frame(panel, bg=PANEL_BG)
        speed_row.pack(pady=(12, 0))

        tk.Label(speed_row, text="Speed:", bg=PANEL_BG, fg=STATUS_COL,
                 font=("Georgia", 11)).pack(side="left", padx=(0,8))

        self.speed_var = tk.IntVar(value=70)
        slider = ttk.Scale(speed_row, from_=1, to=100,
                           orient="horizontal", length=180,
                           variable=self.speed_var)
        slider.pack(side="left")

        # Step scrubber
        scrub_row = tk.Frame(panel, bg=PANEL_BG)
        scrub_row.pack(pady=(8, 0))

        tk.Label(scrub_row, text="Step:", bg=PANEL_BG, fg=LABEL_COL,
                 font=("Georgia", 11)).pack(side="left", padx=(0,8))

        self.scrub_var = tk.IntVar(value=-1)
        self.scrubber = ttk.Scale(scrub_row, from_=-1, to=N*N-1,
                                  orient="horizontal", length=200,
                                  variable=self.scrub_var,
                                  command=self._on_scrub)
        self.scrubber.pack(side="left")

        self.scrub_label = tk.Label(scrub_row, text="—", bg=PANEL_BG,
                                    fg=LABEL_COL, font=("Georgia", 11), width=4)
        self.scrub_label.pack(side="left", padx=6)

        # Status bar
        self.status_var = tk.StringVar(value="")
        status = tk.Label(self.root, textvariable=self.status_var,
                          bg=BG, fg=STATUS_COL,
                          font=("Georgia", 11, "italic"), pady=10)
        status.pack()

    def _btn(self, parent, text, color, command):
        return tk.Button(parent, text=text, command=command,
                         bg=color, fg="#f0e8d0",
                         font=("Georgia", 10, "bold"),
                         relief="flat", bd=0,
                         padx=14, pady=7,
                         activebackground=color,
                         activeforeground="#ffffff",
                         cursor="hand2")

    # ── Solve ──────────────────────────────────────────────────────────────────
    def _do_solve(self, sx, sy):
        self.start = (sx, sy)
        result = solve(sx, sy)
        self.solution = result
        self.revealed = -1
        self.scrub_var.set(-1)
        self._update_status()

    # ── Drawing ────────────────────────────────────────────────────────────────
    def _draw(self):
        c = self.canvas
        c.delete("all")

        board, path = self.solution if self.solution else (None, None)
        rev = self.revealed

        # File/Rank labels
        for i, lbl in enumerate(FILES):
            x = MARGIN + i * CELL + CELL // 2
            c.create_text(x, MARGIN // 2, text=lbl,
                          fill=LABEL_COL, font=("Georgia", 11, "bold"))
            c.create_text(x, MARGIN + N * CELL + MARGIN // 2, text=lbl,
                          fill=LABEL_COL, font=("Georgia", 11, "bold"))
        for i, lbl in enumerate(RANKS):
            y = MARGIN + i * CELL + CELL // 2
            c.create_text(MARGIN // 2, y, text=lbl,
                          fill=LABEL_COL, font=("Georgia", 11, "bold"))
            c.create_text(MARGIN + N * CELL + MARGIN // 2, y, text=lbl,
                          fill=LABEL_COL, font=("Georgia", 11, "bold"))

        # Board border
        c.create_rectangle(MARGIN, MARGIN,
                           MARGIN + N * CELL, MARGIN + N * CELL,
                           outline=GOLD_DIM, width=3)

        # Cells
        for r in range(N):
            for col in range(N):
                x0 = MARGIN + col * CELL
                y0 = MARGIN + r * CELL
                x1, y1 = x0 + CELL, y0 + CELL

                step = board[r][col] if board else -1
                is_light = (r + col) % 2 == 0
                is_hover = self.hover_cell == (r, col)
                is_start = self.start == (r, col)

                # Base square color
                if is_hover:
                    bg_col = GOLD
                elif board and step >= 0 and (rev == -1 or step <= rev):
                    bg_col = step_color(step)
                else:
                    bg_col = LIGHT_SQ if is_light else DARK_SQ

                c.create_rectangle(x0, y0, x1, y1,
                                   fill=bg_col, outline="", width=0)

                # Start marker when not revealed
                if is_start and rev == -1:
                    c.create_rectangle(x0+2, y0+2, x1-2, y1-2,
                                       outline=GOLD, width=2, fill="")

                # Step number
                if self.show_nums and board and step >= 0 and (rev == -1 or step <= rev):
                    t = step / (N * N - 1)
                    txt_col = TEXT_LIGHT if t > 0.4 else TEXT_DARK
                    cx_ = x0 + CELL // 2
                    cy_ = y0 + CELL // 2
                    c.create_text(cx_, cy_, text=str(step),
                                  fill=txt_col, font=("Georgia", 12, "bold"))

        # Path lines
        if path:
            end = len(path) if rev == -1 else min(rev + 1, len(path))
            pts = path[:end]
            for i in range(1, len(pts)):
                pr, pc = pts[i-1]
                nr, nc = pts[i]
                x1_ = MARGIN + pc * CELL + CELL // 2
                y1_ = MARGIN + pr * CELL + CELL // 2
                x2_ = MARGIN + nc * CELL + CELL // 2
                y2_ = MARGIN + nr * CELL + CELL // 2
                t = i / (N * N - 1)
                col_line = step_color(i)
                c.create_line(x1_, y1_, x2_, y2_,
                              fill=col_line, width=2,
                              stipple="gray50")

        # Knight piece
        knight_pos = None
        if path:
            if rev == -1:
                knight_pos = path[-1]
            elif rev >= 0:
                knight_pos = path[rev]
            elif rev == -1 and not self.animating:
                knight_pos = self.start

        if knight_pos is None and rev == -1 and not self.animating:
            knight_pos = self.start

        if knight_pos:
            kr, kc = knight_pos
            kx = MARGIN + kc * CELL + CELL // 2
            ky = MARGIN + kr * CELL + CELL // 2
            c.create_text(kx, ky, text="♞",
                          font=("Arial", 32), fill="#f0e8d0")

    def _update_status(self):
        if not self.solution:
            self.status_var.set("No solution found from this square.")
            return
        _, path = self.solution
        sx, sy = self.start
        if self.revealed == -1:
            self.status_var.set(
                f"Starting at {FILES[sy]}{RANKS[sx]} — press Animate to begin"
            )
        elif self.revealed == N * N - 1:
            self.status_var.set("✓ Tour complete! All 64 squares visited.")
        else:
            pr, pc = path[self.revealed]
            self.status_var.set(
                f"Step {self.revealed + 1} of {N*N} — "
                f"{FILES[sy]}{RANKS[sx]} → {FILES[pc]}{RANKS[pr]}"
            )

    # ── Events ─────────────────────────────────────────────────────────────────
    def _on_click(self, event):
        if self.animating:
            return
        col = (event.x - MARGIN) // CELL
        row = (event.y - MARGIN) // CELL
        if 0 <= row < N and 0 <= col < N:
            self._do_solve(row, col)
            self._draw()

    def _on_hover(self, event):
        col = (event.x - MARGIN) // CELL
        row = (event.y - MARGIN) // CELL
        cell = (row, col) if (0 <= row < N and 0 <= col < N) else None
        if cell != self.hover_cell:
            self.hover_cell = cell
            self._draw()

    def _on_leave(self, event):
        self.hover_cell = None
        self._draw()

    def _on_scrub(self, val):
        if self.animating:
            return
        self.revealed = int(float(val))
        lbl = "—" if self.revealed == -1 else str(self.revealed)
        self.scrub_label.config(text=lbl)
        self._update_status()
        self._draw()

    # ── Controls ───────────────────────────────────────────────────────────────
    def _toggle_anim(self):
        if self.animating:
            self._pause()
        else:
            self._play()

    def _play(self):
        if not self.solution:
            return
        if self.revealed >= N * N - 1:
            self.revealed = -1
        self.animating = True
        self.anim_btn.config(text="⏸  PAUSE", bg=BTN_RED)
        self._step_anim()

    def _pause(self):
        self.animating = False
        self.anim_btn.config(text="▶  ANIMATE", bg=BTN_GREEN)
        if self._anim_id:
            self.root.after_cancel(self._anim_id)

    def _step_anim(self):
        if not self.animating:
            return
        self.revealed = min(self.revealed + 1, N * N - 1)
        self.scrub_var.set(self.revealed)
        self.scrub_label.config(text=str(self.revealed))
        self._update_status()
        self._draw()

        if self.revealed >= N * N - 1:
            self._pause()
            return

        speed = self.speed_var.get()          # 1–100
        delay = int(ANIM_MAX - (speed / 100) * (ANIM_MAX - ANIM_MIN))
        self._anim_id = self.root.after(delay, self._step_anim)

    def _reset(self):
        self._pause()
        self.revealed = -1
        self.scrub_var.set(-1)
        self.scrub_label.config(text="—")
        self._update_status()
        self._draw()

    def _show_all(self):
        self._pause()
        self.revealed = N * N - 1
        self.scrub_var.set(N * N - 1)
        self.scrub_label.config(text=str(N * N - 1))
        self._update_status()
        self._draw()

    def _toggle_nums(self):
        self.show_nums = not self.show_nums
        self.num_btn.config(text="🔢  SHOW NUMS" if not self.show_nums else "🔢  HIDE NUMS")
        self._draw()


# ── Entry point ────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    root = tk.Tk()
    app = KnightsTourApp(root)
    root.mainloop()
