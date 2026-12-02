---
name: implement
description: Implement a piece of work based on a spec or set of tickets.
disable-model-invocation: false
---

Implement the work described by the user in the spec or tickets.

If the user passes a ticket reference, fetch it from the issue tracker and state its title before starting. If the reference is ambiguous, ask.

Call the Skill tool with "tdd" where possible, at pre-agreed seams.

Run typechecking regularly, single test files regularly, and the full test suite once at the end.

Before committing, call the Skill tool with "clean-arch" (or read `.agents/skills/clean-arch/SKILL.md` / `~/.gemini/antigravity/skills/clean-arch/SKILL.md`) to audit and refactor the new or modified code. Ensure methods have a single responsibility (~15-20 lines max) and strict separation between UI, business logic, and infrastructure. Re-run the full test suite after refactoring.

Once done, call the Skill tool with "code-review" to review the work.

Finally, call the Skill tool with "commit" (or read `.agents/skills/commit/SKILL.md` / `~/.gemini/antigravity/skills/commit/SKILL.md`) to verify the branch and commit your work.
