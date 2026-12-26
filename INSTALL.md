# Install — Elvis Mathu's Nairobi rooftop profile

## Upload on GitHub

1. Open https://github.com/Elvismathu/Elvismathu. GitHub displays the profile README when a public repository has exactly the same name as your account and contains a README.md at its default-branch root.
2. Extract the ZIP locally. Upload the **contents** of the archive to the root of that repository, not the outer archive or an enclosing folder. Preserve the assets/, art/, scripts/ and .github/workflows/ paths. Replace the existing README.md with this version if prompted. Back up any unrelated files you want to keep.
3. The easiest way to upload the workflow's hidden .github folder is GitHub Desktop or Git. From a clone of your profile repository, copy the extracted contents into the clone, then commit and push them:
   ```bash
   git add README.md assets art scripts .github/workflows/refresh-profile.yml INSTALL.md REPO-VISUALS.md preview.html
   git commit -m "Redesign profile with Nairobi rooftop"
   git push
   ```
4. Open repository **Settings → Actions → General**, enable Actions if necessary and ensure the workflow can write repository contents. The workflow explicitly requests contents: write. Open **Actions → Refresh GitHub profile → Run workflow** to run a first refresh. GitHub's scheduled events run on the default branch, and their timing can be delayed.
5. Visit https://github.com/Elvismathu to see the new profile. GitHub may cache image displays; refresh the page if necessary.

## What updates

- A fresh API snapshot was fetched when this package was created. The workflow checks public repositories, stars, followers, following and language bytes approximately four times daily. It cannot expose private activity and uses GitHub's built-in workflow token.
- Repository names, links, descriptions, languages and stars refresh automatically. Actual project GIFs and captures are pinned to the inspected source commits, described in REPO-VISUALS.md.
- The new rooftop hero has a 10-second, gently moving camera loop and a full-resolution still fallback. The painted vehicles are not independently animated. The artwork and screenshots are local repository assets, not external third-party badges or live application embeds.
- The phone and email are publicly visible as requested. Remove the contact line if you prefer to make them private.
- GitHub permits profile README content but does not allow it to replace GitHub's surrounding native profile layout or run custom client-side JavaScript.

Open preview.html locally to inspect a rendering of the README. This is a local approximation, not GitHub's own page.

## Test locally

```bash
python -m pip install -r scripts/requirements.txt
python scripts/test_profile.py
python scripts/test-visuals.py
```

The included original artwork is assets/nairobi-rooftop.png. The animated GIF can be rebuilt with FFmpeg:

```bash
ffmpeg -y -i assets/nairobi-rooftop.png -vf "scale=1600:-1,zoompan=z='1+0.025*(1-cos(2*PI*on/80))/2':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=80:s=800x450:fps=8,split[a][b];[a]palettegen=max_colors=128:stats_mode=full[p];[b][p]paletteuse=dither=bayer:bayer_scale=3" -loop 0 assets/nairobi-rooftop.gif
```
