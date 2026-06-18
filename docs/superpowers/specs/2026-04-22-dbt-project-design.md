# dbt Project Setup — Design Spec

**Date:** 2026-04-22
**Author:** Brandon Dong

## Overview

Scaffold a dbt project named `basket_craft` inside the existing pipeline repo. The project will connect to Snowflake (`BASKET_CRAFT.RAW`) and transform the 8 raw tables loaded by `pipeline/snowflake_load.py`.

## Goals

- Initialize `basket_craft/` dbt project at the repo root via `dbt init`
- Configure a Snowflake profile at `~/.dbt/profiles.yml` (outside the repo — credentials never committed)
- Add generated directories to `.gitignore`

## Non-Goals

- Writing any dbt models (next session)
- CI/CD for dbt runs

## Directory Structure

```
basket-craft-pipeline/
├── basket_craft/          ← created by dbt init
│   ├── models/
│   ├── tests/
│   ├── seeds/
│   ├── dbt_project.yml
│   └── ...
├── pipeline/
├── tests/
└── ...
```

## Scaffold Command

```bash
dbt init basket_craft --adapter snowflake
```

Run from the repo root. The `--adapter snowflake` flag selects the adapter non-interactively.

## Snowflake Profile

Stored at `~/.dbt/profiles.yml` (never committed). Uses the same Snowflake credentials as `pipeline/snowflake_load.py`:

```yaml
basket_craft:
  target: dev
  outputs:
    dev:
      type: snowflake
      account: "{{ env_var('SNOWFLAKE_ACCOUNT') }}"
      user: "{{ env_var('SNOWFLAKE_USER') }}"
      password: "{{ env_var('SNOWFLAKE_PASSWORD') }}"
      role: "{{ env_var('SNOWFLAKE_ROLE') }}"
      warehouse: "{{ env_var('SNOWFLAKE_WAREHOUSE') }}"
      database: "{{ env_var('SNOWFLAKE_DATABASE') }}"
      schema: analytics
```

Target schema is `analytics` (dbt outputs go here, not into `raw`).

## .gitignore Additions

```
basket_craft/target/
basket_craft/dbt_packages/
basket_craft/logs/
```

## Verification

```bash
cd basket_craft && dbt debug
```

Expected: all connection checks pass.
