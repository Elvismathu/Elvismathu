#!/usr/bin/env python3
"""Publish a verified, public-only GitHub profile snapshot for the Nairobi rooftop profile."""
from __future__ import annotations
import html
import json
import os
import re
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

try:
    from .dashboard import snapshot_png
except ImportError:
    from dashboard import snapshot_png

ROOT=Path(__file__).resolve().parents[1]
LOGIN="Elvismathu"
START="<!-- LIVE:START -->"
END="<!-- LIVE:END -->"
ART={"vidasave":"vidasave.gif","crown64":"crown64.gif","pos":"pos.gif"}
CREDIT={"vidasave":"Original repository demo","crown64":"Actual application capture","pos":"Repository screenshot slideshow"}
PRIORITY={n:i for i,n in enumerate(ART)}
PROFILE_NAMES={LOGIN.lower(),LOGIN.lower()+"-"}

def get(path:str):
    headers={"Accept":"application/vnd.github+json","User-Agent":"Elvismathu-profile-refresh",
             "X-GitHub-Api-Version":"2022-11-28"}
    if token:=os.getenv("GITHUB_TOKEN"):headers["Authorization"]="Bearer "+token
    for attempt in range(3):
        try:
            with urlopen(Request("https://api.github.com"+path,headers=headers),timeout=30) as result:
                return json.load(result)
        except HTTPError as exc:
            if exc.code not in (429,500,502,503,504) or attempt==2:
                raise RuntimeError(f"GitHub API returned {exc.code} for {path}") from exc
        except (URLError,TimeoutError):
            if attempt==2:raise
        time.sleep(3*(attempt+1))
    raise RuntimeError("GitHub API retry limit reached")

def repo_path(name:str)->str:
    return f"/repos/{quote(LOGIN,safe='')}/{quote(name,safe='')}"

def repo_url(name:str)->str:
    return f"https://github.com/{quote(LOGIN,safe='')}/{quote(name,safe='')}"

def integer(value,label):
    if type(value) is not int or value<0:raise ValueError("Invalid GitHub "+label)
    return value

def load():
    u=get(f"/users/{LOGIN}")
    if not isinstance(u,dict) or str(u.get("login","")).casefold()!=LOGIN.casefold():
        raise ValueError("GitHub account identity did not match")
    for key in ("public_repos","followers","following"):integer(u.get(key),key)
    repos=[]
    for page in range(1,1001):
        batch=get(f"/users/{LOGIN}/repos?type=owner&per_page=100&page={page}")
        if not isinstance(batch,list):raise ValueError("Unexpected repository response")
        for r in batch:
            if r.get("private") is not False or r.get("owner",{}).get("login","").casefold()!=LOGIN.casefold():continue
            if not isinstance(r.get("name"),str) or not r["name"]:raise ValueError("Invalid repo name")
            integer(r.get("id"),"repo ID");integer(r.get("stargazers_count"),"stars")
            repos.append(r)
        if len(batch)<100:break
    else:raise RuntimeError("Public repo pagination limit reached")
    if len({r["id"] for r in repos})!=len(repos) or len(repos)!=u["public_repos"]:
        raise RuntimeError("Repository list changed or is incomplete; keep the previous snapshot")
    languages=Counter()
    for r in repos:
        if r.get("fork") or r["name"].lower() in PROFILE_NAMES:continue
        data=get(repo_path(r["name"])+"/languages")
        if not isinstance(data,dict) or any(type(v) is not int or v<0 for v in data.values()):
            raise ValueError("Invalid GitHub language bytes")
        languages.update(data)
    return u,repos,languages

def clean(value)->str:
    return html.escape(" ".join(str(value or "").split()),quote=True)

def preview(art:str,label:str,url:str)->str:
    if not (ROOT/"assets"/art).is_file():
        art=art.removesuffix(".gif")+".png"
    credit=CREDIT.get(label.lower(),"Repository visual")
    if label.lower()=="crown64" and not (ROOT/"assets"/"crown64.gif").is_file():
        credit="Original repository artwork"
    if art.endswith(".gif"):
        still=art.removesuffix(".gif")+".png"
        media=(f'<picture><source media="(prefers-reduced-motion: reduce)" srcset="assets/{still}">'
               f'<img src="assets/{art}" alt="{clean(credit)} for {label}" width="480"></picture>')
    else:
        media=f'<img src="assets/{art}" alt="{clean(credit)} for {label}" width="480">'
    return f'<a href="{url}">{media}</a><br><sub>{clean(credit)}</sub><br>'

def description(r):
    desc=" ".join(str(r.get("description") or "No public description provided.").split())
    known={
        "youtube,instagram and facebook video downloader":"YouTube, Instagram and Facebook video downloader.",
        "chess game {python purely}":"Chess game built in Python.",
        "pharmacy point of sale system":"Pharmacy point-of-sale system.",
    }
    desc=known.get(desc.casefold(),desc)
    return clean(desc[:217]+"…" if len(desc)>220 else desc)

def project_card(r:dict)->str:
    name=r["name"];label=clean(name);url=repo_url(name);art=ART.get(name.lower())
    pic=preview(art,label,url) if art else ""
    meta=(clean(r.get("language") or "Language not detected")+f" · ★ {r['stargazers_count']}"
          +(" · Fork" if r.get("fork") else "")+(" · Archived" if r.get("archived") else ""))
    pushed=f'<br><sub>Last push: {clean(r["pushed_at"][:10])}</sub>' if r.get("pushed_at") else ""
    return (f'<td width="50%" valign="top">{pic}<a href="{url}"><strong>{label}</strong></a><br>'
            f'{description(r)}<br><sub>{meta}</sub>{pushed}</td>')

def fallback_card(name,desc,art):
    url=repo_url(name)
    return f'<td width="50%" valign="top">{preview(art,clean(name),url)}<a href="{url}"><strong>{clean(name)}</strong></a><br>{clean(desc)}</td>'

def grid(cards:list[str])->str:
    if not cards:return "_No public project repositories currently listed._"
    rows=[]
    for i in range(0,len(cards),2):
        cells=cards[i:i+2]
        if len(cells)==1:cells=[cells[0].replace('<td width="50%"','<td colspan="2" width="100%" align="center"',1).replace('width="480"','width="760"')]
        rows.append("<tr>\n"+"\n".join(cells)+"\n</tr>")
    return '<table width="100%">\n'+"\n".join(rows)+"\n</table>"

def sorted_projects(repos):
    return sorted((r for r in repos if r["name"].lower() not in PROFILE_NAMES),
                  key=lambda r:(PRIORITY.get(r["name"].lower(),99),r["name"].lower()))

def render(u,repos,languages,verified_at):
    projects=sorted_projects(repos);stars=sum(r["stargazers_count"] for r in repos)
    alt=f"GitHub public snapshot: {u['public_repos']} repositories, {stars} stars received, {u['followers']} followers, {u['following']} following."
    lines=["## Selected projects","",grid([project_card(r) for r in projects]),"",
           "_Project visuals are sourced from the repositories or captured directly from their checked-out source. See [visual provenance](REPO-VISUALS.md). Repository metadata is refreshed automatically; visual assets remain pinned to the inspected commits._","",
           "## GitHub at a glance","",f'<img src="assets/github-snapshot.png" alt="{clean(alt)}" width="100%">',"",
           "<details>","<summary>Read verified metrics and language breakdown</summary>","",
           "| Public repositories | Stars received | Followers | Following |",
           "| :---: | :---: | :---: | :---: |",
           f"| {u['public_repos']} | {stars} | {u['followers']} | {u['following']} |",""]
    total=sum(languages.values())
    if total:
        lines+=["| Language | Share of detected code bytes |","| --- | ---: |"]
        for language,n in sorted(languages.items(),key=lambda kv:(-kv[1],kv[0])):
            if n:lines.append(f"| {clean(language).replace('|','&#124;')} | {n/total:.1%} |")
        lines+=["","_Languages are based on owned, non-fork public projects, excluding the profile repo._"]
    else:lines+=["_No language breakdown available._"]
    lines+=["","</details>","",
            f"_Last verified snapshot: {verified_at[:10]} {verified_at[11:16]} UTC. Stars are received on owned public repos; no estimated contribution counts._","",
            "[All public repositories](https://github.com/Elvismathu?tab=repositories) · [Contribution activity](https://github.com/Elvismathu)"]
    return "\n".join(lines)

def data_json(u,repos,languages,verified_at)->bytes:
    fields=("name","description","language","stargazers_count","fork","archived","pushed_at")
    snapshot={"status":"verified","verified_at":verified_at,"login":LOGIN,
       "public_repos":u["public_repos"],"followers":u["followers"],"following":u["following"],
       "stars_received":sum(r["stargazers_count"] for r in repos),
       "projects":[{k:r.get(k) for k in fields} for r in sorted_projects(repos)],"language_bytes":dict(languages)}
    return (json.dumps(snapshot,ensure_ascii=False,indent=2,sort_keys=True)+"\n").encode("utf-8")

def replace_region(text,start,end,content):
    if text.count(start)!=1 or text.count(end)!=1 or text.index(start)>=text.index(end):
        raise ValueError(f"README must contain exactly one valid {start} marker pair")
    return re.sub(re.escape(start)+".*?"+re.escape(end),lambda _:start+"\n\n"+content+"\n\n"+end,text,flags=re.S)

def write_if_changed(path:Path,data:bytes):
    if path.is_file() and path.read_bytes()==data:return
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_name(path.name+".tmp");tmp.write_bytes(data);tmp.replace(path)

def update():
    readme=ROOT/"README.md"
    # Fetch and validate all account data before updating the snapshot.
    u,repos,languages=load()
    now=datetime.now(timezone.utc).isoformat(timespec="minutes")
    new=replace_region(readme.read_text(encoding="utf-8"),START,END,render(u,repos,languages,now))
    png=snapshot_png(u,repos,languages)
    json_data=data_json(u,repos,languages,now)
    write_if_changed(ROOT/"assets"/"github-snapshot.png",png)
    write_if_changed(ROOT/"assets"/"github-snapshot.json",json_data)
    write_if_changed(readme,new.encode("utf-8"))
    print(f"Verified {len(repos)} public repositories; refreshed rooftop profile.")

if __name__=="__main__":
    update()
