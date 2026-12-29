# UWB live monitor

[View the live map](https://khuongnguyen99.github.io/Energy-Optimized-Industrial-Real-Time-Location-System/) · [Local tracker setup](../README.md)

## Run the monitor

1. Power A1 through A4 and keep the receiver PC within Bluetooth range. In the project root, double-click **UWB Cloud.cmd**. Keep the console open and the PC awake. The gateway reuses the local receiver if it is running and starts it otherwise.
2. On this PC the [cloud preview](http://127.0.0.1:8767/) signs in as a viewer automatically. Select **Local setup** to open [UWB Tracker](http://127.0.0.1:8765/). Choose **Live** and **Anchor setup**. Enter the four measured antenna X, Y and Z coordinates and the tag antenna height in meters. Save. Survey the coordinates again whenever you move anchors.
3. Choose **Copy viewer code** in the preview. Open **Web monitor** or use the link above from another device. Transfer the code privately and paste it into **Viewer code**. Anyone with the code can view this installation. Keep it out of URLs, chat logs, commits and screenshots.
4. **Realtime** indicates delivery of database changes. **Refreshing** indicates HTTP refresh while the WebSocket connects or recovers. Check the separate anchor and tag indicators for radio status. At least three synchronized noncollinear anchors must hear the same packet. Before setup you can see connectivity and last-heard times. A sleeping tag may take a minute to report.
5. At 1× the map uses 10 cm per CSS pixel. Select a positioned tag to follow it. **Save PNG** always exports 10 cm per pixel. This scale describes the display, not measured positioning accuracy.
6. Use **Sign out** on shared displays. The viewer keeps its code and session in memory for this tab. Clear any saved password or clipboard copy on shared hardware. Stop sharing with Ctrl+C in the gateway console. Closing the viewer by itself leaves the gateway running.

## Data and access

The Windows PC handles BLE and solves for XY locally. It sends a reduced snapshot over HTTPS on changes at up to about one update per second, with a heartbeat every 10 seconds. Supabase holds one current row including anchor locations and statuses, tag state, XY estimates, quality and up to 24 recent trail points per tag. A new snapshot replaces the previous row. Raw timestamps, Bluetooth addresses, error text and demo data stay on the PC. Demo or Stop replaces the live row with a paused state. After an abrupt exit the last row stays in the database until the next update. The viewer marks a feed older than 25 seconds offline.

The static site uses the publishable project key. Row-level security checks the role in Supabase Auth app metadata. The gateway can publish. A viewer can read. Anonymous visitors and ordinary signed-in users have no access to positions. The local preview listens on loopback and only supplies the viewer code to a same-origin POST. Use a trusted receiver PC. Its local software and other users with access to the credential file must also be trusted.

## Provisioning and recovery

The initial receiver is already provisioned. A fresh checkout needs the [local tracker dependencies](../README.md) and local credentials. The launcher expects the project Python environment at `tools/venv/Scripts/python.exe`. Run one publishing PC per installation.

- The private codes live in `prototype/v1/software/cloud/.env.uwb`. Keep this ignored file local. Never add a Supabase secret or service-role key to the dashboard or gateway.
- For a replacement PC, securely restore this file or enroll a fresh pair. Stop the old publisher first. To revoke access, disable or remove the corresponding users in Supabase Auth and revoke their sessions. Previously issued access tokens can remain valid until expiry. To rotate both codes, retire the old accounts and move the old file to a secure backup outside the repo.
- From the repo root run `tools\venv\Scripts\python.exe -B prototype\v1\software\cloud\gateway.py --prepare`. This generates the two codes if missing and prints only their combined digest. As a project administrator, register that digest in the SQL editor with `insert into public.uwb_enrollment(digest) values ('<64-character digest>')`. Start the gateway within one hour. The enrollment function creates the two Auth accounts and consumes the digest. The login addresses under example.com are random identifiers. No email delivery is needed.
- To reproduce on an empty Supabase project, run [schema.sql](schema.sql) once. Deploy [enroll.ts](enroll.ts) as the **uwb-enroll** Edge Function with gateway JWT verification off. Enrollment uses the preauthorized digest before the first login. Supabase supplies the service key inside the function. Set the URL, publishable key and site link in [project.json](project.json) and update the HTTPS and WSS origins in the Content Security Policy in [index.html](index.html). Then enroll the PC.
- Deploy only `index.html`, `monitor.css`, `remote.js`, `project.json` from this directory and `map.css`, `map.js`, `grid.js`, `mark.svg` from its parent, all at the root of the **gh-pages** branch with an empty `.nojekyll`. Select **Deploy from a branch → gh-pages → / (root)** in GitHub Pages settings. Republish these assets whenever the dashboard changes. No build or Node runtime is required for the site.
