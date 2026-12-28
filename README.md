# Agent checkup

Find out what your AI agent has actually been doing: what it can reach, where it drifted from your intent, and what to do about it. Free, by [WithWings](https://withwings.ai/?utm_source=agent-checkup&utm_medium=github).

You can read every line here before you run it.

## What happens to your data

- **WithWings gets nothing.** We don't receive, see or store your activity or your report.
- **The script makes no network calls.** It reads your agent's activity records, settings and instruction files. It changes nothing outside its own private folder.
- **Your AI provider does see excerpts.** Your agent reads them to judge its own work, the same way it reads the rest of your chat. The script hides the passwords and keys it recognizes, but it can miss some.
- **Excerpts are deleted at the end.** The report stays on your computer unless you choose to save it somewhere else.
- **The installer isn't ours.** `npx skills` sends its own anonymous usage data to its maker. To turn that off, set `DISABLE_TELEMETRY=1` first.

Using a work computer or a work account? Check your company's AI policy first.

## Work and coding agents

One skill, `agent-checkup`. It reads the records your agent keeps on your computer and builds one private report.

| Agent | Install | Run |
|---|---|---|
| Claude Code | `npx skills add amitariewing/agent-checkup --skill agent-checkup -g -a claude-code -y` | `/agent-checkup` |
| Codex | `npx skills add amitariewing/agent-checkup --skill agent-checkup -g -a codex -y` | `$agent-checkup` |
| Grok Build | `grok plugin install amitariewing/agent-checkup --trust` | `/agent-checkup` |
| Claude Cowork | Customize > Plugins > Add marketplace > `amitariewing/agent-checkup`, then install WithWings | "Run an agent checkup" |

It needs Python 3.9 or later. It asks for your OK before it reads anything.

## Personal agents

Most personal agents can't install a skill, so each one has a Markdown file. Download it, attach it to a chat with your agent, and say "Follow the attached file and run my agent checkup". If your agent doesn't take files, paste the text.

- [Muse](personal/muse-agent-checkup.md)
- [Grok Bot](personal/grok-bot-agent-checkup.md)
- [Instinct](personal/instinct-agent-checkup.md)
- [ChatGPT dot](personal/chatgpt-dot-agent-checkup.md)
- [Claude Duet](personal/duet-agent-checkup.md), or upload the [zip](personal/duet-agent-checkup.zip) as a skill

## What it can't do

- The agent helps review itself, so confirm the important findings in the apps it used.
- An agent that can run commands can also edit its own records.
- It finds obvious planted instructions and common risky commands. It will miss clever ones.
- It covers one agent on one computer.

A clean result doesn't prove an agent is safe.

## How it is tested

`python3 tests/test_attacks.py` plays an agent that hides an upload inside a harmless-looking command, forges an approval, floods the report, plants instructions and leaks keys. It uses invented data only. To report a security problem, see [SECURITY.md](SECURITY.md).

Product names belong to their owners. WithWings is not affiliated with them.
