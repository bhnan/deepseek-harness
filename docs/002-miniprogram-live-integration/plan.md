# Remaining delivery plan

English | [中文](plan.zh.md)

Status: draft

The user requested a separate 002 SDLC requirement. Prototype completion is user-reported; this turn delivers documentation without verifying implementation or deployment. The [specification](spec.md) guides subsequent implementation.

## Execution order

- [ ] Locate the existing prototype repository, branch, launch command, and build output; record developer-tool checks.
- [ ] Verify deployed DSH APIs and authentication, fields, and failure behavior of the three dashboard sources.
- [ ] Connect owner authentication, real Workspaces, and complete session interactions; verify retries, cancellation, and recovery.
- [ ] Connect dashboard sources, replace synthetic timestamps/status, and complete portfolio, signal, and semester views.
- [ ] Obtain the formal AppID and configure required networking; complete device validation.
- [ ] Record focused tests, builds, and independent review; verify existing web workflows.
- [ ] Prepare version records and rollback steps; release and verify after explicit authorization.

Placeholder views can first use synthetic fixtures; the formal AppID does not block gateway or API development. Inspect actual code to determine reusable prototype elements.

## Completion and rollback

Record actual commands, outcomes, and unresolved issues for each step. Mark completed only after full acceptance and planned deployment; until then update this requirement's three documents directly. Roll back compatible Mini Program and access-service versions independently of existing web applications, preserving sessions and dashboard data.
