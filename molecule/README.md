# Molecule scaffold

`default/` is the template scenario for the collection's roles. To add a
scenario for a role, copy this directory to
`roles/<role>/molecule/<scenario>/`, point `converge.yml` at the role and
`verify.yml` at its assertions, then run molecule from the role directory,
with the collection staged under `ANSIBLE_COLLECTIONS_PATH` so that
`zaephor.drivers.<role>` resolves.

The scaffold uses molecule's `default` driver and the `ansible` verifier:
molecule provisions nothing, so the platform names are the hosts the
scenario converges on. Keep them under `example.com` until real test
endpoints exist; never commit real hostnames or credentials. The `default`
driver connects to its platforms locally, and the scaffold's converge and
verify playbooks only print that no role was tested, so `molecule test`
succeeds from the repository root before any real endpoint is configured.
