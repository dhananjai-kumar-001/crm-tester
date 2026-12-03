# Live CRM Payload Tester

SquadStack's tool for creating test leads and moving them through live journey stages through the CRM upsert API.

Teammates: see [INSTALL.md](INSTALL.md).

## How it's built

| Path | What it is |
|---|---|
| `app/Index.html` | The whole interface |
| `app/main.py` | Starts a small local server, sends updates to the API from this computer (so no browser CORS block), and opens the app window |
| `.github/workflows/build.yml` | Builds the Mac and Windows apps on GitHub's computers |
| `version.txt`, `app/config.json` | Filled in automatically at build time |

Only `squadstack.com` and `squadstack.ai` addresses can be called. To allow more, edit `ALLOWED_DOMAINS` in `app/main.py`.

## Publishing a new version

1. Make the change (edit the files in GitHub, or ask Claude to push it).
2. On the repo page, open **Releases > Draft a new release**.
3. **Choose a tag**: type the next version, for example `v1.0.1`, and choose "Create new tag". Use a higher number than the last release every time.
4. **Release title**: one line saying what changed. It appears in the teammates' update bar.
5. Click **Publish release**.
6. Open the **Actions** tab. After about 10 minutes, the release has the Mac `.zip` files, the Windows `.exe` and `latest.json` attached.

Everyone on an older version sees the yellow "Version … is available" bar the next time they open the app.

## Fixing a release without changing its version

Actions > **Build apps** > **Run workflow**, type the existing tag (for example `v1.0.0`) and click **Run workflow**. It rebuilds from the latest code, replaces that release's files, and rewrites its page with the download guide.

## Sharing

Send teammates the link to the latest release:
`https://github.com/<owner>/<repo>/releases/latest`

The automatic update bar only works if the repo is **public** (GitHub hides release files of private repos from apps). The code holds no tokens or secrets; tokens are typed in by each user and stay on their computer. If the repo must stay private, the apps still work but won't show the update bar.

## Running from source (for testing a change)

```
pip3 install -r requirements.txt
python3 app/main.py
```
