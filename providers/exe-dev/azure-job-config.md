# Azure Container Apps Job configuration inventory

Scope: [#110](https://github.com/TeaShaman-cyber/theseus-cloud-shell/issues/110),
following [the scoped enrollment recipe (#81)](workload-credential-enrollment.md).
The live wrapper is read-only. The replacement-collection model is strictly
offline; no live update adapter, credential retrieval or transfer is provided.

## Operator workflow

Run on the governed exe.dev shell, selecting the existing resource explicitly:

```sh
python3 providers/exe-dev/azure_job_config.py \
  --resource-group example-group --name example-job \
  --expect-name example-secret --expect-ref example-secret
```

The program invokes the existing installed `az-owner` wrapper with a fixed
`containerapp job show` command and a JMESPath metadata projection. It does
not call the secret listing/showing commands, start a Job, or request values.
Target names must satisfy a conservative ASCII allowlist; invalid resource
group or Job names are rejected before invoking the provider. The caller does
not impose a hard subprocess timeout: az-owner must exit normally to clean up
its temporary credential context. The helper does not guarantee a maximum
wall-clock duration. A hung invocation is unresolved; do not force-kill or
blindly retry it.
Output is restricted to names, referenced names, provisioning status and
missing/dangling names. References cover container and init-container env,
registry password references, event-trigger scaling rule authentication, and
explicit or implicit-all secret volumes. See the [Jobs response schema](https://learn.microsoft.com/en-us/rest/api/resource-manager/containerapps/jobs/get?view=rest-resource-manager-containerapps-2025-07-01).
Absent names metadata is a failure, not proof of an empty collection.
References are checked as sets, not exact container-to-variable bindings;
this is not a full configuration drift detector. An empty expectation means
inventory plus consistency validation, not proof of workload readiness.

See Microsoft Learn: [Job show](https://learn.microsoft.com/en-us/cli/azure/containerapp/job?view=azure-cli-latest#az-containerapp-job-show)
and [Job secret operations](https://learn.microsoft.com/en-us/cli/azure/containerapp/job/secret?view=azure-cli-latest).
The latter documents individual create/update requests; the offline model
deliberately assumes collection replacement to test preservation, not to
assert that the fake reproduces every Azure CLI or API version.

Before and after any separately authorized operator enrollment, read the
inventory independently and compare prior names/references with expected
additions. Do not retry a blocked or ambiguous write. Any enrollment remains
operator-controlled under #81 and provider/host approval boundaries. The
metadata result does not verify secret contents or authenticated data-plane
access. Those checks are separate. No Key Vault, new resources or permissions
are necessary for this inventory.

## Offline QA

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v tests.test_azure_job_config
python3 tools/dev/check.py
# Additional provider-shaped projection test, using jmespath==1.0.1:
PYTHONDONTWRITEBYTECODE=1 python3 tools/dev/check_azure_job_projection.py
```

The synthetic adapter accepts only fixture-labelled inputs; it is in-memory
and has no network operations. It models preserving unrelated entries and
references, repeated identical updates (no second write), provider failure
without retry and independent readback detecting a lossy replacement. An
invalid initial inventory prevents the synthetic write. Post-write metadata
must match the exact expected name and reference sets. A failed write receipt
reports whether the synthetic readback is unchanged, without asserting that
real provider failures are atomic.
Receipts distinguish PLANNED, EXECUTED, FAILED and VERIFIED; a no-op has no
EXECUTED state. Diagnostics never include fixture values or provider stderr.
