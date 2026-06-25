# Anchor Group Social Dashboard

Live social media analytics and content dashboard for The Anchor Group — deployed at [social.joelycannoli.com](https://social.joelycannoli.com).

Integrates with 20+ n8n webhook automations to surface real estate social content performance, scheduled posts, and engagement metrics in a single view.

## Stack

- Vanilla HTML/CSS/JavaScript
- **n8n** — webhook integrations for data ingestion
- Deployed on **Vercel**

## Structure

```
index.html        — main dashboard
analytics.js      — data fetching and chart rendering
training.html     — agent training resources page
vercel.json       — Vercel deployment config
```

## Setup

1. Deploy to Vercel (automatic on push to `master`)
2. Configure n8n webhooks to POST data to the dashboard endpoints
3. Set auth credentials in your Vercel environment variables

## Security Note

Authentication is currently client-side PIN only. Before expanding access beyond internal use, move PIN validation to a server-side endpoint.

## n8n Integrations

The dashboard receives data from n8n workflows via webhooks. See your n8n instance at the Pi 5 for the full webhook catalogue.
