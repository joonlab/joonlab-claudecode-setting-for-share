---
name: viteplus
description: >
  Vite+ (vp) 통합 프론트엔드 툴체인을 사용한 프로젝트 생성, 개발, 빌드, 테스트, 코드 품질 관리.
  Activate when: (1) user requests creating a new frontend/web project ("프로젝트 만들어줘",
  "새 프로젝트", "앱 만들어줘", "React 프로젝트", "Vue 프로젝트", "SPA 만들어줘"),
  (2) user mentions "vite+", "viteplus", "vp create", "vp" commands,
  (3) user asks to scaffold, check, test, or build a Vite-based project,
  (4) user is in a directory containing vite-plus in package.json.
  Provides automated project scaffolding with `--agent claude --no-interactive`,
  unified check/test/build workflows, and vite.config.ts configuration guidance.
---

# Vite+ (vp) Skill

## Prerequisites

Verify `vp` is installed: `vp --version`. If missing:
```bash
curl -fsSL https://vite.plus | bash && source ~/.zshrc
```

## Workflow 1: Create New Project

### Template Decision Table

| User wants | Command |
|-----------|---------|
| React app | `vp create vite --directory <name> --agent claude --no-interactive -- --template react-ts` |
| Vue app | `vp create vite --directory <name> --agent claude --no-interactive -- --template vue-ts` |
| Svelte app | `vp create svelte --directory <name> --agent claude --no-interactive` |
| Solid app | `vp create vite --directory <name> --agent claude --no-interactive -- --template solid-ts` |
| Vanilla TS | `vp create vite --directory <name> --agent claude --no-interactive -- --template vanilla-ts` |
| Next.js | `vp create create-next-app --directory <name> --agent claude --no-interactive` |
| Nuxt | `vp create create-nuxt --directory <name> --agent claude --no-interactive` |
| npm library | `vp create vite:library --directory <name> --agent claude --no-interactive` |
| Monorepo | `vp create vite:monorepo --directory <name> --agent claude --no-interactive` |

### Full Scaffolding Flow

```bash
# 1. Create (always use --agent claude --no-interactive)
vp create vite --directory my-app --agent claude --no-interactive -- --template react-ts

# 2. Enter project and install
cd my-app && vp install

# 3. Verify
vp check && vp build
```

Key flags:
- `--agent claude` generates Claude Code instruction files
- `--no-interactive` enables fully automated execution
- `--hooks` sets up pre-commit hooks (default in non-interactive mode)

## Workflow 2: Develop & Iterate

After code edits, run the unified quality check:

```bash
vp check --fix    # Format + lint + type-check + auto-fix
vp test           # Run tests
vp build          # Production build
```

### Post-Edit Quality Loop

After writing or modifying code, always run:
```bash
vp check --fix && vp test && vp build
```

## Workflow 3: Migrate Existing Vite Project

```bash
cd /path/to/existing-vite-project
vp migrate --agent claude --no-interactive
vp install && vp check && vp test && vp build
```

## Command Quick Reference

| Command | Purpose |
|---------|---------|
| `vp create` | Create new project |
| `vp migrate` | Migrate existing Vite project |
| `vp install` | Install dependencies (auto-detects PM) |
| `vp dev` | Dev server with HMR |
| `vp check` | Format + lint + type-check |
| `vp check --fix` | Auto-fix all fixable issues |
| `vp test` | Run tests (Vitest) |
| `vp build` | Production build |
| `vp pack` | Package library for npm |
| `vp run <task>` | Run task with caching |
| `vp add <pkg>` | Add dependency |
| `vp env` | Manage Node.js version |

## Configuration

All config in `vite.config.ts` using `defineConfig` from `vite-plus`. For detailed config structure, see `references/config.md`.

## Key Tips

- Always use `--agent claude` when creating projects for Claude Code integration
- `vp check --fix` is the single most useful command after editing code
- Package manager is auto-detected from lockfiles (pnpm/npm/yarn)
- `vp env pin <version>` pins Node.js version for the project
