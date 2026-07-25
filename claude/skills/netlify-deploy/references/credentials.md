# Netlify Credentials

## Access Token

토큰은 macOS 키체인에 보관된다 (AKM X4 개선, 2026-07-18 이전 완료).

```bash
NETLIFY_AUTH_TOKEN=$(security find-generic-password -s NETLIFY_AUTH_TOKEN -w)
```

## Account Slug

```
joonlab
```

## Usage in Commands

```bash
NETLIFY_AUTH_TOKEN=$(security find-generic-password -s NETLIFY_AUTH_TOKEN -w) netlify deploy --prod
```

Use account slug when creating sites: `joonlab`
