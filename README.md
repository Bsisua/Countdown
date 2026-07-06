# Countdown Timer Server (for Klaviyo / any email tool)

This is a self-hosted replacement for MailTimers / Sendtric / CountdownMail /
SnapTimers / MailCountdowns / Countdown Builder. It generates a countdown
image on demand, computing the correct remaining time on every request —
that's the entire trick behind all of those paid services.

## How it works
Email clients strip JavaScript, so a "live" countdown in an email is really
just an `<img>` tag pointing at a URL. Every time the recipient opens the
email, their client re-fetches that image. This server calculates
`end_date - now` fresh on every single fetch and draws a PNG showing the
correct days/hours/minutes/seconds at that moment, with caching disabled so
the image is never shown stale.

## Font

The countdown digits use **DSEG7 Classic Bold** — an open-source font
that imitates a real LED/LCD digital clock display, including the faint
"unlit segment" ghosting effect behind each lit digit. It's bundled in
`fonts/DSEG7Classic-Bold.ttf` and licensed under the SIL Open Font
License 1.1, so it's free to use and redistribute, including commercially.
Labels ("DAYS", "HOURS", etc.) use a clean bold sans-serif (DejaVu Sans
Bold, bundled with Pillow) for readability at small sizes.

Want a different look? Swap the file at `fonts/DSEG7Classic-Bold.ttf` for
any other `.ttf` you own the rights to use, or point `DIGIT_FONT_PATH` in
`app.py` at a different bundled font.

## 1. Deploy it (pick one — all have free tiers)

### Option A: Render.com (recommended, easiest)
1. Create a free account at https://render.com
2. Push this folder to a GitHub repo (or use Render's "Deploy from folder" if offered)
3. In Render: New → Web Service → connect your repo
4. Runtime: Python 3
5. Build command: `pip install -r requirements.txt`
6. Start command: `gunicorn app:app`
7. Deploy. You'll get a URL like `https://your-app.onrender.com`

### Option B: Railway.app
1. Create account at https://railway.app
2. New Project → Deploy from GitHub repo (this folder)
3. Railway auto-detects Python + the Procfile below
4. Add this as `Procfile` in the repo root if it's not already there:
   ```
   web: gunicorn app:app
   ```
5. Deploy, then grab the generated public URL

### Option C: Fly.io / a VPS you already have
Any host that can run a Python/WSGI app works — just run:
```
pip install -r requirements.txt
gunicorn app:app -b 0.0.0.0:8080
```
and put it behind HTTPS (Klaviyo/most email clients expect https:// image URLs).

## 2. Build your image URL

```
https://YOUR-DOMAIN/timer.png?end=2026-07-31T10:00:00-07:00
```

The `end` value must be ISO 8601 with a UTC offset (California = `-07:00` in
summer/PDT, `-08:00` in winter/PST).

Optional customization params:
| Param      | Meaning                                  | Default                  |
|------------|-------------------------------------------|---------------------------|
| `bg`       | digit box background (hex, no `#`)        | `111111`                 |
| `fg`       | digit color (hex, no `#`)                  | `ffffff`                 |
| `label`    | "DAYS/HOURS/..." label color (hex, no `#`) | `888888`                 |
| `page_bg`  | overall background, `transparent` or hex   | `transparent`             |
| `expired`  | text shown once countdown hits zero        | `This offer has ended`   |
| `scale`    | sharpness multiplier, 1–3                  | `2`                       |

Example with custom colors:
```
https://YOUR-DOMAIN/timer.png?end=2026-07-31T10:00:00-07:00&bg=00CCFF&fg=ffffff&label=333333
```

## 3. Add it to Klaviyo

1. In the email editor, drag an **Image block** to where you want the timer
2. Click the image block → "Select image"
3. Go to the **Dynamic image** tab
4. Paste your full timer URL (from step 2) into the dynamic URL field
5. Save, preview, send yourself a test

That's it — no HTML block needed, and it will always show the correct
countdown at the moment each recipient opens the email, same as the paid
services.

## Notes / limitations (same ones every one of these services has)
- Apple Mail pre-loads/caches images before the recipient actually opens the
  mail, so the time shown can be a little stale for Apple Mail users — this
  affects every countdown-image service, not just this one.
- This shows the *exact* remaining time as of the moment of image fetch —
  it does not animate/tick live while the email stays open (none of the
  major services truly do this either, despite being marketed as "live").
- Once the countdown passes the end date, it automatically swaps to your
  `expired` message text instead of `00:00:00:00`.
