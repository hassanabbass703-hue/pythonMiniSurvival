
import sqlite3, random, tkinter as tk
from tkinter import ttk, messagebox

db = sqlite3.connect("survival.db")
db.execute("""CREATE TABLE IF NOT EXISTS save
(h INTEGER, hu INTEGER, th INTEGER, secs INTEGER, best INTEGER)""")
if not db.execute("SELECT * FROM save").fetchone():
    db.execute("INSERT INTO save VALUES(100,100,100,0,0)")
db.commit()

h, hu, th, secs, best = db.execute("SELECT * FROM save").fetchone()
items = {
    "Chips": (25,0,0), "Apple": (15,10,0),
    "Water": (0,40,0), "Bandage": (0,0,30),
    "Meat": (35,0,0), "Juice": (20,30,0),
    "Medkit": (0,0,80)
}
loot = {"Chips":4,"Apple":4,"Water":4,"Bandage":1}
recipes = {"Juice":{"Apple":1,"Water":1},
           "Medkit":{"Bandage":2}}
icons = dict(zip(items,["🍟","🍎","💧","🩹","🥩","🧃","🧰"]))
inv = {n:0 for n in items}
for n,q in db.execute("SELECT name,qty FROM inventory"):
    if n in inv: inv[n] = q

BG = "#1e1e2e"
root = tk.Tk()
root.title("SURVIVAL PRO")
root.geometry("380x620")
root.resizable(False,False)
root.configure(bg=BG)
style = ttk.Style()
style.theme_use("clam")

def save():
    db.execute("DELETE FROM save")
    db.execute("INSERT INTO save VALUES(?,?,?,?,?)",
               (h,hu,th,secs,best))
    db.execute("CREATE TABLE IF NOT EXISTS inventory(name TEXT PRIMARY KEY,qty INT)")
    db.execute("DELETE FROM inventory")
    db.executemany("INSERT INTO inventory VALUES(?,?)",
                   [(n,q) for n,q in inv.items() if q>0])
    db.commit()

def say(t):
    msg.config(text=t)

def refresh():
    for k,v in [("Health",h),("Hunger",hu),("Thirst",th)]:
        bars[k].config(value=max(0,v))
        labels[k].config(text=f"{k}: {v}/100")
    listing.delete(0,"end")
    for n,q in inv.items():
        if q: listing.insert("end",f"{icons[n]} {n} x{q}")
    total = sum(inv.values())
    clock.config(text=f"{'🌙 NIGHT' if secs%120>=60 else '☀ DAY'} | Day {secs//120+1} | {secs//60}m {secs%60}s")
    bag.config(text=f"🎒 Backpack: {total}/12 | 🏆 Best: {best//60}m {best%60}s")
    save()

def add(n,q=1):
    inv[n] = max(0,inv[n]+q)

def scavenge():
    if sum(inv.values())>=12:
        say("Backpack full!"); return
    search.config(state="disabled")
    root.after(2000,lambda:search.config(state="normal"))
    r=random.random()
    if r < (0.28 if secs%120>=60 else 0.12):
        if messagebox.askyesno("Wolf encounter","A wolf appears! Fight?"):
            if random.random()<0.5:
                add("Meat"); say("You survived! Found meat.")
            else:
                damage(25); say("Wolf attack! -25 health")
        else:
            damage(5); say("Escaped! -5 health")
    elif r<0.40:
        say("Nothing found. Try again!")
    else:
        n=random.choices(list(loot),weights=list(loot.values()))[0]
        add(n); say(f"Found {icons[n]} {n}!")
    refresh()

def damage(x):
    global h
    h=max(0,h-x)

def use():
    selection=listing.curselection()
    if not selection: return
    n=listing.get(selection[0]).split()[1]
    if inv[n]<=0: return
    global h,hu,th
    a,b,c=items[n]
    add(n,-1)
    hu=min(100,hu+a)
    th=min(100,th+b)
    h=min(100,h+c)
    say(f"Used {n} successfully!")
    refresh()

def craft(n):
    if any(inv[i]<q for i,q in recipes[n].items()):
        say("Not enough crafting materials!")
        return
    for i,q in recipes[n].items(): add(i,-q)
    add(n)
    say(f"Crafted {n}!")
    refresh()

def tick():
    global h,hu,th,secs,best
    secs+=1
    best=max(best,secs)
    if secs%10==0:
        hu=max(0,hu-2)
        th=max(0,th-2)
    if secs%2==0 and (hu==0 or th==0):
        damage(1)
        say("⚠ Find food and water!")
    refresh()
    if h<=0:
        messagebox.showinfo("Game Over",f"Survived {secs//60}m {secs%60}s")
        h,hu,th,secs=100,100,100,0
        inv.update({n:0 for n in inv})
        refresh()
    root.after(1000,tick)

tk.Label(root,text="🏕 SURVIVAL PRO",font=("Segoe UI",20,"bold"),
         fg="#a6e3a1",bg=BG).pack(pady=12)

bars,labels={},{}
for k,c in [("Health","#e74c3c"),("Hunger","#f39c12"),("Thirst","#3498db")]:
    labels[k]=tk.Label(root,bg=BG,fg="white",font=("Arial",11,"bold"))
    labels[k].pack()
    bars[k]=ttk.Progressbar(root,length=310,maximum=100)
    bars[k].pack(pady=4)
    style.configure("Horizontal.TProgressbar",background=c)

clock=tk.Label(root,bg=BG,fg="#a6e3a1",font=("Arial",11))
clock.pack(pady=8)
bag=tk.Label(root,bg=BG,fg="#f9e2af")
bag.pack()
msg=tk.Label(root,text="Survive as long as possible!",
             bg=BG,fg="white",wraplength=330)
msg.pack(pady=12)

listing=tk.Listbox(root,height=9,bg="#313244",fg="white",
                   font=("Arial",12),bd=0,
                   selectbackground="#585b70")
listing.pack(fill="x",padx=25,pady=8)

def button(text,cmd,color):
    return tk.Button(root,text=text,command=cmd,bg=color,
                     fg="#1e1e2e",font=("Arial",10,"bold"),
                     width=15,bd=0,pady=7)

row=tk.Frame(root,bg=BG)
row.pack(pady=5)
search=button("🔍 Scavenge",scavenge,"#a6e3a1")
search.pack(in_=row,side="left",padx=5)
button("✋ Use Item",use,"#89b4fa").pack(in_=row,side="left",padx=5)

row=tk.Frame(root,bg=BG)
row.pack(pady=5)
button("🧃 Craft Juice",lambda:craft("Juice"),
       "#f9e2af").pack(in_=row,side="left",padx=5)
button("🧰 Craft Medkit",lambda:craft("Medkit"),
       "#f38ba8").pack(in_=row,side="left",padx=5)

listing.bind("<Double-Button-1>",use)
root.protocol("WM_DELETE_WINDOW",lambda:(save(),root.destroy()))
refresh()
tick()
root.mainloop()
