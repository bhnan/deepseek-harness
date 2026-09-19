# Mini Program live integration and prototype completion

English | [中文](intent.zh.md)

Status: scope accepted. Owner: 边浩男.

## Starting point and goal

Continue from [001 mobile workbench](../001-mobile-workbench/intent.md) and the user-reported Mini Program prototype. Complete live integration and placeholder content in the existing code. Developer-tool execution remains independently unverified; portfolio, signal, and semester views are placeholders, drawer times and cloud status are synthetic, and device preview awaits a formal AppID.

## Scope

- Integrate gateway authentication, DSH Workspace, sessions, and streaming interactions.
- Connect trading, calendar, and student portfolio sources; complete portfolio, signal, and semester views.
- Use real update times and connectivity, distinguishing loading, empty records, unavailable integration, and failures.
- Configure the formal AppID and networking; perform device validation, web regression, and release preparation.

Preserve existing PC and mobile-browser entries and workflows. Prefer the implemented prototype's stack; rebuilding the prototype, migrating web pages, and a new H5 application are outside scope. Subsequent delivery records belong here; 001 remains a reference.

## Success criteria

The Mini Program operates real sessions and displays source data, retries without duplicate sends, and recovers history after reconnecting. Placeholder views become usable and status values are real. Device validation and existing-web regression have recorded evidence. Production release requires explicit authorization.
