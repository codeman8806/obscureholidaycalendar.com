# Obscure Holiday Discord Bot

Node.js Discord bot that answers holiday questions using `holidays.json`.

## Features
- Slash commands (Discord highlights these):
  - `/today` — today’s holiday
  - `/date MM-DD` — holiday on a specific date (e.g., `12-08`)
  - `/search <query>` — search by name/keywords
  - `/random` — random holiday
  - `/facts <name|MM-DD>` — quick fun facts
  - `/invite` — get the bot invite link
  - `/support` — landing/help link
  - `/app` — app store/site links
  - `/slack` — Slack bot link
  - `/setup` — configure daily posts (premium unlocks time/timezone/branding)
  - `/categories` — list holiday categories + server settings
  - `/setcategories` — premium: set allowed holiday categories
  - `/excludesensitive` — premium: toggle sensitive holiday filtering
  - `/trial` — admin: view 7-day trial status/start 7-day trial
  - `/overrides` — admin: show blocked/forced holiday overrides
  - `/why` — admin: explain why a holiday was filtered
  - Premium adds control, not more noise.
  - `/premium` — check your premium status
  - `/upgrade` — get a Stripe checkout link to upgrade
  - `/tomorrow` — tomorrow’s holiday (premium)
  - `/upcoming` — upcoming holidays (premium)
  - `/grantpremium` — owner only
  - `/installcount` — owner only
  - `/help` — list commands
- Presence/status set on startup (“Watching obscure holidays”).
- Optional daily auto-post to a channel at 00:05 (local time).

## Setup
1) Create a Discord application + bot at https://discord.com/developers/applications  
   - Enable **Message Content Intent** is NOT required for slash commands.  
   - Copy the bot token.
2) In this `bot/` folder:  
   - `npm install`  
   - Set env:  
     - `DISCORD_BOT_TOKEN=your_token_here`  
     - Optional: `BOT_INVITE_URL=https://discord.com/oauth2/authorize?client_id=1447955404142153789&permissions=2684438528&integration_type=0&scope=applications.commands+bot` (defaults to this if unset)  
     - Optional: `DAILY_CHANNEL_ID=<channel_id>` to enable daily auto-post at 00:05.  
     - Optional: `GUILD_ID=<guild_id>` to register slash commands to one guild for instant availability (otherwise they register globally and may take a few minutes).  
     - Optional: `SUPPORT_URL=https://www.obscureholidaycalendar.com/discord-bot/` to point `/support` to your landing page.
     - Optional: `DATA_DIR=/app/data` — mount a Railway volume (or any persistent disk) here so guild config and premium status survive redeploys instead of living only in the git working directory. Without this, both files are read/written next to the bot's own code and are lost on any redeploy that doesn't preserve the filesystem.
     - Optional: `GUILD_CONFIG_PATH=<path>` / `PREMIUM_CONFIG_PATH=<path>` to override each file's location individually instead of using `DATA_DIR` for both.
     - Optional: `BOT_OWNER_ID=<your_user_id>` for owner-only commands (`/grantpremium`, `/installcount`).
     - Optional: `PREMIUM_ROLE_ID=<role_id>` if using Discord Server Subscriptions for premium.
     - Optional: `TOPGG_TOKEN=<api_token>` to auto-post server counts to top.gg (global commands recommended; interval defaults to 30 min, override with `TOPGG_POST_INTERVAL_MIN`).
    - Optional Stripe (for paid premium):  
      - `STRIPE_SECRET_KEY=<sk_live_or_test>`  
      - `STRIPE_PRICE_ID_INTRO=<price_0_99>`  
      - `STRIPE_PRICE_ID_STANDARD=<price_3_99>`  
      - Optional: `STRIPE_PRICE_ID_TRIAL=<price_id>` (defaults to standard price)  
      - Optional: `STRIPE_TRIAL_DAYS=7`  
      - `STRIPE_WEBHOOK_SECRET=<whsec_...>`  
      - `STRIPE_SUCCESS_URL` / `STRIPE_CANCEL_URL` (defaults to your discord-bot page)  
      - Optional: `STRIPE_PORTAL_URL=<portal_link>` (preferred upgrade link for trial reminders)  
      - `PORT` (Railway injects this; HTTP server listens here for Stripe/webhook)  
      - Optional: `PUBLIC_BASE_URL=https://your-bot-host.example.com` (used for trial start links)
      - Optional: `DISCORD_ADMIN_TOKEN=<random string>` (enables `GET /admin/stats` with header `x-admin-token`, which returns the server count for the owner dashboard)
   - Run `npm start`.
3) Invite the bot to your server using the OAuth URL with `bot` scope and at least `Send Messages` / `Embed Links` permissions.

## Hosting tips
- Any Node 18+ host works (Railway/Render/Fly/Heroku-style dyno).  
- Mount/sync `holidays.json` alongside the bot (it reads `../holidays.json`).  
- Keep the bot token secret; use host-level secrets/env vars.
