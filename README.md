# Theseus Cloud Shell

A single, provider-neutral home for **tested remote Linux / MCP engineering experience** across Theseus. When a new cloud-shell provider appears, add a provider adapter here rather than starting another repository.

**Governance:** [Theseus Project Contract](https://github.com/TeaShaman-cyber/theseus-research/blob/main/governance/chatgpt-project-contract.yaml) remains the source of authority. Cloud Shell owns operational guidance and reusable code, **not** project permission or provider secrets.

## Start here

- [AGENTS.md](AGENTS.md) — thin agent entrypoint.
- [RULES.md](RULES.md) — portable runtime invariants.
- [Exe.dev](providers/exe-dev/README.md) — current preferred cloud-shell route, observable limits, credential lifecycle.
- [Fly Sprites](providers/sprites/README.md) — provider adapter; original evidence stays in [theseus-sprites](https://github.com/TeaShaman-cyber/theseus-sprites).
- [MarcoPolo](providers/marcopolo/README.md) — legacy/fallback adapter; original evidence stays in [marcopolo-cookbook](https://github.com/TeaShaman-cyber/marcopolo-cookbook).
- [Native GitHub](modules/github/README.md) — reusable `git`/`gh` and API acceptance boundaries.
- [Repository map](docs/repository-map.md) — exact-SHA, derived navigation artifacts, based on [Session Search #152](https://github.com/TeaShaman-cyber/theseus-session-search-lab/issues/152).

## Connected cloud platforms

The governed exe.dev shell is also an operator surface for external cloud platforms, not just a remote Linux host. The following platform-level routes are accepted; service-specific authorization and live billing must be verified for each intended operation.

- **Microsoft Azure** — [Azure control plane](providers/exe-dev/README.md#current-infrastructure), certificate-backed `az-owner` CLI; subscription-level operator identity verified.
- **Google Cloud (GCP)** — [Google Cloud control plane](providers/exe-dev/README.md#google-cloud-control-plane-2026-12-02), keyring-backed `gcloud` CLI and authenticated REST API; project discovery and billing inventory verified. Google Drive is a separate, already verified use of the same credential, not the limit of the platform integration.

These are connected cloud platforms accessed from exe.dev, not additional cloud-shell execution providers.

Historical coordination: [Theseus Research #106](https://github.com/TeaShaman-cyber/theseus-research/issues/106), [exe.dev #112](https://github.com/TeaShaman-cyber/theseus-research/issues/112), [consolidation #113](https://github.com/TeaShaman-cyber/theseus-research/issues/113).

The Git repo contains source and verified runbooks, **not** VM filesystems, OAuth secrets, private backups, or live credentials. An installed plugin/runtime is a separate state and requires independent readback.

Run the offline source check with `python3 tools/dev/check.py`.
