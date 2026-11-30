Set up or re-sync the Safe Vibe Coding Kit plugins on this computer.

<!-- Made By FALCREB -->

1. Start your reply by showing this banner exactly as it is, inside a code block:

```text
███╗   ███╗ █████╗ ██████╗ ███████╗    ██████╗ ██╗   ██╗
████╗ ████║██╔══██╗██╔══██╗██╔════╝    ██╔══██╗╚██╗ ██╔╝
██╔████╔██║███████║██║  ██║█████╗      ██████╔╝ ╚████╔╝
██║╚██╔╝██║██╔══██║██║  ██║██╔══╝      ██╔══██╗  ╚██╔╝
██║ ╚═╝ ██║██║  ██║██████╔╝███████╗    ██████╔╝   ██║
╚═╝     ╚═╝╚═╝  ╚═╝╚═════╝ ╚══════╝    ╚═════╝    ╚═╝

███████╗ █████╗ ██╗      ██████╗██████╗ ███████╗██████╗
██╔════╝██╔══██╗██║     ██╔════╝██╔══██╗██╔════╝██╔══██╗
█████╗  ███████║██║     ██║     ██████╔╝█████╗  ██████╔╝
██╔══╝  ██╔══██║██║     ██║     ██╔══██╗██╔══╝  ██╔══██╗
██║     ██║  ██║███████╗╚██████╗██║  ██║███████╗██████╔╝
╚═╝     ╚═╝  ╚═╝╚══════╝ ╚═════╝╚═╝  ╚═╝╚══════╝╚═════╝
```

2. If `~/.claude/scripts/kit_settings.json` does not exist or has no `lsp` value, ask me whether I write TypeScript/JavaScript or PHP (that decides whether language servers are installed). Otherwise keep the saved choice.
3. See the current state first, without changing anything (use `python3` instead of `python` on macOS/Linux):
   `python ~/.claude/scripts/install.py --check --lang en`
4. If something is missing, list it briefly and run the setup:
   `python ~/.claude/scripts/install.py --lang en --lsp <yes|no> --claude-md review`
   - If a required program (node, gh, etc.) is MISSING, do not install it yourself; tell me where to get it.
   - If the git identity is MISSING, tell me how to set it with my own name and GitHub email; do not invent values.
   - If NEWER VERSION is reported for an npm tool, only tell me; do not upgrade it.
   - Never pass `--claude-md replace` unless I explicitly ask for the kit's rules to replace mine.
5. If `CLAUDE.md` is reported as NEEDS REVIEW, I have my own rules. Compare and merge them with me; never overwrite my file without my approval:
   - Read `~/.claude/CLAUDE.md` (mine) and `~/.claude/kit/CLAUDE.md` (the kit's). Compare by meaning, not by wording or headings.
   - If `~/.claude/kit/merged-base.md` exists, I merged before and it holds the kit's rules from that merge. A rule of mine that matches it came from the old kit, not from me: update it to the new kit's wording (or drop it if the new kit dropped it) and list it under kit changes. Keep my earlier choices unless the kit's rule on that topic changed. Without that file, treat differences that are only the kit's own updates (renamed commands, added notes) as kit changes, not conflicts.
   - Sort every difference into three groups:
     - **Only in the kit:** new rules. List them briefly; they will be added.
     - **Only in mine:** my own rules (for example a backup routine). They are kept and moved to a final `## My own rules` section, unless they conflict with a kit rule.
     - **Conflicts:** the same topic with a different instruction. Number them. For each, show both rules in one line each, explain in one plain sentence what the difference means in practice, and give your recommendation. Recommend the kit's rule by default. For security, git safety and approvals, recommend the stricter of the two, which is usually the kit's; never recommend replacing a stricter rule of mine with a looser one. Recommend mine also when it is a personal preference that weakens nothing (language, package manager, naming), and say why.
   - Ask once for all conflicts: I can answer "all fine" or name exceptions ("keep mine for 3").
   - Show the final change summary (added / kept / changed) and wait for my approval. If I want to postpone, change nothing.
   - After approval: copy my current `~/.claude/CLAUDE.md` to `~/.claude/kit-backups/<YYYY-MM-DD_HH-MM-SS>/CLAUDE.md`, then write the merged file: the kit's file as the base (keep its `Made By FALCREB` line), with the chosen changes and the `## My own rules` section at the end.
   - Run `python ~/.claude/scripts/install.py --mark-merged --lang en`, so I am not asked again until the kit's rules change.
6. If anything was installed or merged, remind me to restart Claude Code.

Finish with a short summary: what was already in place, what was installed, what happened to my CLAUDE.md, and what failed or needs me. No long logs.
