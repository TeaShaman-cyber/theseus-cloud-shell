# Scoped Neon → Azure Job connection-string bridge

Follow-up to [#110](https://github.com/TeaShaman-cyber/theseus-cloud-shell/issues/110): [#112](https://github.com/TeaShaman-cyber/theseus-cloud-shell/issues/112).
Uses the existing governed exe.dev Neon CLI profile, the managed
`/usr/local/bin/neon` Node 22 launcher, and `az-owner`; no new secret store,
cloud resource, grant, or paid service. Invoking `~/.local/bin/neon` directly
can pick up system Node 18 and fail before reading Neon.

## What it does

`neon_azure_job_bridge.py` obtains **one explicit PostgreSQL connection URI**
for a selected Neon project, branch, database and role, keeps it in process
memory, and passes it via stdin to the restricted `az-owner
job-secret-set-stdin` subcommand. The latter runs Azure CLI internally under
the existing ephemeral Azure operator context. The URI is not passed through
OS argv, printed, persisted as a file, or returned in the receipt. Provider
stderr/stdout are suppressed at the credential boundary. This does **not**
guarantee eradication from process memory or Azure-side telemetry.

The default mode is a read-only Azure Job preflight:

```sh
python3 providers/exe-dev/neon_azure_job_bridge.py \
  --project-id example-project-123 --branch br-example-123 \
  --role-name example_reader --database-name example_db \
  --resource-group rg-example --job-name example-job \
  --secret-name neon-metadata
```

The same command with `--apply` is a **stateful enrollment**. It requires
separate current authorization and host approval and should only be used
after explicit operator inspection of the named source role and destination.
Do not replay a refused operation through this route.

## Invariants and limits

- Existing Job secret names and references are inventoried before enrollment;
  independently read back afterward. Missing/dangling refs or a lossy update
  causes failure/AMBIGUOUS, never a blind retry.
- Metadata cannot prove that the *value* was installed correctly, nor can it
  prove equality on repetition. A bounded authenticated workload check is
  still required for complete acceptance. Existing-name updates may change
  an unknown value even if the name list stays identical.
- The restricted bridge supports **only Neon PostgreSQL connection URIs**,
  not arbitrary CLI output, router bearer tokens, API keys, or passwords.
- The code has no hard timeout on the `az-owner` process because that wrapper
  owns cleanup of the temporary Azure login directory. A hung process is not
  automatically retried.
- A successful synthetic test does not certify live secret enrollment. Do not
  run a live `--apply` simply to validate software correctness.
- The `az-owner` runtime projection must be installed by its established
  governed deployment path before this command can work live; a Git commit
  by itself does not install it.
- Do not use `--debug`, tracing wrappers, or shell history that captures
  secret-bearing process streams. Never log the connection URI.

## Offline verification

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v \
  tests.test_neon_azure_job_bridge tests.test_az_owner_secret_stdin
python3 tools/dev/check.py
```

Uses fakes and synthetic fixture URIs, not live credentials. The read-only
preflight can then be checked against an authorized existing Job.
