"""Check sandbox passthrough logic."""
from temporalio.worker.workflow_sandbox import SandboxedWorkflowRunner, SandboxRestrictions

r = SandboxRestrictions.default
r2 = r.with_passthrough_modules("agent_framework", "temporalio.contrib.agent_framework")
print("passthrough_modules (relevant subset):")
for m in sorted(r2.passthrough_modules):
    if "agent" in m or "contrib" in m or "temporal" in m.lower():
        print(f"  {m}")

# Check if our module would match
for m in [
    "temporalio.contrib.agent_framework._temporal_aware_chat_client",
    "agent_framework._tools",
    "temporalio.contrib.agent_framework",
    "temporalio.contrib",
    "temporalio",
]:
    matched = any(m == p or m.startswith(p + ".") for p in r2.passthrough_modules)
    print(f"  {m}: passthrough={matched}")

# Check if temporalio itself is in invalid_modules
print("\ninvalid_module_members (temporal-related):")
for m in sorted(r2.invalid_module_members.keys()):
    if "temporal" in m.lower():
        print(f"  {m}: {r2.invalid_module_members[m]}")
