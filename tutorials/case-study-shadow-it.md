# Case Study — Shadow IT & Shadow AI: Recent Attacks, CVEs and How to Hunt Them

**Relates to:** [Module 04 — Agents & Tool Abuse](04-agent-attacks.md) ·
[Module 05 — AI Supply Chain](05-supply-chain.md)

> Research date: 4 December 2026. CVSS scores differ between NVD, vendors and CNAs;
> where they disagree, both are given. Always confirm current versions and KEV status
> against the primary advisory before acting.

---

## 1. What is Shadow IT?

**Shadow IT** is any hardware, software, cloud service, account or integration that is
used for company work **without the knowledge, approval or control of the IT/security
team**. It is not usually malicious — people adopt tools to get work done faster.
The security problem is that what the security team cannot see, it cannot patch,
monitor, configure, or revoke.

Common forms:

| Category | Examples | Why it is risky |
|---|---|---|
| Unsanctioned SaaS | Personal Dropbox, Notion, Trello, a free PDF converter | Data leaves corporate control; no SSO/MFA, no logging |
| OAuth / third-party integrations | "Sign in with Google" + "Allow all" to an AI note-taker | A long-lived token with broad scopes that survives password resets |
| **Shadow AI** | ChatGPT/AI office suites on personal accounts, browser AI extensions, MCP servers on a laptop | Prompts contain source code/PII; agents hold persistent tokens |
| Self-hosted "side projects" | Ollama, Langflow, n8n, Jupyter, Ray spun up on a cloud VM or dev box | Often internet-exposed, unauthenticated by default, never patched |
| Orphaned / unmanaged identities | Ex-employee SaaS accounts, service accounts without MFA | Credentials from infostealer logs still work |
| Unmanaged devices & dev tools | Personal laptops, unvetted IDE extensions, npm/pip packages | No EDR, no inventory |

**Shadow AI** is the fastest-growing subset. IBM's 2026 *Cost of a Data Breach* report
(as summarised by DeepStrike) puts the share of breaches involving shadow AI at 43%, up
from 20% the year before, averaging USD 5.39M per incident. These are secondary
summaries of vendor figures, so treat them as directional.

### The Shadow IT attack pattern

Almost every incident below follows the same chain:

```
 Employee adopts tool  ──►  Tool gets trust (OAuth scopes / network exposure / stored secrets)
        │                                   │
        ▼                                   ▼
 Security has no inventory      Tool or its vendor is compromised  (CVE, infostealer, token theft)
        │                                   │
        └──────────────►  Attacker inherits the trust  ──►  Data theft / pivot / extortion
```

The **MITRE ATT&CK** techniques that come up again and again:
T1190 (Exploit Public-Facing Application), T1199 (Trusted Relationship),
T1528 (Steal Application Access Token), T1550.001 (Use Alternate Authentication
Material: Application Access Token), T1078 (Valid Accounts), T1552.001 (Credentials in
Files / env vars).

---

## 2. Recent attacks

### 2.1 Vercel × Context.ai — shadow AI OAuth supply chain (April 2026)

**What happened**
- A Vercel employee signed up for Context.ai's consumer **"AI Office Suite"** (now
  deprecated) using their **corporate Google Workspace account** and granted
  **"Allow All"** permissions. Vercel had no contract with Context.ai and had never
  done a security review of it: classic shadow AI.
- Context.ai was compromised. Trend Micro links it to a Lumma Stealer infection around
  February 2026, but the exact mechanism has not been publicly confirmed.
- The attacker used the OAuth grant to take over the employee's Workspace account,
  then the employee's Vercel account, and moved into Vercel's environment.
- They enumerated and decrypted **non-"sensitive" environment variables** for a
  subset of customers. Variables marked *sensitive* were not readable. UpGuard (citing
  CSA) reports a **USD 2M extortion demand**.

**Lessons**
- One consented OAuth app = an identity. "Allow All" on a corporate account is
  equivalent to handing over the password and MFA.
- Vercel now defaults new env vars to *sensitive*. Secrets that decrypt to plaintext
  for any authorised session are only as safe as the weakest identity.

**No CVE.** This was an abuse of legitimate trust (T1199, T1528, T1550.001).

### 2.2 Salesloft Drift → Salesforce — trusted-integration token theft (Aug 2025)

**What happened** (actor tracked by Google as **UNC6395**)
- The attacker got into Salesloft's GitHub account (from March 2025), then into
  **Drift's AWS environment**, and stole **OAuth and refresh tokens** for Drift's
  Salesforce integration.
- From 8 to 18 August 2025 they used those tokens to mass-export Salesforce data from
  customer orgs. They searched the data for AWS keys, passwords and Snowflake tokens
  to pivot further.
- Salesloft revoked all Drift tokens on 20 August 2025. SOCRadar estimates **700+**
  affected organisations.
- **No Salesforce vulnerability was exploited.** The attack used only trusted
  integrations.

**Lessons:** SaaS-to-SaaS integrations are shadow IT that people forget about. Many
teams connected Drift years earlier and never reviewed its scopes again.

**No CVE.** This was a non-human identity (NHI) / token abuse attack.

### 2.3 The self-hosted shadow AI stack under fire (2025–2026)

Developers and business teams spin up AI tooling on cloud VMs and laptops without going
through IT. These tools often ship **without authentication by default**. Across 2026,
the Cloud Security Alliance tracked continuous exploitation:

- **Langflow**: VulnCheck counts **12 distinct Langflow CVEs exploited in the wild in
  2026 alone**. CVE-2026-33017 was exploited within **~20 hours** of disclosure
  (Sysdig). Researchers report tens of thousands of exposed instances. Attackers
  harvest the API keys stored in flows (OpenAI, AWS, database credentials).
- **n8n**: three critical CVEs were under active exploitation by March 2026.
  Shadowserver counted **24,700+ unpatched instances** exposed in February 2026.
- **Ollama**: CSA found **31%** of Ollama API servers it queried answered
  unauthenticated prompts. The "Bleeding Llama" bug may affect **~300,000** servers.

### 2.4 Shadow MCP servers and developer AI tooling (2025)

Developers wire Claude Desktop, Cursor and similar tools to MCP servers using `npx`
one-liners. These are local services that nobody inventories. Two critical CVEs showed
that a malicious URL or web page can lead to code execution on the developer's
workstation (see §3).

### 2.5 Background incidents worth knowing

- **Snowflake customer breaches (2024, UNC5537)**: infostealer-harvested credentials
  for Snowflake accounts **without MFA**, many created outside central IT. About 165
  organisations were affected. No CVE was involved.
- **ShadowRay (2023–2024)**: exposed Ray AI clusters attacked through
  **CVE-2023-48022** (see below). It was the first large campaign against
  self-hosted AI infrastructure.

---

## 3. CVE reference

| CVE | Product | Type | CVSS | Auth? | KEV / ITW | Fixed in |
|---|---|---|---|---|---|---|
| CVE-2026-33017 | Langflow | Code injection (CWE-94/95) → RCE | 9.8 (v3.1) / 9.3 (v4) | No | KEV, exploited in ~20 h | 1.9.0 |
| CVE-2025-3248 | Langflow | Missing auth on code validation → RCE | 9.8 | No | KEV (May 2025) | 1.3.0 |
| CVE-2025-68613 | n8n | Expression injection → RCE | 9.9 | Yes (workflow editor) | KEV (11 Mar 2026) | see advisory |
| CVE-2026-27577 | n8n | Expression sandbox escape → RCE | 9.9 (NVD) / 9.4 | Yes | Exploited ITW | 1.123.22 / 2.9.3 / 2.10.1 |
| CVE-2026-27493 | n8n | Form-node double evaluation → expression injection | 9.5 | **No** (public forms) | Exploited ITW | 1.123.22 / 2.9.3 / 2.10.1 |
| CVE-2026-7482 | Ollama | Heap out-of-bounds read → process memory leak ("Bleeding Llama") | 9.1–9.3 (varies) | No | PoC public | 0.17.1 |
| CVE-2024-37032 | Ollama | Path traversal in model pull → RCE ("Probllama") | 9.1 | No | PoC public | 0.1.34 |
| CVE-2025-6514 | mcp-remote | OS command injection via crafted server URL | 9.6 | No (victim connects) | PoC | 0.1.16 |
| CVE-2025-49596 | MCP Inspector | Missing auth on proxy → RCE via browser (CSRF/DNS-rebinding) | 9.4 / 9.8 (NVD) | No | PoC | 0.14.1 |
| CVE-2023-48022 | Ray (Anyscale) | Unauthenticated Jobs API → RCE (disputed by vendor) | 9.8 | No | ShadowRay campaign | Not patched by design: do not expose the dashboard |

### 3.1 CVE-2026-33017 — Langflow unauthenticated RCE
- **Where:** `POST /api/v1/build_public_tmp/{flow_id}/flow`. This endpoint is meant to
  run *public* flows without authentication.
- **Bug:** It also accepted an optional `data` parameter with **attacker-supplied flow
  definitions**. Flow components contain Python that Langflow executes, so any caller
  could run arbitrary code as the Langflow process.
- **Impact:** Full host takeover. The attacker can also read every credential stored
  in the instance (LLM API keys, vector DB and cloud keys).
- **Exploitation:** In the wild within ~20 h of disclosure (17 Mar 2026). It is in
  CISA KEV, and a Metasploit module exists.
- **Fix:** Upgrade to ≥ 1.9.0. Put Langflow behind SSO/VPN and rotate every secret
  stored in flows.

### 3.2 CVE-2025-3248 — Langflow `/api/v1/validate/code`
- **Bug:** The code-validation endpoint had no authentication. It parsed submitted
  Python and evaluated decorators and default arguments, which led to RCE.
- **Exploitation:** Added to CISA KEV in May 2025. It was used to deploy the Flodrix
  botnet. It was the first Langflow bug exploited in the wild and set the pattern for
  2026.
- **Fix:** Upgrade to ≥ 1.3.0.

### 3.3 CVE-2025-68613 — n8n expression injection RCE
- **Bug:** n8n workflow expressions (`{{ ... }}`) were evaluated in a context that
  could reach Node.js internals. A user who can edit workflows could escape and run
  system commands.
- **Exploitation:** CISA KEV on 11 March 2026. In shadow deployments everyone is often
  an "owner", so the authentication requirement offers little protection.
- **Fix:** Upgrade per the n8n advisory, restrict workflow-edit rights, and do not
  expose the editor to the internet.

### 3.4 CVE-2026-27577 — n8n expression sandbox escape
- **Bug:** A follow-on to CVE-2025-68613. A case missing from the expression
  compiler's AST rewriter let `process` through without being transformed, which gave
  RCE to any authenticated expression (Pillar Security).
- **Fix:** 1.123.22 / 2.9.3 / 2.10.1.

### 3.5 CVE-2026-27493 — n8n Form-node double evaluation
- **Bug:** Form nodes evaluated user-submitted form input as an expression a second
  time. Form endpoints are **public by design**, so this is **unauthenticated**
  expression injection.
- **Impact on its own:** Access to data in the expression context. **When chained
  with CVE-2026-27577, it gives unauthenticated RCE** on the n8n host.
- **Fix:** The same releases as above.

### 3.6 CVE-2026-7482 — Ollama "Bleeding Llama"
- **Bug:** A heap out-of-bounds read in the GGUF model loader. A crafted GGUF file
  sent to `/api/create` makes the server read past a buffer and leak **process
  memory**. That memory can include other users' prompts and responses, and any
  secrets in memory.
- **Why shadow IT matters:** Ollama has **no authentication by default**. It binds to
  localhost, but users set `OLLAMA_HOST=0.0.0.0` to share it, and an estimated
  300,000 servers are reachable.
- **Fix:** Upgrade to ≥ 0.17.1. Put it behind an authenticating reverse proxy.

### 3.7 CVE-2024-37032 — Ollama "Probllama"
- **Bug:** `/api/pull` did not validate the model digest format. A malicious registry
  could supply a digest containing `../`, which led to arbitrary file write and then
  RCE (Wiz).
- **Fix:** Upgrade to ≥ 0.1.34.

### 3.8 CVE-2025-6514 — mcp-remote OS command injection
- **What it is:** `mcp-remote` lets local MCP clients (Claude Desktop, Cursor, etc.)
  talk to remote MCP servers. Versions 0.0.5–0.1.15 are affected.
- **Bug:** A malicious MCP server returns a crafted OAuth `authorization_endpoint`
  URL. mcp-remote passes it to the OS "open URL" routine without sanitising it, which
  gives **command execution on the developer's machine** (JFrog).
- **Fix:** Upgrade to ≥ 0.1.16. Connect only to trusted MCP servers over HTTPS.

### 3.9 CVE-2025-49596 — MCP Inspector RCE
- **What it is:** A developer debugging tool for MCP servers that runs a local proxy.
- **Bug:** Versions below 0.14.1 had no authentication between the Inspector client
  and proxy. Any web page the developer visits can send requests to the local proxy
  (through `0.0.0.0` handling or DNS rebinding) and spawn stdio MCP commands, which
  gives RCE from a browser visit (Tenable / Oligo).
- **Fix:** Upgrade to ≥ 0.14.1. It now uses a session token and binds to localhost.

### 3.10 CVE-2023-48022 — Ray Jobs API (ShadowRay)
- **Bug:** Ray's dashboard/Jobs API (port 8265) has no authentication and accepts
  arbitrary job submissions, which means arbitrary code. Anyscale disputes the CVE
  because Ray is "meant to run in a trusted network".
- **Exploitation:** In the ShadowRay campaign (Oligo, 2024; it returned as ShadowRay
  2.0 in 2025), attackers stole cloud credentials, model weights and
  OpenAI/HuggingFace tokens and ran cryptominers.
- **Fix:** Never expose Ray to the internet. Use network isolation and an
  authenticating proxy.

---

## 4. Hunt side — finding Shadow IT before attackers do

The queries are written in **KQL for Microsoft Defender XDR Advanced Hunting /
Sentinel**. Adapt the table names to your SIEM.

### 4.1 Discover shadow AI services listening on endpoints

```kql
// Processes from self-hosted AI/automation tools listening on the network
let ShadowAIPorts = dynamic([11434, 7860, 7861, 8265, 5678, 6274, 6277, 8888]);
// 11434 Ollama | 7860 Langflow/Gradio | 8265 Ray dashboard | 5678 n8n | 6274/6277 MCP Inspector | 8888 Jupyter
DeviceNetworkEvents
| where Timestamp > ago(7d)
| where ActionType == "ListeningConnectionCreated"
| where LocalPort in (ShadowAIPorts)
| summarize Ports = make_set(LocalPort), Procs = make_set(InitiatingProcessFileName),
            FirstSeen = min(Timestamp) by DeviceName, LocalIP
| order by FirstSeen desc
```

Pay most attention to listeners bound to `0.0.0.0` on servers that are internet-facing.
Cross-check with external attack-surface scans (Shodan/Censys queries for
`port:11434`, Langflow `/api/v1/version`, n8n `/rest/settings`).

### 4.2 Exploitation of Langflow / n8n: shell spawned by the web process

```kql
DeviceProcessEvents
| where Timestamp > ago(14d)
| where InitiatingProcessCommandLine has_any ("langflow", "n8n", "uvicorn", "ollama", "ray")
| where FileName in~ ("sh", "bash", "dash", "curl", "wget", "python", "python3", "nc", "base64", "cmd.exe", "powershell.exe")
| project Timestamp, DeviceName, InitiatingProcessCommandLine, FileName, ProcessCommandLine, AccountName
```

Web-log indicators (WAF / reverse proxy):
- `POST /api/v1/build_public_tmp/*/flow` with a request body containing `data` and
  Python (`import`, `os.system`, `subprocess`): CVE-2026-33017.
- `POST /api/v1/validate/code` from external IPs: CVE-2025-3248.
- Form-submission bodies to n8n `/form/*` containing `{{` or `$(`: CVE-2026-27493.
- `POST /api/create` to Ollama from non-local sources with an unexpected GGUF upload:
  CVE-2026-7482.

### 4.3 Risky OAuth grants to AI / third-party apps (Vercel-style)

```kql
// New OAuth consents with broad scopes (Entra ID / M365)
CloudAppEvents
| where Timestamp > ago(30d)
| where ActionType in ("Consent to application.", "Add delegated permission grant.")
| extend Scopes = tostring(RawEventData.ModifiedProperties)
| where Scopes has_any ("Mail.ReadWrite", "Files.ReadWrite.All", "offline_access", "Directory.ReadWrite", "full_access_as_user")
| project Timestamp, AccountDisplayName, Application, Scopes, IPAddress
```

For **Google Workspace**: Admin console → Security → API controls → *App access
control*. Export the OAuth token audit log (`token` events in the Reports API), filter
for scopes such as `https://mail.google.com/` and `drive`, and look for apps with few
users and unverified publishers.

### 4.4 Token replay from a compromised integration (Drift-style)

```kql
// Bulk data access by a connected app from unusual infrastructure
CloudAppEvents
| where Timestamp > ago(30d)
| where Application has "Salesforce"
| where ActionType has_any ("Query", "Export", "BulkApi")
| summarize Ops = count(), IPs = make_set(IPAddress), UAs = make_set(UserAgent)
          by AccountObjectId, bin(Timestamp, 1h)
| where Ops > 500   // tune to your baseline
```

UNC6395 indicators to look for: Salesforce `EventLogFile` entries showing
`python-requests`, `Salesforce-Multi-Org-Fetcher/1.0` or `Salesforce-CLI` user agents
from Tor/AWS/DigitalOcean egress; SOQL queries for `Case`, `User`, `Account` and
`Opportunity` followed by `DELETE` of query jobs (anti-forensics).

### 4.5 Shadow MCP servers on developer workstations

```kql
DeviceProcessEvents
| where Timestamp > ago(30d)
| where ProcessCommandLine has_any ("mcp-remote", "@modelcontextprotocol/inspector", "mcp-server-")
| summarize Devices = dcount(DeviceName), Examples = make_set(ProcessCommandLine, 5) by FileName
```

Then check versions: anything below `mcp-remote@0.1.16` or
`@modelcontextprotocol/inspector@0.14.1` is vulnerable. Also inventory
`claude_desktop_config.json`, `.cursor/mcp.json` and `.vscode/mcp.json` files through
your EDR file inventory.

### 4.6 Shadow SaaS / AI usage from network logs

```kql
// Uploads to GenAI / file-sharing domains not on the sanctioned list
let Sanctioned = dynamic(["copilot.microsoft.com", "yourcompany.sharepoint.com"]);
DeviceNetworkEvents
| where Timestamp > ago(7d)
| where RemoteUrl has_any ("openai.com", "chatgpt.com", "claude.ai", "gemini.google.com",
                           "deepseek.com", "perplexity.ai", "context.ai", "wetransfer.com", "mega.nz")
| where not(RemoteUrl has_any (Sanctioned))
| summarize Devices = dcount(DeviceName), Users = make_set(InitiatingProcessAccountName, 20) by RemoteUrl
| order by Devices desc
```

Defender for Cloud Apps' *Cloud Discovery* (or Netskope/Zscaler) gives you the same
data with app-risk scores. Use it to sanction, monitor or block apps.

---

## 5. Defensive playbook (prioritised)

1. **Inventory first.** Combine CASB/SSE discovery, OAuth grant exports, EDR listening
   ports, and external ASM scans. You cannot govern what you have not found.
2. **Lock down OAuth consent.** Require admin consent for high-risk scopes and
   unverified publishers. Review grants quarterly and revoke apps that have gone
   unused for 90 days.
3. **Provide a sanctioned alternative.** Give people an approved AI tool with an
   enterprise data agreement. Blocking without an alternative drives usage further
   into the shadows.
4. **Never internet-expose AI infrastructure.** Put Ollama, Langflow, n8n, Ray and
   Jupyter behind SSO/VPN, and subscribe to their security advisories. Treat them as
   production systems.
5. **Patch to the fixed versions** in the table in §3, and check CISA KEV weekly.
6. **Secrets hygiene.** Mark secrets as *sensitive* or *secret* in platforms such as
   Vercel, rotate keys stored in AI flows after any exposure, and prefer short-lived
   tokens.
7. **Identity basics.** Enforce MFA and SSO everywhere (Snowflake lesson). Run
   offboarding that also covers SaaS and OAuth grants. Monitor for infostealer
   credentials.
8. **Developer AI tooling policy.** Keep an allowlist of MCP servers and IDE extensions,
   pin versions, and scan config files.

---

## 6. References

**Shadow IT / Shadow AI context**
- Cloud Security Alliance — Shadow AI Apps (May 2026): <https://labs.cloudsecurityalliance.org/research/csa-research-note-shadow-ai-apps-enterprise-20260530/>
- SecurityWeek — The Shadow AI Problem: <https://www.securityweek.com/the-shadow-ai-problem-how-saas-apps-are-quietly-enabling-massive-breaches/>
- The Hacker News — Think your IdP or CASB covers shadow IT?: <https://thehackernews.com/2025/06/think-your-idp-or-casb-covers-shadow-it.html>
- UpGuard — 10 Shadow AI leaks in plain sight: <https://www.upguard.com/blog/10-shadow-ai-leaks-in-plain-sight>
- DeepStrike — Shadow IT statistics: <https://deepstrike.io/blog/shadow-it-statistics>
- Torii — Shadow IT risk in 2026: <https://www.toriihq.com/articles/shadow-it-risk-level>
- Fidelis — Shadow IT risks, examples and detection: <https://fidelissecurity.com/cybersecurity-101/cloud-security/shadow-it-risks-examples-and-detection/>

**Vercel / Context.ai (2026)**
- Vercel bulletin: <https://www.vercel.com/kb/bulletin/vercel-april-2026-security-incident>
- Trend Micro analysis: <https://www.trendmicro.com/en_us/research/26/d/vercel-breach-oauth-supply-chain.html>
- The Hacker News: <https://thehackernews.com/2026/04/vercel-breach-tied-to-context-ai-hack.html>
- VentureBeat — the OAuth gap: <https://venturebeat.com/security/vercel-breach-exposes-the-oauth-gap-most-security-teams-cannot-detect-scope-or-contain>
- InfoWorld: <https://www.infoworld.com/article/4160856/hackers-exploit-vercels-trust-in-ai-integration-2.html>
- Security Affairs — Anatomy of a shadow AI supply-chain breach: <https://securityaffairs.com/?p=194709>

**Salesloft Drift (2025)**
- BleepingComputer: <https://www.bleepingcomputer.com/news/security/salesloft-breached-to-steal-oauth-tokens-for-salesforce-data-theft-attacks>
- TechCrunch — linked to March GitHub hack: <https://techcrunch.com/2025/09/08/salesloft-says-drift-customer-data-thefts-linked-to-march-github-account-hack/>
- Arctic Wolf bulletin: <https://arcticwolf.com/resources/blog/widespread-salesforce-data-theft-via-compromised-salesloft-drift-oauth-tokens/>
- Security Affairs — UNC6395: <https://securityaffairs.com/181632/hacking/unc6395-targets-salesloft-in-drift-oauth-token-theft-campaign.html>
- CSA — Unpacking the Salesloft incident: <https://cloudsecurityalliance.org/articles/unpacking-the-salesloft-incident>
- SOCRadar: <https://socradar.io/blog/salesloft-drift-breach-everything-you-need-to-know/>

**Self-hosted AI exploitation**
- CSA — Exposed AI infrastructure (May 2026): <https://labs.cloudsecurityalliance.org/research/csa-research-note-exposed-ai-infrastructure-selfhosted-secur/>
- CSA — Langflow CVE-2026-33017: <https://labs.cloudsecurityalliance.org/research/csa-research-note-langflow-cve-2026-33017-ai-platform-rce-20/>
- CSA — Two attackers, two playbooks: Langflow under siege: <https://labs.cloudsecurityalliance.org/research/csa-research-note-langflow-ai-stack-exploitation-20260908-cs/>
- CSA — Agentic AI framework CVEs under active exploitation: <https://labs.cloudsecurityalliance.org/research/csa-research-note-agentic-framework-cves-20260328-csa-styled/>
- CSA — n8n under active exploitation: <https://labs.cloudsecurityalliance.org/research/csa-research-note-n8n-rce-ai-pipeline-attack-surface-2026031/>
- Dark Reading — Critical Langflow flaw exploited: <https://darkreading.com/vulnerabilities-threats/critical-langflow-flaw-exploited-attacks-rise>
- The Stack — Langflow instances exploited again: <https://www.thestack.technology/langflow-instances-are-getting-exploited-again/>
- Expel — AI CVE exploitation: headlines vs reality: <https://expel.com/blog/the-ai-cve-exploitation-evidence-story-headlines-are-scarier-than-reality/>

**CVE records**
- CVE-2026-33017: <https://nvd.nist.gov/vuln/detail/CVE-2026-33017> · <https://osv.dev/vulnerability/GHSA-vwmf-pq79-vjvx> · <https://www.rapid7.com/db/vulnerabilities/cve-2026-33017/>
- CVE-2025-3248: <https://nvd.nist.gov/vuln/detail/CVE-2025-3248>
- CVE-2025-68613: <https://nvd.nist.gov/vuln/detail/CVE-2025-68613> · <https://www.tenable.com/cve/CVE-2025-68613>
- CVE-2026-27577: <https://nvd.nist.gov/vuln/detail/CVE-2026-27577> · <https://advisories.gitlab.com/npm/n8n/CVE-2026-27577/>
- CVE-2026-27493: <https://nvd.nist.gov/vuln/detail/CVE-2026-27493>
- The Hacker News — Critical n8n flaws: <https://thehackernews.com/2026/03/critical-n8n-flaws-allow-remote-code.html>
- CVE-2026-7482: <https://nvd.nist.gov/vuln/detail/CVE-2026-7482> · <https://threatprotect.qualys.com/2026/05/11/ollama-heap-out-of-bounds-read-vulnerability-leads-to-remote-process-memory-leak-cve-2026-7482/> · <https://thehackernews.com/2026/05/ollama-out-of-bounds-read-vulnerability.html>
- CVE-2024-37032: <https://nvd.nist.gov/vuln/detail/CVE-2024-37032>
- CVE-2025-6514: <https://nvd.nist.gov/vuln/detail/CVE-2025-6514> · <https://jfrog.com/blog/2025-6514-critical-mcp-remote-rce-vulnerability/>
- CVE-2025-49596: <https://nvd.nist.gov/vuln/detail/CVE-2025-49596> · <https://www.tenable.com/blog/how-tenable-research-discovered-a-critical-remote-code-execution-vulnerability-on-anthropic>
- CVE-2023-48022: <https://nvd.nist.gov/vuln/detail/CVE-2023-48022>
- CISA Known Exploited Vulnerabilities: <https://www.cisa.gov/known-exploited-vulnerabilities-catalog>

**Frameworks**
- MITRE ATT&CK T1199 Trusted Relationship: <https://attack.mitre.org/techniques/T1199/>
- MITRE ATT&CK T1528 Steal Application Access Token: <https://attack.mitre.org/techniques/T1528/>
- MITRE ATLAS: <https://atlas.mitre.org>

---

## 7. Staying notified

`tools/shadowit_watch.py` runs every 6 hours through
`.github/workflows/shadowit-watch.yml`. It checks the **CISA KEV catalog**, the
**NVD CVE API** and security **news RSS feeds** (The Hacker News, BleepingComputer,
SecurityWeek, Dark Reading) for the products and themes in this case study. For each
new hit, it opens a GitHub issue labelled `shadow-it-watch`.

- To get email or mobile alerts, go to the repository page and choose **Watch → Custom → Issues**.
- To track more products, add keywords to `PRODUCT_KEYWORDS` / `NEWS_THEMES`.
- Optional: add an `NVD_API_KEY` repository secret to get a higher NVD rate limit.
- To test locally: `python tools/shadowit_watch.py --dry-run --days 7`
