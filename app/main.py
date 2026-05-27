import re
import requests

from fastapi import FastAPI, Query, HTTPException

app = FastAPI()

SCRAPEDO_URL = "https://api.scrape.do/"


# =========================================================
# EXTRAI USERNAME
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
# FETCH JSON (AGORA CORRETO)
# =========================================================
def fetch_json(username: str, token: str):

    target = f"https://i.instagram.com/api/v1/users/web_profile_info/?username={username}"

    url = (
        f"{SCRAPEDO_URL}"
        f"?token={token}"
        f"&url={target}"
    )

    headers = {
        "User-Agent": "Instagram 275.0.0.27.98 Android",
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

    try:
        return r.json()
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Resposta não é JSON válido"
        )


# =========================================================
# EXTRAI POSTS (CORRIGIDO)
# =========================================================
def extract_posts(data: dict, amount: int):

    try:
        edges = data["data"]["user"]["edge_owner_to_timeline_media"]["edges"]
    except Exception:
        return []

    results = []

    for edge in edges[:amount]:

        node = edge["node"]

        # mídia (imagem ou vídeo)
        media_url = None

        if node.get("is_video"):
            media_url = node.get("video_url") or node.get("display_url")
        else:
            media_url = node.get("display_url")

        caption = ""

        try:
            caption_edges = node.get("edge_media_to_caption", {}).get("edges", [])
            if caption_edges:
                caption = caption_edges[0]["node"]["text"]
        except:
            caption = ""

        results.append({
            "id": node.get("id"),
            "shortcode": node.get("shortcode"),
            "caption": caption,
            "media": media_url,
            "is_video": node.get("is_video", False),
            "likes": node.get("edge_liked_by", {}).get("count", 0),
            "comments": node.get("edge_media_to_comment", {}).get("count", 0),
            "url": f"https://www.instagram.com/p/{node.get('shortcode')}/"
        })

    return results


# =========================================================
# ENDPOINT POSTS
# =========================================================
@app.get("/posts")
def posts(
    username: str = None,
    url: str = None,
    amount: int = 5,
    token: str = Query(...)
):

    username_final = extract_username(username, url)

    data = fetch_json(username_final, token)

    posts = extract_posts(data, amount)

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

    username_final = extract_username(username, url)

    data = fetch_json(username_final, token)

    return {
        "username": username_final,
        "keys": list(data.keys()) if isinstance(data, dict) else None,
        "sample": str(data)[:1500]
    }