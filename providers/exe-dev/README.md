# exe.dev provider adapter

Status on 2026-11-11: **preferred governed Linux shell candidate**. Live plan/trial/billing state is not inferred from historical trial timing and must be reprobed through an authorized current account surface when it matters. Existing VM `theseus-exe-shell-probe` has been the verified working target; always use `list_vms` before action rather than treating that name as permanent authority.

For workload credentials, see [scoped workload credential enrollment](workload-credential-enrollment.md): provider-supported enrollment, preservation and independent acceptance. For Azure Container Apps Jobs, use the [read-only inventory and synthetic regression model](azure-job-config.md). The [scoped Neon-to-Azure Job bridge](neon-azure-job-bridge.md) and the separate [index-source bearer pairing](index-source-bearer-pair.md) is a separate operator-gated enrollment path, not a generic secret copier.

## Current infrastructure

Observed current state on `theseus-exe-shell-probe`:

- **GitHub:** native `gh` OAuth is stored in GNOME Secret Service, not inline in `~/.config/gh/hosts.yml`. A real reboot verified automatic headless keyring unlock, `gh api`, private HTTPS Git and ordinary `git ls-remote`.
- **Neon:** exe.dev catalog integration `neon` is attached to the VM and injects the Neon management credential at `https://neon.int.exe.xyz`; no Neon API key is stored in the guest. On 2026-11-07 the management API returned HTTP 200, the connection-URI endpoint returned a PostgreSQL URI without printing it, installed `/bin/psql` connected successfully, and `psql -f` executed a read-only SQL file. Database authority still comes from the selected Postgres role; this capability does **not** authorize exposing Session Search corpus rows. See [Neon SQL via provider proxy](#neon-sql-via-provider-proxy-2026-11-07) and [cloud-shell issue #10](https://github.com/TeaShaman-cyber/theseus-cloud-shell/issues/10).
- **Cloudflare (2026-11-20):** exe.dev's `cloudflare` integration is configured and attached to the currently verified VM. Guest Reflection listed its attachment and the credential-injecting proxy returned HTTP 200 from a read-only `GET https://cloudflare.int.exe.xyz/client/v4/accounts`. The independent native ChatGPT Cloudflare connector also successfully listed accounts. These are separate credential and authority surfaces; neither proves the other's mutation permissions. See [Cloudflare via exe.dev proxy](#cloudflare-via-exedev-proxy-2026-11-20).
- **LLM/provider integrations (2026-11-21):** the primary VM currently exposes attached OpenRouter, BotHub, Groq, and NVIDIA NIM routes through exe.dev integrations. The NVIDIA integration is currently named `nvidi-nim` (configured name), targets `https://integrate.api.nvidia.com/` with provider-side Bearer injection, and a guest read-only `GET https://nvidi-nim.int.exe.xyz/v1/models` returned HTTP 200 with 33 model IDs. Presence of the other provider integrations is attachment evidence only unless a target probe is recorded separately. See [LLM/provider integrations](#llmprovider-integrations-2026-11-21) and [cloud-shell issue #22](https://github.com/TeaShaman-cyber/theseus-cloud-shell/issues/22).
- **Turso Platform API + libSQL data plane:** exe.dev integration `turso` is attached and keeps the Platform API credential provider-side. The 2026-11-22 Repository Search work verified short-lived DB-token minting, SQLite upload, SQL-over-HTTP readback, and FTS5/`unicode61` queries without persisting a Turso platform credential in the guest. Native ChatGPT Turso MCP is a separate credential/authority surface. See [the Turso route](#turso-platform-api-and-libsql-data-plane-via-exedev) and [cloud-shell issue #30](https://github.com/TeaShaman-cyber/theseus-cloud-shell/issues/30).
- **Supabase (2026-11-28):** native catalog API integration `supabase` is attached to the governed VM for the isolated Observatory project. Provider-side server credential, REST CRUD and analytical RPC verified; native Supabase MCP independently provides SQL and migrations. See [Supabase REST and MCP](#supabase-rest-and-mcp-2026-11-28).
- **Vercel (2026-12-02):** native catalog integration `vercel` is attached; provider-held token, user and four team project identities verified through `https://vercel.int.exe.xyz`. Existing keyring-backed CLI and independent ChatGPT MCP remain available. See [Vercel API proxy](#vercel-api-proxy-via-exedev-2026-12-02).
- **Layerbase (2026-12-04):** provider-held HTTP proxy `layerbase` attached to the governed VM; authenticated account and inventory readback, Free quota and DuckDB PGWire TLS verified. See [Layerbase control plane](#layerbase-control-plane-2026-12-04).
- **Phonix and Mat3ra (2026-12-07):** owner-enrolled scientific HTTP proxies; Phonix archive download and checksums verified, Mat3ra MCP read-only discovery verified. See [scientific integrations](#scientific-data-and-compute-integrations-2026-12-07).
- **AiiDAlab (2026-12-07):** owner-enrolled HTTP proxy; personal JupyterHub authorization, server readiness, kernel inventory and contents readback verified. See [AiiDAlab API](#aiidalab-personal-jupyterhub-api-2026-12-07).
- **Zenodo:** native provider-held HTTP proxy `zenodo` is attached to the governed VM; authenticated draft list, creation and manuscript file upload/readback verified. See [Zenodo via exe.dev](#zenodo-via-exedev-http-proxy-2026-11-27).
- **Azure control plane:** official Azure CLI 2.92.0 is installed from the Microsoft Ubuntu repository. Dedicated service principal `theseus-exe-operator` (`appId 9d03ca4c-53e1-4b57-9acf-728d4985457d`) has Azure RBAC `Owner` at subscription scope `/subscriptions/d760fa4b-978b-4b6d-a62e-93b55bc36746`. This is the explicitly authorized full Azure operator identity for the cloud shell; the narrower existing Translator workload identity remains unchanged.
- **Azure certificate/keyring:** the service-principal private key was generated on this exe.dev VM and never transferred to the laptop or chat. The combined private-key + public-certificate PEM is stored in GNOME Secret Service under `app=theseus, credential=azure-exe-operator`; only the public certificate was uploaded through the already authenticated Windows Azure CLI. Certificate SHA-256 fingerprint is `A8:61:CD:48:39:6A:AF:89:63:D1:E6:15:9A:81:87:F7:DA:F1:2D:D0:AC:96:E4:A6:56:B3:28:5E:DD:FC:AE:86`, expiring 2028-11-06 UTC.
- **Azure runtime wrapper:** versioned source `providers/exe-dev/az-owner` is projected as `/home/exedev/.local/bin/az-owner`. Every invocation retrieves the PEM from Secret Service, materializes it only below `/run/user/1000`, creates a temporary `AZURE_CONFIG_DIR` on the same tmpfs, performs certificate-based service-principal login for the fixed tenant/subscription, runs the requested `az` command, then removes the temporary PEM and Azure CLI cache. Persistent `~/.azure` is absent after accepted runs.
- **Azure acceptance:** independent Windows-side readback verified `ServicePrincipal / Owner` at subscription scope. On exe.dev, `az-owner account show` reports the intended enabled subscription/tenant with `user.type=servicePrincipal`, `az-owner resource list` returns the current inventory, and `az-owner role assignment list` reads back `Owner`. After a real VM reboot the GNOME keyring remained unlocked and all checks passed again with `~/.azure` absent and zero `theseus-azure-owner-*` tmpfs leftovers.
- **Google Cloud control plane (2026-12-02):** Google Cloud is a connected cloud platform, alongside Azure. Native Google Cloud SDK 592.0.0 with the governed `gcloud-keyring` launcher provides authenticated CLI and REST access. Project discovery and billing inventory are VERIFIED; service-specific permissions and mutations remain UNKNOWN. See [Google Cloud control plane](#google-cloud-control-plane-2026-12-02) and [cloud-shell issue #72](https://github.com/TeaShaman-cyber/theseus-cloud-shell/issues/72).
- **Google Drive corpus transport:** The same Google Cloud SDK and user OAuth also support Drive. User OAuth was granted with `gcloud auth login --enable-gdrive-access`. The one-time login staging directory lived under `/run/user/1000` on tmpfs. The resulting Google credential was moved into the existing GNOME Secret Service login keyring.
- **Keyring-backed gcloud:** canonical runtime helper `/home/exedev/.local/bin/gcloud-keyring` reconstructs the credential-bearing gcloud state only in a temporary directory under `/run/user/1000`, invokes `gcloud` with the explicit stored account, then removes that temporary directory. The security invariant is **no persistent credential/token material in the default gcloud state**; plain diagnostic calls may create empty SQLite schema files under `~/.config/gcloud`. ADC remains absent. Do not use literal file nonexistence as the auth canary.
- **Drive acceptance:** direct Google Drive API `drive/v3/about` returned HTTP 200 before and after a real VM reboot. Fresh 2026-11-11 readback again confirmed the absolute-path `gcloud-keyring` helper can mint an access token and Drive `/about` returns HTTP 200 without exposing the token. Nested `bash -lc` was observed to reset PATH and hide `~/.local/bin`; use the governed helper path or verify the effective inner-shell PATH. Read-only inspection of default `credentials.db` / `access_tokens.db` found zero credential/token rows; empty schema files are not credential drift.
- **Grafana Cloud observability:** official Grafana `gcx` 1.7.1 is installed at `/home/exedev/.local/share/theseus/gcx/bin/gcx` and projected as `/home/exedev/.local/bin/gcx`. The archive and extracted binary were checked against the same pinned SHA-256 values already versioned in `TeaShaman-cyber/marcopolo-cookbook` issue #133 / `grafana/gcx.sh`.
- **Grafana OAuth/keyring:** context `tealaphid71` uses browser OAuth with `GCX_KEYCHAIN=on`. `~/.config/gcx/config.yaml` is mode 0600; read-only inspection found the OAuth field names but no obvious inline token/refresh-token values. Authentication depends on the same GNOME Secret Service login keyring rather than the MarcoPolo-era `GCX_KEYCHAIN=off` plaintext fallback.
- **Grafana acceptance:** `gcx config check` is online, `gcx dashboards get session-search-candidate` succeeds, and a real Tempo TraceQL metrics query against `grafanacloud-traces` returned nonzero Session Search series. After a real reboot, the keyring remained unlocked and all three checks passed again without re-login.
- **Observability authority boundary:** Grafana Cloud is the shared observability runtime and `gcx` on exe.dev is an operator/readback executor. The canonical Session Search telemetry contract and dashboard-as-code remain owned by `TeaShaman-cyber/theseus-session-search-lab` issue #109; installing `gcx` here does not transfer configuration ownership or authorize Grafana writes.
- **Arcade Cloud operator route:** native exe.dev HTTP Proxy integration `arcade-api` targets `https://api.arcade.dev` and stores/injects the Arcade project `Authorization: Bearer` credential provider-side. The real project key is not stored in GNOME Keyring, shell environment, helper source, or VM filesystem.
- **Arcade SDK runtime:** isolated venv `/home/exedev/.local/share/theseus/arcade-sdk` pins `arcadepy==1.8.0`, matching the previously verified Windows fallback. Versioned helper source is `providers/exe-dev/arcade_proxy.py`; runtime projection is `/home/exedev/.local/lib/theseus/arcade_proxy.py` with launcher `/home/exedev/.local/bin/arcade-proxy-python`. `arcadepy` requires a non-empty client `api_key`, so the helper uses the explicit one-character non-secret placeholder `"x"` while exe.dev injects the real Authorization header at the proxy edge.
- **Arcade acceptance:** direct guest GET through `https://arcade-api.int.exe.xyz/v1/workers/theseus-session-search` returned HTTP 200, and `arcadepy` `workers.get("theseus-session-search")` returned the expected project-bound MCP worker. The provider `integrations test arcade-api` command returned HTTP 422 and is **not** counted as success; real target readback is the acceptance signal. After a real VM reboot the proxy still returned HTTP 200 and the pinned SDK/helper readback passed without re-entering the project key.
- **Arcade authority boundary:** this route restores an operator/control-plane capability that previously needed the user laptop. It does not authorize arbitrary Arcade mutation, does not replace the App-backed Session Search consumer gateway, and does not transfer Session Search configuration authority into the cloud-shell repository.
- **Routing invariant:** Drive corpus transport is direct `exe.dev VM -> keyring-backed gcloud -> Google Drive API`. Arcade/MCP is **not** in this Drive path. Session Search consumer/serving authority remains a separate surface.
- **Known boundary:** the headless keyring unlock uses host-encrypted `systemd-creds` material. Root on this VM can decrypt it; no TPM-backed guarantee is claimed. Reboot persistence is VERIFIED on this host, while pause/cold-resume, VM migration and recovery on a replacement host remain UNKNOWN.

The detailed acceptance trail, including the initial Google helper bug and the later Grafana/gcx reboot acceptance, is recorded in [Theseus Research #112](https://github.com/TeaShaman-cyber/theseus-research/issues/112). Session Search observability design, telemetry privacy, dashboard ownership and TraceQL semantics remain tracked in [Session Search #109](https://github.com/TeaShaman-cyber/theseus-session-search-lab/issues/109).

## Google Cloud control plane (2026-12-02)

**Provider status: CONNECTED / VERIFIED for control-plane discovery.** Google Cloud is a platform-level operator integration from the existing exe.dev VM, not merely a Google Drive transport. No additional MCP server or credential enrollment is needed for the verified route.

| Capability | Observed state |
| --- | --- |
| Native Google Cloud CLI | SDK 592.0.0; authenticated project listing VERIFIED |
| Resource Manager REST API v3 | Authenticated project search HTTP 200; identical four active projects |
| Cloud Billing read access | One open and one closed billing account; billing enabled for one of four projects |
| Google Drive API | Separately VERIFIED; existing corpus transport remains unchanged |
| Individual services, IAM mutation permissions, resource creation | UNKNOWN until scoped probes |
| Current card status, spend, credits and free-tier eligibility | UNKNOWN |

**Operator route:** ChatGPT → exe.dev MCP → governed VM → `/home/exedev/.local/bin/gcloud-keyring` → Google Cloud CLI or authenticated REST API. Use this launcher rather than a new persistent raw `gcloud` login. Its temporary credential state remains on tmpfs; secrets are never printed or committed. Default credential and access-token databases each contained zero rows; ADC was absent at acceptance.

**Read-only discovery:**

```sh
/home/exedev/.local/bin/gcloud-keyring projects list
/home/exedev/.local/bin/gcloud-keyring billing accounts list
/home/exedev/.local/bin/gcloud-keyring billing projects describe PROJECT_ID
```

For REST requests, use the launcher's short-lived access token only in process memory or through stdin; never echo it, put it in command arguments, or persist it in logs. The verified REST endpoint was `https://cloudresourcemanager.googleapis.com/v3/projects:search`.

This is a user OAuth identity, not proof of an Azure-equivalent Owner role. Select the intended project explicitly and verify applicable IAM, enabled services, cost and permission before consequential operations. No resources, IAM grants, API enablement, billing changes or new credentials were made during acceptance.

Evidence: [cloud-shell issue #72](https://github.com/TeaShaman-cyber/theseus-cloud-shell/issues/72). The dated observations are not a guarantee of current service availability, billing or token validity. The earlier Drive acceptance and keyring lifecycle constraints above remain applicable.

## Zenodo via exe.dev HTTP proxy (2026-11-27)

The governed VM has an attached native HTTP proxy named `zenodo` targeting `https://zenodo.org/`, with provider-side Bearer injection. Routine unpublished draft operations use `https://zenodo.int.exe.xyz/api/` directly, independent of ChatGPT VZ tool discovery. The existing Vercel adapter remains unchanged.

Read-only acceptance probe:

```sh
curl -fsS https://reflection.int.exe.xyz/integrations |
  jq -e '[.integrations[].name] | index("zenodo") != null'
curl -fsS -H 'Accept: application/vnd.inveniordm.v1+json'   'https://zenodo.int.exe.xyz/api/user/records?size=20' |
  jq '{total:.hits.total,records:[.hits.hits[]|{id,status,is_published}]}'
```

Use current InvenioRDM draft endpoints: POST /api/records creates a draft; GET /api/records/{id}/draft independently verifies it; draft files use initialization, content PUT, commit POST and content readback. Search/list indexing may lag creation; never retry a creation before checking its postcondition. Preserve Git as manuscript authority and Zenodo as its archive projection. Publication, destructive changes and new credential authority remain separate explicit approval boundaries.

Verified in [cloud-shell #39](https://github.com/TeaShaman-cyber/theseus-cloud-shell/issues/39): credential provisioned through owner-approved Desktop Commander Review Panel and native exe.dev stdin, no raw token in guest or Git; attached integration, existing draft reads, new unpublished preprint draft and byte-identical manuscript file readback. See [research #141](https://github.com/TeaShaman-cyber/theseus-research/issues/141) for manuscript-specific evidence. The reused credential's full scopes were not re-inventoried; no publication capability was exercised. Reboot/migration persistence not independently tested for this integration.

## Cloudflare via exe.dev proxy (2026-11-20)

**Verified guest route:** `ChatGPT -> exe.dev MCP run_vm_command -> selected running VM -> https://cloudflare.int.exe.xyz/client/v4/... -> Cloudflare API`. Reflection showed `cloudflare` attached to the VM; the provider-native integration inventory confirmed it configured. A guest read-only `GET /client/v4/accounts` returned HTTP 200. No credentials, account identifiers, or full API response bodies were printed.

**Independent ChatGPT route:** the native Cloudflare connector successfully ran `GET /accounts` with `success=true` and one account in the result. This is a separate session, credential, and permission boundary. It does not establish that the native connector's grant is usable from exe.dev, or vice versa.

**Minimal read-only reprobe** (after fresh `list_vms`):

```bash
set -euo pipefail
curl -fsS --max-time 12 https://reflection.int.exe.xyz/integrations |
  jq -e '[.integrations[]?.name] | index("cloudflare") != null' >/dev/null
status="$(curl -sS --max-time 15 -o /dev/null -w '%{http_code}' \
  https://cloudflare.int.exe.xyz/client/v4/accounts)"
test "$status" = 200
printf 'cloudflare_attachment=present cloudflare_accounts_http=%s\n' "$status"
```

**Authority and limits:** HTTP 200 proves only access to this read-only endpoint at observation time, not Workers, DNS, R2, account-wide administration or write permissions. Before mutation, establish the exact resource, permitted operation and API schema; verify the resulting Cloudflare state independently. Keep provider-held credentials outside guest environment, Git and logs; do not duplicate credentials between native Cloudflare and exe.dev. Reprobe integration attachment after VM replacement, restart or provider changes.

**Observed disposition (2026-11-20):** `VM_RUNNING=VERIFIED`; `CLOUDFLARE_CONFIGURED=VERIFIED`; `CLOUDFLARE_ATTACHED=VERIFIED`; `GUEST_PROXY_ACCOUNTS_HTTP_200=VERIFIED`; `NATIVE_CHATGPT_ACCOUNT_LIST=VERIFIED_INDEPENDENT`; `MUTATION_SCOPES=UNKNOWN_NOT_TESTED`; `PERSISTENCE_AFTER_VM_REPLACEMENT=UNKNOWN_NOT_TESTED`.


### Account-owned workload tokens for GitHub Actions (2026-11-28)

The existing Cloudflare proxy also successfully provisioned a dedicated
Radar Read account token, verified its exact policy and direct API access,
and transferred the value to GitHub Actions Secrets via native gh stdin.
See [Cloudflare account token recipe](cloudflare-account-token-recipe.md)
for the reusable procedure, credential lifecycle and failure boundaries.
This is a later, narrower mutation receipt, not proof of arbitrary
Cloudflare administration or a change to the historical 2026-11-20 receipt.

## LLM/provider integrations (2026-11-21)

The primary governed VM `theseus-exe-shell-probe` currently reports these provider-facing integrations through Reflection: `openrouter`, `bothub-api`, `groq`, `nvidi-nim`, and `nous`. They are swappable inference routes; none is the architectural authority for Mastra or the dreaming worker.

**NVIDIA NIM verified route:** `ChatGPT -> exe.dev MCP -> theseus-exe-shell-probe -> https://nvidi-nim.int.exe.xyz/v1/... -> https://integrate.api.nvidia.com/v1/...`. The exe.dev HTTP proxy target is the host root `https://integrate.api.nvidia.com/`; request paths such as `/v1/models` are appended by the proxy. The integration stores/injects the Bearer credential provider-side. The current configured integration name is intentionally documented exactly as observed: `nvidi-nim`.

A read-only guest probe of `/v1/models` returned HTTP 200 and 33 model IDs. This proves the attached credential can reach NVIDIA model discovery at the observation time; it does not prove arbitrary inference models, quota, spend, retention terms, or future availability. No inference request was made for this acceptance check.

**Nous Research verified route (2026-11-22):** `ChatGPT -> exe.dev MCP -> theseus-exe-shell-probe -> https://nous.int.exe.xyz/v1/... -> https://inference-api.nousresearch.com/v1/...`. The `nous` HTTP proxy integration stores/injects the user's Nous bearer credential provider-side and is attached directly to `vm:theseus-exe-shell-probe`. A guest `GET /v1/models` returned HTTP 200 with 415 model IDs at acceptance. The local staging helper read `NOUS_API_KEY` only on the user's workstation and sent it to `ssh exe.dev integrations add ... --bearer=-` over stdin; the helper was removed after verification. No Nous credential is stored in the guest or repository. See cloud-shell issue #28.

**Other routes:** Reflection also shows `openrouter`, `bothub-api`, and `groq` attached to the VM. Existing OpenRouter integration metadata states that its credential is injected at the proxy and no API key is required in the guest. For BotHub and Groq, this dated checkpoint records attachment only; endpoint/model capability should be probed when a concrete Mastra/provider decision needs it.

**Credential boundary:** provider secrets must stay in exe.dev integration state rather than repository files, `.env`, shell history, process arguments, issue text, or model-visible logs. An integration being attached establishes availability of that proxy surface, not authorization to spend or send private Session Search evidence to that provider.

Evidence / coordination: [cloud-shell issue #22](https://github.com/TeaShaman-cyber/theseus-cloud-shell/issues/22).

## Native OpenRouter Broadcast → Grafana Cloud (2026-12-08)

[Issue #93](https://github.com/TeaShaman-cyber/theseus-cloud-shell/issues/93)
records owner configuration and live acceptance. This is a SaaS-to-SaaS
data path: **OpenRouter → managed Grafana OTLP gateway → Tempo**. No
exe.dev relay, collector, polling process, or additional compute is required.
The existing Grafana MCP and gcx are operator/readback surfaces only.

### Configuration and authority

- Existing Grafana stack: `tealaphid71`; Tempo datasource UID
  `grafanacloud-traces`. Use the actual OTLP instance ID and gateway
  from the stack's OpenTelemetry configuration, not the Tempo query endpoint
  or tenant ID inferred from a datasource.
- [Stack Cloud Access Policies](https://tealaphid71.grafana.net/a/grafana-auth-app):
  use a stack-scoped ingestion token with only `traces:write`.
  [Cloud portal](https://grafana.com/profile/org) exposes the OpenTelemetry
  tile. Keep the token out of Git, logs and chat; enter it directly in
  the destination.
- [OpenRouter default workspace Broadcast](https://openrouter.ai/workspaces/default/observability):
  choose Grafana Cloud, gateway origin (without /otlp), numeric OTLP
  instance ID, ingestion token. Owner-selected settings: **Privacy Mode OFF**,
  numeric sampling rate **1**, no API-key filter (all keys in this workspace),
  and all four additional generation metadata categories (Cost, Identity,
  Request context, Cost allocation Beta). Full prompt and completion
  storage is deliberate for transport-failure diagnosis; restrict Grafana
  read access, avoid sending secrets as prompt content, and consider retention
  and ingestion limits. Other workspaces are not implicitly covered.
- Grafana MCP can query Tempo but does not expose Cloud Access Policy
  management. Stack OAuth and Cloud OAuth are distinct: on 2026-12-08
  gcx 1.7.1 Cloud org listing failed because the separate Cloud OAuth
  token had expired. Do not repair it merely for trace delivery.
  OpenRouter native MCP inference key was verified not to be a management
  key; Broadcast CRUD requires a separate authorized Management API Key.
  No new broad administrative credential was needed for owner setup.
- Vendor references: [Grafana destination](https://openrouter.ai/docs/guides/features/broadcast/grafana),
  [Broadcast](https://openrouter.ai/docs/guides/features/broadcast),
  [Grafana OTLP](https://grafana.com/docs/grafana-cloud/send-data/otlp/send-data-otlp/),
  [OpenRouter management API](https://openrouter.ai/docs/guides/overview/auth/management-api-keys).

### Readback and diagnostic contract

Search the existing Tempo datasource with TraceQL:

    { resource.service.name = "openrouter" }
    { resource.service.name = "openrouter" && span.gen_ai.response.id = "GENERATION_ID" }

Use native Grafana MCP search/get trace or equivalent gcx readback. Export
and search visibility are asynchronous; an immediate empty result is not
proof of lost telemetry. Retrieve the exact trace and inspect the generation
span and its provider-attempt children. Distinguish router generation ID,
request ID, upstream ID, Tempo trace ID, and span ID. Error ownership and
provider HTTP status distinguish upstream failures from client delivery
failures. Never treat a successful span as proof that the client received it.

Verified 2026-12-08 using free models through native OpenRouter MCP:

| Case | Tempo trace ID | Evidence |
| --- | --- | --- |
| Google Gemma 4 upstream 429 | 8d67a3e5a5c2acbaa4829fdefbc85001 | provider-owned error and child attempt |
| NVIDIA Nemotron success, privacy on | aee1d1506f0ea34617ad2841834b07ce | cost 0, tokens 276/15, no content |
| NVIDIA Nemotron success, privacy off | fdb90e7c2b1ea313ce2368260064a88 | cost 0, tokens 275/13, full synthetic input/output |

Final generation ID: `gen-1796754536-8DXOFPC4y3juini4zwtp`;
request ID: `req-1796754536-6KPYxwRQrxpIckXmKnvp`.
The actual prompt (including the MCP-added system message) and exact
completion were independently read from `gen_ai.prompt`, `gen_ai.completion`,
`span.input`, `span.output`. Raw request parameters were present.
Immediate generation API lookup returned 404 while Tempo later returned
the full content. Cost allocation reconciled in the earlier successful
trace. See [final acceptance evidence](https://github.com/TeaShaman-cyber/theseus-cloud-shell/issues/93#issuecomment-7526896117).

**Limit:** normal content persistence and native telemetry are verified,
not universal recovery after a client disconnect. A cancelled/incomplete
generation, ingestion failure, truncation or retention expiry can leave no
recoverable full answer. A controlled disconnect experiment and retention/
quota characterization are follow-up research, not a condition for
claiming this integration configured. Do not copy real prompts into issues.
To roll back, disable only this Broadcast destination and revoke its
dedicated ingestion token.

### Interrupted OpenRouter consultations

See [reasoning consultation timeout guidance](../../modules/brain/README.md#openrouter-reasoning-consultations-explicit-timeout-and-recovery-2026-12-08).
For the tested long-reasoning workload, set native MCP `timeout_ms: 120000`
(or BrainCLI `--timeout 120`) per invocation. A 40s MCP deadline cancelled a
paid generation; both 120s control calls completed. Do not treat this as a
universal service guarantee or change shared default timeouts.

1. Preserve the client status, UTC request window, requested model and any
   returned generation/request ID. No automatic retry of an ambiguous billed
   call.
2. Query the authorized Tempo datasource by generation ID if known; otherwise
   narrow by UTC window, service and requested model, and correlate the prompt
   marker or other matching request metadata. For example:

       { resource.service.name = "openrouter" && span.gen_ai.request.model = "MODEL_ID" }

   Use bounded read-only checks if ingestion is delayed. Multiple matches
   require disambiguation; never assume the newest trace is the failed call.
3. Retrieve the matching trace, inspect generation and provider attempts,
   `gen_ai.completion` and available output fields, generation/request/trace
   IDs, finish reason, cancellation/error ownership, usage and cost. Reconcile
   with OpenRouter get-generation where available. Keep native and normalized
   token counters distinct. Missing data remains UNKNOWN.
4. Distinguish a completed answer lost in delivery from an interrupted
   generation. For the latter, retain the available text explicitly as PARTIAL,
   not a completed answer. A complete recovered answer requires matching
   identity, terminal status and content evidence; retain only authorized
   artifacts in the appropriate private evidence store.
5. If recovery is insufficient, report the unresolved layer and any known
   charge. Consider a separately authorized new call with an adequate
   deadline or the existing BrainCLI route only after reconciliation; do not
   retry blindly.

Support confirmed client disconnect in the 40s incident, not provider or
routing failure. Native MCP error-path correlation and durable partial-result
retrieval remain limitations. The existing [#95](https://github.com/TeaShaman-cyber/theseus-cloud-shell/issues/95)
recovery investigation remains open. Tempo is evidence, not a guaranteed
response archive: export latency, truncation, retention and workspace/key
coverage still matter. No change to Broadcast privacy, logging settings or
credentials is implied by this runbook.

## Native OpenRouter Broadcast → Langfuse Cloud (2026-12-08)

[Issue #96](https://github.com/TeaShaman-cyber/theseus-cloud-shell/issues/96)
extends the verified Grafana integration (#93) with a second native SaaS
destination. OpenRouter sends directly to Grafana Tempo and Langfuse EU;
neither path requires exe.dev, a collector, relay, or custom recovery worker.
Grafana remains unchanged. The connected Langfuse Arcade MCP is a separate
project-scoped readback surface, not an ingestion intermediary.

### Configuration

- Existing EU project: [Langfuse project](https://cloud.langfuse.com/project/cmviq2y3e02lsad0e2jc46ccj).
  Its identity was independently confirmed in observation readback.
  [API Keys](https://cloud.langfuse.com/project/cmviq2y3e02lsad0e2jc46ccj/settings/api-keys):
  create a dedicated project key pair for the destination (Application
  permission preferred for ingestion); keep key values out of Git/chat/logs.
- [OpenRouter default workspace Observability](https://openrouter.ai/workspaces/default/observability):
  add Langfuse, enter project Public Key and Secret Key directly, and set
  Base URL to `https://cloud.langfuse.com` (EU, not the US default).
  Use the same owner-selected settings as Grafana: Privacy Mode OFF,
  sampling rate 1, all workspace keys, all four additional metadata
  categories (Cost, Identity, Request context, Cost allocation Beta).
  Owner configured the destination; live delivery and content were
  verified, not independent administrative configuration readback.
- Keep existing readback credentials separate from the destination key.
  The project MCP exposes observation/metrics reads but no discovered
  project-key creation or organization billing administration route.
- Rollback: disable only Langfuse in Broadcast and revoke its dedicated
  key pair; leave Grafana and existing Langfuse instrumentation alone.
- Vendor guide: [Langfuse Broadcast destination](https://openrouter.ai/docs/guides/features/broadcast/langfuse).

### Verified dual delivery

One free native OpenRouter MCP request to
`nvidia/nemotron-3.5-lightning:free`, input marker
`THESEUS-OR-LF-96-F1`, completion `TWO LIGHTHOUSES ONE SHIP F1`.
Both destinations independently returned the same content, generation ID,
265 input / 13 output tokens, zero inference cost and duration 442 ms.
Both also returned identical trace and child span identifiers:

| Identity | Value |
| --- | --- |
| Trace ID | d017180a8fb71e61cc3f7788a86db222 |
| Generation ID | gen-1796755943-nCNsZbSWJXb6C9PIEAF1 |
| Request ID | req-1796755943-erVLjUaEXRq3aqOtRFrq |
| Generation span/observation | d017180a8fb71e61 |
| Provider attempt span/observation | da430b16db7c9300 |

[Langfuse trace](https://cloud.langfuse.com/project/cmviq2y3e02lsad0e2jc46ccj/traces/d017180a8fb71e61cc3f7788a86db222?observation=d017180a8fb71e61)
and [acceptance receipt](https://github.com/TeaShaman-cyber/theseus-cloud-shell/issues/96#issuecomment-7527590526).
No additional correlation mechanism is needed for this observed route.
Use Tempo TraceQL as above, or Langfuse MCP listObservations with the
traceId and explicit start/end time bounds. Its accepted fields include
`providedModelName`, `input`, `output`, `usageDetails`, `totalCost` and
`metadata`; the generation ID is present in metadata. Prompt/response
content is sensitive; restrict project read access. Do not copy real
prompts into issues. Recovery from interrupted delivery has its own
evidence in [#95](https://github.com/TeaShaman-cyber/theseus-cloud-shell/issues/95);
do not equate complete normal delivery with universal recovery.

### Quota and history (checked 2026-12-08)

Langfuse project billable-units metrics (Dec 1 00:00 UTC through Dec 8
19:00 UTC) returned 1 trace + 2 observations = 3 units. This is measured
project ingestion, not the organization total or a monetary charge.

The published [Hobby tariff](https://langfuse.com/pricing) includes 50,000
units/month at no subscription charge and a 30-day history access window.
A typical request with exactly the observed shape uses three units,
so 50,000 units would cover at most 16,666 such requests/month if there
were no other billable activity; retries and additional spans can reduce
this number. [Billable units](https://langfuse.com/docs/administration/billable-units)
also include scores and facet results; deleting data does not reverse
ingestion counts. [API limits](https://langfuse.com/faq/all/api-limits)
for Hobby: 1,000 ingestion requests/min, 30 general API requests/min,
100 Metrics v2 requests/day. The
[history access window is not a deletion policy](https://langfuse.com/docs/administration/data-retention).
Check organization Settings → Billing/Usage for actual plan and shared
consumption; organization-level plan and remaining allowance were not
exposed by the project connector. No tariff, retention, or sampling
changes were made during acceptance. Do not assume Langfuse is an
unlimited archive or that a free model means free telemetry.
No new monitoring infrastructure is required.

## NanoGPT subscription inference (2026-12-05)

**Verified on both `theseus-exe-shell-probe` and `theseus-reviewer-lab`.**
The owner attached the native exe.dev HTTP proxy `nanogpt` to both VMs,
targeting `https://api.nano-gpt.com` with provider-side Bearer injection.
No separate guest API key or coding agent is required. Use the existing
exe.dev MCP for interactive shell access and direct HTTP from the reviewer VM.

- OpenAI-compatible inference base: `https://nanogpt.int.exe.xyz/api/v1`.
- Included-model catalog: `GET /api/subscription/v1/models`.
- Authenticated quota and billing policy: `GET /api/subscription/v1/usage`.

Before inference, verify the live attachment and subscription policy:

```bash
curl -fsS --max-time 12 https://reflection.int.exe.xyz/integrations |
  jq -e 'any(.integrations[]; .name == "nanogpt")'
curl -fsS --max-time 15 https://nanogpt.int.exe.xyz/api/subscription/v1/usage |
  jq -e '.active == true and .allowOverage == false and
    .routing.billingMode == "subscription_only" and
    .routing.paidSpendPolicyAllowsBalance == false and
    .routing.paidOverageEnabled == false and
    .routing.subscriptionQuotaAvailable == true'
curl -fsS --max-time 15 https://nanogpt.int.exe.xyz/api/subscription/v1/models |
  jq -r '.data[].id'
```

A bounded CLI inference canary (after these checks and confirmation that
the model is included):

```bash
curl -fsS --max-time 90 https://nanogpt.int.exe.xyz/api/v1/chat/completions \
  -H 'Content-Type: application/json' \
  --data '{"model":"moonshotai/kimi-k2.7-code","messages":[{"role":"user","content":"Reply with exactly NANOGPT_OK and nothing else."}],"max_tokens":64,"stream":false}' |
  jq -e '{content:.choices[0].message.content,finish:.choices[0].finish_reason,cost:.usage.cost} |
    select(.content=="NANOGPT_OK" and .finish=="stop" and .cost==0)'
```

**Observed acceptance:** active subscription, 60 million weekly input
quota units, subscription-only billing with balance spending and overage
disabled; catalog 299 IDs. Direct Kimi K2.7 Code inference returned the
expected marker and reported USD 0 independently on both VMs (55 and
48 total tokens, respectively). These are dated observations, not a
guarantee of future quota or model availability. Do not select paid
providers or override billing; stop if subscription policy or quota fails.
Official terms remain applicable to personal/noncommercial use.

**Subscription quota accounting (verified 2026-12-06):** the weekly
60 million allowance is measured in weighted input-token units, not
necessarily raw input tokens. Cached input counts in full; output on
included models does not consume the input allowance. The
[subscription page](https://nano-gpt.com/subscription) lists models
with a 2x multiplier; the list may change. Examples at verification time:

| Exact model ID | Quota multiplier |
|---|---:|
| `deepseek/deepseek-v4.1-flash-1017:thinking` | 1x |
| `xiaomi/mimo-v2.6-pro` | 1x |
| `moonshotai/kimi-k2.7-code` | 2x |
| `z-ai/glm-5.4:thinking` | 2x |

In isolated subscription-only experiments, GLM reported 235262 input
tokens and consumed 470524 quota units; Kimi reported 3662 and consumed
7324. MiMo and DeepSeek Flash matched raw input at 1x. These are expected
weighted debits, not duplicate monetary billing. All reported inference
costs were zero. Evidence:
[model-usage-lab #30](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/30#issuecomment-7455537307).

Keep raw `usage.prompt_tokens`, measured account quota delta, expected
multiplier with dated source, and reported monetary cost separate.
For isolated requests, expected quota debit is raw input multiplied by
the applicable tariff. Concurrent account activity invalidates direct
per-request attribution from balance snapshots. An unknown multiplier
must remain unknown; do not assume 1x or hardcode this dated list as
an enduring tariff. Recheck the official subscription terms and live
subscription eligibility before budgeting.

**Correction verified 2026-12-08:** NanoGPT support (Milan) identified
the personalized catalog as the source of machine-readable subscription
multipliers. The ordinary subscription catalog still lacks this field.
Use the authenticated, detailed personalized catalog:

```bash
curl -fsS --max-time 25 'https://nanogpt.int.exe.xyz/api/personalized/v1/models?detailed=true' |
  jq '.data[] | select(.subscription.included == true) |
      {id, inputTokenMultiplier: .subscription.inputTokenMultiplier}'
```

Live readback returned 299 model IDs; the four models in the table above
all had `subscription.included=true` and matching numeric
`subscription.inputTokenMultiplier` (1, 1, 2, 2 respectively).
Without `detailed=true` the personalized endpoint returned minimal
records without the subscription block. Use the live multiplier rather
than a hardcoded table; a missing multiplier remains unknown.
Milan confirmed that per-request weighted quota debit is not currently
available in usage metadata and the request has been noted.
This is a read-only catalog verification, not new inference.
All existing subscription-only admission checks and the no-paid-fallback
boundary remain unchanged.


### Request-specific billing recovery (verified 2026-12-10)

[Request Billing](https://docs.nano-gpt.com/api-reference/endpoint/request-billing)
documents a read-only lookup of primary request accounting:
`GET /api/v1/usage/requests/{request_id}`. Capture the server-generated
`X-Request-ID` response header before consuming SSE. Use the same
inference key (here, the existing provider-held proxy credential).
The lookup is available within a rolling 24-hour window from the
accounting timestamp, not from the time of the lookup.

**Live evidence:** on the reviewer VM, three previously completed
subscription-included DeepSeek 1017 requests returned HTTP 200 and
decimal cost "0" USD. Recorded input/output pairs matched the retained
SSE receipts exactly: 121122/7569, 128772/2498, 131805/5587.
All three lookup responses had `usage.reasoning_tokens=null`, although
the original SSE receipts retained reasoning counts. Missing detail
is UNKNOWN, not zero. No new inference was used for this verification.

- This recovers primary monetary/token accounting, not generation text,
  effective reasoning effort, actual upstream identity or weighted
  subscription quota debit. It excludes refunds and separately billed
  extras. Interrupted-stream accounting can contain estimates; that
  case has not yet been live-verified on our subscription.
- A missing record does not establish zero cost. Respect the documented
  lookup window and any Retry-After; do not repeat inference to recover
  accounting. X-Request-ID is a correlation ID, not an idempotency key.
- Preserve the original stream receipt separately from later accounting.
  Do not add reasoning tokens to output totals again.

Evidence: [#104](https://github.com/TeaShaman-cyber/theseus-cloud-shell/issues/104).
Keep actual request identifiers and private payloads out of public Git.
The existing subscription-only/no-paid-fallback boundary is unchanged.


### Native NanoGPT logging and observability (2026-12-08)

**Owner-confirmed configuration:** existing API-key Request/Response Logging
was enabled; retention changed from 7 to 30 days on 2026-12-08.
This is owner UI evidence, not independent API readback of key settings
or live content retrieval. [API key settings](https://nano-gpt.com/api)
and [Usage](https://nano-gpt.com/usage) are the native control/readback UI.

- [Privacy](https://nano-gpt.com/privacy) and [support](https://nano-gpt.com/support)
  document optional encrypted API request/response body logging for 1–30 days.
  It applies to new supported Chat Completions calls made with an enabled key;
  it is not retroactive and does not cover every API endpoint. Billing rows
  and stored content are distinct. Staff debugging access is a separate
  opt-in; leave it off unless specifically needed and authorized. Its actual
  current state was not independently checked. Disabling key logging also
  removes that key's stored logs from the user's view and schedules deletion.
- [Evals and Observability](https://docs.nano-gpt.com/api-reference/evals)
  is a separate per-request opt-in, not an automatic consequence of enabling
  key logging. On supported Chat Completions requests, the documented fields
  are:

      "metadata": {
        "nanogpt_eval_trace": true,
        "nanogpt_eval_store_content": true
      }

  The eval-specific metadata is stripped before provider dispatch; optional
  project/group identifiers are documented. If output is unavailable, the
  recorder may produce only metadata with
  `content_suppressed_reason=output_content_unavailable`.
  Documented reads: `GET /api/v1/evals/traces`,
  `GET /api/v1/evals/traces/{trace_id}`, and
  `GET /api/v1/evals/dashboard`. Default eval trace retention is 30 days.
  These endpoints and content recovery have not yet been live-tested on
  our existing subscription-only credentials. Do not silently add metadata
  to every client or alter billing policy.
- No native outbound Grafana, Langfuse or generic OTLP destination was found
  in reviewed NanoGPT documentation. This is a discovery result, not a
  guarantee that the vendor has no undocumented capability.
  Compare verified OpenRouter native destinations (#93/#96 above).
  A proposed opt-in server-side export would avoid a customer-maintained
  collector and let us correlate provider execution with interrupted delivery.
  [Vendor feedback form](https://nano-gpt.com/feedback).
  Coordination: [#98](https://github.com/TeaShaman-cyber/theseus-cloud-shell/issues/98).
  Feedback submission and vendor acceptance are distinct from this docs update.

**Operational boundary:** use the existing subscription-only admission
checks before any inference. No new relay, scheduled polling, tracing
automation, paid request or new key is required for the documentation
change. Native logging may help recover a completed response, but partial
or cancelled generation and actual recovery remain unverified for NanoGPT.
Keep private prompts and credentials out of Git and public feedback.

**Scope:** direct API / curl is the accepted interface for this task.
The unnecessary NanoGPT-specific OpenCode config created during the
initial smoke test was removed from the primary VM after exact hash
verification; the preexisting executable was not installed or modified by
this task. No standalone NanoGPT MCP server, new runtime or additional
credential is needed. Production reviewer configuration, CI integration,
other models' inference, and reboot persistence remain unverified here.

Evidence: [cloud-shell issue #78](https://github.com/TeaShaman-cyber/theseus-cloud-shell/issues/78).
Vendor references: [subscription usage](https://docs.nano-gpt.com/api-reference/endpoint/subscription-usage),
[models](https://docs.nano-gpt.com/api-reference/endpoint/models),
[billing policy](https://docs.nano-gpt.com/api-reference/miscellaneous/billing-override).

## Neon SQL via provider proxy (2026-11-07)

Route: `ChatGPT -> exe.dev MCP run_vm_command -> verified VM -> https://neon.int.exe.xyz -> Neon management API -> ephemeral connection URI -> /bin/psql -> PostgreSQL`.

**FACT / observed:** Reflection reports the `neon` catalog integration with credentials injected by the provider proxy. `GET /api/v2/projects` returned HTTP 200. On an isolated Session Search benchmark branch, `GET /api/v2/projects/{project_id}/connection_uri?...` returned a standard PostgreSQL URI; the URI itself was never printed. `/bin/psql` then connected to the requested database and a second probe successfully executed a read-only `.sql` file with `psql -f`.

**Credential boundary:** the Neon API credential remains provider-side. The returned database URI contains a Postgres role password and must be treated as ephemeral secret material: keep it only in process/shell memory for the duration of the command, do not echo it, write it to Git, logs, receipts, command-line documentation or persistent config. No dedicated Neon API key, Neon CLI login, or GNOME-Keyring credential is currently required in the VM.

**Authority boundary:** the provider integration can obtain connection material, but the selected Postgres role still determines database authority. Existing capability roles and project-specific change control remain authoritative. Connection success does not authorize arbitrary DDL/DML or disclosure of private corpus rows.

**Repo-native SQL path:** use a version-controlled SQL file as the input and `psql -f`, rather than copying a long SQL body through an MCP/JSON payload. A bounded pattern is:

    set -euo pipefail
    uri_json="$(mktemp)"
    trap 'rm -f "$uri_json"' EXIT
    curl -fsS       "https://neon.int.exe.xyz/api/v2/projects/$PROJECT_ID/connection_uri?branch_id=$BRANCH_ID&database_name=$DATABASE_NAME&role_name=$ROLE_NAME&pooled=false"       -o "$uri_json"
    uri="$(jq -er '.uri' "$uri_json")"
    PGCONNECT_TIMEOUT=10 psql "$uri" -X -v ON_ERROR_STOP=1 -f path/to/versioned.sql
    unset uri

Callers must source `PROJECT_ID`, `BRANCH_ID`, `DATABASE_NAME`, and `ROLE_NAME` from the authorized project workflow rather than hard-code remembered runtime identities. For migrations requiring a capability role, use the already-authorized Postgres role transition (for example `SET LOCAL ROLE ...`) rather than creating or broadening credentials merely to run the migration.

**Historical disposition (2026-11-07):** `NEON_INTEGRATION_ATTACHED=VERIFIED`; `MANAGEMENT_API=VERIFIED`; `CONNECTION_URI=VERIFIED`; `PSQL_DIRECT_CONNECT=VERIFIED`; `PSQL_FILE_EXECUTION=VERIFIED`; `SEPARATE_NEON_CLI_KEYRING=NOT_NEEDED_CURRENTLY`. Revisit a dedicated CLI/keyring only if the provider proxy cannot support a required operation or if a later workflow needs an independent credential boundary.

Evidence / coordination: [theseus-cloud-shell#10](https://github.com/TeaShaman-cyber/theseus-cloud-shell/issues/10).

### Native Neon CLI and Object Storage (2026-12-09)

Supersedes the November conclusion that a separate Neon CLI was unnecessary.
On December 2 the owner authorized native Neon CLI 9.11.4 in the existing
browser terminal; OAuth profile `theseus-monitoring-admin` uses the OS keyring.
On December 9 the user-local package and named profile were verified again:
the CLI listed the personal organization projects, read the isolated research
sandbox via `neon api`, and listed its branch buckets (empty). No new OAuth
enrollment or API key was needed. The provider proxy is a distinct surface:
it returned 404 for this sandbox although its own project listing succeeded.
Do not infer identical scope or change the default profile.

Use `neon --profile theseus-monitoring-admin` with explicit project and branch
options; the shared launcher pins Node 22 and exposes the already installed
user-local binary without altering credentials. `theseus-run neon` remains
valid. Inspect `neon buckets object put --help` and `get --help` for direct
local-file transport; use `neon api` for management operations not exposed as
subcommands. Use MCP for bounded inspection and independent readback.
Keep object bytes on the runtime-to-storage path; never copy them through
chat. Object transfer and Range GET remain to be qualified on an isolated
storage target, not assumed from CLI discovery. Do not use the account-wide
operator profile as a production reader credential.

Evidence: [cloud-shell #67](https://github.com/TeaShaman-cyber/theseus-cloud-shell/issues/67).


## Turso Platform API and libSQL data plane via exe.dev

Route boundaries:

```text
management: ChatGPT -> exe.dev MCP -> selected VM -> https://turso.int.exe.xyz -> Turso Platform API
database: selected VM -> short-lived DB token -> database host /v1/upload or /v2/pipeline
```

**FACT / credential boundary:** the attached exe.dev `turso` integration stores and injects the durable Turso Platform API credential at the provider proxy. The guest does not need that credential in environment variables, files, Git, or command arguments.

**FACT / DB-token and data-plane route (2026-11-22):** the Platform API successfully minted short-lived database tokens through the provider proxy. Repository Search used those tokens only transiently, then uploaded existing SQLite/FTS5 projections directly through the database host `/v1/upload` endpoint. SQL-over-HTTP readback through `/v2/pipeline` independently returned expected artifact identity, row counts, FTS results, `PRAGMA quick_check = ok`, `PRAGMA integrity_check = ok`, WAL mode, and page geometry. A roughly 460 MB projection was accepted by this route.

**FACT / libSQL compatibility:** the current Repository Search `fts5(... tokenize=unicode61)` query schema worked without translation to PostgreSQL. Ordinary FTS query parity was observed against the local SQLite reference.

**Observed limitation:** SQL-over-HTTP rejected connection-local `CREATE VIRTUAL TABLE temp... USING fts5vocab(...)` in the tested route. Repository Search ordinary FTS remains usable, but its existing local `projection_fingerprint()` cannot yet be recomputed remotely by that exact inspection method. Do not weaken the fingerprint contract to hide this limitation.

**Independent ChatGPT surface:** the native Turso MCP can create/configure databases and run SQL, but it is a separate OAuth/credential and permission boundary from the exe.dev provider integration. Success on one surface does not authorize the other.

The small management re-probe from the earlier 2026-11-07 section remains appropriate for checking current integration reachability: list organizations, derive the visible organization from the response, and list databases through `https://turso.int.exe.xyz`. That read-only probe does not by itself prove fresh DB-token or SQL capability.

**Current disposition:** `TURSO_INTEGRATION_ATTACHED=VERIFIED`; `PLATFORM_API=VERIFIED`; `DB_TOKEN_MINT=VERIFIED`; `SQL_OVER_HTTP=VERIFIED`; `SQLITE_UPLOAD=VERIFIED`; `FTS5_UNICODE61=VERIFIED`; `REMOTE_TEMP_FTS5VOCAB=UNAVAILABLE_OBSERVED`; `NATIVE_CHATGPT_TURSO_MCP=VERIFIED_SEPARATE_SURFACE`.

Evidence / coordination: [theseus-cloud-shell#6](https://github.com/TeaShaman-cyber/theseus-cloud-shell/issues/6), [theseus-cloud-shell#30](https://github.com/TeaShaman-cyber/theseus-cloud-shell/issues/30), [Repository Search #132](https://github.com/TeaShaman-cyber/theseus-repo-search-lab/issues/132), and merged [Repository Search PR #133](https://github.com/TeaShaman-cyber/theseus-repo-search-lab/pull/133).
## Azure Data Explorer (Kusto) via existing az-owner (2026-11-25)

For the free ADX research cluster, reuse the existing certificate-backed
`/home/exedev/.local/bin/az-owner` wrapper. No new permanent token,
HTTP proxy, custom MCP or login is required for ordinary data-plane operations.
The cluster URI is runtime configuration; do not commit it or credentials.

```sh
# CLUSTER = exact verified HTTPS Kusto cluster URI, DB = intended database.
az-owner rest --method post --url "$CLUSTER/v2/rest/query" \
  --resource "$CLUSTER" --headers Content-Type=application/json \
  --body "$(jq -n --arg db "$DB" --rawfile csl query.kql '{db:$db,csl:$csl}')" \
  --only-show-errors -o json

# For an authorized management command in a reviewed KQL file:
az-owner rest --method post --url "$CLUSTER/v1/rest/mgmt" \
  --resource "$CLUSTER" --headers Content-Type=application/json \
  --body "$(jq -n --arg db "$DB" --rawfile csl command.kql '{db:$db,csl:$csl}')" \
  --only-show-errors -o json
```

Use the documented absolute wrapper path if PATH is masked. Inspect full
query response frames, including completion/errors, before accepting results;
HTTP 200 alone is insufficient. Read back state after authorized mutations.
The wrapper obtains Entra credentials for the requested cluster audience and
cleans its temporary CLI state; no access token needs to be copied into chat.

**Verified:** initial valid-token query returned HTTP 403; after the cluster
owner granted the existing service principal Database User on
`repository_search`, fresh `print canary=42` and
`.show database repository_search principal roles` succeeded. Native
`az-owner rest` then returned exact edges (1,2),(2,3) for
`datatable(s:long,t:long)[1,2,2,3] | make-graph s --> t with_node_id=key |
graph-match (a)-[e]->(b) project src=a.key, dst=b.key`, and `.show tables`
returned an empty inventory. This verifies small transient graph support on
the actual free cluster; not full corpus performance or every graph operator.

**Authority:** Azure subscription Owner does not imply ADX Database Admin.
Database User can read the database and create/administer its own tables
and functions; granting roles to other principals and creating new databases
may require additional authority. Do not infer or escalate it. Free cluster
creation is a separate Microsoft user web flow; do not use paid ARM
provisioning as a substitute. For new cloud resources record ownership,
source, exact target and retirement before creation per housekeeping.
A future MCP is an optional interface, not a way to bypass database roles.
The free cluster is for public mathematical artifacts, not private history.

Sources: [ADX free cluster](https://learn.microsoft.com/azure/data-explorer/start-for-free),
[RBAC](https://learn.microsoft.com/kusto/access-control/role-based-access-control?view=azure-data-explorer),
[graph operators](https://learn.microsoft.com/kusto/query/graph-operators?view=azure-data-explorer).
Research owner: [Repository Search #131](https://github.com/TeaShaman-cyber/theseus-repo-search-lab/issues/131).

### Free ADX role enrollment and Vercel Preview federation (2026-12-02)

**Avoid repeated owner interaction.** ARM Owner and Kusto data-plane roles
are independent. Free ADX is not an ordinary subscription-managed ARM
cluster; a missing ARM cluster inventory is not proof of missing ADX.
Database User cannot grant another principal Viewer. Do not elevate the
workbench operator merely to enroll a dedicated reader.

For an explicitly authorized workload identity, read back its Azure identity
and exact federated credential using the governed CLI. For Vercel, verify
the actual project OIDC configuration and use an exact issuer, audience,
project and environment subject (Preview only in this experiment). No
wildcard trust, production permission, client secret, or paid cluster upgrade
is needed. Configuration readback is not proof of a successful token exchange.

**Owner handoff:** if the database grant returns 403, inspect the existing
principal inventory before concluding which authority is missing. In the
observed case, the workbench was Database User and the owner was a Microsoft
Account administrator. Device-code login failed with AADSTS530035
(BlockedBySecurityDefaults); the temporary CLI cache was removed.
Microsoft documents device-code blocking for new tenants with security
defaults from 2026-07-01. Do not disable security defaults, repeat the same
failed flow, transfer user tokens, or request broader roles.

Use the official Kusto query editor with the owner's normal interactive
sign-in and MFA. A documented UI deep link to the exact cluster/database
can prefill the reviewed KQL with URL-encoded query text and
`autorun=false`; management commands require deliberate execution.
Show the owner the intended database, identity and role before execution.
The approved operation in this case was one additive database Viewer grant,
not a replacement of existing roles. Resolve the managed identity's current
client ID and tenant ID from Azure, not historical receipts. Do not commit
live tenant, identity or cluster values to this guide. See Microsoft's
[principal syntax](https://learn.microsoft.com/en-us/kusto/management/reference-security-principals?view=azure-data-explorer)
and [database role management](https://learn.microsoft.com/en-us/kusto/management/manage-database-security-roles?view=azure-data-explorer).

**Independent readback:** use a reviewed repository-native read-only witness
with bounded output, not repeated long inline Python/SQL payloads. Validate
the response shape, match the exact principal and require the expected role
without extra roles in the inspected database inventory. Missing, malformed
or inaccessible results are not success. The Repo Search witness
`research/stateless-serving/verify_kusto_viewer.py` returned VERIFIED for
exactly Database repository_search Viewer; five focused tests and 923
repository tests passed, with 35 Preview tests passing. The original
multi-line tool call was rejected by the host; shorter ordinary probes
worked, but payload length as the cause remains UNKNOWN. Keep normal
operations bounded and versioned for reproducibility, never as a way to
circumvent a security refusal. Distinguish tool rejection from ADX 403.

**Acceptance boundary:** identity, federation configuration and database
Viewer assignment were independently verified. Hosted Vercel token exchange,
query parity and denial of non-Preview identities were not verified in this
receipt. Do not infer end-to-end readiness from role configuration alone.

Sources: [Entra security defaults](https://learn.microsoft.com/entra/fundamentals/security-defaults#block-device-code-flow),
[ADX UI deep links](https://learn.microsoft.com/en-us/kusto/api/rest/deeplink?view=azure-data-explorer),
[free ADX feature comparison](https://learn.microsoft.com/azure/data-explorer/start-for-free#feature-comparison),
[Repo Search #123 receipt](https://github.com/TeaShaman-cyber/theseus-repo-search-lab/issues/123#issuecomment-7354360372),
[versioned witness](https://github.com/TeaShaman-cyber/theseus-repo-search-lab/blob/a9d891e74035feecccd893f54d893a1005c1e32c/research/stateless-serving/verify_kusto_viewer.py).

## MotherDuck native DuckDB via exe.dev (2026-11-25)

The attached HTTP Proxy integration `motherduck` targets `https://api.motherduck.com`; exe.dev retains and injects the permanent Bearer credential. Native DuckDB uses a temporary 300-second Read/Write token from the REST API, not an MCP relay. No separate keyring or permanent VM credential is needed.

Run trusted, reviewed SQL files with the governed launcher from the checked-out repository:

```sh
python3 providers/exe-dev/motherduck_native.py my_db /absolute/path/to/query.sql
```

The launcher requires the verified single-user account shape (one active human user, no pagination; otherwise it fails closed). It mints a uniquely named token through the provider proxy, gives it to DuckDB only in the child environment, uses temporary HOME/XDG paths on tmpfs, disables core dumps and skips the CLI init file. It imposes a 240-second subprocess timeout, revokes the exact minted token and independently checks absence; ambiguous mint outcomes are reconciled by unique name without reissuing POST. Output is CSV buffered until successful execution and cleanup. Driver error details are suppressed because they may contain credentials. Do not use untrusted SQL or SQL that exports credentials. The temporary token still has the user's read/write authority while valid; tmpfs and revocation do not prove forensic erasure. A hard termination or unavailable cleanup API may leave the token valid until its requested expiry. Reconcile before retrying an ambiguous stateful SQL operation.

**Live acceptance:** local DuckDB 1.5.5 connected to MotherDuck 1.5.6 and read `my_db`. A local 399,960-byte ZSTD Parquet fixture of 100,000 synthetic graph edges was loaded using `CREATE TABLE ... AS SELECT * FROM read_parquet(...)`. A fresh native connection and the separate official ChatGPT MCP both returned 100,000 rows, 100,000 distinct source IDs, and zero formula/NULL/domain mismatches. The unique test table was dropped and catalog readback returned zero remaining tables of that name; the local fixture was removed. No existing table was changed. This is an ingestion-path acceptance, not a benchmark or proof that a complete RH corpus fits the account or the launcher's timeout.

**Status:** `REST_PROXY=VERIFIED`; `NATIVE_DUCKDB=VERIFIED`; `PARQUET_100K_INGEST=VERIFIED`; `SEPARATE_CHATGPT_MCP=VERIFIED`; `FULL_CORPUS_INGEST=UNKNOWN`.

Evidence: [Cloud Shell #32](https://github.com/TeaShaman-cyber/theseus-cloud-shell/issues/32), [Repository Search #131](https://github.com/TeaShaman-cyber/theseus-repo-search-lab/issues/131). Vendor API: [create token](https://motherduck.com/docs/sql-reference/rest-api/users-create-token/), [revoke token](https://motherduck.com/docs/sql-reference/rest-api/users-delete-token/).

### Routing summary: direct MCP vs provider-native control

The current control model is intentionally two-layered:

```text
ChatGPT exe.dev MCP
  -> list_vms / create_vm / run_vm_command / get_cli_help
  -> selected guest

selected guest + attached provider integration
  -> https://exe.int.exe.xyz/exec       # exe.dev account control
  -> https://<service>.int.exe.xyz/...  # provider-held service credential/proxy
```

Therefore, **not exposed as a direct MCP action != unavailable**. For account-control work, first confirm the live VM and that the provider-native `exe` integration is attached, then use a bounded read-only `/exec` canary before consequential account operations. For service integrations, distinguish catalog availability, configured integration, attachment to this VM, and real target readback.

Likewise, guest shell `PATH`, credential stores and repository runtime pins are part of routing. A helper hidden by a login shell, a raw CLI bypassing its governed wrapper, or a host-default Python mismatch is not evidence that the underlying provider capability is broken.

## Actual ChatGPT MCP surface

Executable: `get_cli_help`, `list_vms`, `create_vm`, `run_vm_command`.
NOT EXPOSED **as direct ChatGPT MCP actions**: `pause`, `resume`, `billing`, `integrations add/list/attach/test`. This does **not** mean exe.dev account controls are unavailable to us: when the provider-native `exe` integration is attached to the selected VM, it supplies an authenticated account-control bridge at `https://exe.int.exe.xyz/exec`. Do not try nested `ssh exe.dev` as a prerequisite, and do not infer account-level unavailability from the four MCP actions alone.

### Provider-native account control from inside the VM (2026-11-07)

Live target `theseus-exe-shell-probe` was confirmed running. Reflection lists `exe` and `turso` attached; direct POST from the VM to `https://exe.int.exe.xyz/exec` succeeded for `whoami --json`, `integrations list --json` (11 configured entries), and `integrations catalog upstash --json` (Upstash available). This is independently checked current evidence, not simply an advertised CLI command.

Safe read-only verification, using bounded output and no secret fields:

```bash
curl -fsS https://reflection.int.exe.xyz/integrations |
  jq -e '[.integrations[].name] | index("exe") != null'
curl -fsS -X POST https://exe.int.exe.xyz/exec   --data-raw 'integrations list --json' |
  jq -c 'if type == "array" then {"count":length} else {"keys":keys} end'
curl -fsS -X POST https://exe.int.exe.xyz/exec   --data-raw 'integrations catalog upstash --json' |
  jq -c 'if type == "array" then {"count":length} else {"keys":keys} end'
```

Boundaries: `exe` is a provider-held delegated integration, so it must be re-probed on each VM and used within its actual granted authority. Keep all integration credentials provider-side, never in ChatGPT output, the VM environment, command strings, Git or logs. Current Upstash catalog requires a concrete database `subdomain` and secret REST `token`. Seeing a catalog entry is **not** evidence of an Upstash database or attached integration; no Redis resource or key has been created. The original guest `ssh exe.dev` permission denial and laptop SSH registration prompt were irrelevant to this functioning bridge. See Theseus Research #112 and cloud-shell issue #8.

For commands: use bounded calls and verify guest exit and external target readback. Failed composition/host filtering is not guest failure; do not repeat an uncertain stateful operation blindly.

## GitHub and credentials: historical accepted probe

At trial VM, GitHub CLI 2.103.3 used native OAuth device flow (full granted GitHub scopes determined by `gh auth status`), then migrated existing token into GNOME Secret Service with `gh auth token | gh auth login --with-token` entirely inside VM. No token crossed chat/tools. The initial headless OAuth wrote plaintext `hosts.yml`; migration readback established `(keyring)`, **zero nonempty inline oauth_token fields**, API and private Git reads PASS.

No desktop login exists. Ubuntu GNOME Keyring was configured for automatic unlock through a user systemd service override using `systemd-creds` with host-encrypted unlock material; a genuine reboot confirmed `Locked=false`, `gh api user` and normal private HTTPS `git ls-remote` PASS. The host key is not a TPM guarantee; privileged root access on the guest can decrypt. Neither keyring migration nor credential recovery to a new host has been tested. Never copy token/keyring material into Git.

**Source of exact commands and verification:** [Theseus Research #112](https://github.com/TeaShaman-cyber/theseus-research/issues/112). This provider guide points to the receipt; it does not copy secret-bearing configuration, and does not certify cross-host portability.

## Cost / lifecycle boundary

User confirmed a 7-day trial; live account billing and exact final charges are **UNKNOWN** from the exposed MCP tools. Provider pause/resume cannot currently be invoked directly from this MCP: standby lifecycle still **NOT_TESTED**, not equivalent to reboot. Prefer one VM and short work until plan limits and acceptance are confirmed.

**Next capacity-specific gap:** an authorized account-admin route for lifecycle/billing or explicit NOT_EXPOSED disposition. No duplicate MCP bus or self-written OAuth system by default.

## Session Search accepted-corpus recovery handoff

Coordination: `TeaShaman-cyber/theseus-session-search-lab#211` and this repository issue #12.

The exe.dev adapter source is `providers/exe-dev/session_search_drive.py`. It reuses the existing keyring-backed Google OAuth route and the Session Search repo-native handoff validator; it does not define corpus authority itself.

Recovery route:

```text
current Drive pointer (discovered by protocol property)
  -> immutable recovery receipt
  -> exact projection + accepted-evidence Drive objects
  -> byte/hash readback
  -> decode projection according to receipt encoding
  -> session_search.recovery_handoff verify-local
  -> private local corpus lock
```

The pointer is discovered by Drive custom property (`theseus_recovery_kind=session-search-current-v1`), not by a corpus filename, date, row count, or remembered Drive ID. Zero or multiple pointers fail closed.

Publication is the final acceptance step for a newly verified corpus. The adapter first re-downloads the already staged projection/evidence objects and verifies their exact identities, uploads and reads back an immutable receipt, then updates the single current pointer. Existing pointer bytes are retained before update; a mismatched post-update readback triggers restoration and verification of the previous pointer. Publication finishes only after a fresh-runtime-style recovery probe recreates a valid local corpus lock.

Large recovery projection/evidence objects are staged through the adapter's bounded resumable uploader rather than loaded into model/chat memory or one giant request body:

    session_search_drive.py --session-search-repo <repo> stage-file \
      --source <private-file> \
      --kind <session-search-projection-v1|session-search-evidence-v1> \
      --receipt-out <private-0600-json> \
      --workdir <private-readback-dir>

stage-file uploads bounded chunks, independently downloads the resulting object, verifies exact size/SHA, deletes the temporary readback copy, and prints only bounded public-safe status metadata. The mode-0600 receipt contains the private Drive ID/size/SHA needed to assemble the subsequent publish spec. Staging never updates the current recovery pointer; publish remains the only pointer-promotion path.

Provider-specific Drive IDs, hashes, private filenames, OAuth tokens and corpus contents are never printed by the adapter or committed here. Accepted evidence remains authority; Drive remains private recovery transport.

## Independent model consultation (Brain CLI)

See [Brain CLI installation and operating contract](../../modules/brain/README.md)
and the [measured comparison](../../research/advisor-cli/README.md).
Use the pinned user-local executable with the explicit Nous, OpenRouter or BotHub profile; no copied
provider credentials, model aliases or automatic retries. This is an optional
advisory route, not a default model, a worker runtime or a verification gate.


## Supabase REST and MCP (2026-11-28)

Scope: isolated `theseus-observatory` project, Frankfurt, PostgreSQL 17.12,
creation quote USD 0/month. Authority and workload research:
[Observatory #35](https://github.com/TeaShaman-cyber/theseus-public-observatory/issues/35).
The native catalog API integration is named `supabase` on the verified VM.
Re-probe attachment and the target project rather than assuming this name or
billing status remains current.

- Owner configures Supabase (API) with the intended project ref and a server-side
  secret API key. Keep the secret in exe.dev's credential boundary, never in
  browser code, repository files, chat, guest environment or logs.
  The secret key bypasses RLS: treat every process on an attached VM as
  privileged for the project. Scope attachment to the intended VM. Do not
  expose the proxy through a public application or attach it indiscriminately.
- A publishable key only provides anonymous/client access; initial auth health
  HTTP 200 did not establish server-side capability. REST root returned HTTP 401
  with that key. Owner recreated the integration with a secret key; actual
  auth health and REST OpenAPI root then returned HTTP 200.
- Guest route: `https://supabase.int.exe.xyz/rest/v1/<table>` and
  `/rest/v1/rpc/<function>`. The provider injects credentials. No key is
  needed in curl or client headers. Restrict grants, enable RLS on exposed
  tables, use security-invoker functions with explicit EXECUTE grants, and
  revoke default public/anon/authenticated access unless required.
- Native Supabase MCP is a separate authority domain: SQL, migrations and
  extension administration. It is not a guest SQL transport. REST permits
  table operations and explicit RPCs, not arbitrary SQL text.
- Acceptance: [CRUD receipt](https://github.com/TeaShaman-cyber/theseus-public-observatory/issues/35#issuecomment-7239354260).
  POST 201, GET/PATCH/DELETE 200, independent SQL readback, test table removed.
  Analytical RPC fixture JOIN + partitioned LAG returned all four exact rows
  (HTTP 200, 106 ms guest wall); no broad SQL-execution RPC was installed.
- Autonomous scheduler canary: pg_cron 1.6.4 and pg_net 0.20.4 enabled.
  A 10-second one-shot job ran successfully and self-unscheduled; one public
  GitHub API GET returned HTTP 200. Independent REST readback matched the
  request ID. Temporary table/RPC removed and job absence verified. Extensions
  and migration/run history remain. Persist durable probe receipts explicitly;
  pg_net responses are transient. This is a capability test, not a guarantee
  of scheduling precision or continuous operation on the free plan.
  [Scheduler receipt](https://github.com/TeaShaman-cyber/theseus-public-observatory/issues/35#issuecomment-7239482533).
- A separate native `db:supabase` PostgreSQL broker is **not needed currently**.
  Revisit only for an evidenced requirement such as arbitrary guest SQL,
  interactive transactions, COPY, or tooling that cannot use REST/RPC.
  CI credentials and GitHub integration remain separate from VM and MCP
  credentials; no assumption of CI authorization from these tests.

Vendor references: [API keys](https://supabase.com/docs/guides/api/api-keys),
[database functions](https://supabase.com/docs/guides/database/functions),
[Cron](https://supabase.com/docs/guides/cron),
[pg_net](https://supabase.com/docs/guides/database/extensions/pg_net).

## Vercel native CLI and keyring (2026-11-28)

Issue [#55](https://github.com/TeaShaman-cyber/theseus-cloud-shell/issues/55).
Vercel CLI 68.0.0 (Node 22.23.5 on this VM) is installed at
`~/.local/opt/vercel-68.0.0/node_modules/.bin/vercel`. For routine work use
`~/.local/bin/vercel` (source: [vercel-keyring](vercel-keyring)), not the raw
CLI. The wrapper uses the same GNOME Secret Service login keyring as gh/gcloud,
with its own `app=theseus credential=vercel-cli-oauth` record. No Vercel
account token, default home auth.json or project secrets are needed.
OAuth access and refresh state is reconstructed only in private tmpfs,
serialized with flock and written back after CLI rotation even when the
command fails. Telemetry is disabled; ordinary temporary state is removed.
If keyring writeback fails, the new state is retained in private tmpfs for
owner recovery; never print it. Host-root trust and reboot/migration
limitations remain as documented above.

For owner-authorized initial enrollment or reauthorization, use the pinned
raw CLI with `--global-config` pointing at a new mode-0700 tmpfs directory
under `/run/user/$(id -u)`. In a tmux session use
`timeout --foreground 600` around the native `vercel login` command;
ordinary timeout creates a background process group and this CLI can stop
on terminal input (observed SIGTTIN-like stopped state). Share only the
official device approval URL/code with the owner. After successful
`whoami`, use `secret-tool store` with the auth.json file on stdin, verify
the installed wrapper with `whoami`, then remove the exact staging directory.
Do not log credential values, pass them as arguments, or copy the laptop
credential. Use a fresh device authorization rather than an old code.

Acceptance: identity `teashaman-cyber`, team `semyon-s-nakama` on Hobby,
four existing projects enumerated. Live wrapper readback succeeded; synthetic
tests cover cleanup, rotation on failed command and rejection of auth
overrides. Real token expiry/refresh and reboot persistence for this particular
CLI have not yet been exercised. ChatGPT Vercel MCP remains an independent
already-connected route; official get-started setup was checked, so no
duplicate agent plugin or MCP registration was necessary. At the original
2026-11-28 enrollment the catalog Vercel API proxy was not attached.
It has since been independently enrolled and verified; see below.
No project was created, linked, deployed or modified by the CLI enrollment.

## Vercel API proxy via exe.dev (2026-12-02)

Issue [#70](https://github.com/TeaShaman-cyber/theseus-cloud-shell/issues/70),
following [#55](https://github.com/TeaShaman-cyber/theseus-cloud-shell/issues/55).
The owner used the ready-made Vercel catalog template in exe.dev Integrations
and supplied the access token directly to the provider. No custom HTTP
proxy or new OAuth enrollment was required. The credential is separate from
the keyring-backed CLI OAuth state and the ChatGPT Vercel MCP connection.
exe.dev holds and injects the token; no token value is needed in guest commands.

Live acceptance on `theseus-exe-shell-probe`: both provider integration
inventory and guest Reflection listed `vercel` (type catalog).
Authenticated read-only API calls returned the expected user
`teashaman-cyber` and all four project IDs in team `semyon-s-nakama`,
matching the independent ChatGPT MCP inventory. These checks do not prove
write privileges, token expiry, billing plan changes, or replacement-VM
attachment.

For read-only discovery and REST automation from the attached VM:

```bash
curl -fsS --max-time 15 https://reflection.int.exe.xyz/integrations |
  jq -e '[.integrations[].name] | index("vercel") != null'
curl -fsS --max-time 20 https://vercel.int.exe.xyz/v2/user |
  jq '{username:.user.username}'
curl -fsS --max-time 20 \
  'https://vercel.int.exe.xyz/v9/projects?limit=20&teamId=team_3sFOXp5V5U43gViffB3RIeiu' |
  jq '{projects:[.projects[]|{name,id}],pagination}'
```

Team ID above is the observed target, not a universal default; revalidate
identity and target before operations. API endpoints are versioned per path.
The catalog token is account/team-wide, not a per-project credential;
do not infer authorization for a mutation from a successful read.

Use the proxy for direct REST operations when it is the thinnest route,
the existing `~/.local/bin/vercel` wrapper for native build/link/deploy
workflows, and the independent ChatGPT Vercel MCP for supported direct
operations. Do not copy tokens between the three routes or replace a working
authorization merely because a different route fails. The proxy is a
management-plane convenience, not a runtime dependency of an application
deployed to Vercel. No project, deployment, billing or integration settings
were changed during this verification.

## Supabase native CLI (2026-11-28)

Issue [#57](https://github.com/TeaShaman-cyber/theseus-cloud-shell/issues/57).
Supabase CLI 3.4.0 is pinned in
`~/.local/opt/supabase-3.4.0/node_modules/.bin/supabase`, exposed via
`~/.local/bin/supabase`. Installed using npm with Node 22; no local Docker
stack is required for the remote management/SQL operations verified here.

Owner enrollment: native `supabase login --no-browser --name theseus-exe-dev`
in a private VM terminal (for tmux use `timeout --foreground 600`).
The owner opens the official browser link, then enters the one-time
verification code in that same terminal. The CLI provisions a management
access token and stores it using its own native GNOME Secret Service support.
No custom keyring wrapper is required. Keyring item metadata and unlocked
collection were verified; default plaintext fallback
`~/.supabase/access-token` was absent. No token value was read into chat,
Git, logs or arguments. Do not confuse this management token with the
provider-held project server API key. Reboot persistence and token expiry
have not been tested for this CLI. Account login can authorize more than
one project; restrict commands to the explicitly intended target.

Verified read-only commands (CLI v3 uses local by default for SQL):

```sh
supabase projects list
supabase db query --remote=zqdgntltouekxizeuwrm --read-only 'select count(*) from public.observatory_journal'
supabase db advisors --remote=zqdgntltouekxizeuwrm --type security --level warn
supabase functions list --remote=zqdgntltouekxizeuwrm
```

Acceptance: eight journal rows, four verified sync executions, latest
14:00:00.789404 UTC. Advisors returned the existing pg_net public-schema
warning. Functions list was empty. SQL worked without an environment access
token, project link, database password or additional db broker. CLI v3.4.0
help confirms `functions deploy --use-api` for server-side bundling without
Docker; deployment itself is not yet tested. Hosted changes require explicit
confirmation; do not use automatic approval outside authorized scope.

Important target distinction: CLI inventory lists `theseus-observatory`
(`zqdgntltouekxizeuwrm`, original organization) and a separate
`supabase-sky-pillar` (`aopazdiywkjlsuysyqvs`, Vercel Marketplace
organization). Never assume Vercel workspace variables target the observatory.
Check runtime target before enabling any function writes. No change was made
to either database, Vercel integration or project link in this enrollment.
REST/RPC remains the data plane; native MCP remains an independent management
surface. Use native CLI for versioned development/diagnostics and explicit
remote SQL. No additional database credential broker is needed for this use.

References: [CLI login](https://supabase.com/docs/reference/cli/supabase-login),
[CLI v3 target changes](https://supabase.com/changelog/supabase-cli-v3).

## SonarQube Cloud native CLI (2026-11-29)

Issue [#60](https://github.com/TeaShaman-cyber/theseus-cloud-shell/issues/60).
Official Linux x86-64 SonarQube CLI 1.13.1 (distribution 1.13.1.18209)
is installed at `~/.local/share/sonarqube-cli/bin/sonar`, exposed through
`~/.local/bin/sonar`. Vendor-published SHA-256 verified:
`b2e3facf6038514c846f7c3cfa2b7cf0a0761c8b052fc5b76fe424cdfbc9c9b7`.
No shell profile edits, local MCP container, hooks or credential wrapper.

Owner enrollment uses the vendor's interactive browser login in a private
exe.dev terminal:

```sh
SONARQUBE_CLI_DISABLE_BROWSER=true ~/.local/bin/sonar auth login -o teashaman-cyber
```

The CLI offers the official browser URL and a native token-entry fallback.
The owner completes the flow privately; do not relay tokens through chat.
The exact owner-selected completion mechanism was not observed. The CLI
subsequently verified the EU endpoint and organization, with source
`OS Keychain`, including a fresh invocation without token environment
overrides. GNOME Secret Service login collection was unlocked. No token
value was retrieved. A real VM reboot on 2026-11-29 changed the kernel boot
ID; the first probe preceded user D-Bus readiness. After normal startup,
GNOME Secret Service was unlocked and the CLI authenticated via OS Keychain
without another login. Project inventory (18) and issue query (144 total)
passed again; GitHub CLI authentication also remained valid.

Read-only acceptance:

```sh
~/.local/bin/sonar auth status
~/.local/bin/sonar list projects
~/.local/bin/sonar list issues -p TeaShaman-cyber_theseus-session-search-lab --page-size 1
```

Inventory returned 18 projects; issue search returned one row of 144.
ChatGPT's SonarQube MCP is a separate authenticated runtime. No provider
proxy or new QA gate is required. Use existing project authorization for
targeted operations; do not modify findings or analysis configuration merely
because CLI access works. Rollback: native logout, then remove the exact
CLI symlink and binary if no longer required.

Reference: [vendor CLI authentication source](https://github.com/SonarSource/sonarqube-cli/blob/1.13.1.18209/src/core/auth/token.ts).

## PostHog native CLI via existing provider proxy (2026-11-30)

Issue [#16](https://github.com/TeaShaman-cyber/theseus-cloud-shell/issues/16);
reviewer evidence consumer [research #144](https://github.com/TeaShaman-cyber/theseus-research/issues/144).
Official `@posthog/cli@0.20.2`, installed under
`~/.local/opt/posthog-cli-0.20.2` using the existing Node 24.20.0.
Reproduce with that Node on PATH:
`npm install --prefix "$HOME/.local/opt/posthog-cli-0.20.2" --save-exact --no-audit --no-fund @posthog/cli@0.20.2`.
Registry integrity: sha512-cBWCiuCvR18Y6Y9v81o5NgeNylDXr32qBeQYmEl/DvxDxVelbuquY+YHGdVwWUKzwqBm9jZdzYHIVZwdvDXm1w==.

Project the reviewed `posthog-cli-proxy` as `~/.local/bin/posthog-cli`.
It uses the already-attached PostHog provider proxy at
`https://posthog.int.exe.xyz`, fixed project 649512. The CLI requires a
nonempty credential setting; the literal placeholder is not a real key.
Provider injects the actual authorization, so no additional keyring item
or browser login is needed. The wrapper clears inherited environment
credentials and rejects normal CLI target/auth override flags; it is not
a sandbox or permission boundary. Do not send secrets as tool arguments.
Actual permissions remain provider-held. Keep TLS verification enabled.

Read-only acceptance:
```sh
posthog-cli --version
posthog-cli api search 'scout-config-list|scout-runs-list'
posthog-cli api info scout-config-list
posthog-cli api call scout-config-list '{}'
posthog-cli api call scout-runs-list '{"skill_name":"signals-scout-local-lab-mutants","limit":5}'
```

The existing Scout remains disabled and emit=false. No new Scout run,
publication, scheduling or credential expansion follows from installation.
Use the vendor tool schemas and dry-run before authorized mutations.
Actual current Scout execution availability remains unverified (historical
manual dispatch returned HTTP 429). ChatGPT MCP scopes are independent.
Official docs: https://posthog.com/docs/cli.

## 365SMS credential enrollment — pending acceptance (2026-12-02)

Tracking: [#68](https://github.com/TeaShaman-cyber/theseus-cloud-shell/issues/68).
The owner enrolled an API credential privately in the existing GNOME Secret
Service using an interactive tmux session. An independent lookup with output
discarded confirmed the item exists; the enrollment session has closed.
No credential value is part of this repository or the operational receipt.

The vendor API uses query authentication; generic exe.dev HTTP-proxy help
documents header injection, not arbitrary credential query injection.
No provider proxy or new service was installed. DNS and HTTPS origin
reachability were observed from the existing VM (HTTP 200, TLS verify 0).
This does not establish authenticated API reachability.

**Status:** enrollment VERIFIED; API authentication and account balance UNKNOWN.
An authenticated balance attempt was blocked by the ChatGPT tool layer before
an upstream response was observed. Root cause remains UNKNOWN. No paid or
activation operations were performed by this workflow. No reusable adapter
has been accepted; do not mark #68 complete or treat enrollment as service
acceptance. Keep the existing credential private; no re-enrollment is needed
merely because the API verification remains pending.

## CodeRabbit operator access (2026-12-04)

Tracking: [Theseus Research #150](https://github.com/TeaShaman-cyber/theseus-research/issues/150).

Official CodeRabbit CLI 0.9.8 is installed on the primary exe.dev VM. The US-region User API key is enrolled in GNOME Secret Service under `app=theseus, credential=coderabbit-user`. No provider HTTP proxy is required. ChatGPT's independent CodeRabbit MCP connection is also verified.

For authenticated CLI API reads use Bash and the existing keyring entry, without printing or persisting the key:

```bash
"$HOME/.local/bin/coderabbit" api --api-key-file <(secret-tool lookup app theseus credential coderabbit-user) me
"$HOME/.local/bin/coderabbit" api --api-key-file <(secret-tool lookup app theseus credential coderabbit-user) repositories list
````

Both commands passed on 2026-12-04. The sole installed repository was `TeaShaman-cyber/theseus-session-search-lab`. MCP independently read usage, configuration and PR review status. Always match the reviewed SHA to the current PR head. A green check alone is not proof of completed review.

User-key API writes and plan-specific entitlements remain unverified. Local working-tree review and CLI OAuth are outside the current PR QA scope. Do not request another login or API key merely to use the verified operator route. Never expose the key in logs, chat, source or command arguments. No reboot acceptance has been performed for this credential.


## Layerbase control plane (2026-12-04)

**CONNECTED / VERIFIED** for the selected exe.dev VM. The owner enrolled a
native HTTP proxy named `layerbase` targeting `https://cloud.layerbase.dev`,
with provider-side Bearer injection, attached only to the governed VM.
No personal API key is required in the guest. The user's browser VM terminal
is Bash, not the exe.dev account command console; native `integrations add`
is not executable there. For enrollment use the authenticated
[Integrations UI](https://exe.dev/integrations). Do not embed keys in
command strings or copy them from ChatGPT OAuth.

After selecting and verifying the live VM, run from a current checkout:

```bash
python3 -B providers/exe-dev/layerbase_probe.py
```

This bounded read-only check verifies Reflection attachment, authenticated
`GET /v1/me`, and `GET /v1/databases`. It outputs only plan, counts,
creation quota and status, never raw identity, API key metadata, database
credentials or connection strings. Initial verified result: Free, one
database, one of five monthly programmatic creates used.

Repository Search pilot (#341): `repo-search-graphs`, DuckDB 1.5.6 behind
Duckgres, PGWire via native psql with TLS verify-full. Lentil and Veil
exact graph parity verified; no other existing backend replaced.
Database connection material remains distinct from the account API key.
The pilot uses owner access only from the governed operator runtime; the
production reader credential boundary remains unqualified. Do not copy
the account API key or owner connection into Vercel. Vendor documents
write-capable HTTP keys; database-scoped does not establish read-only.
No new permission, automated branch creation, keep-alive or paid plan.
Shared region placement is provider-selected; no EU-only claim.

Operator use can rely on the verified HTTP proxy and standard psql; a
separate CLI login or installation is not needed for this route.
Reference: [#76](https://github.com/TeaShaman-cyber/theseus-cloud-shell/issues/76),
[Repo Search #341](https://github.com/TeaShaman-cyber/theseus-repo-search-lab/issues/341),
[vendor serverless docs](https://layerbase.com/docs/cloud/serverless-edge).

## Shared Node.js runtime lanes (#84)

The native noninteractive guest PATH may put distro Node 18 ahead of any
user-installed runtime. Install pinned Node 22 and 24 once per Linux x86-64
guest, without replacing distro packages or existing user/service executables:

```sh
sudo ./providers/exe-dev/install-node-runtimes.sh
./providers/exe-dev/test-node-runtimes.sh
```

The installer verifies official Node.js archive SHA-256 pins, stores each
version under `/opt/theseus/node/v<version>`, and installs explicit launchers
in `/usr/local/bin`. Pins: v22.23.5 and v24.23.0; archive checksums are in the
installer, from https://nodejs.org/dist/v22.23.5/SHASUMS256.txt and
https://nodejs.org/dist/v24.23.0/SHASUMS256.txt.

Use the project-required lane, for example:

```sh
node22 --version
npm22 --version
node24 --version
npm24 --version
with-node22 npm ci
with-node24 npm test
with-node24 sh -c 'node --version && npm --version'
```

The `with-node*` launchers prepend the corresponding runtime directory for
the whole command and its children. The npm/npx aliases also select matching
Node, not the distro interpreter. Bare `node` is intentionally unchanged;
do not rely on it in a noninteractive guest command. No daemon, profile
rewrite, project dependency sharing, or service restart is required.
Project lockfiles still govern dependencies and native addon ABI compatibility.
Use native npm cache or locked project installs rather than downloading Node
through npx for each worktree.

For updates, review version and official SHA-256 pins together, rerun the
live acceptance, and retain old runtime versions until their consumers are
retired. For rollback, stop using the explicit launchers; existing distro and
user-local Node paths are unchanged. Retire the exact eight launcher files
and the two versioned directories only after checking ownership and consumers.

## Shared development tools and native MCP discovery (#86)

Run `theseus-doctor` first when a tool or cloud authorization appears absent.
The native noninteractive PATH differs from the interactive shell. The explicit
entry `theseus-run COMMAND` selects Node 22 and shared user toolchains; use
`theseus-run with-node24 COMMAND` for Node 24. Bare distro node/cargo/python
are intentionally not replaced.

After the Node runtime installer (#84), as the ordinary exedev user:

```sh
./providers/exe-dev/install-shared-tools.sh
./providers/exe-dev/test-shared-tools.sh
theseus-run npm --version
theseus-run with-node24 npm --version
az-owner account show
```

This reuses uv-managed Python 3.11.18, 3.13.18, 3.14.10 and distro Python
3.12; Ruff 0.17.6; locked Biome 2.6.6 and pnpm 11.3.0; ShellCheck 0.11.0;
rustup 1.29.3 / Rust 1.100.1 (minimal); elan 4.2.3 (manager only, no
default local Lean compiler). Existing tool managers
are reused rather than overwritten. New QA npm installs are in
`~/.local/opt/theseus-shared-tools`, pnpm uses its normal shared store.
SpecD 0.2.0 uses the same pinned shared-cache recipe as Repo Search at
eff27ed59049a311d13d99226fac2ffe819b3df9, in shared-tools/specd, with Node 22
and a native SQLite smoke check. Existing repository-specific installs are
not changed; native ABI and exact lock/runtime keys still matter. Old
cache targets may be retired only after their worktree consumers are gone.
Do not replace a project's pinned dependencies with global QA CLI versions.

**Lean runner-first (housekeeping #14).** Keep the lightweight elan manager
without installing a local Lean compiler by default. Formal research and
project QA use the existing hosted calculator/replay or project workflows
with exact source/version/cache and independently checked result receipts.
Exporter codegraph QA installs its own pinned Lean on the hosted runner.
The shared installer installs only the manager if missing; the shared smoke
check inspects manager availability and toolchain inventory without invoking
Lean or Lake. Check `elan toolchain list` before invoking a project pin:
elan may download it automatically. A local exception requires evidenced
runner insufficiency, explicit owner approval, owning Issue and retirement
trigger. Preserve source, evidence and project pins; retire unused approved
local versions using `elan toolchain uninstall <exact-version>` after
checking consumers and recoverability. Never change a pin to avoid an
installation. Existing explicit exceptions are not uninstalled by bootstrap.

The existing Azure, Google and Neon wrappers are also discoverable through
/usr/local/bin (ordinary exedev only). The installer assumes their separately
governed enrollment has already occurred; no new authorization or persistent
credential store is created. **For Azure use az-owner, not raw az login.**
A raw CLI auth error is not a diagnosis of the governed credential state.
The default toolchain install uses official pinned checksums for new manager
and ShellCheck downloads; existing working managers are reused. The installer
does not overwrite conflicting launcher names. To update an existing launcher,
review and migrate the exact old installed source before replacing it.
Rollback: stop using theseus-run and retire only verified owned launchers
and unused versioned tools. No service restarts or distro package changes.

## Scientific data and compute integrations (2026-12-07)

Both integrations are owner-enrolled native HTTP proxies on the governed
exe.dev VM. Use [Integrations UI](https://exe.dev/integrations) for enrollment;
credentials remain provider-side. Do not copy tokens to guest files, Git,
command arguments or chat. Recheck attachment through Reflection and actual
target responses; tags alone are not authentication evidence.

| Integration | Upstream | Injected headers | Guest endpoint |
|---|---|---|---|
| phonix-db | https://phonix-db.org | Authorization: Bearer (API key) | https://phonix-db.int.exe.xyz |
| mat3ra | https://mcp.mat3ra.com | X-Account-Id and X-Auth-Token | https://mat3ra.int.exe.xyz/mcp |

```bash
curl -fsS --max-time 10 https://reflection.int.exe.xyz/integrations |
  jq -e '([.integrations[] | select(.type=="http-proxy") | .name] |
  (index("phonix-db") != null and index("mat3ra") != null))'
```

### Phonix: authenticated data downloads

Generate the API key in the [Phonix account](https://phonix-db.org/account/).
The [download documentation](https://phonix-db.org/download.html) specifies
Bearer auth, CC BY 4.0, at most three concurrent downloads per IP and 10 MB/s
per download. Keep versioned release paths unchanged when replacing the host.
For the YAG reference (mp-3050, release v2026.03.28.1):

```bash
base=https://phonix-db.int.exe.xyz/ver2026.03.28.1/tar
curl -fsSI --max-time 15 "$base/data_0003001-0004000/mp-3050.tar.gz"
# In an explicitly selected research artifact directory:
curl -fS --max-time 300 -O "$base/data_0003001-0004000/mp-3050.tar.gz"
curl -fS --max-time 60 "$base/SHA256SUMS" -o Phonix-SHA256SUMS
grep -E '  (\./)?data_0003001-0004000/mp-3050\.tar\.gz$' Phonix-SHA256SUMS |
  sed -E 's#  (\./)?data_0003001-0004000/#  #' | sha256sum --strict -c -
```

Live 2026-12-07 HEAD returned HTTP 200 and 104398095 bytes. Earlier both
YAG archives were downloaded, gzip-tested and matched vendor checksums;
fresh local hashes agree:
- mp-3050.tar.gz: 9ff560314f5539c633043ec761a3169c59c1a20023ec6e627d8c4b8306599e14
- mp-3050-volrelax.tar.gz: 5a522babcce0ba5a2d0fa923b89e613acf6e4c84781fd48975b0298cedab2845

Raw archives remain in ~/workdata/phonix-yag-issue6-20261206, owned by
Materials Lab #6; do not commit them. See the [research receipt](https://github.com/TeaShaman-cyber/theseus-materials-lab/issues/6#issuecomment-7461414354).
Phonix is a data source, not a remote simulation engine.

### Mat3ra: remote materials simulation MCP

Owner creates the two API token values under [Account Preferences](https://docs.mat3ra.com/accounts/ui/preferences/api/).
The native HTTP proxy can inject both headers (repeatable header configuration).
Use the verified MCP endpoint, not the REST hostname or a separate SSH key.
The live server accepted JSON-RPC requests with application/json responses:

```bash
curl -fsS --max-time 20 https://mat3ra.int.exe.xyz/mcp \
  -H 'Content-Type: application/json' -H 'Accept: application/json' \
  --data-binary '{"jsonrpc":"2.0","id":1,"method":"tools/list"}' |
  jq -e '.result.tools | map(.name)'

curl -fsS --max-time 20 https://mat3ra.int.exe.xyz/mcp \
  -H 'Content-Type: application/json' -H 'Accept: application/json' \
  --data-binary '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"get_workflows","arguments":{"query":"phonon"}}}' |
  jq -e '.result | select(.isError == false) | .structuredContent.result'
```

Observed seven tools: get_workflows, get_material, save_material, create_job,
submit_job, job_status, get_property. Phonon workflows for Quantum ESPRESSO
and MatterSim returned successfully; get_material("silicon") returned mp-149.
A nonexistent job lookup returned application-level 404, consistent with auth
but not proof of actual job permissions. No credential output.

The [free compute conditions](https://docs.mat3ra.com/other/community-programs/)
allow individuals, cluster-101 only, queue D only, one node/job, up to 10 queued
jobs, default 10 GB disk. Core/time limits follow queue policy. Explicitly
select cluster-101 and D, one processor for the first tiny reference run; do
not use auto-selected or paid queues. Owner reports no payment card enrolled;
this is not independently verified billing state. Check actual job
configuration and free entitlement before submit; no paid compute or plan
upgrade authorized. Do not blindly retry create/submit after ambiguous results.
SSH access is separate and not needed. Record job ID, workflow, settings,
status and property readback in Materials Lab, not secrets.

References: [Mat3ra MCP docs](https://docs.mat3ra.com/mcp-server/overview/),
[Phonix release](https://phonix-db.org/ver2026.03.28.1/index.html),
[Materials Lab #17](https://github.com/TeaShaman-cyber/theseus-materials-lab/issues/17),
[Cloud Shell #88](https://github.com/TeaShaman-cyber/theseus-cloud-shell/issues/88).

### AiiDAlab: personal JupyterHub API (2026-12-07)

Owner enrolled a native HTTP proxy named `aiidalab`, targeting
`https://aiidalab-demo.materialscloud.io`, attached to the governed exe.dev VM.
After GitHub sign-in at [AiiDAlab demo](https://demo.aiidalab.io/), generate
a personal API token at [JupyterHub token page](https://aiidalab-demo.materialscloud.io/hub/token).
In the exe.dev HTTP Proxy custom header field use **one line**, not separate
lines or a Bearer value:

```text
Authorization: token YOUR_TOKEN
```

Only the owner enters the real token in the provider UI. Do not copy it to
chat, guest environment, Git or logs. Prefer own-server scoped access;
the enrolled token currently also has own-server lifecycle and token scopes,
so do not exercise those additional permissions without authorization.
Use the authenticated guest route:

```bash
curl -fsS --max-time 10 https://reflection.int.exe.xyz/integrations |
  jq -e 'any(.integrations[]; .name=="aiidalab" and .type=="http-proxy")'
base=https://aiidalab.int.exe.xyz
user_info=$(curl -fsS --max-time 15 "$base/hub/api/user")
server=$(printf '%s' "$user_info" | jq -er '.server | select(type=="string" and test("^/user/[A-Za-z0-9._-]+/$"))')
printf '%s' "$user_info" | jq '{kind, server, ready:([.servers[]? | .ready] | any)}'
curl -fsS --max-time 15 "$base${server}api/kernelspecs" |
  jq '{default,kernels:(.kernelspecs|keys)}'
curl -fsS --max-time 15 "$base${server}api/contents/apps" |
  jq '{type,entries:[.content[]|{name,type}]}'
```

Acceptance observed: initial HTTP 403 from JupyterHub 4.1.6 was resolved
after owner corrected the Authorization header format. Subsequent
authenticated /hub/api/user returned the intended personal server, ready.
Kernel specs returned Python 3 (ipykernel); contents API listed apps/home
and apps/quantum-espresso; three idle running Python kernels were visible.
No kernel was created, attached to, restarted or executed by this check.
Installed app directory is not proof of working Quantum ESPRESSO execution.
REST access is verified; WebSocket kernel channels, actual AiiDA/QE jobs,
compute limits and persistence are not yet qualified. Never reuse an
existing interactive kernel without checking ownership and purpose.

The public demo may reset user environments and has limited resources.
Do not treat its files as canonical storage; retain scientific results
in the governed research project, with provenance. Do not infer direct
AiiDA REST or SSH access from JupyterHub authorization. No paid resources,
new servers or persistent external services authorized by this receipt.
See [JupyterHub API docs](https://jupyterhub.readthedocs.io/en/stable/howto/rest.html),
[Jupyter Server API](https://jupyter-server.readthedocs.io/en/latest/developers/rest-api.html),
[Cloud Shell #90](https://github.com/TeaShaman-cyber/theseus-cloud-shell/issues/90)
and [Materials Lab #17](https://github.com/TeaShaman-cyber/theseus-materials-lab/issues/17).

## Look In infrastructure audit telemetry (2026-12-10)

[Provider documentation](https://exe.dev/docs/look-for-agents).
Issue [#106](https://github.com/TeaShaman-cyber/theseus-cloud-shell/issues/106).
Account collection enabled at 17:52:58 UTC, using provider-hosted storage.
Read-only integration `look`, type `look`, attached exclusively to
`vm:theseus-exe-shell-probe`; account scope user. No new credentials,
login, external S3 bucket, subscription or VM resource change.
Personal plan base price remained 1500 USD cents/month; own-bucket
entitlement false. Separate Look In fees and retention duration are
not explicitly established by the reviewed documentation. No guarantee
of future zero incremental charge is inferred from unchanged plan.

Verified DuckDB 1.5.5 access to all five Iceberg views. VM metrics and
SSH access rows observed for both VMs. At 17:55:28 UTC the provider's
newest control_plane_commands and integration_uses timestamps were
still null, despite ordinary control-plane reads and a successful
reviewer GitHub read after activation. Delivery of these channels is
not yet verified. HTTP request events were also not observed.
Collection begins at activation; no earlier incident recovery implied.
Provider documents best-effort delivery, not lossless audit.

### Read-only diagnosis

Recheck attachment by type, not guessed integration name.
From the primary VM, with the existing provider-held exe route:

```bash
curl -fsS --max-time 15 -X POST https://exe.int.exe.xyz/exec \
  --data-raw 'look status' | jq '{enabled,enabled_at,newest}'
curl -fsS --max-time 10 https://reflection.int.exe.xyz/integrations |
  jq '[.integrations[]|select(.type=="look")|{name,type}]'
duckdb -init providers/exe-dev/look.sql -csv -c "
  SELECT vm_name,count(*) AS samples,max(timestamp) AS newest
  FROM vm_metrics WHERE timestamp>=now()-INTERVAL 15 MINUTE
  GROUP BY vm_name;
  SELECT command_name,outcome,count(*) AS events
  FROM control_plane_commands WHERE timestamp>=now()-INTERVAL 15 MINUTE
  GROUP BY ALL;
  SELECT vm_name,integration_type,integration_name,status,outcome,
         count(*) AS events
  FROM integration_uses WHERE timestamp>=now()-INTERVAL 15 MINUTE
  GROUP BY ALL;"
```

The versioned SQL initializes an in-memory DuckDB session, using
the provider-signed endpoint without storing a credential.
Local deployed copy: `~/.config/theseus/look/look.sql`.
Keep queries time-bounded and inspect newest timestamps. Do not treat
empty results as proof of absence of actions. Log text, IP addresses,
actor identity and request paths can be sensitive; use aggregate
diagnostics and do not export raw records or grant other VMs access
without a separate scope decision. Look In is a provider audit source,
not an OTLP exporter or full application trace. Existing OTLP/Grafana
work is unchanged.
