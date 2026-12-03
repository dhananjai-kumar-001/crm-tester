# Installing Live CRM Payload Tester

Download the file for your computer from the latest release page:

| Your computer | File |
|---|---|
| Mac with Apple chip (M1, M2, M3, M4) | `LiveCRMPayloadTester-mac-apple-silicon.zip` |
| Older Intel Mac | `LiveCRMPayloadTester-mac-intel.zip` |
| Windows 10 or 11 | `LiveCRMPayloadTester-windows.exe` |

Not sure which Mac you have? Apple menu > About This Mac. "Chip: Apple M…" means Apple chip.

## Mac

1. Download the `.zip`. Safari unzips it for you; in Chrome, double-click the `.zip` in Downloads.
2. Double-click **Live CRM Payload Tester**. macOS blocks it the first time, because the app isn't registered with Apple. Click **Done**.
3. Open **System Settings > Privacy & Security**. Scroll to **Security**. Next to the line about Live CRM Payload Tester, click **Open Anyway** and confirm with your password or Touch ID.
4. Open the app again and click **Open**. From now on it opens normally.

Optional: move the app into **Applications** so it's easy to find later.

## Windows

1. Double-click `LiveCRMPayloadTester-windows.exe`.
2. If you see "Windows protected your PC", click **More info**, then **Run anyway**.
3. Optional: move the file somewhere permanent, such as Documents, then right-click it and choose **Pin to Start**.

## Using it

The tester opens in its own window, on a welcome screen with two choices:

- **Create a lead**: enter the endpoint, token, stages and the payload, then click **Create lead**. The lead is created and you land on its stages. If the endpoint contains "created" (for example `.../lead-created`), stage updates go to the same address with "updated" (`.../lead-updated`). Otherwise they go to the same address.
- **Update a lead**: enter the endpoint, token and stages, then the lead ID, and click stages to update it.

The welcome screen also shows your public IP, for whitelisting.

Closing the window quits it. Your setup and token stay saved on your computer between launches.

## Updates

When a new version is out, a bar at the top of the app says so. Click **Download update** and install it the same way as above (Mac: replace the old app). Your setup is kept.

## If something goes wrong

- **"Port 8765 is being used by another program"**: quit the other program, or restart your computer.
- **Windows shows a blank window**: install Microsoft Edge WebView2 Runtime (free, from Microsoft), then open the app again.
- A troubleshooting log is saved at:
  - Mac: `~/Library/Application Support/LiveCRMPayloadTester/app.log`
  - Windows: `%APPDATA%\LiveCRMPayloadTester\app.log`
