import sqlite3, random, tkinter as tk
from tkinter import messagebox
try: import winsound
except ImportError: winsound = None

db = sqlite3.connect("survival.db")
db.executescript("""
CREATE TABLE IF NOT EXISTS items(name TEXT PRIMARY KEY, hunger INT, thirst INT, heal INT);
CREATE TABLE IF NOT EXISTS inventory(name TEXT PRIMARY KEY, qty INT);
CREATE TABLE IF NOT EXISTS player(id INT PRIMARY KEY, health INT, hunger INT, thirst INT);
CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY, v INT);
INSERT OR IGNORE INTO items VALUES('Chips',25,0,0),('Apple',15,10,0),('Water',0,40,0),('Bandage',0,0,30),
 ('Meat',35,0,0),('Juice',20,30,0),('Medkit',0,0,80);
INSERT OR IGNORE INTO player VALUES(1,100,100,100);
INSERT OR IGNORE INTO meta VALUES('secs',0),('best',0);
""")
st = dict(zip(("health", "hunger", "thirst"), db.execute("SELECT health,hunger,thirst FROM player").fetchone()))
secs, best = (db.execute("SELECT v FROM meta WHERE k=?", (k,)).fetchone()[0] for k in ("secs", "best"))
ICON = {"Chips": "🍟", "Apple": "🍎", "Water": "💧", "Bandage": "🩹", "Meat": "🥩", "Juice": "🧃", "Medkit": "🧰"}
ORDER = list(ICON)
LOOT = {"Chips": 3, "Apple": 3, "Water": 3, "Bandage": 1}           # bandages are rare
RECIPES = {"Juice": {"Apple": 1, "Water": 1}, "Medkit": {"Bandage": 2}}
G, OR, OR2 = "#3d8b3d", "#f0a030", "#f7c46c"                         # forest green, orange panel, light slot
cur, sel, cool = [], [None], [False]

root = tk.Tk(); root.title("Survival"); root.geometry("560x720"); root.resizable(0, 0); root.configure(bg=G)
hearts = tk.Label(root, bg=G, fg="#ff4d4d", font=("Segoe UI Symbol", 20)); hearts.pack(pady=(10, 0))
bars = {k: tk.Label(root, bg=G, font=("Consolas", 14, "bold")) for k in ("hunger", "thirst")}
for b in bars.values(): b.pack()
clock = tk.Label(root, fg="white", bg=G, font=("Segoe UI", 10)); clock.pack(pady=4)
msg = tk.Label(root, text="Stay alive!", fg="#fff3b0", bg=G, font=("Segoe UI", 11, "italic"), wraplength=500); msg.pack()

def total_dummy(): pass
def have(n): return (db.execute("SELECT qty FROM inventory WHERE name=?", (n,)).fetchone() or (0,))[0]
def add(n, q=1): db.execute("INSERT INTO inventory VALUES(?,?) ON CONFLICT(name) DO UPDATE SET qty=qty+?", (n, q, q))
def night(): return secs % 120 >= 60                                  # 60 s day, 60 s night
def hurt(n):
    st["health"] = max(0, st["health"] - n)
    if winsound: winsound.Beep(300, 120)

def slot(parent, cmd, size, font):
    f = tk.Frame(parent, bg=OR2, bd=3, relief="ridge", width=size, height=size)
    ic = tk.Label(f, bg=OR2, font=("Segoe UI Emoji", font)); ic.place(relx=.5, rely=.5, anchor="center")
    q = tk.Label(f, bg=OR2, font=("Segoe UI", 9, "bold")); q.place(relx=1, rely=0, anchor="ne")
    for w in (f, ic, q): w.bind("<Button-1>", lambda e: cmd())
    return f, ic, q

# ---- tabs + pages ----
tabs = tk.Frame(root, bg=G); tabs.pack(pady=6)
body = tk.Frame(root, bg=G, height=330); body.pack(fill="x"); body.pack_propagate(False)
pages = {n: tk.Frame(body, bg=OR, bd=4, relief="ridge") for n in ("Backpack", "Crafting", "Explore")}
def show(n):
    for p in pages.values(): p.pack_forget()
    pages[n].pack(padx=20, pady=4, fill="both", expand=True)
for n, e in (("Backpack", "🎒"), ("Crafting", "🛠"), ("Explore", "🔍")):
    tk.Button(tabs, text=f"{e}\n{n}", command=lambda n=n: show(n), bg=OR, activebackground=OR2, relief="ridge", bd=4,
              font=("Segoe UI", 10, "bold"), width=11).pack(side="left", padx=5)

def pick(i):
    if i < len(cur): sel[0] = cur[i][0]; refresh()
inner = tk.Frame(pages["Backpack"], bg=OR); inner.pack(expand=True)
grid = [slot(inner, lambda i=i: pick(i), 74, 24) for i in range(12)]
for i, s in enumerate(grid): s[0].grid(row=i // 4, column=i % 4, padx=4, pady=4)
tk.Button(inner, text="✋ Use selected", command=lambda: use(), bg=OR2, relief="ridge", bd=4, font=("Segoe UI", 10, "bold")).grid(row=3, column=0, columnspan=4, pady=4)

for n, r in RECIPES.items():
    row = tk.Frame(pages["Crafting"], bg=OR); row.pack(pady=22)
    tk.Label(row, bg=OR, font=("Segoe UI Emoji", 15), text=f"{ICON[n]} {n} = " + " + ".join(f"{q}{ICON[i]}" for i, q in r.items())).pack(side="left", padx=10)
    tk.Button(row, text="Craft", command=lambda n=n: craft(n), bg=OR2, relief="ridge", bd=4, font=("Segoe UI", 10, "bold")).pack(side="left")

tk.Label(pages["Explore"], bg=OR, font=("Segoe UI", 11), text="Search for supplies.\nWolves are worse at night 🌙").pack(pady=30)
btn = tk.Button(pages["Explore"], text="🔍 Scavenge", command=lambda: scavenge(), bg="#a6e3a1", relief="ridge", bd=4, font=("Segoe UI", 14, "bold")); btn.pack()

# ---- actions ----
def refresh():
    h = -(-st["health"] // 10)
    hearts["text"] = f"{'♥' * h}{'♡' * (10 - h)}  {st['health']}"
    for k, ic, c in (("hunger", "🍖", "#ffd54f"), ("thirst", "💧", "#4fc3f7")):
        n = round(st[k] / 10); bars[k]["text"] = f"{ic} {'█' * n}{'░' * (10 - n)} {st[k]}"; bars[k]["fg"] = "#ff5555" if st[k] <= 20 else c
    cur[:] = sorted(db.execute("SELECT name,qty FROM inventory WHERE qty>0"), key=lambda r: ORDER.index(r[0]))[:12]
    for i, s in enumerate(grid):
        n, c = cur[i] if i < len(cur) else ("", 0)
        s[1]["text"], s[2]["text"] = ICON.get(n, ""), c or ""
        for w in s: w["bg"] = "#ffe08a" if n and n == sel[0] else OR2
    for i, s in enumerate(hot[:7]): s[2]["text"] = have(ORDER[i]) or ""; s[1]["fg"] = "black" if have(ORDER[i]) else "#b8863b"
    clock["text"] = f"{'🌙' if night() else '🌞'} Day {secs // 120 + 1}    ⏱ {secs // 60}m{secs % 60}s    🏆 best {best // 60}m{best % 60}s"
    db.execute("UPDATE player SET health=?,hunger=?,thirst=? WHERE id=1", tuple(st.values()))
    db.execute("UPDATE meta SET v=? WHERE k='secs'", (secs,)); db.execute("UPDATE meta SET v=? WHERE k='best'", (best,)); db.commit()

def scavenge():
    if cool[0]: msg["text"] = "Wait, you're catching your breath..."; return
    cool[0] = True; btn.config(state="disabled"); root.after(3000, lambda: (cool.__setitem__(0, False), btn.config(state="normal")))
    r = random.random()
    if r < (.30 if night() else .15):                                 # wolves are worse at night
        if messagebox.askyesno("🐺 Wolf!", "A wolf attacks! Fight it?\n(No = run away)"):
            if random.random() < .5: add("Meat"); msg["text"] = "You beat the wolf! Got 🥩 Meat"
            else: hurt(25); msg["text"] = "The wolf won! -25 health"
        else: hurt(5); msg["text"] = "You ran away. -5 health"
    elif r < .45: msg["text"] = "You searched... and found nothing."
    else:
        n = random.choices(list(LOOT), list(LOOT.values()))[0]; add(n); msg["text"] = f"Found {ICON[n]} {n}!"
    refresh()

def craft(name):
    if any(have(i) < q for i, q in RECIPES[name].items()):
        msg["text"] = "Need: " + ", ".join(f"{q} {i}" for i, q in RECIPES[name].items()); return
    for i, q in RECIPES[name].items(): add(i, -q)
    add(name); msg["text"] = f"Crafted {ICON[name]} {name}!"; refresh()

def use(name=None):
    name = name or sel[0]
    if not name or not have(name): msg["text"] = "Pick an item you have first."; return
    h, th, he = db.execute("SELECT hunger,thirst,heal FROM items WHERE name=?", (name,)).fetchone()
    add(name, -1)
    for k, v in (("hunger", h), ("thirst", th), ("health", he)): st[k] = min(100, st[k] + v)
    msg["text"] = f"Used {ICON[name]} {name}"; refresh()

def tick():
    global secs, best
    secs += 1; best = max(best, secs)
    if secs % 10 == 0:                    # every 10 s: -1 hunger, -1 thirst
        st["hunger"] = max(0, st["hunger"] - 1); st["thirst"] = max(0, st["thirst"] - 1)
    if secs % 2 == 0 and 0 in (st["hunger"], st["thirst"]):   # starving: -1 health / 2 s
        st["health"] -= 1; msg["text"] = "⚠ Starving! Eat or drink!"
    refresh()
    if st["health"] <= 0:
        messagebox.showinfo("Game over", f"You survived {secs // 60}m {secs % 60}s. Try again!")
        st.update(health=100, hunger=100, thirst=100); secs = 0; refresh()
    root.after(1000, tick)

# ---- hotbar (keys 1-7 use items, 8 scavenges) ----
acts = [lambda n=n: use(n) for n in ORDER] + [lambda: scavenge()]
bar = tk.Frame(root, bg=OR, bd=4, relief="ridge"); bar.pack(side="bottom", pady=10)
hot = [slot(bar, acts[i], 58, 18) for i in range(8)]
for i, s in enumerate(hot):
    s[0].grid(row=0, column=i, padx=2, pady=2)
    k = tk.Label(s[0], text=i + 1, bg=OR2, font=("Segoe UI", 8)); k.place(relx=0, rely=1, anchor="sw")
    if i < 7: s[1]["text"] = ICON[ORDER[i]]
    else: s[1]["text"] = "🔍"
root.bind("<Key>", lambda e: acts[int(e.char) - 1]() if e.char in "12345678" and e.char else None)
show("Backpack"); refresh(); tick(); root.mainloop()