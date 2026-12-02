---
name: login
description: Log in to Plurity through the browser, or check which organization is connected. Use when a Plurity tool says "Not logged in", or when the user wants to connect, switch or check their Plurity account.
---

Log the user in to Plurity. No password or key is typed into the chat.

1. Call `whoami`. If it reports a valid login for the organization the user wants, say so and stop.
2. Otherwise call `login` (with `restart: true` to switch organization). It returns a link and a code.
3. Show the user the link and the code. Tell them to open the link, sign in, choose the organization and click **Approve**, and to approve only a request they started themselves.
4. When they say they approved, call `login` again. If it answers `waiting`, ask them to finish the approval and call it once more. Do not loop more than a few times.
5. Confirm the organization from the result, and offer the next step (publish a site, add a page, connect a domain).

If the login fails or expires, call `login` again with `restart: true`. To disconnect this machine, call `logout`; the key itself is revoked on the API keys page at account.plurity.ai.
