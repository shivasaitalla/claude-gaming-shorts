# One-time publishing setup
Credentials live only in `GamingChannel/config/` (folder mode 700, files 600). Never commit, share or paste them in chat.
Save files directly. A copied value can be saved with `! pbpaste > <file> && chmod 600 <file>`.

## YouTube (Data API v3 upload + Analytics)
1. Google Cloud console: use the project that holds the existing API key (or a new one).
   - **APIs & Services → Library:** enable **YouTube Data API v3** and **YouTube Analytics API**.
2. **OAuth consent screen:** External, Testing mode. Add your own Google account as a test user.
   - Scopes: `youtube.upload`, `youtube.readonly`, `yt-analytics.readonly`.
3. **Credentials → Create credentials → OAuth client ID → Desktop app.**
   - Download the JSON to `GamingChannel/config/youtube_client_secret.json`, then `chmod 600`.
4. **Authorise:** `cd "$W" && .venv/bin/python tools/publish_youtube.py --auth-only`.
   - A browser consent opens; the redirect listener binds to 127.0.0.1 only.
   - The token is saved to `config/youtube_token.json`.
5. **Audit:** uploads from an un-audited API project are **locked private**. To publish publicly through the API, submit the project for YouTube's **API Services audit** (Google's "YouTube API Services – Audit and Quota Extension" form).
   - Until it's approved, upload private via the API, then switch the video to Public in YouTube Studio (or upload in the app).

## Instagram (Graph API content publishing + insights)
1. Switch your Instagram account to **Professional (Creator)** and link it to a **Facebook Page** you manage.
2. developers.facebook.com: **Create app → Business**.
   - Add the **Instagram Graph API** product; you're the admin, so Development mode works for your own account.
3. **Graph API Explorer:** generate a User token with:
   - `instagram_basic`
   - `instagram_content_publish`
   - `instagram_manage_insights`
   - `pages_show_list`
   - `pages_read_engagement`

   Then exchange it for a **long-lived** token (60 days).
4. **Find your IG user id:** `GET /me/accounts` → page id → `GET /{page-id}?fields=instagram_business_account`.
5. **Write** `config/instagram.json` = `{"ig_user_id": "...", "access_token": "...", "graph": "https://graph.facebook.com/v22.0"}`, then `chmod 600`.
   - Bump the Graph version if Meta has retired v22.0.
6. **Refresh** the long-lived token before 60 days (`/oauth/access_token?grant_type=fb_exchange_token…`).
   - `/short-analytics` warns when Instagram calls start failing.

## TikTok (optional, later)
The Content Posting API needs an app review; un-audited apps can only post privately. Upload in the app until approved.
