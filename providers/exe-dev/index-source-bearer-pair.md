# Scoped Session Search index-source bearer enrollment

Tracking: [Cloud Shell #115](https://github.com/TeaShaman-cyber/theseus-cloud-shell/issues/115)
and [Session Search #540](https://github.com/TeaShaman-cyber/theseus-session-search-lab/issues/540).

This is **not** the PostgreSQL connection-URI bridge from #112. It enrolls
a new **distinct** bearer for one already-existing isolated Neon Function
and an existing Azure Container Apps Job. No credentials in agent command
arguments, Git, files, shell history, stdout, stderr or result receipt.

## Use

Default command performs read-only preflight:

```sh
python3 providers/exe-dev/index_source_pair.py \
  --project-id PROJECT_ID --branch-id BRANCH_ID --function FUNCTION_SLUG \
  --group EXISTING_AZURE_GROUP --job EXISTING_AZURE_JOB
```

Adding `--apply` makes **two scoped provider mutations** and binds the
Azure environment reference after an authenticated no-write probe.
Run only after current authorization. No automatic retries of failed or
ambiguous writes; an ambiguous state is a stop/inspection point.
Never reroute a host-refused operation through this command.

Mechanics: cryptographic random token in process memory; existing
`az-owner job-secret-set-stdin`; Neon management API deployment update
with only `environment` (current source bundle and other variables
inherited); await independently observed active deployment change;
a POST of invalid `{}` to the protected endpoint must yield HTTP 400
with the token (401 means auth failed); then set Azure Job secretref
`SESSION_SEARCH_INDEX_SOURCE_TOKEN=secretref:index-source-token`.
Read back all existing names and references unchanged.

The authenticated 400 verifies the bearer gate, **not** downstream DB
authorization or any real source fetch. Verify one bounded indexing
batch and the writer release before scaling the job.

No new services, Key Vault, Grafana modifications or role grants.
Source API: https://neon.com/docs/reference/api/functions/create-project-branch-function-deployment

QA: `python3 tools/dev/check.py` and focused
`python3 -m unittest -v tests.test_index_source_pair`.
