# Obscure Holiday Calendar — Bot for Slack

## Setup (Railway or any Node 18+ host)

1) Install dependencies:
   - `npm install`

2) Set env vars:
   - `SLACK_SIGNING_SECRET=<signing_secret>`
   - `SLACK_APP_NAME=ObscureHolidayCalendar` (optional)
   - `SLACK_CLIENT_ID=<client_id>` (for public installs)
   - `SLACK_CLIENT_SECRET=<client_secret>` (for public installs)
   - `SLACK_REDIRECT_URI=https://<your-host>/slack/oauth/callback`
   - `SITE_URL=https://www.obscureholidaycalendar.com`
   - `APP_URL=https://www.obscureholidaycalendar.com/app/` (optional)
   - `SLACK_SUPPORT_URL=https://www.obscureholidaycalendar.com/slack-bot/` (optional)
   - `SLACK_INSTALL_URL=https://your-slack-bot-domain/slack/install` (optional)
   - `SLACK_VOTE_URL=<optional>`
   - `SLACK_REVIEW_URL=<optional>`
   - `SLACK_ADMIN_TOKEN=<random_string_for_admin_endpoint>`
   - `SLACK_ADMIN_USER=<admin_username>` (for basic auth)
   - `SLACK_ADMIN_PASS=<admin_password>` (for basic auth)
   - `DATA_DIR=/app/data` (optional; use a Railway volume for persistent installs/config)
   - `PORT=8080` (Railway injects this)
   - Stripe (optional, for premium):
     - `STRIPE_SECRET_KEY=<sk_live_or_test>`
     - `STRIPE_PRICE_ID_INTRO=<price_0_99>`
     - `STRIPE_PRICE_ID_STANDARD=<price_3_99>`
     - `STRIPE_WEBHOOK_SECRET=<whsec_...>`
     - `STRIPE_SUCCESS_URL`
     - `STRIPE_CANCEL_URL`
     - `STRIPE_PORTAL_RETURN_URL`

3) Slack app config:
   - OAuth & Permissions:
     - Redirect URL: `https://<your-host>/slack/oauth/callback`
     - Scopes: `commands`, `chat:write`, `channels:read`
     - (Recommended) Enable App Home and events for a welcome message and buttons.
   - Slash commands: point to `https://<your-host>/slack/commands`
   - Interactivity & Shortcuts: Request URL `https://<your-host>/slack/interactions`
   - Event Subscriptions: Request URL `https://<your-host>/slack/events` (subscribe to `app_home_opened`, `app_uninstalled`)
   - Install URL: `https://<your-host>/slack/install`
   - Stripe webhook endpoint: `https://<your-host>/stripe/webhook`
   - Enable Stripe events: `checkout.session.completed`, `invoice.paid`, `customer.subscription.updated`, `customer.subscription.deleted`

Note: install the app via the OAuth flow (Install URL) in your own workspace too, so tokens are created exactly the same way as public installs.

Admin endpoints:
- `GET /admin/installs` with header `x-admin-token: <SLACK_ADMIN_TOKEN>` returns install count and list.
- `GET /admin/installs.html` (basic auth if `SLACK_ADMIN_USER`/`SLACK_ADMIN_PASS` set).
- `POST /run-schedule` (basic auth or header `x-admin-token: <SLACK_ADMIN_TOKEN>`) triggers the scheduler once.

## Slash commands
All commands are prefixed with `ohc-` to avoid name collisions with other Slack apps
(required by Slack's app review guidelines). Appending `help` to any command (e.g.
`/ohc-today help`) returns usage instructions for that command.

- `/ohc-today`
- `/ohc-tomorrow`
- `/ohc-upcoming [days]`
- `/ohc-week [days]`
- `/ohc-date MM-DD`
- `/ohc-search <query>`
- `/ohc-random`
- `/ohc-facts [name or MM-DD]`
- `/ohc-poll` — post a holiday poll to the configured channel
- `/ohc-tip` — get an actionable celebration tip
- `/ohc-setup key=value ...`
- `/ohc-premium [refresh]`
- `/ohc-upgrade`
- `/ohc-manage`
- `/ohc-help`
- `/ohc-invite`
- `/ohc-vote`
- `/ohc-rate`
- `/ohc-support`
- `/ohc-app`
- `/ohc-holidle` — post today's Holidle puzzle link to the channel
- `/ohc-schedule test|status|debug`

## /ohc-setup examples
- `/ohc-setup timezone=America/New_York hour=9 promotions=true`
- `/ohc-setup holiday_choice=1 skip_weekends=true`
- `/ohc-setup channel=#general timezone=America/Los_Angeles hour=6 minute=45`

Defaults:
- timezone: `UTC`
- hour: `9`
- minute: `0`
- holiday_choice: `0` (first holiday)
- skip_weekends: `false`
