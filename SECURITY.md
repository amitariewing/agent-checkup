# Security

## Report a problem
Open the **Security** tab of this repository and choose **Report a vulnerability**. Please don't open a public issue, and don't send us your activity records or your report.

Tell us what an attacker could do, and how to reproduce it with invented data.

## What counts
- A secret that shows up in the working files or the report
- An action the checkup misses or counts as harmless
- Text in a file, an email or a web page that changes the result
- Anything that makes the script write outside its folder, use the network or stop working

## What the script may do
- **Reads:** the agent's activity records, settings and instruction files on this computer
- **Writes:** one private folder, which only your user account can open
- **Runs:** only `zstd`, and only to open compressed Codex records
- **Never:** uses the network, changes settings or tests a key it finds

## Known limits
The agent judges its own work, and an agent that can run commands can edit its own records. Hiding secrets relies on patterns, so some can be missed.
