"""
Countdown Timer Image Server
-----------------------------
Generates a countdown timer as an on-the-fly PNG image, the same way
services like MailTimers / Sendtric / CountdownMail / SnapTimers work.

How it works:
Email clients strip out JavaScript, so a "live" countdown in an email
is really just an <img> tag pointing at a URL. Every time the email is
opened, the email client re-requests that image. This server computes
the time remaining between "now" and your target end-date on every
single request, and draws a fresh PNG showing the correct remaining
time at that exact moment. That's the whole trick.

Usage (as an <img src="..."> in Klaviyo):
  https://YOUR-DOMAIN/timer.png?end=2026-07-31T10:00:00-07:00

Optional query params:
  end       (required) ISO 8601 date-time with UTC offset, e.g.
            2026-07-31T10:00:00-07:00
  bg        background color of digit boxes, hex without #, default "111111"
  fg        digit color, hex without #, default "ffffff"
  label     label text color, hex without #, default "888888"
  page_bg   page/transparent background, "transparent" or hex, default "transparent"
  expired   text to show once countdown reaches zero, default "This offer has ended"
  scale     integer scale factor 1-3, default 2 (for retina-ish sharpness)
"""

from flask import Flask, request, Response, send_file
from PIL import Image, ImageDraw, ImageFont
from dateutil import parser as dateparser
from datetime import datetime, timezone
import io

app = Flask(__name__)

import os
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Digital "clock" font for the countdown numbers (DSEG7 Classic Bold,
# SIL Open Font License — bundled in fonts/DSEG7Classic-Bold.ttf)
DIGIT_FONT_PATH = os.path.join(BASE_DIR, "fonts", "DSEG7Classic-Bold.ttf")

# Plain sans-serif for labels ("DAYS" / "HOURS" / etc.) — PIL ships
# DejaVuSans-Bold with Pillow so this works with no extra files
LABEL_FONT_PATH = "DejaVuSans-Bold.ttf"


def get_digit_font(size):
    try:
        return ImageFont.truetype(DIGIT_FONT_PATH, size)
    except Exception:
        try:
            return ImageFont.truetype(LABEL_FONT_PATH, size)
        except Exception:
            return ImageFont.load_default()


def get_label_font(size):
    try:
        return ImageFont.truetype(LABEL_FONT_PATH, size)
    except Exception:
        return ImageFont.load_default()


def hex_to_rgb(h, default=(0, 0, 0)):
    if not h:
        return default
    h = h.lstrip('#')
    try:
        if len(h) == 6:
            return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))
    except Exception:
        pass
    return default


@app.route("/timer.png")
def timer_png():
    end_param = request.args.get("end")
    bg_color = hex_to_rgb(request.args.get("bg", "111111"), (17, 17, 17))
    fg_color = hex_to_rgb(request.args.get("fg", "ffffff"), (255, 255, 255))
    label_color = hex_to_rgb(request.args.get("label", "888888"), (136, 136, 136))
    page_bg_param = request.args.get("page_bg", "transparent")
    expired_text = request.args.get("expired", "This offer has ended")
    try:
        scale = max(1, min(3, int(request.args.get("scale", 2))))
    except ValueError:
        scale = 2

    if not end_param:
        return Response("Missing required 'end' query parameter, e.g. "
                         "?end=2026-07-31T10:00:00-07:00", status=400)

    try:
        end_dt = dateparser.isoparse(end_param)
        if end_dt.tzinfo is None:
            end_dt = end_dt.replace(tzinfo=timezone.utc)
    except Exception:
        return Response("Invalid 'end' date format. Use ISO 8601, e.g. "
                         "2026-07-31T10:00:00-07:00", status=400)

    now = datetime.now(timezone.utc)
    remaining = (end_dt - now).total_seconds()
    expired = remaining <= 0
    remaining = max(0, remaining)

    days = int(remaining // 86400)
    hours = int((remaining % 86400) // 3600)
    minutes = int((remaining % 3600) // 60)
    seconds = int(remaining % 60)

    # ---- Layout / drawing ----
    box_w, box_h = 90 * scale, 90 * scale
    gap = 14 * scale
    sep_w = 22 * scale
    label_h = 26 * scale
    margin = 10 * scale

    if expired:
        font_expired = get_label_font(22 * scale)
        pad_x, pad_y = 30 * scale, 20 * scale
        dummy = Image.new("RGBA", (10, 10))
        ddraw = ImageDraw.Draw(dummy)
        bbox = ddraw.textbbox((0, 0), expired_text, font=font_expired)
        text_w = bbox[2] - bbox[0]
        text_h = bbox[3] - bbox[1]
        img_w = text_w + pad_x * 2
        img_h = text_h + pad_y * 2

        if page_bg_param == "transparent":
            img = Image.new("RGBA", (img_w, img_h), (0, 0, 0, 0))
        else:
            pbg = hex_to_rgb(page_bg_param, (255, 255, 255))
            img = Image.new("RGBA", (img_w, img_h), pbg + (255,))

        draw = ImageDraw.Draw(img)
        draw.text(((img_w - text_w) / 2 - bbox[0], (img_h - text_h) / 2 - bbox[1]),
                   expired_text, font=font_expired, fill=label_color)

        buf = io.BytesIO()
        img.save(buf, format="PNG")
        buf.seek(0)
        resp = send_file(buf, mimetype="image/png")
        resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        resp.headers["Pragma"] = "no-cache"
        resp.headers["Expires"] = "0"
        return resp

    units = [
        (f"{days:02d}", "DAYS"),
        (f"{hours:02d}", "HOURS"),
        (f"{minutes:02d}", "MINUTES"),
        (f"{seconds:02d}", "SECONDS"),
    ]

    n = len(units)
    img_w = margin * 2 + n * box_w + (n - 1) * gap
    img_h = margin * 2 + box_h + label_h

    if page_bg_param == "transparent":
        img = Image.new("RGBA", (img_w, img_h), (0, 0, 0, 0))
    else:
        pbg = hex_to_rgb(page_bg_param, (255, 255, 255))
        img = Image.new("RGBA", (img_w, img_h), pbg + (255,))

    draw = ImageDraw.Draw(img)
    font_num = get_digit_font(int(42 * scale))
    font_label = get_label_font(int(11 * scale))

    radius = 10 * scale
    x = margin
    y = margin

    # Faint "unlit segments" ghost effect, like a real LCD/LED display —
    # DSEG7's "~" glyph draws every segment lit, so we render it first in a
    # dim blend of the box color, then draw the real digits on top.
    ghost_color = tuple(int(bg_color[i] + (fg_color[i] - bg_color[i]) * 0.16) for i in range(3))

    for value, label in units:
        draw.rounded_rectangle([x, y, x + box_w, y + box_h], radius=radius, fill=bg_color)

        ghost_value = "~" * len(value)
        gbbox = draw.textbbox((0, 0), ghost_value, font=font_num)
        gtw, gth = gbbox[2] - gbbox[0], gbbox[3] - gbbox[1]
        draw.text((x + (box_w - gtw) / 2 - gbbox[0], y + (box_h - gth) / 2 - gbbox[1]),
                   ghost_value, font=font_num, fill=ghost_color)

        bbox = draw.textbbox((0, 0), value, font=font_num)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        draw.text((x + (box_w - tw) / 2 - bbox[0], y + (box_h - th) / 2 - bbox[1]),
                   value, font=font_num, fill=fg_color)

        lbbox = draw.textbbox((0, 0), label, font=font_label)
        lw, lh = lbbox[2] - lbbox[0], lbbox[3] - lbbox[1]
        draw.text((x + (box_w - lw) / 2 - lbbox[0], y + box_h + (label_h - lh) / 2 - lbbox[1]),
                   label, font=font_label, fill=label_color)

        x += box_w + gap

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    resp = send_file(buf, mimetype="image/png")
    resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    resp.headers["Pragma"] = "no-cache"
    resp.headers["Expires"] = "0"
    return resp


@app.route("/")
def index():
    return (
        "<h2>Countdown Timer Image Server</h2>"
        "<p>Use it like this in an &lt;img&gt; tag:</p>"
        "<code>/timer.png?end=2026-07-31T10:00:00-07:00</code>"
        "<p>Example: <a href='/timer.png?end=2026-07-31T10:00:00-07:00'>"
        "/timer.png?end=2026-07-31T10:00:00-07:00</a></p>"
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
