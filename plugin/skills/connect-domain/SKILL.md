---
name: connect-domain
description: Connect the user's own domain to a Plurity site, explain the DNS records to add, and check until it is live. Use when the user wants their site on their own domain such as www.example.com.
---

Connect a custom domain. Only connect a domain the user owns.

1. If a tool says "Not logged in", follow the `login` skill first.
2. Pick the site (`list_toll_sites`) and ask which hostname to use. Prefer a subdomain such as `www.example.com`. A root domain (`example.com`) usually cannot hold a CNAME; use `www`, or the DNS provider's ALIAS/ANAME/CNAME-flattening feature, and forward the root to `www`.
3. Call `add_site_domain`. If it is refused because the domain is already connected to another page, tell the user the message as it is and stop: do not try to work around it. It means they must remove it there first, or contact support if they are the real owner.
4. Show the user the DNS records from `setup_instructions`, exactly as given (type, name, value), and where to add them (the provider that manages the DNS of the domain). Many providers want the name without the zone, for example `www` instead of `www.example.com`.
5. If you can reach the user's DNS provider (an API, CLI or another tool of theirs), offer to add the records for them. Say exactly which records you will add and wait for a clear yes. Never use a credential the user did not give you for this.
6. Call `check_site_domain` every minute or so, a few times. It goes pending, then validating, then `active`. Do not loop forever: if it is still pending after about ten minutes, show the records again and ask the user to verify them.
7. When it is `active`, tell the user the address. The first domain to go live becomes the main address and the default plurity.ai address then redirects to it. `set_main_site_domain` changes that later. Browsers cache redirects, so an old redirect may need a private window.

Never call `remove_site_domain` without asking: the address stops working.
