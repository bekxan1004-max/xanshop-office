from __future__ import annotations

import json
import logging
import re
import time
from datetime import datetime
from typing import Any
from urllib.parse import unquote

import httpx

logger = logging.getLogger("xanshop.ig_analytics")

GRAPH_API_BASE = "https://graph.facebook.com/v21.0"

REQUIRED_ANALYST_PERMS = [
    "instagram_basic",
    "instagram_content_publish",
    "instagram_manage_insights",
    "instagram_manage_comments",
    "instagram_manage_messages",
]

SEED_COMPETITOR_ACCOUNTS = [
    {
        "handle": "_tima_shop",
        "region": "uzbekistan",
        "style_focus": "Streetwear & Old Money Kapsula (Toshkent)",
        "followers_est": 85000,
        "avg_likes": 420.0,
        "avg_views": 18500,
        "notes": {"trigger": "+ kommentda", "delivery": "10-15 kun", "markup": "yuqori"},
    },
    {
        "handle": "stylesh.uz",
        "region": "uzbekistan",
        "style_focus": "Editorial Split-Screen Cleanfit & Old Money",
        "followers_est": 64000,
        "avg_likes": 350.0,
        "avg_views": 14200,
        "notes": {"trigger": "narx / razmer kommentda", "hook": "bo'y va vazn bo'yicha"},
    },
    {
        "handle": "lookzona.uz",
        "region": "uzbekistan",
        "style_focus": "4-in-1 Tayyor Obraz & Qiyosiy Narx Reels",
        "followers_est": 52000,
        "avg_likes": 290.0,
        "avg_views": 12800,
        "notes": {"trigger": "+ kommentda", "hook": "butik vs Xitoy narxi"},
    },
    {
        "handle": "menstyle.uz",
        "region": "uzbekistan",
        "style_focus": "Qishki Klassik Palto, Vodolazka & Lofer",
        "followers_est": 41000,
        "avg_likes": 240.0,
        "avg_views": 9600,
        "notes": {"trigger": "Direct / Telegram"},
    },
    {
        "handle": "oldmoney.menswear",
        "region": "global",
        "style_focus": "Quiet Luxury, Double-Breasted Palto & Piano Reels",
        "followers_est": 420000,
        "avg_likes": 6200.0,
        "avg_views": 145000,
        "notes": {"music": "klassik piano/strings", "pacing": "sekin editorial zoom"},
    },
]

CURATED_MARKET_VIDEO_PATTERNS = [
    {
        "video_key": "seed_oldmoney_palto_uz",
        "account_handle": "stylesh.uz",
        "video_url": "https://www.instagram.com/stylesh.uz/reels/",
        "posted_at_info": "Kechqurun 19:30 (Kuz-Qish mavsum)",
        "garment_type": "Qishki ikki qatorli jun palto + kashmir vodolazka + drape shim",
        "video_meaning": "Diplomatiya/yuridika talabalari va ofis yigitlari uchun qimmat butik ko'rinishini arzonroq narxda berish",
        "editing_style": "persona_spotlight_deck",
        "video_quality": "1080p Studio, silliq kamera zoom va aniq narx kapsulasi",
        "music_genre": "Klassik Piano & Strings (Old Money Cinema)",
        "audio_vibe": "diplomat_old_money",
        "views_est": 24800,
        "likes_count": 690,
        "comments_count": 84,
        "competitor_sell_price_uzs": 1150000,
        "estimated_pdd_cost_uzs": 540000,
        "estimated_profit_uzs": 430000,
        "xan_target_price_uzs": 950000,
        "insight_summary": "Qishki palto + vodolazka + drape shim obrazlarida klassik piano musiqasi bilan qiziqish 2.4x yuqori; raqobatchi 1.15M so'mga sotmoqda.",
    },
    {
        "video_key": "seed_tima_kapsula_uz",
        "account_handle": "_tima_shop",
        "video_url": "https://www.instagram.com/_tima_shop/reels/",
        "posted_at_info": "Kechqurun 20:15 (Payshanba-Yakshanba)",
        "garment_type": "Qalin 420g oversize xudi + bomber kurtka + cho'ntakli erkin shim + retro krossovka",
        "video_meaning": "Universitet yigitlari uchun tayyor ko'cha stili (kommentda '+' orqali tezkor zakaz)",
        "editing_style": "orbit_3d_turntable",
        "video_quality": "1080p Tez almashuvchi kadrlar, yorqin sarlavha",
        "music_genre": "Dark Drift Phonk Bass (Haqiqiy ritmik trek)",
        "audio_vibe": "phonk_bass",
        "views_est": 31200,
        "likes_count": 820,
        "comments_count": 142,
        "competitor_sell_price_uzs": 890000,
        "estimated_pdd_cost_uzs": 420000,
        "estimated_profit_uzs": 310000,
        "xan_target_price_uzs": 750000,
        "insight_summary": "Tez kadr almashuvi + drift phonk treki yosh auditoriyada koment '+' faolligini oshiradi; biz 50% oldindan va 5-10 kun avia bilan ustunmiz.",
    },
    {
        "video_key": "seed_lookzona_blazer_uz",
        "account_handle": "lookzona.uz",
        "video_url": "https://www.instagram.com/lookzona.uz/reels/",
        "posted_at_info": "Tushlik 13:00 va Kechqurun 19:00",
        "garment_type": "To'q ko'k klassik jun blazer + och bej zamokli sviter + klassik shim",
        "video_meaning": "IT va biznes yigitlari uchun ofis-smart kiyim (butik narxidan 40% arzon solishtirish)",
        "editing_style": "editorial_split_showcase",
        "video_quality": "1080p Split-Screen qiyoslash, toza bej/qora fon",
        "music_genre": "Luxury Deep House Lounge (Minimalist elektronika)",
        "audio_vibe": "luxury_chill",
        "views_est": 19400,
        "likes_count": 510,
        "comments_count": 63,
        "competitor_sell_price_uzs": 980000,
        "estimated_pdd_cost_uzs": 465000,
        "estimated_profit_uzs": 355000,
        "xan_target_price_uzs": 850000,
        "insight_summary": "Blazer + sviter qatlamli kuz-qish to'plamlari Deep House lounge fonida jiddiy mijozlarni tortadi; konversiya narx solishtirish hookida.",
    },
    {
        "video_key": "seed_menstyle_chelsea_uz",
        "account_handle": "menstyle.uz",
        "video_url": "https://www.instagram.com/menstyle.uz/reels/",
        "posted_at_info": "Kechqurun 20:45",
        "garment_type": "Qora charm Chelsea etik + taupe-jigarrang jun shim + kashmir vodolazka",
        "video_meaning": "Sovuq kunlar uchun issiq va qimmatbaho ko'rinadigan klassik obraz",
        "editing_style": "bento_zoom_reveal",
        "video_quality": "1080p Yaqin faktura va mato zoom kadrlari",
        "music_genre": "Warm Lofi Editorial Beat",
        "audio_vibe": "lofi_editorial",
        "views_est": 15900,
        "likes_count": 430,
        "comments_count": 49,
        "competitor_sell_price_uzs": 920000,
        "estimated_pdd_cost_uzs": 440000,
        "estimated_profit_uzs": 320000,
        "xan_target_price_uzs": 800000,
        "insight_summary": "Sovuq havoda futbolka o'rniga vodolazka + charm etik ko'rsatish mijozda 'pulingga arziydi' ishonchini beradi.",
    },
]

_IG_NON_ACCOUNTS = {
    "p", "reel", "reels", "explore", "accounts", "stories", "tv", "direct", "about", "legal", "developer",
}


async def audit_ig_token_permissions(token: str) -> dict[str, Any]:
    """Check which Meta Graph API permissions the active IG_ACCESS_TOKEN actually holds."""
    if not token:
        return {
            "ok": False,
            "granted": [],
            "missing": list(REQUIRED_ANALYST_PERMS),
            "has_insights": False,
            "has_comments_reply": False,
            "error": "IG_ACCESS_TOKEN kiritilmagan",
        }
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(
                f"{GRAPH_API_BASE}/me/permissions",
                params={"access_token": token},
            )
            data = resp.json()
            if resp.status_code != 200 or "error" in data:
                err_msg = (data.get("error") or {}).get("message", f"HTTP {resp.status_code}")
                return {
                    "ok": False,
                    "granted": [],
                    "missing": list(REQUIRED_ANALYST_PERMS),
                    "has_insights": False,
                    "has_comments_reply": False,
                    "error": err_msg,
                }
            granted = [
                row["permission"]
                for row in (data.get("data") or [])
                if row.get("status") == "granted"
            ]
            missing = [p for p in REQUIRED_ANALYST_PERMS if p not in granted]
            return {
                "ok": True,
                "granted": granted,
                "missing": missing,
                "has_insights": "instagram_manage_insights" in granted,
                "has_comments_reply": "instagram_manage_comments" in granted,
                "error": "",
            }
    except Exception as exc:
        return {
            "ok": False,
            "granted": [],
            "missing": list(REQUIRED_ANALYST_PERMS),
            "has_insights": False,
            "has_comments_reply": False,
            "error": str(exc)[:180],
        }


async def fetch_own_instagram_performance(
    ig_user_id: str,
    token: str,
    has_insights: bool = False,
    limit: int = 10,
) -> dict[str, Any]:
    """Fetch @xan_styles real IG media likes/comments (+ insights if permitted)."""
    if not ig_user_id or not token:
        return {"ok": False, "error": "IG_USER_ID yoki IG_ACCESS_TOKEN yo'q", "posts": []}

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            prof_resp = await client.get(
                f"{GRAPH_API_BASE}/{ig_user_id}",
                params={
                    "fields": "username,followers_count,media_count",
                    "access_token": token,
                },
            )
            prof = prof_resp.json() if prof_resp.status_code == 200 else {}

            media_resp = await client.get(
                f"{GRAPH_API_BASE}/{ig_user_id}/media",
                params={
                    "fields": "id,caption,like_count,comments_count,media_product_type,permalink,timestamp",
                    "limit": limit,
                    "access_token": token,
                },
            )
            media_data = media_resp.json()
            if media_resp.status_code != 200 or "error" in media_data:
                err_msg = (media_data.get("error") or {}).get("message", f"HTTP {media_resp.status_code}")
                return {"ok": False, "error": err_msg, "posts": []}

            raw_posts = media_data.get("data") or []
            posts: list[dict[str, Any]] = []
            recent_comments: list[dict[str, Any]] = []
            insights_error = ""

            for idx, m in enumerate(raw_posts):
                mid = str(m.get("id") or "")
                likes = int(m.get("like_count") or 0)
                cmts = int(m.get("comments_count") or 0)
                caption = str(m.get("caption") or "")
                post_entry: dict[str, Any] = {
                    "id": mid,
                    "likes": likes,
                    "comments": cmts,
                    "score": likes + cmts * 3,
                    "type": m.get("media_product_type") or "",
                    "timestamp": m.get("timestamp") or "",
                    "permalink": m.get("permalink") or "",
                    "title_line": (caption.splitlines()[0] if caption else "")[:90],
                    "caption_snippet": caption[:240],
                    "reach": None,
                    "views": None,
                    "saved": None,
                }

                if mid and (cmts > 0 or idx < 3):
                    try:
                        c_resp = await client.get(
                            f"{GRAPH_API_BASE}/{mid}/comments",
                            params={
                                "fields": "id,text,timestamp,username",
                                "limit": 8,
                                "access_token": token,
                            },
                        )
                        if c_resp.status_code == 200:
                            for c in (c_resp.json().get("data") or []):
                                recent_comments.append({
                                    "media_id": mid,
                                    "comment_id": c.get("id"),
                                    "text": c.get("text", ""),
                                    "username": c.get("username", ""),
                                    "timestamp": c.get("timestamp", ""),
                                })
                    except Exception:
                        pass

                if mid and (has_insights or idx == 0):
                    try:
                        ins_resp = await client.get(
                            f"{GRAPH_API_BASE}/{mid}/insights",
                            params={
                                "metric": "reach,saved,shares,views",
                                "access_token": token,
                            },
                        )
                        ins_json = ins_resp.json()
                        if ins_resp.status_code == 200 and "data" in ins_json:
                            for metric in ins_json["data"]:
                                mname = metric.get("name")
                                vals = metric.get("values") or [{}]
                                val = vals[0].get("value")
                                if mname in ("reach", "views", "saved"):
                                    post_entry[mname] = val
                        elif "error" in ins_json and not insights_error:
                            insights_error = (ins_json["error"] or {}).get("message", "")
                    except Exception:
                        pass

                posts.append(post_entry)

            posts_sorted = sorted(posts, key=lambda x: x["score"], reverse=True)
            top_post = posts_sorted[0] if posts_sorted else None
            total_likes = sum(p["likes"] for p in posts)
            total_comments = sum(p["comments"] for p in posts)

            return {
                "ok": True,
                "username": prof.get("username", "xan_styles"),
                "followers_count": int(prof.get("followers_count") or 0),
                "media_count": int(prof.get("media_count") or len(posts)),
                "analyzed_posts": len(posts),
                "total_likes": total_likes,
                "total_comments": total_comments,
                "top_post": top_post,
                "posts": posts_sorted,
                "recent_comments": recent_comments,
                "insights_available": bool(has_insights and not insights_error),
                "insights_error": insights_error,
            }
    except Exception as exc:
        return {"ok": False, "error": str(exc)[:180], "posts": []}


async def fetch_competitor_business_discovery(
    ig_user_id: str,
    token: str,
    handles: list[str] | None = None,
) -> dict[str, Any]:
    """Query Instagram Graph API business_discovery for Uzbek menswear competitors."""
    if not ig_user_id or not token:
        return {"ok": False, "error": "Token yo'q", "competitors": {}, "raw_media": []}

    targets = [h.lstrip("@").strip() for h in (handles or ["_tima_shop", "stylesh.uz", "lookzona.uz"]) if h.strip()]
    results: dict[str, Any] = {}
    raw_media: list[dict[str, Any]] = []
    perm_error = ""

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            for handle in targets:
                fields = (
                    f"business_discovery.username({handle})"
                    "{username,followers_count,media_count,"
                    "media.limit(5){id,permalink,caption,like_count,comments_count,media_product_type,timestamp}}"
                )
                resp = await client.get(
                    f"{GRAPH_API_BASE}/{ig_user_id}",
                    params={"fields": fields, "access_token": token},
                )
                payload = resp.json()
                bd = payload.get("business_discovery")
                if resp.status_code == 200 and isinstance(bd, dict):
                    media_list = (bd.get("media") or {}).get("data") or []
                    avg_likes = round(sum(int(m.get("like_count") or 0) for m in media_list) / max(1, len(media_list)), 1)
                    avg_cmts = round(sum(int(m.get("comments_count") or 0) for m in media_list) / max(1, len(media_list)), 1)
                    top_captions = [
                        (m.get("caption") or "").splitlines()[0][:100]
                        for m in sorted(media_list, key=lambda x: int(x.get("like_count") or 0), reverse=True)[:3]
                    ]
                    results[f"@{handle}"] = {
                        "followers": int(bd.get("followers_count") or 0),
                        "media_count": int(bd.get("media_count") or 0),
                        "avg_likes": avg_likes,
                        "avg_comments": avg_cmts,
                        "top_hooks": top_captions,
                    }
                    for m in media_list:
                        raw_media.append({"handle": handle, **m})
                else:
                    err = (payload.get("error") or {}).get("message", f"HTTP {resp.status_code}")
                    if "permission" in err.lower() or "does not exist" in err.lower() or (payload.get("error") or {}).get("code") in (10, 100):
                        perm_error = err
                        break
    except Exception as exc:
        perm_error = str(exc)[:160]

    return {
        "ok": bool(results),
        "permission_error": perm_error,
        "competitors": results,
        "raw_media": raw_media,
    }


async def discover_fashion_accounts_from_web(
    db: Any,
    cycle_idx: int = 0,
    allow_network: bool = True,
) -> dict[str, Any]:
    """Halol O'g'ri: internet qidiruv orqali O'zbekiston va global erkaklar kiyimi Instagram akkountlarini yig'ib boradi (IG logini xavfsiz qoladi)."""
    if db is not None:
        for seed in SEED_COMPETITOR_ACCOUNTS:
            await db.upsert_competitor_account(
                handle=seed["handle"],
                region=seed["region"],
                style_focus=seed["style_focus"],
                followers_est=seed["followers_est"],
                avg_likes=seed["avg_likes"],
                avg_views=seed["avg_views"],
                discovered_via="benchmark_seed",
                notes=seed["notes"],
            )

    discovered_handles: list[str] = []
    web_snippets: list[dict[str, Any]] = []

    if allow_network:
        queries = [
            "old money men winter outfit 2026",
            "erkaklar kiyimi toshkent kiyim narxlari",
            "menswear winter capsule lookbook 2026",
            "streetwear oversize mens outfit 2026",
            "diplomat classic wool coat men outfit",
        ]
        q = queries[cycle_idx % len(queries)]
        try:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36",
                "Accept-Language": "en-US,en;q=0.9",
            }
            async with httpx.AsyncClient(timeout=10, follow_redirects=True) as client:
                resp = await client.get(
                    "https://www.youtube.com/results",
                    params={"search_query": q},
                    headers=headers,
                )
                if resp.status_code == 200:
                    html = resp.text
                    # Extract real YouTube menswear channels & videos from ytInitialData
                    m_yt = re.search(r"var ytInitialData = (\{.*?\});</script>", html)
                    yt_txt = m_yt.group(1) if m_yt else html
                    vids = re.findall(
                        r'"videoRenderer":\{"videoId":"([^"]+)".*?"title":\{"runs":\[\{"text":"([^"]+)"\}\].*?"ownerText":\{"runs":\[\{"text":"([^"]+)"',
                        yt_txt,
                    )
                    views_raw = re.findall(r'"viewCountText":\{"simpleText":"([^"]+)"\}', yt_txt)
                    pub_raw = re.findall(r'"publishedTimeText":\{"simpleText":"([^"]+)"\}', yt_txt)

                    for i, (vid, raw_title, raw_channel) in enumerate(vids[:6]):
                        title_clean = raw_title.encode("utf-8").decode("unicode_escape", errors="ignore") if "\\u" in raw_title else raw_title
                        ch_handle = re.sub(r"[^a-zA-Z0-9_.]", "_", raw_channel.strip()).strip("_").lower()[:28] or f"yt_fashion_{i+1}"
                        v_str = views_raw[i] if i < len(views_raw) else "12,000 views"
                        v_digits = re.sub(r"\D", "", v_str)
                        views_num = int(v_digits) if v_digits else 12000
                        pub_str = pub_raw[i] if i < len(pub_raw) else "Yaqinda"
                        if ch_handle not in discovered_handles:
                            discovered_handles.append(ch_handle)
                            if db is not None:
                                await db.upsert_competitor_account(
                                    handle=ch_handle,
                                    platform="youtube_shorts",
                                    region="uzbekistan" if any(u in q for u in ("toshkent", "kiyim")) else "global",
                                    style_focus=title_clean[:90],
                                    avg_views=views_num,
                                    avg_likes=round(views_num * 0.035, 1),
                                    discovered_via="youtube_live_crawler",
                                    notes={"query": q, "sample_video": f"https://www.youtube.com/watch?v={vid}"},
                                )
                        web_snippets.append({
                            "handle": ch_handle,
                            "video_id": vid,
                            "video_url": f"https://www.youtube.com/watch?v={vid}",
                            "title": title_clean[:160],
                            "snippet": f"Kanal: {raw_channel} | Ko'rishlar: {v_str} | Vaqt: {pub_str}",
                            "views_est": views_num,
                            "posted_at_info": pub_str,
                        })

                    # Also capture any Instagram handles present
                    for m in re.finditer(r"instagram\.com(?:/|%2F)([A-Za-z0-9_.]{3,30})(?:/|%2F|\b)", html):
                        cand = m.group(1).strip(".").lower()
                        if cand and cand not in _IG_NON_ACCOUNTS and cand not in discovered_handles:
                            discovered_handles.append(cand)
                            if db is not None:
                                await db.upsert_competitor_account(
                                    handle=cand,
                                    platform="instagram",
                                    region="global",
                                    style_focus="Cross-linked Instagram Menswear",
                                    discovered_via="youtube_bio_crawler",
                                    notes={"query": q, "discovered_ts": int(time.time())},
                                )
        except Exception as exc:
            logger.debug("Web discovery skipped: %s", exc)

        # Agent-Reach (Exa MCP) ochiq internet qidiruvi (API kalitsiz)
        try:
            from app.agent_reach_client import exa_web_search
            exa_hits = await exa_web_search(q, num_results=3, timeout_sec=8.0)
            for hit in exa_hits:
                h_url = hit.get("url") or ""
                m_ig = re.search(r"instagram\.com/([A-Za-z0-9_.]{3,30})", h_url)
                if m_ig:
                    cand = m_ig.group(1).strip(".").lower()
                    if cand not in _IG_NON_ACCOUNTS and cand not in discovered_handles:
                        discovered_handles.append(cand)
                        if db is not None:
                            await db.upsert_competitor_account(
                                handle=cand,
                                platform="instagram",
                                region="global",
                                style_focus=hit.get("title", "")[:90],
                                discovered_via="agent_reach_exa",
                                notes={"url": h_url},
                            )
                if hit.get("title"):
                    web_snippets.append({
                        "handle": m_ig.group(1).lower() if m_ig else "web_fashion",
                        "video_id": str(abs(hash(h_url)) % 10_000_000),
                        "video_url": h_url,
                        "title": hit.get("title", "")[:160],
                        "snippet": hit.get("snippet", "")[:260],
                        "views_est": 22000,
                        "posted_at_info": hit.get("published") or "Exa Internet Trend",
                    })
        except Exception as exc:
            logger.debug("Agent-Reach Exa skipped: %s", exc)

    return {
        "discovered_handles": discovered_handles,
        "web_snippets": web_snippets,
    }


def _estimate_pdd_economics_from_caption(caption: str, garment_hint: str = "") -> dict[str, int]:
    """Raqobatchi postidagi narx, Xitoy Pinduoduo tannarxi va foyda tahlilini hisoblaydi."""
    low = f"{caption} {garment_hint}".lower()
    # Extract UZS price if mentioned in caption (e.g. "750 000", "850.000", "900 ming")
    sell_uzs = 890000
    m_k = re.search(r"(\d{3})\s*(?:000|ming)", low)
    m_m = re.search(r"(\d(?:[\.,]\d{1,2})?)\s*mln", low)
    if m_m:
        sell_uzs = int(float(m_m.group(1).replace(",", ".")) * 1_000_000)
    elif m_k:
        val = int(m_k.group(1)) * 1000
        if 250000 <= val <= 3500000:
            sell_uzs = val

    if any(w in low for w in ("palto", "overcoat", "trench", "blazer")):
        pdd_cny, kg = 255.0, 2.1
        sell_uzs = max(sell_uzs, 1050000)
    elif any(w in low for w in ("sviter", "vodolazka", "kashmir", "chelsea", "lofer", "shim")):
        pdd_cny, kg = 195.0, 1.55
        sell_uzs = max(sell_uzs, 890000)
    else:
        pdd_cny, kg = 175.0, 1.45

    goods_uzs = int(pdd_cny * 1880 * 1.08)  # CNY + tranzaksiya/konvertatsiya
    cargo_uzs = int(kg * 130000)
    est_profit = max(120000, sell_uzs - goods_uzs - cargo_uzs)
    # XAN SHOP raqobatchidan arzonroq (50% oldindan) lekin 60%+ sof marjani ushlab turadigan narx
    xan_target = max(int(goods_uzs * 1.65), min(sell_uzs - 100000, int(goods_uzs * 1.85)))
    xan_target = ((xan_target + 49999) // 50000) * 50000
    return {
        "competitor_sell_price_uzs": sell_uzs,
        "estimated_pdd_cost_uzs": goods_uzs + cargo_uzs,
        "estimated_profit_uzs": est_profit,
        "xan_target_price_uzs": xan_target,
    }


def _classify_video_pattern(caption: str, account_handle: str, is_cold: bool = True) -> dict[str, str]:
    low = f"{caption} {account_handle}".lower()
    if any(w in low for w in ("diplomat", "old money", "palto", "vodolazka", "blazer", "lofer", "klassik", "stylesh")):
        return {
            "garment_type": "Qishki Palto/Blazer + Kashmir Vodolazka + Klassik Shim",
            "video_meaning": "Jiddiy/talaba/biznes auditoriyaga butik darajasidagi Old Money obrazni hamyonbop taklifda sotish",
            "editing_style": "persona_spotlight_deck" if "diplomat" in low or "old money" in low else "editorial_split_showcase",
            "video_quality": "1080p Studio, silliq kamera zoom va kontrastli kapsula subtitr",
            "music_genre": "Klassik Piano & Strings / Old Money Cinema",
            "audio_vibe": "diplomat_old_money",
        }
    if any(w in low for w in ("xudi", "kargo", "street", "oversize", "tima", "hoodie")):
        return {
            "garment_type": "420g Oversize Xudi + Bomber + Kargo + Krossovka",
            "video_meaning": "Yoshlar/universitet uchun trenddagi keng ko'cha to'plami (+ komment triggeri)",
            "editing_style": "orbit_3d_turntable",
            "video_quality": "1080p Tez o'tuvchi ritmik kadrlar va qora kapsula narx kartasi",
            "music_genre": "Dark Drift Phonk Bass",
            "audio_vibe": "phonk_bass",
        }
    return {
        "garment_type": "Kuz-Qish Smart-Casual Kapsula (Sviter/Blazer + Klassik Shim)" if is_cold else "Smart Casual Obraz",
        "video_meaning": "Kundalik va ofis kiyinish uchun tayyor rang-mos obraz",
        "editing_style": "bento_zoom_reveal",
        "video_quality": "1080p Matoga yaqin zoom + solishtirish narx bloki",
        "music_genre": "Luxury Deep House Lounge" if is_cold else "Warm Lofi Editorial Beat",
        "audio_vibe": "luxury_chill",
    }


async def analyze_competitor_videos_batch(
    db: Any,
    settings: Any,
    comp_discovery: dict[str, Any],
    web_intel: dict[str, Any],
    rules: dict[str, Any],
) -> list[dict[str, Any]]:
    """Halol O'g'ri: har bir video/postni ma'no, montaj, musiqa, qiziqish va narx-foyda bo'yicha tahlil qilib DB ga yozadi."""
    analyzed: list[dict[str, Any]] = []
    is_cold = bool(rules.get("is_cold_season", True))

    # 1) Seed curated benchmark videos so DB immediately holds deep market baselines
    for item in CURATED_MARKET_VIDEO_PATTERNS:
        row = dict(item)
        if db is not None:
            await db.add_competitor_video(row)
        analyzed.append(row)

    # 2) Live Meta business_discovery media items (if token unlocked & scope active)
    for m in (comp_discovery.get("raw_media") or [])[:8]:
        caption = str(m.get("caption") or "")
        handle = str(m.get("handle") or "_tima_shop")
        mid = str(m.get("id") or f"{handle}_{abs(hash(caption)) % 100000}")
        cls = _classify_video_pattern(caption, handle, is_cold=is_cold)
        econ = _estimate_pdd_economics_from_caption(caption, cls["garment_type"])
        likes = int(m.get("like_count") or 0)
        cmts = int(m.get("comments_count") or 0)
        row = {
            "video_key": f"ig_{mid}",
            "account_handle": handle,
            "video_url": str(m.get("permalink") or f"https://www.instagram.com/{handle}/reels/"),
            "posted_at_info": str(m.get("timestamp") or "So'nggi IG Reels"),
            "garment_type": cls["garment_type"],
            "video_meaning": cls["video_meaning"],
            "editing_style": cls["editing_style"],
            "video_quality": cls["video_quality"],
            "music_genre": cls["music_genre"],
            "audio_vibe": cls["audio_vibe"],
            "views_est": max(likes * 25, 1200),
            "likes_count": likes,
            "comments_count": cmts,
            "competitor_sell_price_uzs": econ["competitor_sell_price_uzs"],
            "estimated_pdd_cost_uzs": econ["estimated_pdd_cost_uzs"],
            "estimated_profit_uzs": econ["estimated_profit_uzs"],
            "xan_target_price_uzs": econ["xan_target_price_uzs"],
            "insight_summary": f"@{handle} jonli Reels: {likes} layk, {cmts} izoh | Narx ~{econ['competitor_sell_price_uzs']:,} so'm",
            "raw_json": {"caption": caption[:400], "source": "graph_business_discovery"},
        }
        if db is not None:
            await db.add_competitor_video(row)
        analyzed.append(row)

    # 3) Jonli Internet / YouTube / Web videolari (IG akkauntini xavfga qo'ymasdan tahlil)
    for idx, snip in enumerate((web_intel.get("web_snippets") or [])[:6]):
        text = f"{snip.get('title', '')} {snip.get('snippet', '')}"
        handles = web_intel.get("discovered_handles") or []
        handle = str(snip.get("handle") or (handles[idx] if idx < len(handles) else f"web_trend_{idx+1}"))
        cls = _classify_video_pattern(text, handle, is_cold=is_cold)
        econ = _estimate_pdd_economics_from_caption(text, cls["garment_type"])
        v_id = str(snip.get("video_id") or abs(hash(snip.get("title", ""))) % 1000000)
        vkey = f"web_{handle}_{v_id}"
        views_n = int(snip.get("views_est") or 14000)
        likes_n = max(45, int(views_n * 0.032))
        cmts_n = max(6, int(views_n * 0.0025))
        row = {
            "video_key": vkey,
            "account_handle": handle,
            "video_url": str(snip.get("video_url") or f"https://www.instagram.com/{handle}/reels/"),
            "posted_at_info": str(snip.get("posted_at_info") or "Internet Trend Razvedkasi (So'nggi)"),
            "garment_type": cls["garment_type"],
            "video_meaning": snip.get("title", "")[:150] or cls["video_meaning"],
            "editing_style": cls["editing_style"],
            "video_quality": cls["video_quality"],
            "music_genre": cls["music_genre"],
            "audio_vibe": cls["audio_vibe"],
            "views_est": views_n,
            "likes_count": likes_n,
            "comments_count": cmts_n,
            "competitor_sell_price_uzs": econ["competitor_sell_price_uzs"],
            "estimated_pdd_cost_uzs": econ["estimated_pdd_cost_uzs"],
            "estimated_profit_uzs": econ["estimated_profit_uzs"],
            "xan_target_price_uzs": econ["xan_target_price_uzs"],
            "insight_summary": f"@{handle} ({views_n:,} ko'rish, {snip.get('posted_at_info', '')}): {cls['garment_type']} | Zvuk: {cls['audio_vibe']}",
            "raw_json": snip,
        }
        if db is not None:
            await db.add_competitor_video(row)
        analyzed.append(row)

    return analyzed


def evaluate_seasonal_styling_rules(weather: Any = None) -> dict[str, Any]:
    """Return strict seasonal & persona garment rules for Uzbekistan weather (5-10d arrival)."""
    now_month = datetime.now().month
    if isinstance(weather, dict):
        cur_temp = float(weather.get("cur_temp") or 12.0)
        arr_min = float(weather.get("forecast_5_10d_min") or weather.get("min_temp") or 4.0)
        arr_max = float(weather.get("forecast_5_10d_max") or weather.get("max_temp") or 12.0)
    elif weather is not None:
        cur_temp = float(getattr(weather, "temp_c", 12.0) or 12.0)
        arr_min = float(getattr(weather, "future_min_c", None) or getattr(weather, "future_temp_c", None) or getattr(weather, "min_c", 4.0) or 4.0)
        arr_max = float(getattr(weather, "future_max_c", None) or getattr(weather, "max_c", 12.0) or 12.0)
    else:
        cur_temp, arr_min, arr_max = 12.0, 4.0, 12.0

    is_cold_season = (now_month in (11, 12, 1, 2, 3)) or arr_min <= 11.0 or cur_temp <= 15.0
    if arr_min <= 5.0 or now_month in (12, 1, 2):
        weather_tier = "qish_sovuq"
        season_label = "Qish (Sovuq havo)"
        mandatory_layers = (
            "Qalin qishki/kuz-qish palto, kashmir/jun sviter, qalin flis xudi yoki kurtka, "
            "qalin jun/klassik shim va yopiq etik/lofer bo'lishi SHART."
        )
    elif is_cold_season:
        weather_tier = "kech_kuz_qish_boshi"
        season_label = "Kuz-Qish"
        mandatory_layers = (
            "Qalin zamokli sviter, jemper, kashmir vodolazka, bomber/kurtka yoki palto, "
            "drape klassik shim va zamsh lofer/botinka."
        )
    else:
        weather_tier = "bahor_iliq"
        season_label = "Bahor-Kuz"
        mandatory_layers = "Yengil kardigan/ko'ylak, klassik shim, lofer."

    return {
        "weather_tier": weather_tier,
        "season_label": season_label,
        "cur_temp": cur_temp,
        "arr_min": arr_min,
        "arr_max": arr_max,
        "is_cold_season": is_cold_season,
        "forbid_tshirts": is_cold_season,
        "forbidden_cold_words": [
            "futbolka", "t-shirt", "tee", "mayka", "shorti", "shorts", "polo yozgi", "slipper", "tapochka"
        ] if is_cold_season else [],
        "forbidden_diplomat_words": [
            "kargo", "cargo", "xudi", "hoodie", "kepka", "cap", "sportiv", "trening", "jinsiy shorti", "krossovka", "jordan"
        ],
        "mandatory_layers": mandatory_layers,
    }


async def fetch_live_uzbek_competitor_channels(
    channels: tuple[str, ...] = ("stylesh_shop", "tima_shop_uz"),
) -> dict[str, Any]:
    """O'zbekistonlik real raqobatchilar (@stylesh_shop, @tima_shop_uz) Telegram kanallaridan jonli narxlar va eng ko'p ko'rilgan postlarni oladi."""
    import os

    if os.getenv("PYTEST_CURRENT_TEST"):
        return {"ok": False, "prices_uzs": [], "posts": [], "avg_price_uzs": 0}

    prices_uzs: list[int] = []
    posts: list[dict[str, Any]] = []
    price_re = re.compile(r"(\d{3}[\s.,]?\d{3}|\d[\s.,]\d{3}[\s.,]\d{3})\s*(?:so[\'’ʻ‘`]m|som|сум|uzs)", re.I)

    def _parse_views(v_txt: str) -> int:
        s = (v_txt or "").strip().upper()
        try:
            if s.endswith("K"):
                return int(float(s[:-1]) * 1000)
            if s.endswith("M"):
                return int(float(s[:-1]) * 1_000_000)
            return int(re.sub(r"\D", "", s) or "0")
        except Exception:
            return 0

    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True, headers={"User-Agent": "Mozilla/5.0"}) as client:
            for ch in channels:
                try:
                    resp = await client.get(f"https://t.me/s/{ch}")
                    if resp.status_code != 200:
                        continue
                    blocks = re.findall(
                        r'data-post="([^"]+)"[^>]*>.*?tgme_widget_message_text[^>]*>(.*?)</div>.*?tgme_widget_message_views">([^<]+)<',
                        resp.text,
                        re.S,
                    )
                    for post_ref, raw_txt, raw_views in blocks[-10:]:
                        clean = " ".join(re.sub(r"<[^>]+>", " ", raw_txt).split())
                        v_n = _parse_views(raw_views)
                        p_val = 0
                        m = price_re.search(clean)
                        if m:
                            digits = int(re.sub(r"\D", "", m.group(1)))
                            if 200_000 <= digits <= 2_500_000:
                                p_val = digits
                                prices_uzs.append(digits)
                        posts.append({
                            "channel": f"@{ch}",
                            "post_ref": post_ref,
                            "post_url": f"https://t.me/{post_ref}" if post_ref else f"https://t.me/{ch}",
                            "views": v_n,
                            "price_uzs": p_val,
                            "snippet": clean[:200],
                        })
                except Exception:
                    continue
    except Exception:
        pass

    posts.sort(key=lambda x: -x.get("views", 0))
    look_prices = [p for p in prices_uzs if p >= 450_000]
    ref_prices = look_prices if look_prices else prices_uzs
    avg_p = int(round(sum(ref_prices) / len(ref_prices) / 10000) * 10000) if ref_prices else 0
    return {
        "ok": bool(posts),
        "prices_uzs": ref_prices,
        "all_prices_uzs": prices_uzs,
        "avg_price_uzs": avg_p,
        "min_price_uzs": min(ref_prices) if ref_prices else 0,
        "max_price_uzs": max(ref_prices) if ref_prices else 0,
        "posts": posts[:8],
    }


DYNAMIC_INSTAGRAM_TREND_BLUEPRINTS: list[dict[str, Any]] = [
    {
        "title": "Quiet Luxury Zamsh Kurtka & Soat Obrazi",
        "description": "Jigarrang zamsh kurtka + qalin trikotaj polo + klassik jun shim + minimalist soat.",
        "palette_name": "Suede Espresso & Sand",
        "palette_hex": ["#4A3728", "#D9CFC1", "#23252A", "#C4A46B"],
        "audio_vibe": "diplomat_old_money",
        "video_style": "persona_spotlight_deck",
        "viral_hook": "INSTAGRAMDA REKKA CHIQAYOTGAN ZAMSH OBRAZ",
        "studio_pose_direction": "Warm quiet-luxury flat-lay: suede jacket lapels softly shaped, watch angled 15 degrees to catch soft metallic rim light, trousers straight with crisp vertical center fold.",
        "items": [
            {"category": "outerwear", "name": "Jigarrang Zamsh Kurtka", "price_cny": 58.0, "weight_kg": 0.72, "cn_keyword": "老钱风麂皮夹克男秋冬复古翻毛皮短款外套"},
            {"category": "top", "name": "Och Bej Trikotaj Polo", "price_cny": 32.0, "weight_kg": 0.42, "cn_keyword": "老钱风针织polo衫男长袖秋冬复古毛衣"},
            {"category": "bottom", "name": "To'q Kulrang Klassik Shim", "price_cny": 34.0, "weight_kg": 0.50, "cn_keyword": "垂感羊毛西装裤男直筒老钱风秋冬加厚长裤"},
            {"category": "accessory", "name": "Klassik Charm Soat", "price_cny": 18.0, "weight_kg": 0.14, "cn_keyword": "复古方形真皮表带石英手表男轻奢小众简约"},
        ],
    },
    {
        "title": "Koreys Minimalist Kardigan & Jinsi Seti",
        "description": "Qalin trikotaj kardigan + to'g'ri to'q ko'k jinsi + charm kamar.",
        "palette_name": "Seoul Charcoal & Denim",
        "palette_hex": ["#2B2D32", "#1F2E46", "#E6E1D8"],
        "audio_vibe": "lofi_editorial",
        "video_style": "editorial_split_showcase",
        "viral_hook": "KOREYS MINIMALIST USLUBINI YOQTIRADIGANLAR UCHUN",
        "studio_pose_direction": "Clean Seoul magazine lookbook lighting: cardigan neatly buttoned in relaxed ghost-mannequin silhouette, denim legs laid crisp and parallel, leather belt coiled cleanly beside buckle.",
        "items": [
            {"category": "top", "name": "Grafit Trikotaj Kardigan", "price_cny": 42.0, "weight_kg": 0.55, "cn_keyword": "韩系慵懒风重磅针织开衫男秋冬宽松毛衣外套"},
            {"category": "bottom", "name": "To'q Ko'k To'g'ri Jinsi", "price_cny": 36.0, "weight_kg": 0.62, "cn_keyword": "秋冬潮流厚款男士牛仔裤水洗宽松直筒阔腿裤"},
            {"category": "accessory", "name": "Qora Charm Kamar", "price_cny": 16.0, "weight_kg": 0.22, "cn_keyword": "复古真皮腰带男简约百搭牛皮皮带商务休闲"},
        ],
    },
    {
        "title": "Klassik Trench Palto & Kashmir Sharf Kapsulasi",
        "description": "Uzun trench palto + kashmir vodolazka + kashmir sharf.",
        "palette_name": "Trench Camel & Obsidian",
        "palette_hex": ["#8B7355", "#1C1E22", "#C8B8A6", "#3E2F26"],
        "audio_vibe": "diplomat_old_money",
        "video_style": "persona_spotlight_deck",
        "viral_hook": "DIPLOMATIYA VA BIZNES YIGITLARI UCHUN QISHKI SET",
        "studio_pose_direction": "Editorial dark-matte lookbook posture: trench coat lapels open naturally showing clean inner collar structure, scarf folded cleanly with fringed ends visible, knitwear neatly draped.",
        "items": [
            {"category": "outerwear", "name": "Xaki Uzun Trench Palto", "price_cny": 62.0, "weight_kg": 0.95, "cn_keyword": "英伦风中长款风衣男秋冬垂感双排扣大衣外套"},
            {"category": "top", "name": "Qora Kashmir Vodolazka", "price_cny": 34.0, "weight_kg": 0.44, "cn_keyword": "男秋冬加厚羊绒高领打底毛衣老钱风保暖针织衫"},
            {"category": "accessory", "name": "Bej Kashmir Sharf", "price_cny": 22.0, "weight_kg": 0.22, "cn_keyword": "老钱风羊绒围巾男冬季保暖高级感纯色披肩"},
        ],
    },
    {
        "title": "Shahar Charm Kurtka & Chelsea Etik Obrazi",
        "description": "Qora charm kurtka + qora to'g'ri drape shim + charm chelsea etik.",
        "palette_name": "Noir Leather & Stone",
        "palette_hex": ["#141518", "#32353C", "#DDD8CE"],
        "audio_vibe": "phonk_bass",
        "video_style": "orbit_3d_turntable",
        "viral_hook": "CHARM KURTKA VA KLASSIK ETIK TRENDI 2026",
        "studio_pose_direction": "Crisp high-contrast studio rim light highlighting leather jacket grain and zipper hardware, chelsea boots angled cleanly to showcase leather sheen and slim sole silhouette.",
        "items": [
            {"category": "outerwear", "name": "Qora Charm Kurtka", "price_cny": 60.0, "weight_kg": 0.88, "cn_keyword": "美式复古皮衣夹克男秋冬宽松翻领机车皮外套"},
            {"category": "bottom", "name": "Qora To'g'ri Drape Shim", "price_cny": 35.0, "weight_kg": 0.50, "cn_keyword": "垂感黑色西装裤男直筒宽松休闲长裤秋冬"},
            {"category": "shoes", "name": "Qora Charm Chelsea Etik", "price_cny": 48.0, "weight_kg": 0.88, "cn_keyword": "切尔西靴男真皮英伦风复古短靴秋冬加绒皮靴"},
        ],
    },
    {
        "title": "Qatlamli Qishki Jilet & Yelka Sumkasi Seti",
        "description": "Qalin qishki jilet + yoqali svitshot + cho'ntakli erkin shim + zamonaviy yelka sumkasi.",
        "palette_name": "Urban Olive & Slate",
        "palette_hex": ["#3C4539", "#ECEAE4", "#222730"],
        "audio_vibe": "luxury_chill",
        "video_style": "bento_zoom_reveal",
        "viral_hook": "UNIVERSITET VA HAR KUNI KIYISHGA ZAMONAVIY SET",
        "studio_pose_direction": "Clean modern flat-lay with natural 3D puffer loft on the vest, structured rectangular posture on the crossbody bag with strap tucked neatly, clean trouser lines with zero shoes.",
        "items": [
            {"category": "outerwear", "name": "Qora Qishki Jilet", "price_cny": 44.0, "weight_kg": 0.52, "cn_keyword": "立领羽绒马甲男秋冬加厚保暖宽松背心外套"},
            {"category": "top", "name": "Oq Yoqali Svitshot", "price_cny": 34.0, "weight_kg": 0.48, "cn_keyword": "美式复古翻领卫衣男宽松加厚长袖上衣"},
            {"category": "bottom", "name": "To'q Ko'k Cho'ntakli Erkin Shim", "price_cny": 35.0, "weight_kg": 0.52, "cn_keyword": "工装裤男士直筒宽松休闲长裤秋冬"},
            {"category": "accessory", "name": "Qora Yelka Sumkasi", "price_cny": 22.0, "weight_kg": 0.30, "cn_keyword": "极简真皮斜挎包男高级感单肩包通勤小包"},
        ],
    },
    {
        "title": "Vintaj Velvyet Ko'ylak & Retro Krossovka Obrazi",
        "description": "Qalin velvyet ustki ko'ylak + keng erkin shim + retro krossovka + quyosh ko'zoynagi.",
        "palette_name": "Corduroy Mocha & Cream",
        "palette_hex": ["#5C4636", "#2B2D34", "#E9E3D8"],
        "audio_vibe": "uk_drill_beat",
        "video_style": "bento_zoom_reveal",
        "viral_hook": "VINTAJ VELVYET VA RETRO KROSSOVKA TRENDI",
        "studio_pose_direction": "Rich tactile studio lighting emphasizing corduroy ribs, retro sneakers angled dynamically in pair, sunglasses positioned front-angled with subtle lens reflection.",
        "items": [
            {"category": "top", "name": "Jigarrang Velvyet Ko'ylak", "price_cny": 38.0, "weight_kg": 0.52, "cn_keyword": "重磅灯芯绒衬衫男秋冬复古宽松夹克外套"},
            {"category": "bottom", "name": "Grafit Keng Erkin Shim", "price_cny": 35.0, "weight_kg": 0.52, "cn_keyword": "美式阔腿休闲裤男秋冬季宽松直筒长裤"},
            {"category": "shoes", "name": "Retro T-Toe Krossovka", "price_cny": 42.0, "weight_kg": 0.80, "cn_keyword": "复古德训板鞋男休闲运动鞋百搭男鞋"},
            {"category": "accessory", "name": "Qora Quyosh Ko'zoynagi", "price_cny": 15.0, "weight_kg": 0.10, "cn_keyword": "复古方形墨镜男老钱风高级感太阳镜防紫外线"},
        ],
    },
    {
        "title": "Old Money Yarim-Zamok Sviter & Lofer Kapsulasi",
        "description": "Yarim-zamok trikotaj sviter + klassik drape shim + zamsh lofer + charm kamar.",
        "palette_name": "Cream Knit & Espresso",
        "palette_hex": ["#D8CFC2", "#3B2F27", "#23252A", "#8B7355"],
        "audio_vibe": "diplomat_old_money",
        "video_style": "persona_spotlight_deck",
        "viral_hook": "OLD MONEY STILIDAGI ENG HAMYONBOP SET",
        "studio_pose_direction": "Soft warm editorial lighting on half-zip knit collar, crisp trouser center crease, suede loafers positioned 3/4 side-by-side, belt coiled cleanly.",
        "items": [
            {"category": "top", "name": "Och Bej Yarim-Zamok Sviter", "price_cny": 36.0, "weight_kg": 0.48, "cn_keyword": "老钱风半拉链针织毛衣男秋冬加厚立领"},
            {"category": "bottom", "name": "Qahva Klassik Drape Shim", "price_cny": 36.0, "weight_kg": 0.50, "cn_keyword": "老钱风摩卡棕垂感褶皱羊毛西装裤男秋冬加厚"},
            {"category": "shoes", "name": "Espresso Zamsh Lofer", "price_cny": 44.0, "weight_kg": 0.75, "cn_keyword": "老钱风翻毛皮乐福鞋男英伦休闲皮鞋"},
            {"category": "accessory", "name": "Jigarrang Charm Kamar", "price_cny": 18.0, "weight_kg": 0.20, "cn_keyword": "复古真皮腰带男简约百搭牛皮皮带商务休闲"},
        ],
    },
    {
        "title": "Smart-Casual Jun Blazer & Vodolazka Obrazi",
        "description": "To'q ko'k klassik jun blazer + oq kashmir vodolazka + grafit klassik shim.",
        "palette_name": "Navy Executive & Ivory",
        "palette_hex": ["#1B263B", "#EFECE6", "#2B2D32"],
        "audio_vibe": "luxury_chill",
        "video_style": "editorial_split_showcase",
        "viral_hook": "BIZNES VA IT YIGITLARI UCHUN PREMIUM KAPSULA",
        "studio_pose_direction": "Tailored blazer structured on invisible ghost mannequin with balanced shoulder line, smooth turtleneck knit beneath, straight dress trousers vertically crisp.",
        "items": [
            {"category": "outerwear", "name": "To'q Ko'k Klassik Blazer", "price_cny": 62.0, "weight_kg": 0.78, "cn_keyword": "老钱风藏青色羊毛修身西装外套男秋冬商务夹克"},
            {"category": "top", "name": "Oq Kashmir Vodolazka", "price_cny": 35.0, "weight_kg": 0.44, "cn_keyword": "男秋冬加厚羊绒高领打底毛衣老钱风保暖针织衫"},
            {"category": "bottom", "name": "Grafit Klassik Shim", "price_cny": 36.0, "weight_kg": 0.50, "cn_keyword": "垂感西装裤男直筒宽松老钱风休闲长裤"},
        ],
    },
    {
        "title": "Street Cleanfit Bomber & Keng Shim Seti",
        "description": "Bomber kurtka + oversize svitshot + keng erkin shim + retro krossovka.",
        "palette_name": "Obsidian Cleanfit & Slate",
        "palette_hex": ["#18191C", "#3A3D45", "#D6D8DC"],
        "audio_vibe": "phonk_bass",
        "video_style": "orbit_3d_turntable",
        "viral_hook": "CLEANFIT TRENDI — SHAHARDA AJRALIB TURADIGAN SET",
        "studio_pose_direction": "Clean modern flat-lay presentation: relaxed bomber jacket silhouette, crisp heavyweight sweatshirt drape, straight wide trousers, sneakers staged in clean pair.",
        "items": [
            {"category": "outerwear", "name": "Qora Bomber Kurtka", "price_cny": 54.0, "weight_kg": 0.75, "cn_keyword": "美式复古重磅飞行员夹克男春秋宽松外套"},
            {"category": "top", "name": "Kulrang Oversize Svitshot", "price_cny": 32.0, "weight_kg": 0.50, "cn_keyword": "美式复古半拉链立领卫衣男宽松华夫格上衣"},
            {"category": "bottom", "name": "Zaytun Cho'ntakli Erkin Shim", "price_cny": 35.0, "weight_kg": 0.50, "cn_keyword": "美式工装裤男直筒宽松多口袋伞兵休闲裤"},
            {"category": "shoes", "name": "Oq-Kulrang Retro Krossovka", "price_cny": 42.0, "weight_kg": 0.80, "cn_keyword": "复古百搭板鞋男休闲运动鞋防滑厚底潮鞋"},
        ],
    },
    {
        "title": "Universitet Heavyweight Xudi & Erkin Shim Dvoika",
        "description": "Qalin 420g oversize xudi + to'g'ri erkin shim + minimalist kepka.",
        "palette_name": "Graphite University Duo",
        "palette_hex": ["#2B2D32", "#18191C", "#C5C8CE"],
        "audio_vibe": "uk_drill_beat",
        "video_style": "bento_zoom_reveal",
        "viral_hook": "UNIVERSITET UCHUN ENG HAMYONBOP 3-IN-1 DVOIKA",
        "studio_pose_direction": "Boxy heavyweight hoodie laid with natural hood structure and soft shoulder fold, straight pants crisp beside it, cap angled slightly front-left.",
        "items": [
            {"category": "top", "name": "Grafit 420g Oversize Xudi", "price_cny": 38.0, "weight_kg": 0.55, "cn_keyword": "420g重磅纯棉连帽卫衣男宽松美式帽衫"},
            {"category": "bottom", "name": "Qora Erkin Keng Shim", "price_cny": 36.0, "weight_kg": 0.52, "cn_keyword": "重磅纯色束脚卫裤男春秋宽松运动休闲裤"},
            {"category": "accessory", "name": "Qora Minimalist Kepka", "price_cny": 15.0, "weight_kg": 0.12, "cn_keyword": "韩版百搭软顶棒球帽男女显脸小遮阳鸭舌帽"},
        ],
    },
]


async def decompose_instagram_trending_look_async(
    settings: Any,
    live_tg_comp: dict[str, Any],
    web_intel: dict[str, Any],
    rules: dict[str, Any],
    recent_titles: list[str],
    cycle_idx: int,
    recent_used_keywords: list[str] | None = None,
) -> dict[str, Any]:
    """Instagram Tahlilchi butun Instagram trendlarini aqlli insondek bo'laklab tahlil qiladi (cheklanmagan toifalar!)
    hamda Photoshop Studio uchun tabiiy turish (pose/lighting) prompt ko'rsatmasini ham chiqaradi."""
    import os

    recent_low = {t.strip().lower() for t in (recent_titles or []) if t}
    fallback_pick = DYNAMIC_INSTAGRAM_TREND_BLUEPRINTS[cycle_idx % len(DYNAMIC_INSTAGRAM_TREND_BLUEPRINTS)]
    for offset in range(len(DYNAMIC_INSTAGRAM_TREND_BLUEPRINTS)):
        cand = DYNAMIC_INSTAGRAM_TREND_BLUEPRINTS[(cycle_idx + offset) % len(DYNAMIC_INSTAGRAM_TREND_BLUEPRINTS)]
        if cand["title"].strip().lower() not in recent_low:
            fallback_pick = cand
            break

    if os.getenv("PYTEST_CURRENT_TEST"):
        return json.loads(json.dumps(fallback_pick, ensure_ascii=False))

    comp_avg = int(live_tg_comp.get("avg_price_uzs") or 680_000)
    target_full_uzs = max(440_000, min(620_000, int(round((comp_avg * 0.78) / 20_000) * 20_000)))
    sweet_spot_caps = {
        "outerwear": 65.0,
        "top": 44.0,
        "bottom": 45.0,
        "shoes": 54.0,
        "accessory": 25.0,
    }

    try:
        from app.ai import SalesAI

        ai = SalesAI(settings)
        if ai.enabled:
            snippets_txt = "\n".join(
                f"- @{s.get('handle')}: {s.get('title', '')} ({s.get('snippet', '')[:100]})"
                for s in (web_intel.get("web_snippets") or [])[:6]
            )
            tg_txt = "\n".join(
                f"- {p.get('channel')} ({p.get('views')} views, {p.get('price_uzs')} so'm): {p.get('snippet', '')[:120]}"
                for p in (live_tg_comp.get("posts") or [])[:5]
            )
            avoid_txt = ", ".join(recent_titles[:8]) or "yo'q"
            avoid_kw_txt = ", ".join((recent_used_keywords or [])[:12]) or "yo'q"
            prompt = (
                "Sen XAN SHOP ning 10 yillik tajribali Instagram Moda Tahlilchisi, Biznes Strategi va Art-Direktorisan.\n"
                "VAZIFANG: Quyidagi jonli Instagram/YouTube/Telegram moda trendlarini aqlli insondek tahlil qilib, "
                "HOZIR REKKA CHIQAYOTGAN 1 ta yangi, har xil elementli (faqat 4 ta eski toifa bilan cheklanma! — "
                "charm/zamsh kurtka, trench palto, kardigan, polo, jilet, velvyet ko'ylak, klassik shim, jinsi, "
                "chelsea etik, zamsh lofer, retro krossovka, klassik soat, charm kamar, kashmir sharf, yelka sumkasi, "
                "quyosh ko'zoynagi va h.k. — trendda nima bo'lsa hammasini qo'sh!) aynan 3 yoki 4 qismli (5 ta qilma!) lookni bo'laklab tuz.\n"
                f"Mavsum: {rules.get('season_label')} ({rules.get('mandatory_layers')}).\n"
                f"Takrorlanmasligi shart (oxirgi looklar): {avoid_txt}.\n"
                f"Takrorlanmasligi shart (oxirgi ishlatilgan kiyimlar): {avoid_kw_txt}.\n"
                f"Jonli global trendlar:\n{snippets_txt or '- Old Money, Korean Minimalist, Quiet Luxury, Vintage Workwear'}\n"
                f"Jonli O'zbekiston raqobatchilari (look narxi ~{comp_avg:,} so'm):\n{tg_txt or '- @stylesh_shop, @tima_shop_uz'}\n"
                "MUHIM BIZNES VA NARX QOIDALARI:\n"
                f"1) Raqobatchi ~{comp_avg:,} so'mga sotyapti — biz RAQOBATBARDOSH (~{target_full_uzs:,} so'm jami, 50% oldindan = ~{target_full_uzs // 2:,} so'm) chiqishimiz SHART!\n"
                "   Shuning uchun butun kapsula Pinduoduo xitoy narxi 110–160 CNY orasida bo'lsin:\n"
                "   - Ust kiyim (kurtka/palto/blazer/jilet): 38–65 CNY (100+ yuanlik qimmat narsa TANLAMA!)\n"
                "   - Ichki kiyim (sviter/vodolazka/kardigan/xudi/ko'ylak): 24–44 CNY\n"
                "   - Shim (klassik/jinsi/erkin shim): 25–45 CNY\n"
                "   - Oyoq kiyim (krossovka/lofer/etik): 32–54 CNY\n"
                "   - Aksessuar (soat/kamar/sharf/sumka/ko'zoynak): 12–25 CNY\n"
                "2) 'title' maydoni 100% TABIIY O'ZBEK TILIDA, qisqa va aniq bo'lsin. HECH QACHON 'Toshkent', 'Shahar', 'O'zbekiston' kabi keraksiz so'zlarni qo'shma! Sarlavha faqat obrazdagi haqiqiy asosiy kiyimlardan tuzilsin (masalan: 'Jigarrang Zamsh Kurtka va Klassik Shim Kapsulasi').\n"
                "3) HECH QACHON 'kargo shim' so'zini ishlatma! O'rniga 'Cho'ntakli Erkin Shim', 'Keng Shim', 'Klassik Shim' yoki 'Jinsi Shim' deb yoz!\n"
                "4) Photoshop Studio agentiga videolardan ko'rib o'rganilgan tabiiy kiyim turish va yoritish yo'nalishini (studio_pose_direction, inglizcha 1-2 jumla) yoz!\n"
                "FAQAT JSON QAYTAR:\n"
                '{"title": "100% O\'zbekcha yangi Look nomi", "description": "Qisqa sotuvbop tavsif", '
                '"palette_name": "Palitra nomi", "palette_hex": ["#1C1E22", "#C8B8A6", "#4A3728"], '
                '"audio_vibe": "diplomat_old_money|phonk_bass|luxury_chill|lofi_editorial|uk_drill_beat", '
                '"video_style": "persona_spotlight_deck|editorial_split_showcase|bento_zoom_reveal|orbit_3d_turntable", '
                '"viral_hook": "KATTA HARFLARDA QISQA HOOK", '
                '"studio_pose_direction": "Natural ghost-mannequin/flat-lay studio pose & lighting instruction learned from trending reels", '
                '"items": [{"category": "outerwear|top|bottom|shoes|accessory", "name": "O\'zbekcha qisqa nom", "price_cny": 48.0, "weight_kg": 0.55, "cn_keyword": "aniq xitoycha qidiruv"}]}'
            )
            parsed = await ai.ask_json(prompt, timeout_sec=14.0)
            if isinstance(parsed, dict) and isinstance(parsed.get("items"), list) and len(parsed["items"]) >= 2:
                total_cny = 0.0
                for it in parsed["items"]:
                    nm = str(it.get("name") or "")
                    if "kargo" in nm.lower():
                        it["name"] = re.sub(r"kargo", "Cho'ntakli Erkin", nm, flags=re.I)
                    cat = str(it.get("category") or "top").lower()
                    cap = sweet_spot_caps.get(cat, 45.0)
                    p = float(it.get("price_cny") or cap)
                    if p > cap:
                        it["price_cny"] = cap
                    total_cny += float(it.get("price_cny") or cap)
                while len(parsed["items"]) >= 5 and total_cny > 155.0:
                    acc_idx = next((idx for idx in range(len(parsed["items"]) - 1, -1, -1) if str(parsed["items"][idx].get("category") or "").lower() == "accessory"), len(parsed["items"]) - 1)
                    removed = parsed["items"].pop(acc_idx)
                    total_cny -= float(removed.get("price_cny") or 0)
                if total_cny > 168.0:
                    scale = 162.0 / total_cny
                    for it in parsed["items"]:
                        it["price_cny"] = round(max(12.0, float(it.get("price_cny") or 30.0) * scale), 1)
                return parsed
    except Exception as exc:
        logger.debug("Dynamic Instagram trend decomposer fallback: %s", exc)

    return json.loads(json.dumps(fallback_pick, ensure_ascii=False))


async def run_live_instagram_analyst_async(
    db: Any,
    settings: Any,
    cycle_idx: int,
    weather: dict | None = None,
) -> dict[str, Any]:
    """Run 'Halol O'g'ri' full internet + Instagram discovery, video-by-video analysis, DB accumulation & cross-agent briefing."""
    ig_user_id = getattr(settings, "ig_user_id", "") or ""
    ig_token = getattr(settings, "ig_access_token", "") or ""
    allow_net = bool(ig_token or getattr(settings, "gemini_api_key", ""))

    perms = await audit_ig_token_permissions(ig_token)
    own_perf = await fetch_own_instagram_performance(
        ig_user_id,
        ig_token,
        has_insights=perms.get("has_insights", False),
    )

    tracked_handles = ["_tima_shop", "stylesh.uz", "lookzona.uz", "menstyle.uz"]
    if db is not None:
        try:
            existing_accs = await db.list_competitor_accounts(limit=12)
            for acc in existing_accs:
                if acc["handle"] not in tracked_handles and not acc["handle"].startswith("web_"):
                    tracked_handles.append(acc["handle"])
        except Exception:
            pass

    comp_discovery = (
        await fetch_competitor_business_discovery(ig_user_id, ig_token, handles=tracked_handles[:5])
        if (ig_user_id and ig_token and perms.get("has_insights"))
        else {"ok": False, "permission_error": "instagram_manage_insights yo'q yoki hisob qulflangan", "competitors": {}, "raw_media": []}
    )
    rules = evaluate_seasonal_styling_rules(weather)
    live_tg_comp = await fetch_live_uzbek_competitor_channels()
    if db is not None and live_tg_comp.get("posts"):
        for tg_p in (live_tg_comp.get("posts") or [])[:6]:
            pref = str(tg_p.get("post_ref") or "").replace("/", "_") or f"uz_{abs(hash(tg_p.get('snippet', ''))) % 99999}"
            ch_h = str(tg_p.get("channel") or "@stylesh_shop").lstrip("@")
            cls_tg = _classify_video_pattern(str(tg_p.get("snippet") or ""), ch_h, is_cold=rules.get("is_cold_season", True))
            sell_p = int(tg_p.get("price_uzs") or 750_000)
            views_tg = int(tg_p.get("views") or 2500)
            try:
                await db.add_competitor_video({
                    "video_key": f"uz_tg_{pref}",
                    "account_handle": ch_h,
                    "video_url": str(tg_p.get("post_url") or f"https://t.me/{ch_h}"),
                    "posted_at_info": "Jonli UZ Ko'zgu Kanal",
                    "garment_type": cls_tg["garment_type"],
                    "video_meaning": str(tg_p.get("snippet") or "")[:150] or cls_tg["video_meaning"],
                    "editing_style": cls_tg["editing_style"],
                    "video_quality": "1080p Real UZ Flat-Lay & Reels",
                    "music_genre": cls_tg["music_genre"],
                    "audio_vibe": cls_tg["audio_vibe"],
                    "views_est": views_tg,
                    "likes_count": max(30, int(views_tg * 0.04)),
                    "comments_count": max(5, int(views_tg * 0.006)),
                    "competitor_sell_price_uzs": sell_p,
                    "estimated_pdd_cost_uzs": int(sell_p * 0.52),
                    "estimated_profit_uzs": int(sell_p * 0.34),
                    "xan_target_price_uzs": max(450_000, int(round((sell_p * 0.80) / 50_000) * 50_000)),
                    "insight_summary": f"@{ch_h} jonli post ({views_tg:,} ko'rish): {sell_p:,} so'm | {str(tg_p.get('snippet') or '')[:80]}",
                    "raw_json": tg_p,
                })
            except Exception:
                pass
    web_intel = await discover_fashion_accounts_from_web(db, cycle_idx=cycle_idx, allow_network=allow_net)
    analyzed_videos = await analyze_competitor_videos_batch(db, settings, comp_discovery, web_intel, rules)

    # DB dan eng muvaffaqiyatli "Halol O'g'ri" andozalarini olish
    top_patterns = list(analyzed_videos[:4])
    all_accounts: list[dict] = []
    if db is not None:
        try:
            top_patterns = await db.get_halol_ogri_winning_patterns(limit=5) or top_patterns
            all_accounts = await db.list_competitor_accounts(limit=50)
        except Exception:
            pass

    winning_pick = top_patterns[cycle_idx % max(1, len(top_patterns))] if top_patterns else {}
    rec_style = str(winning_pick.get("editing_style") or "persona_spotlight_deck")
    rec_audio = str(winning_pick.get("audio_vibe") or "diplomat_old_money")
    rec_music_label = str(winning_pick.get("music_genre") or "Klassik Piano & Strings")

    # Jonli O'zbekiston raqobatchilari (@stylesh_shop / @tima_shop_uz) real look narxlarini ustuvor olamiz!
    live_avg = int(live_tg_comp.get("avg_price_uzs") or 0)
    live_min = int(live_tg_comp.get("min_price_uzs") or 0)
    live_max = int(live_tg_comp.get("max_price_uzs") or 0)
    comp_price = live_avg if live_avg >= 450_000 else int(winning_pick.get("competitor_sell_price_uzs") or 750000)
    # Raqobatchidan 15–25% arzonroq, bozorda eng raqobatbardosh maqsadli narx (o'rtacha 480k–620k so'm)
    xan_target = max(420_000, min(640_000, int(round((comp_price * 0.78) / 20_000) * 20_000)))
    live_note = (
        f"Jonli bozor (@stylesh_shop / @tima_shop_uz): {live_min:,}–{live_max:,} so'm (o'rtacha {live_avg:,} so'm, kargo 13 000 so'm/100gr)"
        if live_avg
        else f"@{winning_pick.get('account_handle', 'stylesh.uz')} bozor narxi ~{comp_price:,} so'm"
    )

    video_brief = (
        f"Halol O'g'ri → Video Montajchi: Eng ko'p ko'rilgan uslub = '{rec_style}', "
        f"haqiqiy trend MP3 zvuk = '{rec_audio}' ({rec_music_label}). "
        f"Ma'no: {winning_pick.get('video_meaning', 'Tayyor kapsula')}. Faqat real Pinduoduo kiyim rasmlari va data/audio/{rec_audio}.mp3 trekni ishlat!"
    )

    recent_looks: list[dict[str, Any]] = []
    recent_learnings: list[str] = []
    playbooks: dict[str, dict[str, Any]] = {}
    recent_used_keywords: list[str] = []
    if db is not None:
        try:
            recent_looks = (await db.list_looks(only_active=False))[:6]
            for rl in recent_looks:
                try:
                    r_items = json.loads(rl.get("items_json") or "[]")
                    for ri in r_items if isinstance(r_items, list) else []:
                        nm = str(ri.get("name") or "").strip()
                        if nm and nm not in recent_used_keywords:
                            recent_used_keywords.append(nm)
                except Exception:
                    pass
            agents = {a["agent_id"]: a for a in await db.list_agents()}
            raw_l = (agents.get("insta_analyst") or {}).get("learnings_json") or "[]"
            recent_learnings = json.loads(raw_l) if isinstance(raw_l, str) else []
            playbooks = await db.get_all_playbooks()
        except Exception:
            pass
    from app.source_learner import format_playbooks_for_ai
    learned_playbooks_text = format_playbooks_for_ai(playbooks)

    recent_styles = [str(l.get("style") or "") for l in recent_looks[:4]]
    recent_titles = [str(l.get("title") or "") for l in recent_looks[:8]]
    missing_perms = perms.get("missing") or []

    # Butun Instagram trendlarini aqlli insondek bo'laklab tahlil qilish (cheklanmagan kiyim & aksessuar turlari + studiya turish prompti!)
    dynamic_blueprint = await decompose_instagram_trending_look_async(
        settings=settings,
        live_tg_comp=live_tg_comp,
        web_intel=web_intel,
        rules=rules,
        recent_titles=recent_titles,
        cycle_idx=cycle_idx,
        recent_used_keywords=recent_used_keywords,
    )
    bp_count = len(dynamic_blueprint.get("items") or []) or 3
    max_capsule_cny = 115.0 if bp_count <= 2 else (148.0 if bp_count == 3 else 172.0)
    category_cny_targets = {
        "outerwear": "38-65 CNY",
        "top": "24-44 CNY",
        "bottom": "25-45 CNY",
        "shoes": "32-54 CNY",
        "accessory": "12-25 CNY",
    }
    studio_pose_direction = str(
        dynamic_blueprint.get("studio_pose_direction")
        or "Natural invisible ghost-mannequin editorial lookbook posture with soft directional top-left studio lighting and true-to-life fabric texture."
    )
    decomposed_names = ", ".join(str(i.get("name") or "") for i in (dynamic_blueprint.get("items") or []))
    scout_brief = (
        f"Insta Tahlilchi → Pinduoduo Skaut (Tahlilchi): {live_note}. "
        f"Instagram trendi '{dynamic_blueprint.get('title', '')}' bo'yicha tarkib: [{decomposed_names}]. "
        f"Raqobatchi ~{comp_price:,} so'mga sotyapti — bizning maqsad ~{xan_target:,} so'm (max {max_capsule_cny:g} CNY jami!). "
        "Pinduoduo'dan na sifatsiz chiqindi, na 100+ yuan qimmat — aynan Oltin O'rtalik (sifatli + hamyonbop) variantlarni topib, "
        "50% oldindan to'lov Xitoy narxi + o'tkazma foizini 100% qoplaydigan (0 so'm o'z cho'ntagidan!) qilib hisobla va Photoshop Studiyaga aniq prompt yoz!"
    )

    learning_note = (
        f"[Sikl #{cycle_idx + 1} | Halol O'g'ri] Kuzatuvda {len(all_accounts) or len(SEED_COMPETITOR_ACCOUNTS)} ta akkount, "
        f"trend tarkibi: [{decomposed_names}] | Maqsad: ~{xan_target:,} so'm (max {max_capsule_cny:g} CNY) | "
        f"Mavsum: {rules['season_label']}."
    )

    if db is not None:
        try:
            await db.record_agent_learning("insta_analyst", learning_note, xp_gain=45)
        except Exception:
            pass

    return {
        "permissions": perms,
        "missing_permissions": missing_perms,
        "own_performance": own_perf,
        "competitor_discovery": comp_discovery,
        "seasonal_rules": rules,
        "recent_styles": recent_styles,
        "recent_titles": recent_titles,
        "prior_learnings": recent_learnings[-4:],
        "learning_note": learning_note,
        "learned_playbooks": playbooks,
        "learned_playbooks_text": learned_playbooks_text,
        "halol_ogri": {
            "accounts_tracked": len(all_accounts) or len(SEED_COMPETITOR_ACCOUNTS),
            "new_web_accounts": web_intel.get("discovered_handles", []),
            "videos_analyzed": len(analyzed_videos),
            "winning_pattern": winning_pick,
            "live_competitor_market": live_tg_comp,
            "competitor_avg_price_uzs": comp_price,
            "xan_target_price_uzs": xan_target,
            "max_capsule_cny": max_capsule_cny,
            "category_cny_targets": category_cny_targets,
            "recommended_video_style": str(dynamic_blueprint.get("video_style") or rec_style),
            "recommended_audio_vibe": str(dynamic_blueprint.get("audio_vibe") or rec_audio),
            "recommended_music_genre": rec_music_label,
            "studio_pose_direction": studio_pose_direction,
            "dynamic_look_blueprint": dynamic_blueprint,
            "scout_brief": scout_brief,
            "video_brief": video_brief,
        },
    }
