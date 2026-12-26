"""Generate a high-contrast public GitHub snapshot from verified API data.

No stock metrics are provided; an uninitialised dashboard contains only a status message.
The PNG is generated locally in the Actions job so it does not depend on external stat-card services.
"""
from __future__ import annotations
from io import BytesIO
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from collections import Counter

W, H = 1120, 448
INK = "#0B1824"
TILE = "#142636"
BORDER = "#314858"
CREAM = "#FFF3DC"
TEXT = "#ECF0EC"
MUTED = "#B3C2C8"
TEAL = "#8DBEAD"
AMBER = "#E7BF84"
COLORS = ["#94C4B0", "#E9BD80", "#98B8DD", "#D4A6AB", "#BAAFD9", "#B8C4B6"]

def font(size: int, bold=False):
    # DejaVu is common on GitHub's Linux runners; Pillow's bundled default
    # keeps the generator usable when the host does not provide system fonts.
    names = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf",
    ]
    for name in names:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default(size=size)

def fit(draw, text, width, size=18, bold=False, minimum=12):
    for n in range(size, minimum-1, -1):
        f=font(n,bold)
        if draw.textlength(text,font=f)<=width:
            return f,text
    f=font(minimum,bold)
    while text and draw.textlength(text+"…",font=f)>width:
        text=text[:-1]
    return f,text+"…"

def place(draw, x, y, text, size=18, fill=TEXT, bold=False, width=None):
    if width is None:
        draw.text((x,y),text,font=font(size,bold),fill=fill)
    else:
        f,text=fit(draw,text,width,size,bold)
        draw.text((x,y),text,font=f,fill=fill)

def panel(draw, rect, radius=16, fill=TILE, outline=BORDER):
    draw.rounded_rectangle(rect, radius, fill=fill, outline=outline, width=1)

def metrics(user, repos, languages):
    public_count=int(user["public_repos"])
    stars=sum(int(r["stargazers_count"]) for r in repos)
    values=[public_count,stars,int(user["followers"]),int(user["following"])]
    if any(v<0 for v in values): raise ValueError("Negative GitHub metric")
    total=sum(languages.values())
    lang_rows=[(k,v) for k,v in sorted(languages.items(), key=lambda x:(-x[1],x[0])) if v>0]
    if total and len(lang_rows)>6:
        remainder=sum(v for _,v in lang_rows[5:])
        lang_rows=lang_rows[:5]+[("Other languages",remainder)]
    return values,lang_rows,total

def snapshot_png(user=None, repos=None, languages=None) -> bytes:
    im=Image.new("RGB",(W,H),INK); d=ImageDraw.Draw(im)
    # Warm quiet editorial accents, no fictitious charts or decorative ratings.
    d.rounded_rectangle((0,0,W-1,H-1),24,fill=INK,outline=BORDER,width=2)
    d.rounded_rectangle((30,29,37,64),3,fill=AMBER)
    place(d,52,27,"GitHub at a glance",27,CREAM,True)
    place(d,52,62,"Public account snapshot",15,MUTED)
    if user is None:
        panel(d,(30,112,1090,413),20)
        place(d,60,170,"Waiting for the first verified refresh",29,CREAM,True,width=970)
        place(d,60,224,"The profile will populate from GitHub after the setup workflow succeeds.",18,MUTED,width=970)
        place(d,60,275,"No estimates or placeholder numbers are displayed.",17,TEAL,width=970)
    else:
        repos=repos or []; languages=languages or Counter()
        vals,rows,total=metrics(user,repos,languages)
        labels=["Public repositories","Stars received","Followers","Following"]
        for i,(label,value) in enumerate(zip(labels,vals)):
            x=30+i*268
            panel(d,(x,112,x+254,231),15)
            place(d,x+18,133,str(value),43,CREAM,True,width=218)
            place(d,x+18,193,label,16,MUTED,width=218)
        panel(d,(30,245,1090,413),18)
        place(d,49,263,"Languages by detected code bytes",18,CREAM,True)
        if not total or not rows:
            place(d,49,314,"No detected language data for the included public projects.",17,MUTED,width=1000)
        else:
            # A single segmented bar with accurate proportions, plus readable labels.
            left,right,y0,y1=49,1070,305,327
            curr=left
            for i,(name,amount) in enumerate(rows):
                end=right if i==len(rows)-1 else round(left+(right-left)*sum(v for _,v in rows[:i+1])/total)
                if end>curr:d.rectangle((curr,y0,end-1,y1),fill=COLORS[i])
                curr=end
            for i,(name,amount) in enumerate(rows):
                col=i%3;row=i//3;x=49+col*343;y=341+row*30
                d.rounded_rectangle((x,y+3,x+13,y+16),3,fill=COLORS[i])
                label=f"{name}  {amount/total:.1%}"
                place(d,x+22,y,label,15,TEXT,width=313)
    out=BytesIO();im.save(out,format="PNG",optimize=True);return out.getvalue()

if __name__=="__main__":
    path=Path(__file__).resolve().parents[1]/"assets"/"github-snapshot.png"
    path.write_bytes(snapshot_png())
