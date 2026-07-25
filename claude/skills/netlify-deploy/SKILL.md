---
name: netlify-deploy
description: Deploy web projects to Netlify using CLI. This skill should be used when the user requests to deploy a website, web app, or static files to Netlify, or asks about Netlify deployment. Triggers include "Netlify 배포", "deploy to Netlify", "Netlify에 올려줘", or similar deployment requests.
---

# Netlify Deploy

## Overview

Deploy web projects to Netlify using the Netlify CLI. Supports static HTML sites, React/Vue/Next.js builds, and any web project. Handles both new site creation and updates to existing sites.

## Credentials

Credentials are stored in `references/credentials.md`. Read this file to get the access token and account slug before any deployment operation.

## Deployment Workflow

### Step 1: Verify Netlify CLI Installation

```bash
which netlify || npm install -g netlify-cli
```

### Step 2: Analyze Project Structure

Before deployment, analyze the project folder to determine:

1. **Static HTML site**: Contains `index.html` at root → deploy root folder (`.`)
2. **React/Vue (Vite)**: Contains `package.json` with vite → build output is `dist/`
3. **Create React App**: Contains `package.json` with react-scripts → build output is `build/`
4. **Next.js static export**: Contains `next.config.js` → build output is `out/`
5. **Custom build**: Check `package.json` for build script and output directory

For projects requiring build:
```bash
cd <project-folder> && npm install && npm run build
```

### Step 3: Create New Site (if needed)

To create a new site with a specific name:

```bash
NETLIFY_AUTH_TOKEN="<token>" netlify sites:create --name "<site-name>" --account-slug "<account-slug>" --disable-linking
```

The output provides:
- **Site URL**: `https://<site-name>.netlify.app`
- **Site ID**: Used for subsequent deployments

### Step 4: Deploy

For production deployment:

```bash
cd <project-folder> && NETLIFY_AUTH_TOKEN="<token>" netlify deploy --prod --dir=<output-dir> --site="<site-id>"
```

Parameters:
- `--prod`: Deploy to production (main URL)
- `--dir`: Build output directory (`.`, `dist`, `build`, etc.)
- `--site`: Site ID from creation step or existing site

### Step 5: Verify and Report

After successful deployment, report:
- Production URL: `https://<site-name>.netlify.app`
- Admin URL: `https://app.netlify.com/projects/<site-name>`

## Common Operations

### List Existing Sites

```bash
NETLIFY_AUTH_TOKEN="<token>" netlify sites:list
```

### Update Existing Site

```bash
cd <project-folder> && NETLIFY_AUTH_TOKEN="<token>" netlify deploy --prod --dir=<output-dir> --site="<site-id-or-name>"
```

### Preview Deployment (Draft)

Omit `--prod` flag to create a draft deployment with a unique preview URL:

```bash
NETLIFY_AUTH_TOKEN="<token>" netlify deploy --dir=<output-dir> --site="<site-id>"
```

### Delete Site

```bash
NETLIFY_AUTH_TOKEN="<token>" netlify sites:delete <site-id> --force
```

## Build Output Directory Reference

| Project Type | Build Command | Output Dir |
|--------------|---------------|------------|
| Static HTML | (none) | `.` |
| Vite (React/Vue) | `npm run build` | `dist` |
| Create React App | `npm run build` | `build` |
| Next.js (export) | `npm run build` | `out` |
| Gatsby | `npm run build` | `public` |
| Hugo | `hugo` | `public` |
| Jekyll | `jekyll build` | `_site` |

## Error Handling

### "Site name already taken"
Choose a different site name or deploy to the existing site using its ID.

### "Unauthorized"
Verify the access token in `references/credentials.md` is valid.

### "Build failed"
Run `npm install` first, then check for build errors with `npm run build`.
