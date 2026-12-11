# Set up your personal Letterboxd Analytics dashboard

This project publishes a personal static dashboard through GitHub Pages. It does not use a central account or database.

## Before you start: read the privacy warning

The free GitHub Pages option for a personal GitHub account requires a public repository. Anything committed to that repository can be read by anyone. In particular, the Letterboxd export ZIP is public while it is committed, and deleting it in a later commit does **not** remove it from Git history. The generated film diary and analytics are also public. If you do not want your viewing history to be public, do not use this public GitHub Pages setup; use a private hosting arrangement instead.

## 1. Create your copy

1. Open the template repository on GitHub.
2. Select **Use this template** and create a repository under your own account.
3. Keep the repository public if you intend to use free GitHub Pages.
4. Make sure GitHub Actions are enabled for the repository.
5. Open **Settings → Actions → General → Workflow permissions** and select **Read and write permissions**. The workflow still scopes its token to the specific permissions it needs.

## 2. Add your Letterboxd export

1. Request and download your Letterboxd account data export from Letterboxd.
2. In your repository, open the `imports/` folder.
3. Upload the ZIP file using the exact path `imports/letterboxd-export.zip`.
4. Commit the upload.

The initial workflow processes the archive and removes it from the latest repository version after a successful import. **The original ZIP remains in Git history**, so this cleanup is not a privacy safeguard.

## 3. Add your repository secrets

Open **Settings → Secrets and variables → Actions → New repository secret** and add:

| Secret name | Value |
|---|---|
| `TMDB_API_KEY` | Your TMDB API key. Used to add posters and film metadata. |
| `LETTERBOXD_RSS_URL` | Your personal Letterboxd RSS feed URL, for example `https://letterboxd.com/your-username/rss/`. |

Do not put these values in source files or the dashboard. The workflow reads them as Actions secrets. The RSS URL is treated as private configuration even though the repository itself is public.

## 4. Enable GitHub Pages

1. Open **Settings → Pages**.
2. Under **Build and deployment**, choose **GitHub Actions** as the source.
3. Save the setting.

## 5. Run the first import

1. Open the repository's **Actions** tab.
2. Select **Build and deploy Letterboxd Analytics**.
3. Select **Run workflow**.
4. Choose `import` as the mode and run it.
5. Wait for the workflow to finish successfully.

The workflow creates the persistent JSON library, calculates the initial analytics and deploys the static dashboard. The first import may take longer if your archive contains many films or TMDB is slow to respond.

## 6. Visit your dashboard

After the Pages deployment completes, open **Settings → Pages** to find your published URL. You do not need to upload the ZIP again. The generated database is retained in your repository and the dashboard reads it when it loads.

## 7. Automatic and manual updates

The scheduled workflow checks your RSS feed daily at approximately 07:00 India Standard Time. GitHub scheduled jobs are best-effort, so the run may start later than the configured time.

To refresh manually, open **Actions → Build and deploy Letterboxd Analytics → Run workflow** and choose:

- `sync` to check RSS for new diary entries;
- `build` to rebuild the dashboard from the stored database without fetching RSS;
- `import` only when performing the initial import or intentionally re-importing an export.

The RSS feed may expose only a limited recent window. The workflow merges new items into your persistent database and does not delete older diary entries merely because they are absent from the feed.

## Troubleshooting

- **No dashboard data:** check that `imports/letterboxd-export.zip` existed when you ran the initial `import` workflow.
- **RSS sync fails:** confirm `LETTERBOXD_RSS_URL` is present and is the feed URL for your own account.
- **No posters or metadata:** confirm `TMDB_API_KEY` is configured; unmatched films can remain without TMDB enrichment.
- **Pages is not published:** check that Pages uses **GitHub Actions** and inspect the latest deployment in the Actions tab.
- **A scheduled update has not appeared yet:** GitHub scheduling can be delayed; run `sync` manually to check the feed immediately.
