# dbt Project Setup Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Scaffold a `basket_craft` dbt project in the repo root, configure a Snowflake connection profile, and verify `dbt debug` passes.

**Architecture:** `dbt init` creates the project scaffold at `./basket_craft/`. The Snowflake connection profile lives at `~/.dbt/profiles.yml` (outside the repo — never committed). `.gitignore` is updated to exclude dbt build artifacts.

**Tech Stack:** `dbt-core 1.11.8`, `dbt-snowflake 1.11.4`, Snowflake (`BASKET_CRAFT` database)

---

## File Map

| Action | Path | Responsibility |
|---|---|---|
| Create (via dbt init) | `basket_craft/` | dbt project scaffold |
| Create | `~/.dbt/profiles.yml` | Snowflake connection profile (not committed) |
| Modify | `.gitignore` | Exclude dbt build artifacts |

---

## Task 1: Initialize the dbt Scaffold

**Files:**
- Create: `basket_craft/` (entire directory tree, created by dbt)

> Note: `dbt` is not on PATH in the bash shell. Use the full Windows path to the executable throughout this plan: `C:\Users\brand\AppData\Local\Python\pythoncore-3.14-64\Scripts\dbt.exe`

- [ ] **Step 1: Run dbt init from the repo root**

```bash
cd /c/Users/brand/isba-4715/basket-craft-pipeline
"C:\Users\brand\AppData\Local\Python\pythoncore-3.14-64\Scripts\dbt.exe" init basket_craft --adapter snowflake
```

Expected output: dbt prints scaffold creation messages and exits without interactive prompts. A `basket_craft/` directory now exists in the repo root.

- [ ] **Step 2: Verify the scaffold was created**

```bash
ls basket_craft/
```

Expected: `dbt_project.yml  models/  tests/  seeds/  analyses/  macros/  snapshots/`

- [ ] **Step 3: Verify profile name in dbt_project.yml**

```bash
grep "^profile" basket_craft/dbt_project.yml
```

Expected output: `profile: 'basket_craft'`

This must match the profile name we create in Task 2.

- [ ] **Step 4: Commit the scaffold**

```bash
git add basket_craft/
git commit -m "feat: initialize basket_craft dbt project scaffold"
```

---

## Task 2: Create the Snowflake Connection Profile

**Files:**
- Create: `~/.dbt/profiles.yml`

> `~/.dbt/profiles.yml` lives outside the repo and is never committed. It holds your local Snowflake credentials.

- [ ] **Step 1: Create the `~/.dbt/` directory if it doesn't exist**

```bash
mkdir -p ~/.dbt
```

- [ ] **Step 2: Create `~/.dbt/profiles.yml`**

Write this file to `~/.dbt/profiles.yml` (replace each value with the actual credential from your `.env` file — do NOT commit this file):

```yaml
basket_craft:
  target: dev
  outputs:
    dev:
      type: snowflake
      account: JEXAYDZ-UPC21225
      user: brandondong
      password: <your SNOWFLAKE_PASSWORD from .env>
      role: basket_craft_loader
      warehouse: basket_craft_wh
      database: basket_craft
      schema: analytics
      threads: 4
```

The profile name `basket_craft` matches what `dbt_project.yml` declares on its `profile:` line. The `schema: analytics` means dbt will write its output tables to `BASKET_CRAFT.ANALYTICS` — separate from the raw source tables in `BASKET_CRAFT.RAW`.

- [ ] **Step 3: Load env vars and run `dbt debug`**

Source your `.env` file so env vars are available, then verify the connection:

```bash
set -a && source /c/Users/brand/isba-4715/basket-craft-pipeline/.env && set +a
cd /c/Users/brand/isba-4715/basket-craft-pipeline/basket_craft
"C:\Users\brand\AppData\Local\Python\pythoncore-3.14-64\Scripts\dbt.exe" debug
```

Expected output (all checks green):
```
Configuration:
  profiles.yml file [OK found and valid]
  dbt_project.yml file [OK found and valid]

Required dependencies:
  - git [OK found]

Connection:
  account: JEXAYDZ-UPC21225
  user: brandondong
  database: basket_craft
  warehouse: basket_craft_wh
  role: basket_craft_loader
  schema: analytics
  Connection test: [OK connection ok]

All checks passed!
```

If any check fails, verify the value in `~/.dbt/profiles.yml` matches your `.env` file exactly.

---

## Task 3: Update .gitignore and Finalize

**Files:**
- Modify: `.gitignore`

- [ ] **Step 1: Add dbt artifact directories to `.gitignore`**

Add these lines at the bottom of `.gitignore` (in the repo root):

```
# dbt
basket_craft/target/
basket_craft/dbt_packages/
basket_craft/logs/
```

- [ ] **Step 2: Verify the entries are ignored**

```bash
cd /c/Users/brand/isba-4715/basket-craft-pipeline
git check-ignore -v basket_craft/target basket_craft/dbt_packages basket_craft/logs
```

Expected: each path is reported as ignored by `.gitignore`.

- [ ] **Step 3: Confirm `~/.dbt/profiles.yml` is NOT in the repo**

```bash
git status
```

Expected: `~/.dbt/profiles.yml` does not appear in the output (it's outside the repo entirely).

- [ ] **Step 4: Commit**

```bash
git add .gitignore
git commit -m "chore: add dbt artifact directories to .gitignore"
```
