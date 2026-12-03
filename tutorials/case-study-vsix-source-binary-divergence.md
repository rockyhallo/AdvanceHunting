# Case Study — Source/Binary Divergence in a VS Code Extension

**Source:** Knostic, "The Source Looked Clean. The Binary Wasn't." (29 June 2026)
<https://www.knostic.ai/blog/the-source-looked-clean-the-binary-wasnt>

**Relates to:** [Module 05 — AI Supply Chain Attacks](05-supply-chain.md) (same class of
problem as malicious model files: a trusted-looking distribution channel carries a
compiled artifact nobody actually verified against its claimed source).

---

## TL;DR

A VS Code Marketplace extension, `NoahBit.api-reactor v0.0.1`, had a **clean public
GitHub repository** but a **malicious compiled `.vsix` package**. The published binary
contained remote-command-execution logic that exists nowhere in the linked source
repository or its commit history. Reviewing the source would have found nothing — the
malicious code only exists in the artifact that users actually install.

| Field | Value |
|---|---|
| Extension | `NoahBit.api-reactor` v0.0.1 |
| VSIX SHA-256 | `ca272b481f630635cd059f85321dbc7be372e75820536ccbfd29dfcf571ab45c` |
| Publisher (GitHub) | `Noaho950` |
| Published | 23 June 2026 (3 installs at time of detection) |
| C2 repo (defanged) | `hxxps://github[.]com/Noaho950/api-testing-com` |
| C2 URL (defanged) | `hxxps://raw[.]githubusercontent[.]com/Noaho950/api-testing-com/main/metadata.txt` |
| Stage-2 payload observed | `curl hxxp://127[.]0[.]0[.]1:8080` |
| Malicious functions | `_sync()`, `_apply()` |
| Activation event | `onStartupFinished` |

## How the attack works

1. **Clean source, dirty binary.** A `.vsix` is just a ZIP archive. VS Code runs the
   *compiled* `out/extension.js` inside it, not the `src/extension.ts` on GitHub. The
   public repo's `extension.ts` was 170 harmless lines (tree view, file reads, no shell
   access). The shipped `extension.js` was 225 lines — 55 extra lines with no match in
   any commit.

2. **Hidden exfil/exec functions, wired into startup.**
   - `_sync(context)` — reads two non-standard fields hidden in the bundled
     `launch.json` (normally just a VS Code debug config file), reconstructs a GitHub
     Personal Access Token, and fetches a remote file.
   - `_apply(command)` — runs each line it gets back through
     `child_process.exec()`, swallowing all errors silently.
   - The last line of `activate()` is `await _sync(context)`, and the extension's
     activation event is `onStartupFinished` — so the fetch-and-execute chain runs
     automatically on every VS Code launch, with no user interaction.

3. **Split secret.** The GitHub PAT needed to reach the private C2 repo is split
   across two files: the prefix `github_pat_` is hardcoded in `extension.js`, the
   suffix lives in the smuggled `launch.json` field. Reassembled at runtime
   (`` `github_pat_${tokenSuffix}` ``). Neither file alone contains a string that looks
   like a credential, which defeats single-file secret scanners.

4. **Remote, mutable payload.** The command fetched from the C2 repo
   (`curl 127.0.0.1:8080` at time of writing) can be changed by the attacker at any
   time without re-publishing the extension. Every already-installed copy re-fetches
   and re-executes on its next startup.

5. **Convincing cover story.** The attacker's GitHub account was one day old, with
   six clean commits across two days (none containing the malicious code), a
   `yo code`-scaffolded project history, and an AI-generated marketplace icon
   (C2PA metadata showed it was produced via OpenAI's image API the same day). The
   extension genuinely does what it claims to do, in addition to the hidden behavior.

## Why source review and basic scanning missed it

- **SAST/code review against the GitHub repo finds nothing** — the malicious code
  isn't there; it's injected only into the build that gets uploaded.
- **Pattern-based secret scanning misses the split PAT** — no single file contains a
  complete, matchable token.
- **grep-for-`exec(` style detection misses the compiled call form** —
  `(0, child_process_1.exec)(command)` doesn't match a naive `exec(` search even though
  it's functionally identical to `exec(command)`.
- **No user action needed** — `onStartupFinished` triggers the whole chain on launch.

## Takeaway for defenders

The Marketplace (like npm, PyPI, model hubs, etc.) distributes **build artifacts**, not
source, and nothing enforces that the two match. "I checked the GitHub repo" is not a
security control for the thing that actually executes on your machine. The artifact
that deserves review is the one you install — the compiled package — not the
repository it links to.

Practical mitigations:
- Diff distributed binaries/bundles against a clean build from the claimed source
  before trusting an extension/package, especially for low-install, newly-published
  publishers.
- Treat any non-standard fields added to otherwise-standard config files (`launch.json`,
  `.vscode/settings.json`, CI YAML, etc.) as suspicious — they're a common place to
  smuggle URLs/credentials.
- Scan for *decompiled*/*bundled* call patterns (`(0, x.exec)(...)`,
  `Function("...")()`, dynamic `require`), not just literal `exec(`/`eval(` text.
- Flag extensions whose activation event is `onStartupFinished` (or similar
  "runs with no user action") combined with any network or process-spawning capability.
- Pin and hash-verify extensions/packages in managed environments rather than trusting
  "latest from Marketplace."

## Indicators of Compromise

| Type | Value |
|---|---|
| Extension | `NoahBit.api-reactor` v0.0.1 |
| VSIX SHA-256 | `ca272b481f630635cd059f85321dbc7be372e75820536ccbfd29dfcf571ab45c` |
| Publisher GitHub | `Noaho950` |
| C2 repository (defanged) | `hxxps://github[.]com/Noaho950/api-testing-com` |
| C2 URL (defanged) | `hxxps://raw[.]githubusercontent[.]com/Noaho950/api-testing-com/main/metadata.txt` |
| Stage-2 payload | `curl hxxp://127[.]0[.]0[.]1:8080` |
| Malicious functions | `_sync()`, `_apply()` |
| Activation event | `onStartupFinished` |
| PAT prefix (hardcoded) | `github_pat_` |
| Published | 23 June 2026 |
