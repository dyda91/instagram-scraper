import re
import requests

from fastapi import FastAPI, Query, HTTPException

app = FastAPI()

SCRAPEDO_URL = "https://api.scrape.do/"


# =========================================================
# EXTRAIR USERNAME
# =========================================================
def extract_username(username: str = None, url: str = None):

    if username:
        return username.replace("@", "").strip()

    if url:
        match = re.search(
            r"instagram\.com/([A-Za-z0-9._]+)",
            url
        )

        if match:
            return match.group(1)

    raise HTTPException(
        status_code=400,
        detail="Informe username ou url"
    )


# =========================================================
# FETCH HTML
# =========================================================
def fetch_html(username: str, token: str):

    target = f"https://i.instagram.com/api/v1/users/web_profile_info/?username={username}"

    url = (
        f"{SCRAPEDO_URL}"
        f"?token={token}"
        f"&url={target}"
    )

    headers = {
        "User-Agent": (
            "Instagram 275.0.0.27.98 Android"
        ),
        "X-IG-App-ID": "936619743392459"
    }

    r = requests.get(
        url,
        headers=headers,
        timeout=30
    )

    if r.status_code != 200:
        raise HTTPException(
            status_code=500,
            detail=r.text[:500]
        )

    return r.text


# =========================================================
# EXTRAIR POSTS
# =========================================================
def extract_codes(html: str, amount: int):

    matches = re.findall(
        r'"shortcode":"([A-Za-z0-9_-]+)"',
        html
    )

    seen = set()
    clean = []

    for m in matches:

        if m not in seen:
            seen.add(m)
            clean.append(m)

    return [
        {
            "code": c,
            "link": f"https://www.instagram.com/p/{c}/"
        }
        for c in clean[:amount]
    ]


# =========================================================
# POSTS
# =========================================================
@app.get("/posts")
def posts(
    username: str = None,
    url: str = None,
    amount: int = 5,
    token: str = Query(...)
):

    username_final = extract_username(
        username,
        url
    )

    html = fetch_html(
        username_final,
        token
    )

    posts = extract_codes(
        html,
        amount
    )

    return {
        "username": username_final,
        "total": len(posts),
        "posts": posts
    }


# =========================================================
# DEBUG
# =========================================================
@app.get("/debug")
def debug(
    username: str = None,
    url: str = None,
    token: str = Query(...)
):

    username_final = extract_username(
        username,
        url
    )

    html = fetch_html(
        username_final,
        token
    )

    return {
        "username": username_final,
        "size": len(html),
        "sample": html[:1500]
    }