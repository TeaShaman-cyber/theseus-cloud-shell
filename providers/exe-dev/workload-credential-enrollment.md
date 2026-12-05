# Scoped workload credential enrollment

Operator recipe; not a grant of authority. Apply the installed Project
Contract and current Cloud Shell rules. Reuse an already authorized source
role, integration and destination secret facility where suitable. Do not
create credentials, rotate passwords or widen access merely for convenience.

## Workflow

1. **Preflight (read-only).** Verify the current VM, source account, exact
   workload role, destination resource and expected secret names through
   their native provider surfaces. Prefer metadata over secret values.
   Inspect the documented update semantics (especially whether arrays are
   replaced rather than merged). Unexpected existing entries or concurrent
   changes require reconciliation, not overwriting.
2. **Explicit enrollment.** Use the provider-supported secret management
   operation in the authorized operator context. Keep the approved target,
   source scope and intended change visible; require explicit authorization
   for a new grant. Reuse established keyring-backed operator wrappers.
   Avoid manual copying where a supported enrollment mechanism is available.
   Do not place credentials in chat, command arguments, logs, Git, or
   persistent temporary files. Do not export unrelated secrets unnecessarily.
3. **Preserve configuration.** Add only the approved entries. Existing
   credentials, references, permissions, workload image and trigger remain
   unchanged unless separately authorized. If the provider cannot preserve
   unrelated configuration, stop and resolve that boundary before writing.
4. **Verify independently.** Read destination metadata separately: expected
   names and references, prior entries retained and successful provisioning.
   Then perform a bounded authenticated workload test using the enrolled
   reference. Metadata alone does not prove the secret is correct or usable.
   Record the two acceptance levels separately; do not log credentials.
5. **Repeat safely.** A helper should have a read-only preflight, narrowly
   scoped target, synthetic tests for preservation and cancellation, and
   no-op behavior when the desired state is already present. On timeout or
   ambiguous failure, read back before considering further action. A host
   refusal is not authorization to retry through a different surface.
   Respect required approvals and refusals; record the actual unresolved
   operation, not guesses about its cause.

Keep the operator's next action simple; avoid new credential stores or
general-purpose secret-copy utilities. A recipe is not standing permission
to transfer credentials between arbitrary services.

## Observed case: Neon to Azure Container Apps Job (2026-12-05)

Session Search used the existing restricted Neon serving role and its
native SQL/HTTPS interface. The role's existing source lookup was tested
without granting raw table SELECT. The owner was responsible for secret
enrollment in the existing private Azure Job. Synthetic checks of the
task-specific helper passed for preservation, cancellation and no-op
behavior; the live preflight was read-only.

Independent Azure metadata readback after the owner enrollment showed
three intended new secret names, both prior names and references retained,
and provisioning state Succeeded. This verifies configuration presence,
not the secret contents, execution of the helper itself, or authenticated
source reads from the Job. Those data-plane checks remain separate.
No new Neon roles or keys were needed for this observed route.

Related: [Cloud Shell #81](https://github.com/TeaShaman-cyber/theseus-cloud-shell/issues/81).
Provider-specific authority and current settings must be checked again for
another workload. Do not generalize this observation into a mechanism for
avoiding security controls.
