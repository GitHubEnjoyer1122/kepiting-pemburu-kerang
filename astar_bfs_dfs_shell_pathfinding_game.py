"""
Kepiting Pemburu Kerang - Adu Algoritma A* vs BFS vs DFS
--------------------------------------------------------
Jalankan:  pip install pygame   lalu   python kerang_astar.py

Tiga kepiting berlomba menuju SATU kerang (titik awal + kerang diacak tiap ronde, seperti mode analisis): Merah = A*, Biru = BFS, Kuning = DFS.
Ronde baru dimulai setelah ketiganya sampai; yang tiba paling dulu dapat 1 poin.

Pemindai (kotak di peta) tidak pernah menembus rintangan. DFS mundur selangkah demi
selangkah kalau buntu; BFS dan A* berjalan lewat pohon pencarian menuju node berikutnya.
Berpindah/mundur lebih murah daripada memeriksa node (RELOC_COST).
PHYSICAL_SCAN = False mengembalikan perilaku lama (A* dan BFS meloncat).

Tingkat kesulitan = kedalaman = jumlah langkah terpendek kepiting merah ke kerang
(diatur dengan slider di menu).

Analisis N percobaan tanpa animasi: tekan F di dalam game. Ronde yang sudah/sedang ditonton ikut dihitung real-time,
sisanya dilengkapi otomatis sampai total N.
Tekan H di menu untuk panduan semua tombol, dan H di dalam game untuk daftar tombol saat bermain.
"""
import heapq
import math
import random
import sys
import time
from collections import deque

import pygame


# ===== 1. KONFIGURASI =====

# ---- Ukuran layar ----
COLS, ROWS = 32, 20
CELL = 30
HUD_H = 72
MAP_W, MAP_H = COLS * CELL, ROWS * CELL
W, H = MAP_W, MAP_H + HUD_H

# ---- Gerakan ----
SQ2 = math.sqrt(2)
DIRS4 = [(1, 0), (-1, 0), (0, 1), (0, -1)]
DIRS_DIAG = [(1, 1), (1, -1), (-1, 1), (-1, -1)]

# ---- Warna ----
SAND, SAND2 = (240, 221, 172), (235, 214, 163)
HUD_BG = (24, 52, 74)
WHITE = (255, 255, 255)
MINT = (150, 235, 190)          # aksen hijau (garis tepi, judul panel)
GOLD = (255, 220, 120)          # aksen kuning (judul kolom, info)
PANEL_BG = (20, 44, 66)
TEXT_SOFT = (200, 225, 245)
TEXT_DIM = (170, 200, 225)
TEXT_FAINT = (160, 190, 215)

# ---- Kecepatan dan jeda (sengaja pelan) ----
EXPLORE_RATE = 14.0             # langkah pemindai per detik
WALK_SPEED = 2.5                 # sel per detik
FOUND_PAUSE = 1.0               # jeda setelah jalur ketemu, sebelum kepiting jalan
COLLECT_PAUSE = 4.0             # jeda setelah semua kepiting sampai
FAST_FORWARD = 10.0             # kelipatan kecepatan saat SHIFT dinyalakan

# ---- Pemindai ----
PHYSICAL_SCAN = True            # True = pemindai A* dan BFS berjalan lewat sel kosong (tidak meloncat)
RELOC_COST = 0.125              # "harga" satu langkah pindah/mundur dibanding memeriksa 1 node (=1.0). Harus > 0

# ---- Kedalaman (tingkat kesulitan) ----
DEPTH_MIN = 2
DEFAULT_DEPTH = 12              # batas atas dihitung otomatis dari peta

# ---- Analisis ----
TRIAL_OPTIONS = [1, 5, 10, 25]
DEFAULT_TRIALS = 5
ROWS_VIS = 5                    # jumlah percobaan (tiap percobaan = 3 baris: A*, BFS, DFS) yang tampak sekaligus
SEARCH_GUARD = 100000           # batas langkah per pencarian (pengaman)


# ===== 2. PETA  (tetap, tidak random) =====
# '.' kosong | '#' batu | 'c' karang | 'S' posisi awal kepiting merah
# (ketiga kepiting mulai dari sel 'S' yang sama supaya adil)
MAPS = [
    {
        "name": "TELUK LAPANG",
        "desc": "Dasar laut terbuka, rintangan tersebar",
        "color": (84, 184, 120),
        "map": [
            "................................",
            ".............#..................",
            ".......cc.......................",
            ".......cc.......................",
            "........................#.......",
            "............#.......c...........",
            ".........##.........c.....cc....",
            ".........##.........c.....cc....",
            "....................c.....cc....",
            "....................c...........",
            "..S..........#..................",
            ".........................c......",
            ".................c..............",
            "...................##...........",
            "...................##........#..",
            ".......###.........##..c........",
            ".......###......................",
            "................................",
            ".............cc...cc...........c",
            "#####....##..ccccccc............",
        ],
    },
    {
        "name": "LORONG BATU",
        "desc": "Dinding padat dengan banyak jalan buntu",
        "color": (220, 90, 80),
        "map": [
            "......ccc.......c.....#.....#...",
            "......#.........c..####.........",
            "...#.cccc.......c.....#...######",
            "...#..#.........c....##....c....",
            "...#..#.....###.c....##..c.c....",
            "......#.....###......#.....c..##",
            "##....#.#######.c.............##",
            "##..c..#.####...c........c...###",
            ".#........cccc..c.#...........c#",
            "....#####...cc..c........#####c#",
            "..S....................#...#ccc.",
            "...................##.cc...#cc..",
            "..........#cc......###cc...#....",
            ".....#.....cc....#####cc...#....",
            ".................######.......#.",
            "##..................c##c......#.",
            "##...##########......##c......##",
            "##......##c..........##c......#.",
            "###c....##c.....#....##c...#..#.",
            "#.......##c.....#....##c........",
        ],
    },
    {
        "name": "ATOL",
        "desc": "Empat cincin karang, tiap cincin satu celah",
        "color": (90, 170, 220),
        "map": [
            "................................",
            "...#######################.##...",
            ".#.#........................#..#",
            "c..#.cccccccccccccccccccccc.#...",
            "...#.c....................c.#.c.",
            "..c#.c.################.#.c.#...",
            "#..#.c.#................#.c.#...",
            "...#.c.#.cccccccccccccc.#.c.#...",
            "...#.c.#.c............c.#.c.#c..",
            "...#.c.#.c............c.#.c.#...",
            ".S.#.c.#.c............c.#.c.#.#.",
            "...#.c.#.c............c.#.c.#...",
            "...#.c.#.c.cccccccccccc.#.c.#..c",
            "...#.c.#................#.c.#...",
            "..##.c.##################.c.##..",
            ".c.#.c....................c.#...",
            "...#.c.cccccccccccccccccccc.#.c.",
            "..c#........................#...",
            "c..##########################...",
            "................................",
        ],
    },
]


# ===== 3. FUNGSI BANTU GRID =====
def parse_map(rows):
    """Ubah teks peta jadi grid (0 kosong, 1 batu, 2 karang) dan tiga titik awal kepiting."""
    grid = [[{"#": 1, "c": 2}.get(ch, 0) for ch in row] for row in rows]
    sx, sy = next((x, y) for y, row in enumerate(rows) for x, ch in enumerate(row) if ch == "S")
    return grid, [(sx, sy)] * 3          # tiga kepiting, satu titik awal


def grid_moves(diagonal):
    """Daftar gerakan (dx, dy, biaya). Dipakai bersama oleh algoritma pencarian dan pengukur kedalaman."""
    moves = [(dx, dy, 1.0) for dx, dy in DIRS4]
    if diagonal:
        moves += [(dx, dy, SQ2) for dx, dy in DIRS_DIAG]
    return moves


def grid_neighbors(grid, cur, moves):
    """Tetangga yang boleh dilalui dari `cur`. Gerak diagonal tidak boleh memotong sudut rintangan."""
    rows, cols = len(grid), len(grid[0])
    x, y = cur
    for dx, dy, cost in moves:
        nx, ny = x + dx, y + dy
        if not (0 <= nx < cols and 0 <= ny < rows) or grid[ny][nx]:
            continue
        if dx and dy and (grid[y][nx] or grid[ny][x]):
            continue
        yield (nx, ny), cost


def depth_map(grid, start, diagonal):
    """KEDALAMAN tiap sel = jumlah langkah terpendek dari start (kedalaman level BFS).
    Hanya sel yang terjangkau yang ada di hasil."""
    moves = grid_moves(diagonal)
    depth = {start: 0}
    queue = deque([start])
    while queue:
        cur = queue.popleft()
        for nxt, _ in grid_neighbors(grid, cur, moves):
            if nxt not in depth:
                depth[nxt] = depth[cur] + 1
                queue.append(nxt)
    return depth


def step_cost(a, b):
    """Biaya satu langkah antara dua sel bersebelahan (diagonal = akar 2)."""
    return SQ2 if (a[0] != b[0] and a[1] != b[1]) else 1.0


def path_cost(path):
    return sum(step_cost(a, b) for a, b in zip(path, path[1:]))


def center(c):
    """Titik tengah sel (dalam piksel)."""
    return (c[0] * CELL + CELL // 2, c[1] * CELL + CELL // 2)


# ===== 4. ALGORITMA PENCARIAN  (satu langkah pemindai per step, supaya bisa dianimasikan) =====
class GridSearch:
    """Dasar semua algoritma.

    step() melakukan SATU langkah pemindai: memeriksa satu node baru, ATAU berpindah satu sel
    menuju node berikutnya (relocating=True). Pemindai tidak pernah meloncat melewati rintangan.
    """
    RELOC_NAME = "pindah"       # sebutan langkah berpindah tanpa memeriksa node baru

    def __init__(self, grid, start, goal, diagonal=True):
        self.grid, self.start, self.goal, self.diagonal = grid, start, goal, diagonal
        self.moves = grid_moves(diagonal)
        self.closed = set()        # node yang sudah diperiksa
        self.parent = {}           # pohon pencarian
        self.current = None        # posisi pemindai (node yang baru diperiksa / sel yang sedang dilewati)
        self.cursor = None         # posisi pemindai terakhir yang sah (untuk menghitung rute pindah)
        self.travel = deque()      # sisa rute pindah menuju node berikutnya
        self.relocating = False    # True saat langkah ini hanya berpindah/mundur
        self.relocations = 0       # jumlah langkah berpindah/mundur saat eksplorasi
        self.last_cost = 1.0       # waktu animasi yang dipakai langkah terakhir (1.0 periksa node, RELOC_COST pindah)
        self.done = False
        self.path = None           # terisi kalau jalur ketemu

    def move_steps(self):
        """Total langkah dari posisi awal ke kerang pada jalur akhir yang ditemukan."""
        return max(len(self.path) - 1, 0) if self.path else 0

    # ---- antarmuka untuk animasi dan analisis ----
    def frontier(self):
        """Kandidat node berikutnya (untuk digambar)."""
        return []

    def open_size(self):
        """Isi struktur data pencarian saat ini (antrean/tumpukan/open list). Dipakai untuk analisis memori."""
        return 0

    def work(self):
        """Total waktu animasi yang dipakai (node baru + langkah pindah x RELOC_COST). Menentukan waktu eksplorasi."""
        return len(self.closed) + self.relocations * RELOC_COST

    def step(self):
        raise NotImplementedError

    # ---- bantu ----
    def neighbors(self, cur):
        return grid_neighbors(self.grid, cur, self.moves)

    def route(self):
        """Rute dari pemindai kembali ke titik awal lewat pohon pencarian (selalu lewat sel kosong)."""
        out, cur = [], self.current
        while cur is not None:
            out.append(cur)
            cur = self.parent.get(cur)
        return out

    def build_path(self, cur):
        path = [cur]
        while cur in self.parent:
            cur = self.parent[cur]
            path.append(cur)
        path.reverse()
        self.path = path
        self.done = True

    def tree_route(self, a, b):
        """Rute di pohon pencarian dari a ke b (naik ke leluhur bersama, lalu turun). Tidak memuat a.
        Semua sel di dalamnya kosong dan bersebelahan, jadi tidak mungkin menembus rintangan."""
        up, c = [], a
        while c is not None:
            up.append(c)
            c = self.parent.get(c)
        index = {cell: i for i, cell in enumerate(up)}
        down, c = [], b
        while c not in index:
            down.append(c)
            c = self.parent[c]
        return up[1:index[c] + 1] + down[::-1]

    def approach(self, target):
        """Gerakkan pemindai SATU sel menuju `target`.
        True  = pemindai sudah di target (atau baru tiba), target boleh diperiksa pada langkah ini.
        False = langkah ini dipakai untuk berpindah satu sel."""
        if not PHYSICAL_SCAN or self.cursor is None or self.cursor == target:
            return True
        if not self.travel:
            self.travel = deque(self.tree_route(self.cursor, target))
        self.cursor = self.travel.popleft()
        if self.cursor == target:
            return True
        self.current = self.cursor
        self.relocating = True
        self.relocations += 1
        self.last_cost = RELOC_COST
        return False

    def examine(self, cell):
        """Periksa satu node. Return True kalau node itu kerang (jalur selesai)."""
        self.closed.add(cell)
        self.current = self.cursor = cell
        self.relocating = False
        self.last_cost = 1.0
        if cell == self.goal:
            self.build_path(cell)
            return True
        return False


class AStarSearch(GridSearch):
    """A*: urut berdasarkan f = g + h (jarak ditempuh + perkiraan sisa jarak)."""

    def __init__(self, grid, start, goal, diagonal=True):
        super().__init__(grid, start, goal, diagonal)
        self.open = [(self.h(start), 0.0, start)]
        self.g = {start: 0.0}

    def h(self, a):
        dx, dy = abs(a[0] - self.goal[0]), abs(a[1] - self.goal[1])
        if self.diagonal:                       # jarak oktil
            return (dx + dy) + (SQ2 - 2) * min(dx, dy)
        return dx + dy                          # jarak manhattan

    def frontier(self):
        return [c for c in self.g if c not in self.closed]

    def open_size(self):
        return len(self.open)

    def step(self):
        while self.open and self.open[0][2] in self.closed:    # buang entri basi
            heapq.heappop(self.open)
        if not self.open:
            self.done = True                                   # open kosong -> tidak ada jalur
            return
        target = self.open[0][2]
        if not self.approach(target):
            return
        _, g, cur = heapq.heappop(self.open)
        if self.examine(cur):
            return
        for nxt, cost in self.neighbors(cur):
            if nxt in self.closed:
                continue
            ng = g + cost
            if ng < self.g.get(nxt, 1e18):
                self.g[nxt] = ng
                self.parent[nxt] = cur
                heapq.heappush(self.open, (ng + self.h(nxt), ng, nxt))


class BFSSearch(GridSearch):
    """BFS: antrean FIFO, menyebar rata ke segala arah (semua langkah dianggap berbobot sama)."""

    def __init__(self, grid, start, goal, diagonal=True):
        super().__init__(grid, start, goal, diagonal)
        self.queue = deque([start])
        self.seen = {start}

    def frontier(self):
        return list(self.queue)

    def open_size(self):
        return len(self.queue)

    def step(self):
        if not self.queue:
            self.done = True
            return
        target = self.queue[0]
        if not self.approach(target):          # node berikutnya di seberang dinding -> jalan memutar dulu
            return
        self.queue.popleft()
        if self.examine(target):
            return
        for nxt, _ in self.neighbors(target):
            if nxt not in self.seen:
                self.seen.add(nxt)
                self.parent[nxt] = target
                self.queue.append(nxt)


class DFSSearch(GridSearch):
    """DFS: menyelam ke satu arah sampai buntu, lalu MUNDUR (backtracking) selangkah demi selangkah
    lewat jalur yang tadi dilalui sampai ketemu persimpangan yang masih punya cabang belum dicoba."""
    RELOC_NAME = "mundur"

    def __init__(self, grid, start, goal, diagonal=True):
        super().__init__(grid, start, goal, diagonal)
        self.trail = []          # jalur dari titik awal sampai posisi sekarang (isi tumpukan rekursi)
        self.iters = {}          # cabang yang belum dicoba tiap node

    def frontier(self):
        """Cabang yang belum dicoba dari node-node di jalur sekarang."""
        out = set()
        for c in self.trail:
            for nxt, _ in self.neighbors(c):
                if nxt not in self.closed:
                    out.add(nxt)
        return list(out)

    def open_size(self):
        return len(self.trail)

    def _visit(self, cell, par):
        if par is not None:
            self.parent[cell] = par
        self.trail.append(cell)
        if self.examine(cell):
            return
        self.iters[cell] = iter(list(self.neighbors(cell)))

    def step(self):
        if not self.trail:
            if self.current is None:                 # langkah pertama: periksa titik awal
                self._visit(self.start, None)
            else:                                    # sudah mundur sampai titik awal dan tidak ada cabang lagi
                self.done = True
            return
        cur = self.trail[-1]
        for nxt, _ in self.iters[cur]:               # lanjutkan cabang berikutnya yang belum diperiksa
            if nxt not in self.closed:
                self._visit(nxt, cur)
                return
        # buntu -> mundur satu langkah ke node sebelumnya
        self.trail.pop()
        self.relocations += 1
        self.relocating = True
        self.last_cost = RELOC_COST
        if self.trail:
            self.current = self.cursor = self.trail[-1]
        else:
            self.done = True


# ===== 5. ANALISIS  (tanpa animasi) =====
# warna terang supaya terbaca di latar gelap layar hasil
ANALYSIS_ALGOS = [
    ("A*", AStarSearch, (255, 125, 115)),
    ("BFS", BFSSearch, (120, 175, 255)),
    ("DFS", DFSSearch, (255, 214, 90)),
]


def exact_finish(search):
    """Waktu tiba TEPAT (detik): eksplorasi + jeda + jalan. Dipakai game dan analisis supaya pemenangnya sama,
    tidak bergantung pada pembulatan per frame."""
    return search.work() / EXPLORE_RATE + FOUND_PAUSE + path_cost(search.path or []) / WALK_SPEED


def result_row(name, search, cpu_ms, peak, finish):
    """Metrik satu algoritma pada satu kerang (dipakai analisis dan riwayat ronde)."""
    path = search.path or []
    steps = max(len(path) - 1, 0)
    return {
        "name": name,
        "nodes": len(search.closed),              # node yang diperiksa
        "reloc": steps,                           # total langkah jalur dari titik awal ke kerang
        "steps": steps,                           # jumlah langkah jalur
        "cost": path_cost(path),                  # biaya jalur (diagonal = akar 2)
        "cpu": cpu_ms,                            # waktu komputasi nyata (ms)
        "peak": peak,                             # isi antrean/tumpukan terbesar
        "finish": finish,                         # waktu tiba versi game
    }


def make_trial(res, shell, winner=None):
    """Tandai jalur optimal dan pemenang. Seri -> urutan A*, BFS, DFS (sama seperti game)."""
    best = min(r["cost"] for r in res)
    for r in res:
        r["optimal"] = r["cost"] <= best + 1e-9
    if winner is None:
        winner = min(range(len(res)), key=lambda k: res[k]["finish"])
    return {"res": res, "winner": winner, "shell": shell}


def pick_cases(grid, start, dmap, eff, n, diagonal, exclude=()):
    """Pilih n kasus (titik awal, kerang) yang BERBEDA, semuanya dengan jarak terpendek TEPAT = eff.
    Prioritas: kerang di kedalaman eff dari titik 'S' dulu. Kalau kurang dari n, sisanya diambil dari pasangan
    (titik awal lain, kerang) yang jaraknya juga persis eff. Ketiga algoritma tetap mulai dari sel yang sama
    pada tiap kasus, jadi perbandingannya adil dan kedalaman tidak pernah dilonggarkan."""
    exclude = set(exclude)                                    # kasus yang sudah pernah dipakai (untuk melanjutkan)
    cases = [(start, c) for c, d in dmap.items() if d == eff and (start, c) not in exclude]
    random.shuffle(cases)
    cases = cases[:n]
    if len(cases) < n:
        seen = set(cases) | exclude
        others = [c for c in dmap if c != start]              # hanya sel dari wilayah yang terjangkau dari 'S'
        random.shuffle(others)
        extra = {}
        for st in others:                                     # satu kerang acak per titik awal -> variasi titik awal luas
            pool = [c for c, d in depth_map(grid, st, diagonal).items() if d == eff]
            if pool:
                extra[st] = pool
            if len(extra) >= 4 * n:
                break
        starts = list(extra)
        while len(cases) < n and starts:
            st = starts[len(cases) % len(starts)]
            c = random.choice(extra[st])
            if (st, c) not in seen:
                seen.add((st, c))
                cases.append((st, c))
            elif all((st, x) in seen for x in extra[st]):
                starts.remove(st)
    return cases


def analyze_trial(grid, start, goal, diagonal):
    """Jalankan A*, BFS, DFS sampai selesai pada satu kerang (tanpa animasi).
    Ketiganya mulai dari sel yang sama supaya perbandingannya adil."""
    res = []
    for name, cls, _ in ANALYSIS_ALGOS:
        t0 = time.perf_counter()
        srch, peak = cls(grid, start, goal, diagonal), 0
        for _ in range(SEARCH_GUARD):
            if srch.done:
                break
            srch.step()
            peak = max(peak, srch.open_size())
        cpu_ms = (time.perf_counter() - t0) * 1000.0
        finish = exact_finish(srch)
        res.append(result_row(name, srch, cpu_ms, peak, finish))
    t = make_trial(res, goal)
    t["start"] = start
    return t


def summarize(trials):
    """Rata-rata, min, maks tiap metrik per algoritma + jumlah jalur optimal dan jumlah menang."""
    n = len(trials)
    out = []
    for k in range(len(ANALYSIS_ALGOS)):
        rows = [t["res"][k] for t in trials]
        st = {}
        for key in ("nodes", "steps", "cost", "cpu", "peak", "finish", "reloc"):
            vals = [r[key] for r in rows]
            st[key] = {"mean": sum(vals) / n, "min": min(vals), "max": max(vals)}
        st["optimal"] = sum(1 for r in rows if r["optimal"])
        st["wins"] = sum(1 for t in trials if t["winner"] == k)
        out.append(st)
    return out


# ===== 6. KOMPONEN UI SEDERHANA =====
class Dropdown:
    """Dropdown sederhana: kotak utama + daftar pilihan yang membuka ke bawah atau ke atas."""
    ITEM_H = 28

    def __init__(self, options, selected=0):
        self.options, self.selected = options, selected
        self.rect = pygame.Rect(0, 0, 0, 0)
        self.up = False
        self.is_open = False

    def value(self):
        return self.options[self.selected]

    def item_rect(self, i):
        if self.up:
            y = self.rect.y - (len(self.options) - i) * self.ITEM_H
        else:
            y = self.rect.bottom + i * self.ITEM_H
        return pygame.Rect(self.rect.x, y, self.rect.w, self.ITEM_H)

    def click(self, pos):
        """None = klik tidak mengenai dropdown | 'open' | 'closed' | ('pick', i)."""
        if self.is_open:
            self.is_open = False
            for i in range(len(self.options)):
                if self.item_rect(i).collidepoint(pos):
                    self.selected = i
                    return ("pick", i)
            return "closed"                 # klik di luar daftar -> tutup (klik ini tidak diteruskan)
        if self.rect.collidepoint(pos):
            self.is_open = True
            return "open"
        return None


# ===== 7. KEPITING (agen) =====
class Agent:
    def __init__(self, name, title, color, dark, letter, search_cls, offset):
        self.name, self.title = name, title
        self.color, self.dark, self.letter = color, dark, letter
        self.search_cls = search_cls
        self.offset = offset        # geser kecil supaya tiga kepiting tidak saling menutupi
        self.cell = (0, 0)
        self.score = 0
        self.clear()

    def clear(self):
        self.search = None
        self.path = None
        self.idx = 0
        self.t = 0.0
        self.acc = 0.0
        self.timer = 0.0
        self.rank = 0              # urutan tiba di kerang (0 = belum sampai)
        self.cpu_ms = 0.0          # waktu hitung asli selama ronde ini
        self.peak = 0              # isi antrean/tumpukan terbesar selama ronde ini
        self.finish_time = 0.0
        self.exact_finish = 0.0    # waktu tiba tepat (dihitung begitu jalur ketemu)
        self.state = "idle"        # idle | exploring | found | walking | arrived | stuck

    def begin(self, grid, goal, diagonal):
        self.clear()
        self.search = self.search_cls(grid, self.cell, goal, diagonal)
        self.state = "exploring"

    def pos(self):
        if self.state == "walking" and self.path and self.idx < len(self.path) - 1:
            a, b = center(self.path[self.idx]), center(self.path[self.idx + 1])
            t = min(self.t, 1.0)
            return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
        return center(self.cell)

    def update(self, dt, game):
        """Return True kalau kepiting ini baru saja sampai di kerang."""
        if self.state == "exploring":
            self._explore(dt, game)
        elif self.state == "found":
            self.timer -= dt
            if self.timer <= 0:
                self.state = "walking"
        elif self.state == "walking":
            return self._walk(dt, game)
        return False

    def _explore(self, dt, game):
        self.acc += dt * EXPLORE_RATE
        t0 = time.perf_counter()
        while self.acc > 0 and not self.search.done:       # tiap langkah "membayar" last_cost (periksa 1.0, pindah lebih murah)
            self.search.step()
            self.acc -= self.search.last_cost
            self.peak = max(self.peak, self.search.open_size())
        self.cpu_ms += (time.perf_counter() - t0) * 1000.0
        if self.search.done:
            if self.search.path:
                self.path, self.idx, self.t = self.search.path, 0, 0.0
                self.exact_finish = exact_finish(self.search)
                self.state = "found"
                self.timer = FOUND_PAUSE
            else:
                self.state = "stuck"

    def _walk(self, dt, game):
        speed = WALK_SPEED
        while dt > 0 and self.idx < len(self.path) - 1:
            cost = step_cost(self.path[self.idx], self.path[self.idx + 1])
            need = (1.0 - self.t) * cost / speed
            if dt >= need:
                dt -= need
                self.idx += 1
                self.t = 0.0
                self.cell = self.path[self.idx]
            else:
                self.t += dt * speed / cost
                dt = 0
        return self.idx >= len(self.path) - 1


# ===== 8. TATA LETAK UI  (posisi semua kotak/tombol) =====
class Layout:
    ROW_W = 560
    MENU_TOP, MENU_ITEM_H, MENU_GAP = 250, 56, 10

    def menu_rect(self, i):
        return pygame.Rect(W // 2 - self.ROW_W // 2, self.MENU_TOP + i * (self.MENU_ITEM_H + self.MENU_GAP),
                           self.ROW_W, self.MENU_ITEM_H)

    def depth_panel(self):
        bottom = self.menu_rect(len(MAPS) - 1).bottom
        return pygame.Rect(W // 2 - self.ROW_W // 2, bottom + 36, self.ROW_W, 40)

    def depth_minus_rect(self):
        p = self.depth_panel()
        return pygame.Rect(p.x + 110, p.y + 5, 30, 30)

    def depth_slider_rect(self):
        p = self.depth_panel()
        return pygame.Rect(p.x + 150, p.y + 13, p.w - 150 - 90, 14)

    def depth_plus_rect(self):
        p, s = self.depth_panel(), self.depth_slider_rect()
        return pygame.Rect(s.right + 10, p.y + 5, 30, 30)

    def analysis_panel(self):
        p = self.depth_panel()
        return pygame.Rect(p.x, p.bottom + 24, self.ROW_W, 40)

    def start_button(self):
        p = self.analysis_panel()
        return pygame.Rect(W // 2 - 100, p.bottom + 16, 200, 36)

    def place_dropdown(self):
        """Dropdown jumlah percobaan dipakai di menu (buka ke atas) dan di layar hasil (buka ke bawah)."""
        dd = self.trial_dd
        if self.state == "results" or self.live_view:
            dd.rect, dd.up = pygame.Rect(W - 150, 12, 130, 28), False
        else:
            p = self.analysis_panel()
            dd.rect, dd.up = pygame.Rect(p.x + 110, p.y + 6, 110, 28), True

    def guide_button(self):
        return pygame.Rect(W // 2 - 65, 214, 130, 28)     # tengah, di antara kepiting dan daftar peta

    def depth_cap(self):
        """Kedalaman maksimum, SAMA untuk semua peta: kedalaman terjauh yang dimiliki ketiga peta
        (menurut mode 8/4 arah). Slider berhenti di sini."""
        return max(DEPTH_MIN, min(m[self.diagonal] for m in self.map_maxd))

    def clamp_depth(self):
        self.depth = max(DEPTH_MIN, min(self.depth_cap(), self.depth))

    def depth_from_x(self, mx):
        r = self.depth_slider_rect()
        frac = max(0.0, min(1.0, (mx - r.x) / r.w))
        span = max(1, self.depth_cap() - DEPTH_MIN)
        self.depth = int(round(DEPTH_MIN + frac * span))
        self.clamp_depth()


# ===== 9. GAMBAR (semua yang tampil di layar) =====
class Painter:
    # ---------- teks ----------
    def put(self, font, text, color, x, y, align="l"):
        """Tulis teks dengan titik acuan kiri-atas ('l'), tengah-atas ('c'), atau kanan-atas ('r')."""
        surf = font.render(text, True, color)
        r = surf.get_rect()
        if align == "l":
            r.topleft = (x, y)
        elif align == "c":
            r.midtop = (x, y)
        else:
            r.topright = (x, y)
        self.screen.blit(surf, r)

    def text_center(self, font, text, color, cx, cy):
        surf = font.render(text, True, color)
        self.screen.blit(surf, surf.get_rect(center=(cx, cy)))

    def panel(self, rect, fill=PANEL_BG, edge=None, radius=12):
        pygame.draw.rect(self.screen, fill, rect, border_radius=radius)
        if edge:
            pygame.draw.rect(self.screen, edge, rect, 2, border_radius=radius)

    def toast(self, text, color, cy, ink=WHITE):
        """Kotak pesan singkat di tengah layar pada tinggi `cy`."""
        surf = self.mid.render(text, True, ink)
        box = surf.get_rect(center=(W // 2, cy)).inflate(32, 14)
        self.panel(box, color)
        self.screen.blit(surf, surf.get_rect(center=box.center))

    def button(self, rect, label, color, hover, ink=WHITE, radius=8):
        hot = rect.collidepoint(pygame.mouse.get_pos())
        pygame.draw.rect(self.screen, hover if hot else color, rect, border_radius=radius)
        self.text_center(self.font16b, label, ink, rect.centerx, rect.centery)

    # ---------- benda di peta ----------
    def draw_rock(self, surf, x, y):
        r = pygame.Rect(x * CELL + 3, y * CELL + 4, CELL - 6, CELL - 8)
        pygame.draw.rect(surf, (104, 108, 118), r, border_radius=9)
        pygame.draw.rect(surf, (140, 145, 156), (r.x + 4, r.y + 3, r.w // 2, r.h // 3), border_radius=5)

    def draw_coral(self, surf, x, y):
        cx, base = x * CELL + CELL // 2, y * CELL + CELL - 5
        col = (232, 96, 120)
        pygame.draw.line(surf, col, (cx, base), (cx, y * CELL + 7), 4)
        pygame.draw.line(surf, col, (cx, base - 7), (cx - 8, y * CELL + 10), 3)
        pygame.draw.line(surf, col, (cx, base - 11), (cx + 8, y * CELL + 8), 3)
        for px, py in ((cx, y * CELL + 7), (cx - 8, y * CELL + 10), (cx + 8, y * CELL + 8)):
            pygame.draw.circle(surf, (250, 150, 165), (px, py), 3)

    def draw_shell_at(self, cx, cy, bob=True):
        scr = self.screen
        if bob:
            cy += math.sin(self.anim * 4) * 2
        r = CELL * 0.38
        pygame.draw.circle(scr, (255, 214, 226), (int(cx), int(cy)), int(r))
        for i in range(-3, 4):
            ang = math.radians(-90 + i * 24)
            ex, ey = cx + math.cos(ang) * r, cy + math.sin(ang) * r
            pygame.draw.line(scr, (214, 120, 150), (int(cx), int(cy + r * 0.6)), (int(ex), int(ey)), 2)
        pygame.draw.circle(scr, (190, 90, 122), (int(cx), int(cy)), int(r), 2)
        pygame.draw.rect(scr, (190, 90, 122), (int(cx - r * 0.35), int(cy + r * 0.75), int(r * 0.7), 5), border_radius=2)

    def draw_crab_at(self, cx, cy, body, dark, letter=None, wiggle=0.0):
        scr = self.screen
        cx, cy = int(cx), int(cy + wiggle)
        for s in (-1, 1):                                   # kaki
            for k in range(3):
                pygame.draw.line(scr, dark, (cx + s * 8, cy + 2 + k * 3), (cx + s * 15, cy + 6 + k * 3), 2)
        pygame.draw.line(scr, dark, (cx - 9, cy - 4), (cx - 13, cy - 10), 2)  # lengan
        pygame.draw.line(scr, dark, (cx + 9, cy - 4), (cx + 13, cy - 10), 2)
        for s in (-13, 13):                                 # capit
            pygame.draw.circle(scr, body, (cx + s, cy - 11), 5)
            pygame.draw.circle(scr, dark, (cx + s, cy - 11), 5, 1)
        pygame.draw.ellipse(scr, body, (cx - 11, cy - 8, 22, 17))             # badan
        pygame.draw.ellipse(scr, dark, (cx - 11, cy - 8, 22, 17), 2)
        for s in (-4, 4):                                   # mata
            pygame.draw.circle(scr, WHITE, (cx + s, cy - 8), 4)
            pygame.draw.circle(scr, (0, 0, 0), (cx + s, cy - 8), 2)
        if letter:
            surf = self.letter_font.render(letter, True, dark)
            scr.blit(surf, surf.get_rect(center=(cx, cy + 3)))

    def build_static(self):
        """Gambar peta (lantai + rintangan) sekali saja supaya ringan."""
        surf = pygame.Surface((MAP_W, MAP_H))
        for y in range(ROWS):
            for x in range(COLS):
                pygame.draw.rect(surf, SAND if (x + y) % 2 == 0 else SAND2, (x * CELL, y * CELL, CELL, CELL))
                v = self.grid[y][x]
                if v == 1:
                    self.draw_rock(surf, x, y)
                elif v == 2:
                    self.draw_coral(surf, x, y)
        self.static = surf

    # ---------- layar menu ----------
    def draw_dropdown(self):
        scr, dd = self.screen, self.trial_dd
        r = dd.rect
        pygame.draw.rect(scr, (30, 60, 90), r, border_radius=8)
        pygame.draw.rect(scr, MINT, r, 2, border_radius=8)
        self.put(self.font16b, f"{dd.value()} kali", WHITE, r.x + 12, r.y + 4)
        ax, ay = r.right - 16, r.centery
        down = (not dd.up) != dd.is_open
        pts = [(ax - 6, ay - 3), (ax + 6, ay - 3), (ax, ay + 4)] if down else [(ax - 6, ay + 3), (ax + 6, ay + 3), (ax, ay - 4)]
        pygame.draw.polygon(scr, MINT, pts)
        if not dd.is_open:
            return
        mouse = pygame.mouse.get_pos()
        for i, val in enumerate(dd.options):
            ir = dd.item_rect(i)
            pygame.draw.rect(scr, (70, 115, 155) if ir.collidepoint(mouse) else (22, 48, 72), ir)
            if i == dd.selected:
                pygame.draw.circle(scr, MINT, (ir.x + 14, ir.centery), 4)
            self.put(self.font16, f"{val} kali", WHITE, ir.x + 28, ir.y + 4)
        box = pygame.Rect(dd.rect.x, dd.item_rect(0).y, dd.rect.w, len(dd.options) * dd.ITEM_H)
        pygame.draw.rect(scr, MINT, box, 2)

    def draw_menu_header(self):
        self.text_center(self.title_font, "Kepiting Pemburu Kerang", WHITE, W // 2, 62)
        self.text_center(self.font16, "A*   vs   BFS   vs   DFS", TEXT_DIM, W // 2, 108)
        for i, a in enumerate(self.agents):
            cx = W // 2 + (i - 1) * 120
            self.draw_crab_at(cx, 164, a.color, a.dark, a.letter, math.sin(self.anim * 6 + i))
            self.text_center(self.small_b, a.name, a.color, cx, 194)

    def draw_menu_maps(self):
        scr = self.screen
        for i, lv in enumerate(MAPS):
            rect = self.menu_rect(i)
            sel = (i == self.menu_sel)
            if sel:
                pygame.draw.rect(scr, (34, 66, 96), rect, border_radius=10)
            pygame.draw.rect(scr, lv["color"], (rect.x, rect.y + 10, 4, rect.h - 20), border_radius=2)
            self.put(self.big, lv["name"], WHITE if sel else TEXT_SOFT, rect.x + 20, rect.y + 8)
            self.put(self.small, lv["desc"], TEXT_DIM, rect.x + 20, rect.y + 33)

    def draw_menu_depth(self):
        scr = self.screen
        p = self.depth_panel()
        cap = self.depth_cap()
        self.put(self.font16, "Kedalaman", TEXT_SOFT, p.x, p.y + 10)
        for r, label in ((self.depth_minus_rect(), "-"), (self.depth_plus_rect(), "+")):
            pygame.draw.rect(scr, (45, 75, 105), r, border_radius=8)
            self.text_center(self.big, label, WHITE, r.centerx, r.centery - 1)
        bar = self.depth_slider_rect()
        track = pygame.Rect(bar.x, bar.centery - 3, bar.w, 6)
        span = max(1, cap - DEPTH_MIN)                           # ujung kanan slider = kedalaman maks peta ini
        pygame.draw.rect(scr, (45, 75, 105), track, border_radius=3)
        fill_x = bar.x + int(bar.w * (self.depth - DEPTH_MIN) / span)
        if fill_x > bar.x:
            pygame.draw.rect(scr, MINT, (bar.x, track.y, fill_x - bar.x, track.h), border_radius=3)
        pygame.draw.circle(scr, WHITE, (fill_x, bar.centery), 8)
        self.put(self.small, f"{DEPTH_MIN}", TEXT_FAINT, bar.x, bar.bottom + 4)
        self.put(self.small, f"{cap}", TEXT_FAINT, bar.right, bar.bottom + 4, "r")
        self.put(self.big, str(self.depth), MINT, p.right, p.y + 7, "r")

    def draw_menu_analysis(self):
        ap = self.analysis_panel()
        self.put(self.font16, "Percobaan", TEXT_SOFT, ap.x, ap.y + 10)

    def draw_menu_start(self):
        self.button(self.start_button(), f"MULAI  \u00b7  {MAPS[self.menu_sel]['name']}",
                    (220, 170, 60), (235, 190, 80), (40, 30, 10), 10)

    def draw_guide_button(self):
        self.button(self.guide_button(), "Panduan  [H]", (45, 75, 105), (60, 95, 130))

    def draw_guide(self):
        """Panduan semua tombol (menu, game, hasil). Dibuka dengan H atau tombol Panduan di menu."""
        menu_keys = [
            ("H", "buka / tutup panduan ini"),
            ("ESC", "keluar dari game"),
        ]
        game_keys = [
            ("SPASI", "mulai ronde / pause"),
            ("SHIFT", f"percepat x{FAST_FORWARD:g} (nyala / mati)"),
            ("1  2  3  /  TAB", "tampilkan satu kepiting saja (lagi = semua)"),
            ("F  /  G", "analisis N percobaan (ronde yang ditonton ikut real-time)"),
            ("H", "tampilkan / tutup bantuan di dalam game"),
            ("ESC", "kembali ke menu"),
        ]
        pw, ph = 640, 410
        dim = pygame.Surface((W, H), pygame.SRCALPHA)
        dim.fill((0, 0, 0, 140))
        self.screen.blit(dim, (0, 0))
        panel = pygame.Surface((pw, ph), pygame.SRCALPHA)
        pygame.draw.rect(panel, (15, 35, 55, 245), panel.get_rect(), border_radius=16)
        pygame.draw.rect(panel, (90, 130, 165, 255), panel.get_rect(), 1, border_radius=16)
        panel.blit(self.big.render("Panduan tombol", True, WHITE), (24, 14))
        y = 54
        for title, rows in (("DI MENU UTAMA", menu_keys), ("SAAT BERMAIN", game_keys)):
            panel.blit(self.font16b.render(title, True, MINT), (24, y))
            y += 26
            for k, d in rows:
                panel.blit(self.font16b.render(k, True, GOLD), (24, y))
                panel.blit(self.font16.render(d, True, (225, 238, 250)), (230, y))
                y += 23
            y += 12
        panel.blit(self.small.render("Klik atau tekan tombol apa saja untuk menutup", True, TEXT_FAINT), (24, ph - 26))
        self.screen.blit(panel, panel.get_rect(center=(W // 2, H // 2)))

    def draw_menu(self):
        self.clamp_depth()
        self.screen.blit(self.menu_bg, (0, 0))
        self.draw_menu_header()
        self.draw_menu_maps()
        self.draw_menu_depth()
        self.draw_menu_analysis()
        self.draw_menu_start()
        self.draw_guide_button()
        self.text_center(self.small, "klik peta lalu MULAI   \u00b7   H panduan   \u00b7   ESC keluar",
                         TEXT_FAINT, W // 2, H - 26)
        self.place_dropdown()
        self.draw_dropdown()          # digambar terakhir supaya daftar pilihan menimpa elemen lain
        if self.show_guide:
            self.draw_guide()

    def show_busy(self, text):
        self.toast(text, HUD_BG, H // 2)
        pygame.display.flip()

    def draw_results_summary(self, R):
        scr, S, n = self.screen, R["summary"], R["n"]
        cols = [("", 96), ("Node", 104), ("Total Langkah", 104), ("Biaya", 104), ("Optimal", 104),
                ("CPU (ms)", 114), ("Tiba (dtk)", 114), ("Menang", 104)]
        x = (W - sum(w for _, w in cols)) // 2
        x0, cx = x, []
        for label, w in cols:
            cx.append(x + w // 2)
            self.put(self.small, label, TEXT_FAINT, x + w // 2, 84, "c")
            x += w
        pygame.draw.line(scr, (50, 85, 115), (x0, 104), (x, 104), 1)
        metric_col = {1: ("nodes", 1), 2: ("reloc", 1), 3: ("cost", 2), 5: ("cpu", 2), 6: ("finish", 1)}
        best = {m: min(range(3), key=lambda k, m=m: S[k][m]["mean"]) for m, _ in metric_col.values()}
        for k in range(3):
            y = 114 + k * 34
            name, _, col = ANALYSIS_ALGOS[k]
            self.put(self.mid, name, col, cx[0], y, "c")
            for ci, (m, nd) in metric_col.items():
                hi = best.get(m) == k                         # hijau = rata-rata terbaik di kolom itu
                self.put(self.font16b, f"{S[k][m]['mean']:.{nd}f}", MINT if hi else WHITE, cx[ci], y + 3, "c")
            ok = S[k]["optimal"]
            self.put(self.font16b, f"{ok}/{n}", MINT if ok == n else (255, 170, 120), cx[4], y + 3, "c")
            self.put(self.mid, str(S[k]["wins"]), col, cx[7], y, "c")
        pygame.draw.line(scr, (50, 85, 115), (x0, 220), (x, 220), 1)

    def draw_results_table(self, R):
        scr = self.screen
        trials, sc = R["trials"], R["scroll"]
        last = min(len(trials), sc + ROWS_VIS)
        self.put(self.small, "Per ronde" if R.get("live") else "Per percobaan", TEXT_FAINT, 36, 232)
        self.put(self.small, f"{sc + 1}-{last} dari {len(trials)}   (\u2191 \u2193 / roda mouse)", TEXT_FAINT, W - 36, 232, "r")
        # kolom: (label, x tengah). Tiap percobaan = 3 baris (A*, BFS, DFS) dengan metrik selengkap tabel rata-rata.
        X = {"no": 56, "case": 150, "algo": 245, "nodes": 318, "reloc": 400, "cost": 485,
             "opt": 560, "cpu": 635, "finish": 715, "win": 800}
        heads = [("#", "no"), ("Start \u2192 Kerang", "case"), ("Algo", "algo"), ("Node", "nodes"),
                 ("Total Langkah", "reloc"), ("Biaya", "cost"), ("Optimal", "opt"), ("CPU (ms)", "cpu"),
                 ("Tiba (dtk)", "finish"), ("Menang", "win")]
        for label, key in heads:
            self.put(self.small_b, label, TEXT_DIM, X[key], 254, "c")
        pygame.draw.line(scr, (50, 85, 115), (36, 270), (W - 36, 270), 1)
        SUB, GAP = 19, 6                                       # tinggi tiap baris algoritma, jarak antar percobaan
        block = SUB * 3 + GAP
        metrics = {"nodes": 0, "reloc": 0, "cost": 2, "cpu": 2, "finish": 1}
        for r in range(sc, last):
            t = trials[r]
            y0 = 276 + (r - sc) * block
            if (r - sc) % 2 == 0:
                pygame.draw.rect(scr, (28, 56, 82), (36, y0 - 2, W - 72, SUB * 3 + 2), border_radius=4)
            ymid = y0 + SUB
            self.put(self.font, str(t.get("no", r + 1)), TEXT_DIM, X["no"], ymid, "c")
            st = t.get("start")
            lbl = f"({t['shell'][0]}, {t['shell'][1]})" if st is None else f"({st[0]},{st[1]}) \u2192 ({t['shell'][0]},{t['shell'][1]})"
            self.put(self.font, lbl, TEXT_SOFT, X["case"], ymid, "c")
            best = {m: min(res[m] for res in t["res"]) for m in metrics}   # nilai terbaik (terkecil) tiap metrik
            for k in range(3):
                res, (nm, _, col) = t["res"][k], ANALYSIS_ALGOS[k]
                y = y0 + k * SUB
                self.put(self.font16b, nm, col, X["algo"], y - 1, "c")
                for m, nd in metrics.items():
                    hi = res[m] <= best[m] + 1e-9               # hijau = terbaik di percobaan ini (seri -> semua hijau)
                    val = f"{res[m]:.{nd}f}"
                    self.put(self.font16b, val, MINT if hi else WHITE, X[m], y - 1, "c")
                ok = res["optimal"]
                self.put(self.font16b, "Ya" if ok else "Tidak", MINT if ok else (255, 170, 120), X["opt"], y - 1, "c")
                if t["winner"] == k:
                    self.put(self.font16b, "MENANG", col, X["win"], y - 1, "c")
            if t.get("running"):
                self.put(self.small, "berjalan", TEXT_FAINT, W - 40, y0 + 1, "r")
            elif t.get("auto"):
                self.put(self.small, "otomatis", TEXT_FAINT, W - 40, y0 + 1, "r")

    def draw_results(self):
        scr, R = self.screen, self.results
        scr.blit(self.menu_bg, (0, 0))
        live = R.get("live")
        self.put(self.big, f"{'Hasil permainan' if live else 'Hasil'}  \u00b7  {R['map_name']}", WHITE, 36, 14)
        if live:
            sub = f"{R['n']} percobaan   \u00b7   {min(R['played'], R['n'])} dari game, sisanya dihitung tanpa animasi   \u00b7   game dijeda"
        else:
            dep = f"kedalaman {R['depth_set']}" + (f" (dipakai {R['depth_eff']})" if R["clamped"] else "")
            sub = f"{R['n']} percobaan   \u00b7   {dep} persis"
        self.put(self.font16, sub, TEXT_DIM, 36, 46)
        self.draw_results_summary(R)
        self.draw_results_table(R)
        hint = ("R hitung ulang sisanya   \u00b7   ESC / F kembali ke game" if live else
                "R ulang dari awal   \u00b7   ESC kembali")
        self.text_center(self.small, hint, TEXT_FAINT, W // 2, H - 26)
        self.put(self.font16, "Percobaan", TEXT_DIM, W - 164, 16, "r")
        self.place_dropdown()
        self.draw_dropdown()

    def visible(self, i):
        return self.focus is None or self.focus == i

    def draw_overlays(self):
        scr = self.screen
        for i, a in enumerate(self.agents):
            if not self.visible(i) or not a.search:
                continue
            tile = self.tiles[i]
            for (x, y) in a.search.closed:                  # sudah diperiksa -> sel berwarna tipis
                scr.blit(tile, (x * CELL, y * CELL))
            for c in a.search.frontier():                   # kandidat berikutnya -> titik kecil
                pygame.draw.circle(scr, a.color, center(c), 3)
            if a.state == "exploring" and a.search.current:
                pts = [center(c) for c in a.search.route()]   # rute dari titik awal ke pemindai (lewat sel kosong)
                if len(pts) >= 2:
                    pygame.draw.lines(scr, a.dark, False, pts, 2)
                x, y = a.search.current                      # pemindai; putih = sedang berpindah/mundur
                moving = a.search.relocating
                pygame.draw.rect(scr, WHITE if moving else a.dark, (x * CELL + 3, y * CELL + 3, CELL - 6, CELL - 6),
                                 3 if moving else 2, border_radius=4)

    def draw_paths(self):
        for i, a in enumerate(self.agents):
            if not self.visible(i) or not a.path or a.state not in ("found", "walking"):
                continue
            ox, oy = a.offset[0] * 0.6, a.offset[1] * 0.6
            px, py = a.pos()
            pts = [(px + ox, py + oy)] + [(center(c)[0] + ox, center(c)[1] + oy) for c in a.path[a.idx + 1:]]
            if len(pts) >= 2:
                pygame.draw.lines(self.screen, a.color, False, pts, 3)

    def draw_rank_badge(self, a, px, py):
        if not a.rank:
            return
        col = {1: (255, 200, 40), 2: (205, 210, 220), 3: (205, 127, 50)}[a.rank]
        bx, by = int(px + a.offset[0]), int(py + a.offset[1] - 24)
        pygame.draw.circle(self.screen, col, (bx, by), 9)
        pygame.draw.circle(self.screen, (60, 60, 60), (bx, by), 9, 2)
        surf = self.rank_font.render(str(a.rank), True, (40, 40, 40))
        self.screen.blit(surf, surf.get_rect(center=(bx, by)))

    def draw_world(self):
        self.screen.blit(self.static, (0, 0))
        self.draw_overlays()
        self.draw_paths()
        if self.shell:
            self.draw_shell_at(*center(self.shell))
        for a in self.agents:
            px, py = a.pos()
            self.draw_crab_at(px + a.offset[0], py + a.offset[1], a.color, a.dark, a.letter,
                              math.sin(self.anim * 10) if a.state == "walking" else 0)
        for a in self.agents:
            self.draw_rank_badge(a, *a.pos())
        self.draw_hud()
        self.draw_banner()
        if self.state == "collected" and self.history:
            self.draw_round_card()
        if self.show_help:
            self.draw_help()

    def draw_banner(self):
        text, col = None, (40, 110, 170)
        if self.state == "ready":
            text = "Tekan SPASI untuk mulai"
            pulse = 0.5 + 0.5 * math.sin(self.anim * 4)
            col = (int(30 + 20 * pulse), int(90 + 40 * pulse), int(150 + 40 * pulse))
        elif self.paused:
            text = "Jeda  \u00b7  SPASI untuk lanjut"
        elif self.msg_t > 0:
            text = self.msg
            col = self.msg_col or (40, 140, 80)
        if text is not None:
            self.toast(text, col, 30, (30, 30, 30) if sum(col) > 480 else WHITE)

    def draw_round_card(self):
        """Kartu hasil singkat di tengah peta saat ronde selesai."""
        t = self.history[-1]
        order = sorted(range(len(self.agents)), key=lambda k: self.agents[k].rank)
        w, h = 540, 74 + len(order) * 28
        card = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(card, (15, 35, 55, 238), card.get_rect(), border_radius=14)

        def txt(text, font, color, cx, y):
            surf = font.render(text, True, color)
            card.blit(surf, surf.get_rect(midtop=(cx, y)))

        txt(f"Ronde {len(self.history)}  \u00b7  {self.agents[t['winner']].name} tiba paling dulu", self.font16b, WHITE, w // 2, 12)
        xs = [70, 210, 300, 390, 480]
        for x, label in zip(xs, ("", "Node", "Jalur", "Biaya", "Tiba")):
            txt(label, self.small, TEXT_FAINT, x, 42)
        for row, k in enumerate(order):
            a, r, y = self.agents[k], t["res"][k], 66 + row * 28
            txt(f"{a.rank}   {a.name}", self.font16b, a.color, xs[0], y)
            txt(str(r["nodes"]), self.font16, WHITE, xs[1], y)
            txt(str(r["steps"]), self.font16, WHITE, xs[2], y)
            txt(f"{r['cost']:.1f}", self.font16, MINT if r["optimal"] else (255, 170, 120), xs[3], y)
            txt(f"{r['finish']:.1f}s", self.font16, WHITE, xs[4], y)
        self.screen.blit(card, card.get_rect(center=(W // 2, MAP_H // 2)))

    def agent_status(self, a):
        if a.state == "arrived":
            return f"#{a.rank}  {a.finish_time:.1f}s"
        if a.state == "exploring" and a.search and a.search.relocating:
            return a.search.RELOC_NAME
        return {"idle": "siap", "exploring": "memeriksa", "found": "jalur ketemu",
                "walking": "berjalan", "stuck": "tak ada jalur"}[a.state]

    def draw_hud(self):
        scr = self.screen
        y0 = MAP_H
        pygame.draw.rect(scr, HUD_BG, (0, y0, W, HUD_H))
        colw = W // 3
        for i, a in enumerate(self.agents):
            x = 20 + i * colw
            pygame.draw.circle(scr, a.color, (x + 5, y0 + 16), 5)
            self.put(self.font16b, f"{a.name}  \u00b7  {a.score} menang", WHITE, x + 18, y0 + 7)
            checked = len(a.search.closed) if a.search else 0
            plen = (len(a.path) - 1) if a.path else 0
            self.put(self.small, f"Node {checked}   Jalur {plen}   \u00b7   {self.agent_status(a)}",
                     TEXT_FAINT, x + 18, y0 + 30)
        target_n = self.trial_dd.value()
        info = (f"{MAPS[self.map_idx]['name']}   \u00b7   Ronde {len(self.history)}/{target_n}"
                f"   \u00b7   Kedalaman {self.shell_steps}" + (" (maks)" if self.depth_clamped else ""))
        if self.focus is not None:
            info += f"   \u00b7   hanya {self.agents[self.focus].title}"
        if self.speedup > 1.0:
            info += f"   \u00b7   cepat x{FAST_FORWARD:g}"
        self.put(self.small, info, TEXT_DIM, 20, y0 + 52)
        self.put(self.small, "G hasil   \u00b7   H bantuan", TEXT_FAINT, W - 20, y0 + 52, "r")

    def draw_help(self):
        panel = pygame.Surface((560, 276), pygame.SRCALPHA)
        pygame.draw.rect(panel, (15, 35, 55, 235), panel.get_rect(), border_radius=16)
        pygame.draw.rect(panel, (90, 130, 165, 255), panel.get_rect(), 1, border_radius=16)
        lines = [
            ("SPASI", "mulai / pause"),
            ("SHIFT", f"percepat x{FAST_FORWARD:g} (nyala / mati)"),
            ("1  2  3  /  TAB", "tampilkan satu kepiting saja (lagi = semua)"),
            ("F  /  G", "analisis N percobaan (ronde yang ditonton ikut real-time)"),
            ("ESC", "kembali ke menu"),
            ("H", "tutup bantuan"),
        ]
        panel.blit(self.big.render("Bantuan tombol", True, WHITE), (20, 14))
        for i, (k, d) in enumerate(lines):
            panel.blit(self.font16b.render(k, True, GOLD), (20, 52 + i * 24))
            panel.blit(self.font16.render(d, True, (225, 238, 250)), (200, 52 + i * 24))
        ny = 52 + len(lines) * 24 + 8
        for k, note in enumerate(("Sel berwarna = diperiksa  |  titik = kandidat berikutnya",
                                  "Garis tipis = rute pencarian  |  kotak putih = pemindai berpindah/mundur")):
            panel.blit(self.font.render(note, True, (190, 215, 235)), (20, ny + k * 18))
        self.screen.blit(panel, panel.get_rect(center=(W // 2, MAP_H // 2)))

    def draw(self):
        if self.live_view:
            self.draw_results()
        elif self.state == "menu":
            self.draw_menu()
        elif self.state == "results":
            self.draw_results()
        else:
            self.draw_world()
        pygame.display.flip()


# ===== 10. GAME  (status, ronde, analisis, input) =====
class Game(Layout, Painter):
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((W, H))
        pygame.display.set_caption("Kepiting Pemburu Kerang - A* vs BFS vs DFS")
        self.clock = pygame.time.Clock()
        self._init_fonts()
        self._init_agents()
        self._init_settings()
        self._init_depth_limits()
        self._init_background()

    # ---------- inisialisasi ----------
    def _init_fonts(self):
        f = pygame.font.SysFont
        self.font = f("arial", 15)
        self.font16 = f("arial", 16)
        self.font16b = f("arial", 16, bold=True)
        self.letter_font = f("arial", 12, bold=True)
        self.rank_font = f("arial", 13, bold=True)
        self.mid = f("arial", 20, bold=True)
        self.big = f("arial", 22, bold=True)
        self.title_font = f("arial", 44, bold=True)
        self.small = f("arial", 13)
        self.small_b = f("arial", 13, bold=True)

    def _init_agents(self):
        self.agents = [
            Agent("A*", "Merah", (220, 60, 50), (150, 30, 30), "A", AStarSearch, (-5, -3)),
            Agent("BFS", "Biru", (50, 110, 230), (25, 60, 150), "B", BFSSearch, (5, -3)),
            Agent("DFS", "Kuning", (240, 196, 40), (140, 100, 0), "D", DFSSearch, (0, 5)),
        ]
        self.tiles = []                 # kotak transparan untuk node yang sudah diperiksa (satu warna per kepiting)
        for a in self.agents:
            tile = pygame.Surface((CELL, CELL), pygame.SRCALPHA)
            tile.fill((*a.color, 70))
            self.tiles.append(tile)

    def _init_settings(self):
        # tampilan
        self.focus = None               # None = semua kepiting, 0/1/2 = hanya satu
        self.show_help = False
        self.show_guide = False         # panduan tombol di menu utama
        # permainan
        self.diagonal = True
        self.paused = False
        self.speedup = 1.0              # 1.0 = normal, FAST_FORWARD = dipercepat (tombol SHIFT)
        # waktu dan pesan
        self.anim = 0.0
        self.round_time = 0.0
        self.timer = 0.0
        self.msg, self.msg_t, self.msg_col = "", 0.0, None
        # layar dan peta
        self.state = "menu"             # menu | ready | running | collected | results
        self.map_idx = 0
        self.menu_sel = 0
        self.grid = self.shell = self.static = None
        self.origin = (0, 0)
        # analisis
        self.trial_dd = Dropdown(TRIAL_OPTIONS, TRIAL_OPTIONS.index(DEFAULT_TRIALS))
        self.results = None
        self.trial_store = {}           # percobaan analisis tersimpan: (peta, diagonal, kedalaman) -> daftar percobaan
        self.results_back = "menu"      # layar tujuan saat ESC dari hasil
        self.history = []               # hasil tiap ronde yang dimainkan (format sama seperti percobaan analisis)
        self.live_view = False          # True = layar hasil real-time terbuka di atas game (game tetap jalan)
        self.fill, self.fill_tried, self.fill_key = [], 0, None   # percobaan pelengkap tampilan real-time
        self.round_id = 0               # nomor ronde (untuk cache hasil ronde yang sedang berjalan)
        self.round_start = (0, 0)
        self._cur = (None, None)        # (round_id, trial) hasil ronde yang sedang berjalan

    def _init_depth_limits(self):
        """Kedalaman maksimum tiap peta (dari titik 'S'), untuk 8 arah dan 4 arah."""
        self.map_maxd = []
        for lv in MAPS:
            g, st = parse_map(lv["map"])
            self.map_maxd.append({d: max(depth_map(g, st[0], d).values()) for d in (True, False)})
        self.depth_max = max(v for m in self.map_maxd for v in m.values())
        self.depth = min(DEFAULT_DEPTH, self.depth_max)   # SETELAN kedalaman (tingkat kesulitan)
        self.shell_steps = 0            # jarak sebenarnya kerang saat ini (langkah terpendek dari kepiting merah)
        self.depth_clamped = False      # True kalau setelan melebihi kedalaman terjauh yang tersedia

    def _init_background(self):
        """Latar menu (gradasi laut)."""
        self.menu_bg = pygame.Surface((W, H))
        for y in range(H):
            k = y / H
            pygame.draw.line(self.menu_bg, (int(18 + 20 * k), int(70 + 70 * k), int(120 + 60 * k)), (0, y), (W, y))

    # ---------- peta dan kerang ----------
    def start_map(self, idx):
        self.map_idx = idx
        self.grid, starts = parse_map(MAPS[idx]["map"])
        self.origin = starts[0]             # sel 'S' = acuan wilayah yang terjangkau untuk mengacak titik awal
        for a, s in zip(self.agents, starts):
            a.cell = s
            a.score = 0
            a.clear()
        self.paused = False
        self.history = []
        self.live_view = False
        self._cur = (None, None)
        self.build_static()
        self.spawn_shell()
        self.state = "ready"
        self.msg_t = 0.0

    def spawn_shell(self):
        """Seperti mode analisis: tiap ronde dipilih pasangan (titik awal, kerang) BARU dengan jarak terpendek
        TEPAT = kedalaman yang diset. Titik awal diacak dari semua sel yang terjangkau dari 'S' (bukan dari
        posisi kerang sebelumnya), lalu ketiga kepiting diletakkan di sel itu. Kalau setelan lebih dalam dari
        sel terjauh yang ada, dipakai kedalaman terjauh itu (sama seperti analisis)."""
        dmap = depth_map(self.grid, self.origin, self.diagonal)
        deepest = max(dmap.values())
        eff = min(self.depth, deepest)
        self.depth_clamped = self.depth > deepest
        starts = list(dmap)
        random.shuffle(starts)
        start, pool = self.origin, []
        for st in starts:                   # 'S' pasti punya kerang di kedalaman eff, jadi loop ini selalu ketemu
            pool = [c for c, d in depth_map(self.grid, st, self.diagonal).items() if d == eff]
            if pool:
                start = st
                break
        for a in self.agents:
            a.cell = start
        self.shell = random.choice(pool)
        self.shell_steps = eff

    def refresh_shell_steps(self):
        """Hitung ulang jarak kerang (dipakai kalau mode gerak 4/8 arah berubah)."""
        d = depth_map(self.grid, self.agents[0].cell, self.diagonal)
        self.shell_steps = d.get(self.shell, 0)

    def change_depth(self, delta):
        self.depth = self.depth + delta
        self.clamp_depth()

    # ---------- ronde ----------
    def start_round(self):
        self.refresh_shell_steps()
        self.round_start = self.agents[0].cell          # titik awal ronde ini (dipakai riwayat dan tampilan real-time)
        self.round_id += 1
        for a in self.agents:
            a.begin(self.grid, self.shell, self.diagonal)
        self.round_time = 0.0
        self.state = "running"

    def clear_agents(self):
        for a in self.agents:
            a.clear()

    def flash(self, text, secs=2.0, col=None):
        self.msg, self.msg_t, self.msg_col = text, secs, col

    def record_round(self, order):
        """Simpan statistik ronde yang baru selesai (format sama seperti satu percobaan analisis)."""
        if any(a.path is None for a in self.agents):
            return
        res = [result_row(a.name, a.search, a.cpu_ms, a.peak, a.finish_time) for a in self.agents]
        t = make_trial(res, self.shell, self.agents.index(order[0]))
        t["start"] = self.round_start
        self.history.append(t)

    def finish_round(self):
        # urutan akhir dari waktu tiba TEPAT (seri -> urutan A*, BFS, DFS), bukan dari frame mana yang lebih dulu
        order = sorted((a for a in self.agents if a.path is not None),
                       key=lambda a: (a.exact_finish, self.agents.index(a)))
        for i, a in enumerate(order):
            a.rank, a.finish_time = i + 1, a.exact_finish
        order[0].score += 1
        self.record_round(order)
        if len(self.history) >= self.trial_dd.value():
            self.state = "ready"
            self.timer = 0.0
            self.open_game_results()
            return
        self.state = "collected"
        self.timer = COLLECT_PAUSE
        urutan = "   ".join(f"{a.rank}. {a.name}" for a in order)
        self.flash(f"Semua sudah sampai!   {urutan}", COLLECT_PAUSE, order[0].color)

    def update(self, dt):
        self.anim += dt
        if self.msg_t > 0:
            self.msg_t -= dt
        self._tick(dt)                      # game berhenti total selama layar hasil terbuka (lihat _tick)

    def _tick(self, dt):
        if self.state in ("menu", "ready", "results") or self.paused or self.live_view:
            return                          # live_view terbuka -> game dibekukan, data tabel tidak berubah lagi
        if self.state == "running":
            self._update_running(dt)
        elif self.state == "collected":
            self.timer -= dt
            if self.timer <= 0:
                if len(self.history) >= self.trial_dd.value():
                    self.state = "ready"
                    self.open_game_results()
                    return
                self.spawn_shell()
                self.start_round()

    def _update_running(self, dt):
        sdt = dt * self.speedup
        self.round_time += sdt
        for a in self.agents:
            if a.update(sdt, self):
                a.state = "arrived"
                a.rank = sum(1 for b in self.agents if b.rank) + 1
                a.finish_time = a.exact_finish
                self.flash(f"{a.title} ({a.name}) sampai di kerang - urutan {a.rank}", 1.8, a.color)
        if all(a.state in ("arrived", "stuck") for a in self.agents):
            if any(a.rank for a in self.agents):
                self.finish_round()
            else:                                  # tidak ada jalur sama sekali (seharusnya tidak terjadi)
                self.spawn_shell()
                self.clear_agents()
                self.state = "ready"

    # ---------- analisis ----------
    def _results(self, trials, map_idx, **extra):
        """Bungkus kumpulan percobaan/ronde untuk layar hasil."""
        return {"map_idx": map_idx, "map_name": MAPS[map_idx]["name"], "n": len(trials),
                "diagonal": self.diagonal, "trials": trials, "summary": summarize(trials),
                "scroll": 0, **extra}

    def compute_results(self, map_idx, reset=False):
        """Jalankan percobaan analisis (tanpa animasi) pada peta map_idx.
        Percobaan DISIMPAN per (peta, mode gerak, kedalaman) dan dilanjutkan: kalau jumlah dinaikkan (mis. 1 -> 5),
        percobaan lama dipertahankan dan hanya kekurangannya yang dihitung. Kalau jumlah diturunkan, n percobaan
        pertama dipertahankan dan sisanya dibuang. reset=True membuang simpanan dan mulai dari awal."""
        mp = MAPS[map_idx]
        grid, starts = parse_map(mp["map"])
        start = starts[0]
        dmap = depth_map(grid, start, self.diagonal)
        eff = min(self.depth, max(dmap.values()))
        n = self.trial_dd.value()
        key = (map_idx, self.diagonal, eff)
        if reset or key not in self.trial_store:
            self.trial_store[key] = []
        stored = self.trial_store[key]
        if len(stored) < n:
            done = {(t["start"], t["shell"]) for t in stored}
            cases = pick_cases(grid, start, dmap, eff, n - len(stored), self.diagonal, exclude=done)
            for st, c in cases:                      # n kasus BERBEDA, kedalaman SELALU persis eff
                t = analyze_trial(grid, st, c, self.diagonal)
                t["start"] = st
                stored.append(t)
        del stored[n:]                               # jumlah diturunkan -> sisanya dibuang (naik lagi = hitung baru)
        trials = list(stored)
        self.results = self._results(trials, map_idx, depth_set=self.depth, depth_eff=eff, clamped=self.depth > eff)

    def open_results(self, map_idx):
        """Lompat langsung ke hasil analisis (dari menu atau dari tengah game)."""
        self.results_back = "menu" if self.state == "menu" else self.state
        self.trial_dd.is_open = False
        self.show_busy("Menghitung...")
        self.compute_results(map_idx)
        self.state = "results"

    def current_trial(self):
        """Hasil ronde yang SEDANG berjalan, dihitung tanpa animasi dari kasus (titik awal, kerang) yang sama.
        Waktu tibanya memakai rumus yang sama dengan game, jadi pasti cocok dengan yang nanti diumumkan game."""
        if self.state != "running":
            return None
        if self._cur[0] != self.round_id:
            t = analyze_trial(self.grid, self.round_start, self.shell, self.diagonal)
            t["running"] = True
            self._cur = (self.round_id, t)
        return self._cur[1]

    def ensure_fill(self, need):
        """Pastikan ada `need` percobaan pelengkap (dihitung tanpa animasi) di luar ronde yang dimainkan.
        Disimpan per (peta, mode gerak, kedalaman) supaya tabel tidak berubah-ubah tiap frame."""
        dmap = depth_map(self.grid, self.origin, self.diagonal)
        eff = min(self.depth, max(dmap.values()))
        key = (self.map_idx, self.diagonal, eff)
        if self.fill_key != key:
            self.fill, self.fill_tried, self.fill_key = [], 0, key
        if need <= len(self.fill) or need <= self.fill_tried:
            return
        self.fill_tried = need
        used = {(t["start"], t["shell"]) for t in self.history}
        if self.state == "running":
            used.add((self.round_start, self.shell))
        used |= {(t["start"], t["shell"]) for t in self.fill}
        for st, c in pick_cases(self.grid, self.origin, dmap, eff, need - len(self.fill), self.diagonal, exclude=used):
            t = analyze_trial(self.grid, st, c, self.diagonal)
            t["start"] = st
            t["auto"] = True
            self.fill.append(t)

    def refresh_live(self):
        """Tabel real-time dengan TOTAL N percobaan (dropdown). Urutannya: ronde yang sudah/sedang kamu tonton,
        lalu sisanya dihitung tanpa animasi. Tiap ronde baru selesai, ia menggantikan satu baris pelengkap,
        jadi baris yang kamu tonton selalu sama dengan hasil game."""
        old = self.results
        n = self.trial_dd.value()
        played = list(self.history)
        cur = self.current_trial()
        if cur is not None:
            played.append(cur)
        if len(played) >= n:
            rows = [(i + 1, t) for i, t in enumerate(played)][-n:]     # sudah main lebih banyak: tampilkan n terbaru
        else:
            self.ensure_fill(n - len(played))
            rows = [(i + 1, t) for i, t in enumerate(played + self.fill[:n - len(played)])]
        trials = [dict(t, no=no) for no, t in rows]
        R = self._results(trials, self.map_idx, live=True, running=cur is not None, played=len(played))
        max_sc = max(0, len(trials) - ROWS_VIS)
        auto = old is None or old.get("auto", True)             # belum digulir manual -> ikuti ronde yang sedang main
        if auto:
            cur_row = max(0, min(len(trials), len(played) - (rows[0][0] - 1)) - 1)
            R["scroll"] = min(max_sc, max(0, cur_row - ROWS_VIS + 1))
        else:
            R["scroll"] = min(old["scroll"], max_sc)
        R["auto"] = auto
        self.results = R

    def open_game_results(self):
        """Layar hasil real-time: ronde yang sudah selesai + ronde yang sedang berjalan, selalu sinkron dengan game."""
        self.show_help = False
        self.trial_dd.is_open = False
        self.show_busy("Menghitung...")
        self.results = None
        self.live_view = True
        self.refresh_live()

    def rerun_results(self, reset=False):
        self.show_busy("Menghitung...")
        self.compute_results(self.results["map_idx"], reset=reset)

    def scroll_results(self, delta):
        R = self.results
        R["scroll"] = max(0, min(max(0, len(R["trials"]) - ROWS_VIS), R["scroll"] + delta))
        R["auto"] = False

    # ---------- input: keyboard ----------
    def quit(self):
        pygame.quit()
        sys.exit()

    def _key_live(self, key):
        if key == pygame.K_ESCAPE and self.trial_dd.is_open:
            self.trial_dd.is_open = False
        elif key in (pygame.K_ESCAPE, pygame.K_f, pygame.K_g):
            self.live_view = False
        elif key == pygame.K_r:                 # R = buang percobaan pelengkap, hitung ulang
            self.show_busy("Menghitung...")
            self.fill, self.fill_tried = [], 0
            self.refresh_live()
        else:
            self._key_results(key)

    def handle_key(self, key):
        if self.live_view:
            self._key_live(key)
        elif self.state == "results":
            self._key_results(key)
        elif self.state == "menu":
            self._key_menu(key)
        else:
            self._key_game(key)

    def _key_results(self, key):
        R = self.results
        if key == pygame.K_ESCAPE:
            if self.trial_dd.is_open:
                self.trial_dd.is_open = False
            else:
                self.state = self.results_back
                if self.state == "menu":
                    self.menu_sel = R["map_idx"]
        elif key == pygame.K_r and not R.get("live"):
            self.rerun_results(reset=True)       # R = buang simpanan, ulang dari awal
        elif key == pygame.K_UP:
            self.scroll_results(-1)
        elif key == pygame.K_DOWN:
            self.scroll_results(+1)
        elif key == pygame.K_PAGEUP:
            self.scroll_results(-ROWS_VIS)
        elif key == pygame.K_PAGEDOWN:
            self.scroll_results(+ROWS_VIS)
        elif key == pygame.K_HOME:
            R["scroll"], R["auto"] = 0, False
        elif key == pygame.K_END:
            self.scroll_results(len(R["trials"]))

    def _key_menu(self, key):
        if self.show_guide:                 # panduan terbuka: tombol apa pun menutupnya
            self.show_guide = False
            return
        if key == pygame.K_h:
            self.trial_dd.is_open = False
            self.show_guide = True
        elif key == pygame.K_ESCAPE:
            if self.trial_dd.is_open:
                self.trial_dd.is_open = False
            else:
                self.quit()

    def _key_game(self, key):
        if key == pygame.K_ESCAPE:
            if self.show_help:
                self.show_help = False
            else:
                self.state = "menu"
                self.menu_sel = self.map_idx
        elif key == pygame.K_h:
            self.show_help = not self.show_help
        elif key in (pygame.K_f, pygame.K_g):
            self.open_game_results()
        elif key == pygame.K_SPACE:
            if self.state == "ready":
                if len(self.history) >= self.trial_dd.value():
                    self.start_map(self.map_idx)
                self.start_round()
            else:
                self.paused = not self.paused
        elif key in (pygame.K_LSHIFT, pygame.K_RSHIFT):
            self.speedup = 1.0 if self.speedup > 1.0 else FAST_FORWARD
            self.flash(f"Cepat ON (x{FAST_FORWARD:g})" if self.speedup > 1.0 else "Cepat OFF", 1.2)
        elif key in (pygame.K_1, pygame.K_2, pygame.K_3):
            i = key - pygame.K_1
            self.focus = None if self.focus == i else i
        elif key == pygame.K_TAB:
            order = [None, 0, 1, 2]
            self.focus = order[(order.index(self.focus) + 1) % len(order)]

    # ---------- input: mouse ----------
    def handle_mouse(self, e):
        if self.state not in ("menu", "results") and not self.live_view:
            return
        left_down = (e.type == pygame.MOUSEBUTTONDOWN and e.button == 1)
        if self.state == "menu" and self.show_guide:
            if e.type == pygame.MOUSEBUTTONDOWN:
                self.show_guide = False
            return
        if self.state == "menu" and left_down and self.guide_button().collidepoint(e.pos):
            self.trial_dd.is_open = False
            self.show_guide = True
            return
        # dropdown jumlah percobaan (ada di menu dan di layar hasil)
        if left_down:
            self.place_dropdown()
            res = self.trial_dd.click(e.pos)
            if res is not None:
                if isinstance(res, tuple) and self.live_view:
                    self.show_busy("Menghitung...")
                    self.refresh_live()             # jumlah percobaan diganti -> tabel langsung menyesuaikan
                elif isinstance(res, tuple) and self.state == "results":
                    self.rerun_results()            # pilihan baru langsung dihitung ulang
                return
        if self.state == "results" or self.live_view:
            return

        if left_down:
            if self.start_button().collidepoint(e.pos):
                self.start_map(self.menu_sel)
                return
            if self.depth_minus_rect().collidepoint(e.pos):
                self.change_depth(-1)
                return
            if self.depth_plus_rect().collidepoint(e.pos):
                self.change_depth(+1)
                return
        bar = self.depth_slider_rect().inflate(18, 26)
        if bar.collidepoint(e.pos) and (left_down or (e.type == pygame.MOUSEMOTION and e.buttons[0])):
            self.depth_from_x(e.pos[0])
            return
        if left_down:                               # klik peta = memilih (tidak langsung mulai)
            for i in range(len(MAPS)):
                if self.menu_rect(i).collidepoint(e.pos):
                    self.menu_sel = i
                    return

    # ---------- loop utama ----------
    def run(self):
        while True:
            dt = min(self.clock.tick(60) / 1000.0, 0.05)
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    self.quit()
                elif e.type == pygame.KEYDOWN:
                    self.handle_key(e.key)
                elif e.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN):
                    self.handle_mouse(e)
                elif e.type == pygame.MOUSEWHEEL and (self.state == "results" or self.live_view):
                    self.scroll_results(-e.y)
            self.update(dt)
            self.draw()


if __name__ == "__main__":
    Game().run()