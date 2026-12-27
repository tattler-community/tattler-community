# 4.0.2 -- 2026-12-17

- Report BulkGate's own reason when it rejects an SMS, e.g. `Unknown identity / unauthorized` for a wrong `TATTLER_BULKGATE_TOKEN` or `Invalid phone number`. Previously tattler only logged a generic `HTTP Error 401: Unauthorized`
- Send SMS via BulkGate as 7-bit when the content fits the GSM 03.38 alphabet, e.g. `ä ö ü ß €`, keeping 160 characters per part. Previously any non-ASCII character forced unicode, i.e. 70
- Send SMS containing a backslash via BulkGate as unicode, because it drops backslashes from 7-bit messages

# 4.0.1 -- 2026-11-21

- Fix SMS delivery via BulkGate with a text sender like `Acme`: tattler requested it as a verified own number, and now requests it as a text sender
- Accept text senders in `TATTLER_SMS_SENDER`: each entry is either a mobile number in international format (`+16315551234` or `0016315551234`) or an alphanumeric name of up to 11 characters including a letter. Lists may mix both, e.g. `Acme,+16315551234`
- Reject malformed entries in `TATTLER_SMS_SENDER` that were previously let through, e.g. `+1631555abc`, numbers with spaces, or spaces around the commas of a list

# 4.0.0 -- 2026-11-14

- Support user plugins to deliver via vectors like SMS or arbitrary vectors
- Transform existing delivery vectors to be plugins shipping out of the box
- Add support to deliver SMS via EU company [BulkGate](https://www.bulkgate.com); this comes alongside the existing [BulkSMS](https://www.bulksms.com) backend
- Publish `llms.txt` alongside the HTML docs, for AI-assisted use of the documentation
- Fix configuration examples in the docs that set `NOTIF_DEBUG_RECIPIENT_EMAIL`, which tattler ignores, instead of `TATTLER_DEBUG_RECIPIENT_EMAIL`
- Drop support for python 3.10, which reached end of life in October 2026. Tattler now requires python 3.11+

Breaking changes for custom plug-ins:

- Plug-ins must be single files named `*_tattler_plugin.py`, as documented. Plug-ins packaged as folders (`foo_tattler_plugin/__init__.py`) or shipped only as compiled modules are no longer loaded; tattler logs a warning for each plug-in folder it ignores
- Tattler refuses to start if two plug-ins define classes with the same name, or if a plug-in file has the same name as another plug-in file, including those built into tattler: `bulkgate_tattler_plugin.py`, `bulksms_tattler_plugin.py`, `passthrough_addressbook_tattler_plugin.py`. Previously, one of them was silently ignored

# 3.4.0 -- 2026-07-07

- Fix crash when an addressbook plug-in's contact lookup fails transiently (e.g. database connection errors), which caused a `'NoneType' object has no attribute 'get'` error instead of a proper failure response
- Distinguish addressbook backend failures (e.g. database unreachable) from a genuinely unknown recipient: the server now returns `503` instead of `400` when contacts cannot be looked up due to a backend error, and logs include the recipient ID for easier correlation
- Abort notifications with `503` when a context plug-in fails (raises an exception or returns invalid data), instead of silently sending the notification with incomplete context data; failure logs now include the recipient ID and correlation ID
- Document command-line utilities `tattler_server`, `tattler_notify` and `tattler_livepreview` in the online docs, generated directly from the code
- `tattler_livepreview` now supports `--help` and reports command-line errors in standard argparse style
- Drop support for python 3.9, which reached end of life in October 2025. Tattler now requires python 3.10+

# 3.3.0 -- 2026-05-10

- Support delivering email notifications with attachments, both inline and not

# 3.2.0 -- 2026-04-11

- Support comments with `//` in `context.json` files to document fields (e.g. "// always >= 10")

# 3.1.0 -- 2026-04-02

- Add utils to validate that your `send_notification()` always sends the context required by your notification.

# 3.0.0 -- 2026-03-29

- Add support for [MJML](https://mjml.io) templates to improve MUA compatibility and enable live previews
- enterprise: Multilingual templates fall back to the language-agnostic template when the requested language is not available, instead of failing.

# 2.4.1 -- 2025-05-10

- Fix client exception when passing datetime.time objects into the context of a notification

# 2.4.0 -- 2025-02-27

- Client API can now take django models (and other objects) as context and serialize it in depth, including ForeignKeys

# 2.3.0 -- 2025-01-14

- Configure server endpoint for tattler client with variable TATTLER_SERVER_ADDRESS

# 2.2.0 -- 2024-12-03

- Allow customization of SMS 'routing group' to control delivery time, quality cost with `BULKSMS_ROUTING_GROUP` envvar.
- Declare compatibility with python 3.12

# 2.1.0 -- 2024-11-25

- When an addressbook plug-in provides a first name, pass that to `user_firstname` template variable of guessing it from email
- Improve `send()` interface to deliver details of notification failures such as SMTP AUTH errors
- Better document Python client SDK for looking up scopes and events onto tattler server.

# 2.0.1 -- 2024-06-25

- Fix failure to deliver email notification if it's plain-only and contains special characters
- Fix tattler prioritizing old-style template format to new-style if both co-existed

# 2.0.0 -- 2024-06-13

- Add tattler_livepreview to assist template editors with automatic expansion and delivery upon save.
- Rename template files to simplify editing: body and body_plain -> body.txt, body_html -> body.html, subject -> subject.txt, priority -> priority.txt . The old naming is still supported until v3.0, but will log deprecation messages.
- Automatically detect if a common ``_base`` is shared among all scopes, help directly in the template base directory.

# 1.5.2 -- 2024-04-16

- Support sending complex context data using JSON files in `tattler_notify`.
- Support TATTLER_SMTP_TIMEOUT envvar to control SMTP timeout (default 30s).
- Automatically detect when SMTP connection should be TLS based on target port.

# 1.5.1 -- 2024-03-04

- Configure client endpoint programmatically, default to `127.0.0.1:11503`.

# 1.5.0 -- 2024-02-20

- Support running on python 3.9, from good old 2020.
- Support multiple SMS sender IDs.
- Support mobile numbers with '00' prefix when operating without addressbook plug-ins.

# 1.4.0 -- 2024-02-12

- Include new README with screenshots, better description, quickstart, contributing infos and links.
- Add 'user_id' variable to native template context.
- Streamline python package by removing superfluous docs sources, now moved to repo root.

# 1.3.0 -- 2024-02-10

- Fix regression from 1.2.0 preventing loading of templates.
- Fix regression from 1.2.0 where priority of HTML content causing some clients to favor plain text display.
- New demo notification packed with useful tips and reusable style/elements for your own templates.
- Support hostnames in TATTLER_SMTP_ADDRESS envvar.

# 1.2.0 -- 2024-01-20

- Ship with Jinja as default template engine to simplify installation and docs.
- Context plug-ins now inherit ContextPlugin class.
- Renamed demo notification to `demoscope`/`demoevent` (from `sample`).
- Improved documentation, now broken down into sections.
- Added ready-to-use examples for plug-ins that query SQL database.

# 1.1.1 -- 2024-01-14

- Fix built-in demo failing to build the sample SMS template.
- Some rearrangement of the codebase to keep as much of tattler-enterprise as possible in tattler-community too.

# 1.1.0 -- 2023-12-31

- Move SMS templates from event/sms to own subfolder event/sms/body.
- Clearly annotate features specific to enterprise edition in docs.

# 1.0.0 -- 2021-10-31

- Initial release
