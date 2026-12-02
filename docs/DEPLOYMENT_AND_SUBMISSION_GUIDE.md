# Deployment and submission guide

This guide walks through the three things only you can do: publish the repository, deploy the dashboard and record the videos. The code in this repository is already tested and ready.

## 0. Before you start

- Open `reports/Research_Paper_UK_Top50.docx` and replace `[Your name]` on the title page. Re-save it, and re-export a PDF if you want one.
- Review `data/artist_origin_lookup.csv`. It holds origin labels for the top artists, written from general knowledge. Correct anything you know to be wrong, then run `python run_analysis.py` and re-check the paper's origin figures (Section 3.2) if you change it.
- Check the paper's recommendations match what you want to argue. They follow the data, but they are your submission.

## 1. Put the project on GitHub

### Option A: command line

1. Create an empty repository on github.com (for example `uk-top50-market-structure`). Do not add a README or `.gitignore` there; the project already has them.
2. In a terminal, from the project folder:

```bash
git init
git add .
git commit -m "UK Top 50 market structure project"
git branch -M main
git remote add origin https://github.com/<your-username>/uk-top50-market-structure.git
git push -u origin main
```

### Option B: browser upload

1. Create the repository on github.com, then choose **Add file > Upload files**.
2. Drag the **contents** of the project folder (not the folder itself) into the page, so `app.py`, `src/`, `data/` and the others sit at the top level. Browsers can upload folders by drag and drop.
3. Commit the upload to the `main` branch.

> The largest file is about 5.6 MB (`data/processed/uk_top50_clean.csv`), well under GitHub's limits. `.streamlit/config.toml` is a hidden folder; make sure it uploads, because it sets the dashboard theme.

Then paste the repository link into the table at the top of `README.md` and commit.

## 2. Deploy the Streamlit dashboard

Streamlit Community Cloud is free and deploys directly from a public GitHub repository.

1. Go to https://share.streamlit.io and sign in with your GitHub account.
2. Choose **Create app** and pick the option to deploy from an existing GitHub repository.
3. Set:
   - **Repository:** `<your-username>/uk-top50-market-structure`
   - **Branch:** `main`
   - **Main file path:** `app.py`
4. Under **Advanced settings**, choose Python 3.11 or 3.12.
5. Select **Deploy**. The first build takes a few minutes. You will get a link such as `https://<name>.streamlit.app`.
6. Open the link, try each tab and each sidebar filter, then add the link to `README.md`.

Menu labels change over time, so follow Streamlit's current prompts if they differ slightly.

### If the deployment fails

| Symptom | Likely cause and fix |
|---|---|
| `ModuleNotFoundError: src` | `src/__init__.py` is missing from the repo. Add the empty file. |
| `FileNotFoundError` for the CSV | `data/Atlantic_United_Kingdom.csv` did not upload, or the folder was uploaded one level too deep. `app.py` must be at the repository root. |
| `ModuleNotFoundError` for a package | Check it is listed in `requirements.txt`, then reboot the app from its menu. |
| App sleeps after inactivity | Normal on the free tier. Open the link before your video or submission to wake it. |

## 3. Record the videos

Scripts are in this folder:

- `Video_Script_Project_Explanation.md` (about 6 to 7 minutes)
- `Video_Script_Internship_Experience.md` (about 2 to 3 minutes, a template for you to personalise)

Tips:

- Record with OBS Studio, Zoom, Google Meet or Loom. Share your screen, with your face in a corner if you like.
- Wake the Streamlit app and open the paper, notebook and GitHub repo in tabs before you start.
- Upload to YouTube as **Unlisted**, or to Google Drive with access set to "Anyone with the link can view".
- Open each link in a private browser window to confirm a stranger can watch it.

## 4. Final checklist

- [ ] Name added to the research paper
- [ ] Origin lookup reviewed
- [ ] Repository public, with the link in `README.md`
- [ ] Streamlit app live, with the link in `README.md`
- [ ] Project explanation video uploaded and the link tested
- [ ] Internship experience and feedback video uploaded and the link tested
- [ ] All four links submitted with the research paper
