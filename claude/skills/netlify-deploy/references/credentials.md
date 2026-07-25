# Netlify 자격증명

## Access Token — 파일에 적지 마세요

macOS 키체인에 넣고 필요할 때 꺼내 씁니다.

```bash
# 최초 1회 등록
security add-generic-password -s NETLIFY_AUTH_TOKEN -a "$USER" -w '<발급받은 토큰>'

# 사용
NETLIFY_AUTH_TOKEN=$(security find-generic-password -s NETLIFY_AUTH_TOKEN -w) netlify deploy --prod
```

Linux면 `pass`·`secret-tool` 등 OS 시크릿 저장소를, 없으면 최소한 `.env`(gitignore 필수)를 쓰세요.

## Account Slug

```
<본인-netlify-계정-슬러그>
```

사이트를 새로 만들 때 이 슬러그를 지정합니다. **본인 계정 슬러그로 반드시 바꾸세요** — 안 바꾸면 엉뚱한 계정에 배포를 시도합니다.
