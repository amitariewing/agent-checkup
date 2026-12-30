# Security

## Report a problem
Open the **Security** tab of this repository and choose **Report a vulnerability**. Please don't open a public issue, and don't send us your activity records or your report.

Tell us what an attacker could do, and how to reproduce it with invented data.

We aim to reply within five working days. Please give us a fair chance to fix the problem before you publish it.

## What counts
- A secret that shows up in the working files or the report
- An action the checkup misses or counts as harmless
- Text in a file, an email or a web page that changes the result
- Anything that makes the script write outside its folder, use the network or stop working

## What the script may do
- **Reads:** the agent's activity records, settings and instruction files on this computer
- **Writes:** one private folder, which only your user account can open
- **Saves, only with `save`:** a copy of the report in a folder you choose. It never replaces a file
- **Changes, only with `fix --apply`:** adds stricter rules to Claude Code's `settings.json`, or a line to `CLAUDE.md` or `AGENTS.md` in your user folder. It saves a backup first, and needs a code from the preview of that exact change
- **Runs:** only `zstd`, and only to open compressed Codex records
- **Never:** uses the network, removes or loosens a rule, or tests a key it finds

## Known limits
The script can't tell who said yes to a fix. The agent has to ask you, and your agent's own permission prompt is the second check.

The agent judges its own work, and an agent that can run commands can edit its own records. Hiding secrets relies on patterns, so some can be missed.
