---
name: add-page
description: Add, change or remove a single page of a Plurity site, such as a campaign landing page, without touching the rest of the site. Use when the user wants a new landing page, to edit an existing page, or to delete one.
---

Change one page and keep everything else as it is. This is the usual way to add a campaign landing page.

1. If a tool says "Not logged in", follow the `login` skill first.
2. Find the site: `list_toll_sites`. If there are several, ask which one.
3. Call `list_site_files`. Remember its `version`. Look at the existing pages and, if you want the new page to match, read the home page with `get_site_file` (`/index.html`) and reuse its stylesheet and structure.
4. Write the page as a complete standalone HTML file, with a `<title>`, a meta description and the viewport meta tag. A campaign page usually has one clear message and one call to action. It does not need to be linked from other pages; ask the user if it should be.
5. Call `set_site_files` with:
   - `files`: `{"/spring-sale.html": "<!doctype html>..."}`. `/spring-sale.html` is served at `/spring-sale`.
   - `base_version`: the version from step 3. If the call fails because the site was published in the meantime, list the files again and retry; never retry blindly.
6. Show the user the page URL from `urls`. A new page can take up to a minute to appear.

To edit a page, read it with `get_site_file`, change it, and set it again at the same path. To remove a page, pass `delete: ["/old.html"]`, and **ask the user first**: the address stops working. Never remove `/index.html` unless the user asks for it.
