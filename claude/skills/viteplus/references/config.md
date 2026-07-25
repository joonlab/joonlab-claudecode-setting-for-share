# vite.config.ts Configuration Reference

## Unified Config Structure

```typescript
import { defineConfig } from 'vite-plus';

export default defineConfig({
  // Standard Vite options
  server: { port: 3000 },
  build: { outDir: 'dist' },
  plugins: [],

  // Vite+ integrated config blocks
  test: {
    // Vitest config
    include: ['**/*.{test,spec}.{js,ts,jsx,tsx}'],
    environment: 'jsdom',
  },

  lint: {
    // Oxlint config
    ignorePatterns: ['dist/**'],
    options: {
      typeAware: true,
      typeCheck: true,
    },
    rules: {
      // ESLint-compatible rule names
    },
  },

  fmt: {
    // Oxfmt config
    ignorePatterns: ['dist/**'],
    singleQuote: true,
    semi: true,
    sortPackageJson: true,
  },

  run: {
    // Task runner config
    tasks: {
      'custom-task': { command: 'echo hello' },
    },
    cache: true,
    enablePrePostScripts: false,
  },

  pack: {
    // tsdown config for library packaging
    dts: true,
    format: ['esm', 'cjs'],
    sourcemap: true,
    exe: false, // true for standalone binaries
  },

  staged: {
    // Pre-commit check mappings
    '*.{ts,tsx}': 'vp check --fix',
    '*.css': 'vp fmt',
  },
});
```

## Config Block Details

### test (Vitest)
- Jest-compatible API
- `environment`: 'node' | 'jsdom' | 'happy-dom'
- `coverage`: provider, include/exclude patterns
- `browser`: { enabled: true } for browser-mode tests

### lint (Oxlint)
- 600+ ESLint-compatible rules
- `typeAware: true` enables type-based lint rules
- `typeCheck: true` runs tsc-equivalent checks
- 50-100x faster than ESLint

### fmt (Oxfmt)
- Prettier-compatible formatting
- `singleQuote`, `semi`, `tabWidth`, `printWidth`
- 30x faster than Prettier

### run (Vite Task)
- Dependency-aware execution across workspace packages
- Automated input tracking for caching
- `vp cache clear` to reset cache

### pack (tsdown)
- `dts: true` generates TypeScript declarations
- `format: ['esm', 'cjs']` dual module output
- `exe: true` creates standalone Node.js binaries
- Automatic `package.json` exports generation
