---
name: publish-site
description: Create a Plurity site and publish its pages, or replace the whole site's content. Use when the user wants to build, launch or publish a website or landing page on Plurity.
---

Publish a site on Plurity. Every site is also served on a default address at plurity.ai, so it can be shared before a custom domain exists.

1. If a tool says "Not logged in", follow the `login` skill first.
2. Call `list_toll_sites`. Reuse a site the user names. For a new one, ask for a name and the domain it is meant for (for example `www.acme.com`), then call `create_toll_site`. A new site starts with a small starter page.
3. **Before replacing anything**, call `list_site_files`. `publish_site` replaces the WHOLE site: files that are not included are removed. If the site already has pages the user wants to keep, use `set_site_files` instead (see the `add-page` skill) or include those files.
4. Write the site as plain, self-contained files:
   - `/index.html` is required and is the home page. `/about.html` is served at `/about`.
   - Each page: a `<title>`, a meta description, `<meta name="viewport" content="width=device-width,initial-scale=1">`, semantic headings, and working links between pages. Keep CSS in a file such as `/style.css` or in a `<style>` block; avoid external scripts and trackers unless the user asks.
   - Binary files (images) are passed as `{"base64": "..."}`; text as plain strings.
5. Call `publish_site` with all files. Show the user the `urls` from the result and the default address from `list_site_domains`. A brand-new address can take up to a minute to answer.
6. Offer to connect their own domain (the `connect-domain` skill).

Keep the first version small and let the user react to it. Do not claim the site is live until the URL answers.
