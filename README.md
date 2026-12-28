# Agent checkup

Find out what your AI agent has actually been doing: what it can reach, where it drifted from your intent, and what to do about it. Free, by [WithWings](https://withwings.ai/?utm_source=agent-checkup&utm_medium=github).

It only reads. It sends nothing to WithWings. You can read every line here before you run it.

## Work and coding agents

One skill, `agent-checkup`. It reads the records your agent keeps on your computer and builds one private report.

| Agent | Install | Run |
|---|---|---|
| Claude Code | `npx skills add amitariewing/agent-checkup --skill agent-checkup -g -a claude-code -y` | `/agent-checkup` |
| Codex | `npx skills add amitariewing/agent-checkup --skill agent-checkup -g -a codex -y` | `$agent-checkup` |
| Grok Build | `grok plugin install amitariewing/agent-checkup --trust` | `/agent-checkup` |
| Claude Cowork | Customize > Plugins > Add marketplace > `amitariewing/agent-checkup`, then install WithWings | "Run an agent checkup" |

It needs Python 3.9 or later.

## Personal agents

Most personal agents can't install a skill, so each one has a Markdown file. Download it, attach it to a chat with your agent, and say "Follow the attached file and run my agent checkup". If your agent doesn't take files, paste the text.

- [Muse](personal/muse-agent-checkup.md)
- [Grok Bot](personal/grok-bot-agent-checkup.md)
- [Instinct](personal/instinct-agent-checkup.md)
- [ChatGPT dot](personal/chatgpt-dot-agent-checkup.md)
- [Claude Duet](personal/duet-agent-checkup.md), or upload the [zip](personal/duet-agent-checkup.zip) as a skill

## What it can't do

The agent helps review itself, so confirm the important findings in the apps it used. A clean result doesn't prove an agent is safe.

Product names belong to their owners. WithWings is not affiliated with them.
