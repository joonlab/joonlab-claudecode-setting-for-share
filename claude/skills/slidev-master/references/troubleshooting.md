# Slidev 트러블슈팅 가이드

## 개발 이슈

### 슬라이드 업데이트 안 됨

**문제**: `slides.md` 변경사항이 브라우저에 반영 안 됨

**해결책**:
1. 브라우저 강제 새로고침: `Cmd/Ctrl + Shift + R`
2. Vite 캐시 클리어: `slidev --force`
3. `.slidev` 디렉토리 삭제 후 재시작:
   ```bash
   rm -rf .slidev
   slidev
   ```
4. frontmatter 문법 오류 확인 (유효하지 않은 YAML)

### 포트 사용 중

**문제**: `Port 3030 is already in use` 오류

**해결책**:
1. 다른 포트 사용: `slidev --port 8080`
2. 3030 포트 프로세스 종료:
   ```bash
   lsof -ti:3030 | xargs kill -9
   ```
3. `slidev.config.ts`에서 기본 포트 설정:
   ```typescript
   export default defineConfig({
     port: 8080
   })
   ```

### 핫 리로드 작동 안 함

**문제**: 변경사항에 수동 새로고침 필요

**해결책**:
1. 파일 워처 제한 확인 (Linux):
   ```bash
   echo fs.inotify.max_user_watches=524288 | sudo tee -a /etc/sysctl.conf
   sudo sysctl -p
   ```
2. 파일 저장 확인 (에디터 자동저장 체크)
3. 재시작: `Ctrl+C` 후 `slidev` 다시 실행

### 모듈 찾을 수 없음 오류

**문제**: `Cannot find module '@slidev/cli'` 등

**해결책**:
1. 의존성 설치: `pnpm install`
2. node_modules 클리어: `rm -rf node_modules && pnpm install`
3. Node.js 버전 확인: `node --version` (>= 18.0 필요)
4. `package.json`이 있는 프로젝트 디렉토리인지 확인

## 렌더링 이슈

### 레이아웃 찾을 수 없음

**문제**: `Layout "my-layout" not found` 오류

**해결책**:
1. 테마 또는 `./layouts/`에 레이아웃 존재 여부 확인
2. 레이아웃 이름 철자 확인 (대소문자 구분)
3. 커스텀 레이아웃의 경우 `./layouts/`에 `my-layout.vue` 파일 확인
4. 테마 문서에서 사용 가능한 레이아웃 확인

### 이미지 표시 안 됨

**문제**: 이미지가 깨진 아이콘으로 표시되거나 로드 안 됨

**해결책**:
1. 경로가 public 폴더용 `/`로 시작하는지 확인: `/image.png`
2. 파일이 `public/` 디렉토리에 있는지 확인
3. 절대 URL 시도: `https://example.com/image.jpg`
4. 파일 확장자 정확한지 확인
5. 브라우저 콘솔에서 404 오류 확인

### 폰트 로드 안 됨

**문제**: 커스텀 폰트가 나타나지 않음

**해결책**:
1. 인터넷 연결 확인 (Google Fonts용)
2. 설정에서 폰트 이름 철자 확인:
   ```yaml
   fonts:
     sans: "Inter"  # 정확한 이름
   ```
3. 로컬 폰트용 다른 provider 시도: `provider: 'none'`
4. `public/fonts/`에 로컬 폰트 추가 후 CSS 사용:
   ```css
   @font-face {
     font-family: 'MyFont';
     src: url('/fonts/myfont.woff2');
   }
   ```

### 컴포넌트 렌더링 안 됨

**문제**: Vue 컴포넌트가 원시 텍스트로 표시

**해결책**:
1. 컴포넌트 파일이 `./components/` 디렉토리에 있는지 확인
2. 파일명이 컴포넌트 사용과 일치하는지 확인 (대소문자 구분)
3. 컴포넌트에 적절한 `<template>` 구조 확인
4. 컴포넌트 문법 오류 확인
5. 자동 import 실패 시 명시적 import 시도:
   ```markdown
   <script setup>
   import MyComponent from './components/MyComponent.vue'
   </script>
   ```

### 코드 블록 하이라이팅 안 됨

**문제**: 코드가 문법 하이라이팅 없이 표시

**해결책**:
1. 언어 명시: ` ```typescript ` (```` ``` ```` 아님)
2. Shiki 지원 언어인지 확인
3. 코드에 문법 오류 없는지 확인
4. 캐시 클리어: `slidev --force`

### Mermaid 다이어그램 렌더링 안 됨

**문제**: 다이어그램이 텍스트나 오류로 표시

**해결책**:
1. [mermaid.live](https://mermaid.live)에서 문법 검증
2. 이스케이프 필요한 특수 문자 확인
3. Mermaid 블록이 ` ```mermaid `로 시작하는지 확인
4. 문제 격리를 위해 더 간단한 다이어그램 먼저 시도
5. 브라우저 콘솔에서 오류 확인

## 내보내기 이슈

### 내보내기 명령 찾을 수 없음

**문제**: `slidev export` 명령 찾을 수 없음 실패

**해결책**:
1. playwright 설치: `pnpm add -D playwright-chromium`
2. 프로젝트 디렉토리인지 확인
3. `package.json`에 올바른 스크립트 확인:
   ```json
   {
     "scripts": {
       "export": "slidev export"
     }
   }
   ```

### 내보내기 멈춤 또는 타임아웃

**문제**: 내보내기 프로세스가 멈추거나 타임아웃

**해결책**:
1. 타임아웃 증가: `slidev export --timeout 60000`
2. 특정 범위 내보내기: `slidev export --range 1-10`
3. 필요 없으면 Monaco 비활성화: 설정에서 `monaco: false`
4. 무한 애니메이션이나 루프 확인
5. 클릭 없이 시도: `slidev export` (기본값 클릭 없음)

### PDF에 콘텐츠 누락

**문제**: 내보낸 PDF에 요소 누락 또는 잘림

**해결책**:
1. 대기 시간 추가: `slidev export --wait 2000`
2. 지연 로딩 비활성화: 무거운 슬라이드에 `preload: true` 설정
3. 제거해야 할 `display: none` CSS 확인
4. 내보내기 전 모든 이미지 로드 확인
5. CLI 내보내기 대신 브라우저 내보내기 시도

### PDF에서 이모지 깨짐

**문제**: 이모지가 박스나 누락된 문자로 렌더링

**해결책**:
1. 시스템에 Noto Color Emoji 폰트 설치
2. 이모지 문자 대신 이미지 사용
3. CSS에서 폰트 폴백 지정:
   ```css
   body {
     font-family: Inter, "Noto Color Emoji", sans-serif;
   }
   ```

### PPTX 내보내기 이슈

**문제**: PowerPoint 내보내기 실패 또는 손상

**해결책**:
1. Slidev 업데이트: `pnpm update @slidev/cli`
2. 슬라이드 단순화 (복잡한 CSS/애니메이션 제거)
3. 콘텐츠 확인을 위해 PDF로 먼저 내보내기
4. 사용된 컴포넌트 호환성 확인
5. 더 작은 슬라이드 범위 시도

## Monaco 에디터 이슈

### Monaco 로드 안 됨

**문제**: `{monaco}` 코드 블록이 에디터 표시 안 함

**해결책**:
1. headmatter에서 Monaco 활성화: `monaco: 'dev'` 또는 `monaco: true`
2. 캐시 클리어: `slidev --force`
3. 브라우저 콘솔에서 오류 확인
4. TypeScript 사용 시 TypeScript 설정 확인

### TypeScript 타입 작동 안 함

**문제**: Monaco에서 IntelliSense나 타입 오류 없음

**해결책**:
1. frontmatter에서 타입 소스 설정: `monacoTypesSource: 'ata'`
2. `setup/monaco.ts`에서 수동으로 타입 추가:
   ```typescript
   export default defineMonacoSetup(async (monaco) => {
     monaco.languages.typescript.javascriptDefaults.addExtraLib(
       'declare module "my-module" { ... }',
       'file:///my-module.d.ts'
     )
   })
   ```
3. 인터넷 연결 확인 (CDN 타입용)
4. 추가 패키지 지정:
   ```yaml
   monacoTypesAdditionalPackages:
     - vue
     - lodash
   ```

### Monaco 코드 실행 실패

**문제**: `{monaco-run}`이 실행 안 되거나 오류 표시

**해결책**:
1. 코드 문법 오류 확인
2. 브라우저 콘솔에서 런타임 오류 확인
3. 설정에서 의존성 추가:
   ```yaml
   monacoRunAdditionalDeps:
     - lodash@4.17.21
   ```
4. 브라우저 콘솔에서 코드 먼저 테스트
5. 더 나은 오류 메시지를 위해 try-catch 사용

## 애니메이션 & 트랜지션 이슈

### 클릭 애니메이션 작동 안 함

**문제**: `v-click` 요소가 클릭 시 나타나지 않음

**해결책**:
1. 문법 확인: `<div v-click>` 또는 `<v-click>`
2. 충돌하는 CSS 확인 (opacity, display)
3. 정적 내보내기 모드가 아닌지 확인
4. 발표자 모드에서 테스트
5. 브라우저 콘솔에서 Vue 오류 확인

### 트랜지션 끊기거나 느림

**문제**: 슬라이드 트랜지션 지연 또는 끊김

**해결책**:
1. `canvasWidth` 줄이기: `canvasWidth: 800`
2. 더 간단한 트랜지션 사용: `transition: fade`
3. 사용 안 하면 drawings 비활성화: `drawings.enabled: false`
4. 이미지 최적화 (압축, WebP 형식)
5. 동시 애니메이션 제한
6. 프로덕션 빌드에서 테스트: `slidev build`

### 모션 애니메이션 부드럽지 않음

**문제**: `v-motion` 애니메이션 끊김

**해결책**:
1. 애니메이션 복잡도 줄이기
2. 하드웨어 가속 속성 사용 (transform, opacity)
3. 레이아웃 속성 애니메이션 피하기 (width, height)
4. 대상 발표 기기에서 테스트
5. 낮은 stiffness의 spring 애니메이션 사용:
   ```javascript
   const config = {
     x: 0,
     transition: {
       type: 'spring',
       stiffness: 10,
       damping: 15
     }
   }
   ```

## 테마 이슈

### 테마 적용 안 됨

**문제**: frontmatter의 테마 설정이 효과 없음

**해결책**:
1. 테마 설치: `pnpm add slidev-theme-name`
2. 테마 이름 철자 확인 (정확히 일치)
3. `node_modules`에서 테마 확인
4. 로컬 테마 경로 시도: `theme: ./my-theme`
5. 캐시 클리어: `slidev --force`

### 테마 색상 다름

**문제**: 테마 색상이 예상과 다름

**해결책**:
1. `colorSchema` 설정 확인: `colorSchema: 'light'` 또는 `'dark'`
2. `themeConfig`가 테마의 예상 형식과 일치하는지 확인
3. 필요시 커스텀 CSS로 오버라이드
4. 설정 옵션에 대한 테마 문서 확인

## 빌드 & 배포 이슈

### 빌드 실패

**문제**: `slidev build` 명령 실패

**해결책**:
1. Node.js 버전 확인: >= 18.0
2. 캐시 클리어: `rm -rf .slidev dist`
3. 의존성 설치: `pnpm install`
4. 슬라이드 문법 오류 확인
5. 특정 오류에 대한 빌드 출력 검토
6. 최적화 없이 시도: `slidev build --no-optimize`

### 정적 사이트 작동 안 함

**문제**: 빌드된 사이트가 배포 시 작동 안 함

**해결책**:
1. base 경로 설정: `slidev build --base /slides/`
2. 에셋 경로가 상대 경로인지 확인
3. 서버가 SPA 올바르게 제공하는지 확인 (index.html 폴백)
4. 로컬 테스트: `npx serve dist`
5. 브라우저 콘솔에서 오류 확인

### 빌드 후 에셋 로드 안 됨

**문제**: 프로덕션에서 이미지/비디오 404

**해결책**:
1. 파일이 `public/` 디렉토리에 있는지 확인
2. `/`로 시작하는 절대 경로 사용
3. base URL 설정 확인
4. 빌드에 public 에셋 포함 확인
5. 배포 전 `npx serve dist`로 테스트

## 진단 명령어

### Slidev 버전 확인
```bash
pnpm list @slidev/cli
```

### 모든 캐시 클리어
```bash
rm -rf .slidev node_modules/.vite
pnpm install
slidev --force
```

### 상세 로깅
```bash
slidev --log debug
```

### 빌드 테스트
```bash
slidev build --no-bundle
npx serve dist
```

## 도움 받기

문제 지속 시:

1. **문서 확인**: https://sli.dev
2. **GitHub 이슈**: https://github.com/slidevjs/slidev/issues 에서 기존 이슈 검색
3. **Discord 커뮤니티**: https://chat.sli.dev
4. **Stack Overflow**: `slidev` 태그 사용

### 버그 리포트 포함 사항

- Slidev 버전 (`pnpm list @slidev/cli`)
- Node.js 버전 (`node --version`)
- 운영체제
- 최소 재현 (단순화된 `slides.md`)
- 오류 메시지 (전체 스택 트레이스)
- 브라우저 콘솔 출력 (관련 시)
- 재현 단계

### 최소 재현 생성

```yaml
---
theme: default
---

# 테스트 슬라이드

이슈 재현을 위한 최소 테스트

<!-- 여기에 이슈 설명 -->
```

`test-slides.md`로 저장 후 실행: `slidev test-slides.md`
