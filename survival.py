import sqlite3, random, tkinter as tk
from tkinter import ttk, messagebox

db = sqlite3.connect("survival.db")
db.executescript("""
CREATE TABLE IF NOT EXISTS items(name TEXT PRIMARY KEY, hunger INT, thirst INT, heal INT);
CREATE TABLE IF NOT EXISTS inventory(name TEXT PRIMARY KEY REFERENCES items(name), qty INT);
CREATE TABLE IF NOT EXISTS player(id INT PRIMARY KEY, health INT, hunger INT, thirst INT);
INSERT OR IGNORE INTO items VALUES('Chips',25,0,0),('Apple',15,10,0),('Water',0,40,0),('Bandage',0,0,30);
INSERT OR IGNORE INTO player VALUES(1,100,100,100);
""")
st = dict(zip(("health", "hunger", "thirst"), db.execute("SELECT health,hunger,thirst FROM player").fetchone()))
t = 0

root = tk.Tk(); root.title("Survival")
bars = {}
for k in st:
    ttk.Label(root, text=k.title()).pack()
    bars[k] = ttk.Progressbar(root, maximum=100, length=250); bars[k].pack(pady=2)
msg = ttk.Label(root, text="Stay alive!"); msg.pack(pady=4)
inv = tk.Listbox(root, height=6); inv.pack(fill="x", padx=10)

def refresh():
    for k, b in bars.items(): b["value"] = st[k]
    inv.delete(0, "end")
    for n, q in db.execute("SELECT name,qty FROM inventory WHERE qty>0"): inv.insert("end", f"{n} x{q}")
    db.execute("UPDATE player SET health=?,hunger=?,thirst=? WHERE id=1", tuple(st.values())); db.commit()

def add(name):
    db.execute("INSERT INTO inventory VALUES(?,1) ON CONFLICT(name) DO UPDATE SET qty=qty+1", (name,))

def scavenge():
    n = random.choice([r[0] for r in db.execute("SELECT name FROM items")])
    add(n); msg["text"] = f"Found {n}!"; refresh()

def use():
    if not inv.curselection(): return
    name = inv.get(inv.curselection()[0]).rsplit(" x", 1)[0]
    h, th, he = db.execute("SELECT hunger,thirst,heal FROM items WHERE name=?", (name,)).fetchone()
    db.execute("UPDATE inventory SET qty=qty-1 WHERE name=?", (name,))
    for k, v in (("hunger", h), ("thirst", th), ("health", he)): st[k] = min(100, st[k] + v)
    msg["text"] = f"Used {name}"; refresh()

def tick():
    global t
    t += 1
    if t % 10 == 0:                       # every 10 s: -1 hunger, -1 thirst
        st["hunger"] = max(0, st["hunger"] - 1); st["thirst"] = max(0, st["thirst"] - 1)
    if t % 2 == 0 and 0 in (st["hunger"], st["thirst"]):   # starving: -1 health / 2 s
        st["health"] -= 1
    refresh()
    if st["health"] <= 0:
        messagebox.showinfo("Game over", "You died! Restarting...")
        st.update(health=100, hunger=100, thirst=100); refresh()
    root.after(1000, tick)

ttk.Button(root, text="Scavenge", command=scavenge).pack(side="left", padx=10, pady=8)
ttk.Button(root, text="Use selected", command=use).pack(side="right", padx=10, pady=8)
refresh(); tick(); root.mainloop()
