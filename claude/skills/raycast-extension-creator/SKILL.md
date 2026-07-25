---
name: raycast-extension-creator
description: |
  Raycast Extension을 생성하고 설정하는 스킬. 이 스킬은 사용자가 (1) Raycast Extension 생성을 요청하거나,
  (2) "Raycast", "레이캐스트", "Extension" 키워드와 함께 앱/도구 개발을 요청하거나,
  (3) 클립보드, 알림, 시스템 통합 등 Raycast가 잘 지원하는 기능을 요청할 때 사용된다.
  쉘 스크립트(.sh)가 아닌 TypeScript 기반 Extension을 생성하며, Raycast API를 활용한 고급 기능을 제공한다.
---

# Raycast Extension Creator

Raycast Extension을 TypeScript로 생성하고 설정하는 스킬.

## 언제 사용하는가

- Raycast Extension 개발 요청 시
- List, Form, Detail 등 UI가 필요한 앱 요청 시
- 클립보드 히스토리, HUD 알림, 폼 입력 등 Raycast API 필요 시
- 기존 쉘 스크립트를 Raycast Extension으로 업그레이드할 때

## Raycast Extension vs Script Command

| 구분 | Script Command (.sh) | Extension (TypeScript) |
|------|---------------------|----------------------|
| 복잡도 | 단순 명령어 | 복잡한 로직/UI |
| API 접근 | pbcopy/osascript | Raycast API 전체 |
| 클립보드 히스토리 | polling 방식 (불안정) | `Clipboard.copy` (확실) |
| UI | 없음 | Form, List, Detail, Grid |
| 사용 케이스 | 단순 스크립트 | 앱 수준 기능 |

## Extension 생성 워크플로우

### 1. 프로젝트 초기화

```bash
mkdir -p <project-path>/src <project-path>/assets
```

### 2. package.json 템플릿

```json
{
  "$schema": "https://www.raycast.com/schemas/extension.json",
  "name": "<extension-name>",
  "title": "<Extension Title>",
  "description": "<설명>",
  "icon": "icon.png",
  "author": "<author>",
  "categories": ["Productivity"],
  "license": "MIT",
  "commands": [
    {
      "name": "<command-name>",
      "title": "<Command Title>",
      "description": "<명령어 설명>",
      "mode": "view"
    }
  ],
  "dependencies": {
    "@raycast/api": "^1.65.0",
    "@raycast/utils": "^1.10.0"
  },
  "devDependencies": {
    "@raycast/eslint-config": "^1.0.8",
    "@types/node": "20.10.0",
    "@types/react": "18.2.38",
    "eslint": "^8.54.0",
    "prettier": "^3.1.0",
    "typescript": "^5.3.2"
  },
  "scripts": {
    "build": "ray build -e dist",
    "dev": "ray develop",
    "fix-lint": "ray lint --fix",
    "lint": "ray lint"
  }
}
```

### 3. tsconfig.json 템플릿

```json
{
  "$schema": "https://json.schemastore.org/tsconfig",
  "display": "Raycast Extension",
  "compilerOptions": {
    "lib": ["ES2021"],
    "module": "commonjs",
    "target": "ES2021",
    "strict": true,
    "esModuleInterop": true,
    "skipLibCheck": true,
    "forceConsistentCasingInFileNames": true,
    "resolveJsonModule": true,
    "jsx": "react-jsx",
    "outDir": "dist"
  },
  "include": ["src/**/*"]
}
```

### 4. Command Mode 선택

| Mode | 용도 | 예시 |
|------|------|------|
| `no-view` | UI 없이 실행 후 종료 | 클립보드 복사, 시스템 명령 |
| `view` | List/Detail/Form/Grid UI 표시 | 검색, 설정, 데이터 표시 |

### 5. 의존성 설치 및 빌드

```bash
cd <project-path>
npm install
npm run build
npm run dev  # Raycast에 개발 모드로 등록
```

## UI 컴포넌트 선택 가이드

| 컴포넌트 | 용도 | 예시 |
|---------|------|------|
| **List** | 항목 목록 표시/검색 | 파일 목록, 할일, 검색 결과 |
| **Grid** | 이미지 중심 갤러리 | 아이콘 선택, 이미지 갤러리 |
| **Detail** | 마크다운 콘텐츠 | 상세 정보, 문서 뷰어 |
| **Form** | 사용자 입력 수집 | 설정, 데이터 생성 |

**상세 API 참조**: `references/ui-components.md` 확인

## 기본 UI 패턴

### List (목록)

```typescript
import { List, ActionPanel, Action, Icon } from "@raycast/api";

interface Item {
  id: string;
  title: string;
  subtitle?: string;
}

export default function Command() {
  const items: Item[] = [
    { id: "1", title: "항목 1", subtitle: "설명 1" },
    { id: "2", title: "항목 2", subtitle: "설명 2" },
  ];

  return (
    <List searchBarPlaceholder="검색...">
      {items.map((item) => (
        <List.Item
          key={item.id}
          title={item.title}
          subtitle={item.subtitle}
          icon={Icon.Document}
          actions={
            <ActionPanel>
              <Action.CopyToClipboard content={item.title} />
              <Action.OpenInBrowser url={`https://example.com/${item.id}`} />
            </ActionPanel>
          }
        />
      ))}
    </List>
  );
}
```

### Form (입력 폼)

```typescript
import { Form, ActionPanel, Action, showToast, Toast } from "@raycast/api";

interface FormValues {
  title: string;
  description: string;
  priority: string;
}

export default function Command() {
  async function handleSubmit(values: FormValues) {
    await showToast({
      style: Toast.Style.Success,
      title: "저장 완료",
      message: values.title,
    });
  }

  return (
    <Form
      actions={
        <ActionPanel>
          <Action.SubmitForm title="저장" onSubmit={handleSubmit} />
        </ActionPanel>
      }
    >
      <Form.TextField id="title" title="제목" placeholder="제목 입력" />
      <Form.TextArea id="description" title="설명" />
      <Form.Dropdown id="priority" title="우선순위" defaultValue="medium">
        <Form.Dropdown.Item value="high" title="높음" />
        <Form.Dropdown.Item value="medium" title="중간" />
        <Form.Dropdown.Item value="low" title="낮음" />
      </Form.Dropdown>
    </Form>
  );
}
```

### Detail (상세 뷰)

```typescript
import { Detail, ActionPanel, Action } from "@raycast/api";

export default function Command() {
  const markdown = `
# 제목

**굵은 글씨**와 *이탤릭*

## 코드 예시

\`\`\`typescript
const hello = "world";
\`\`\`
  `;

  return (
    <Detail
      markdown={markdown}
      metadata={
        <Detail.Metadata>
          <Detail.Metadata.Label title="상태" text="활성" />
          <Detail.Metadata.Separator />
          <Detail.Metadata.Link
            title="링크"
            target="https://example.com"
            text="바로가기"
          />
        </Detail.Metadata>
      }
      actions={
        <ActionPanel>
          <Action.CopyToClipboard content={markdown} />
        </ActionPanel>
      }
    />
  );
}
```

### Grid (갤러리)

```typescript
import { Grid, ActionPanel, Action } from "@raycast/api";

export default function Command() {
  const emojis = ["🎉", "🚀", "💡", "⭐", "🔥", "💎"];

  return (
    <Grid columns={4} inset={Grid.Inset.Medium}>
      {emojis.map((emoji, index) => (
        <Grid.Item
          key={index}
          content={emoji}
          title={`이모지 ${index + 1}`}
          actions={
            <ActionPanel>
              <Action.CopyToClipboard content={emoji} />
            </ActionPanel>
          }
        />
      ))}
    </Grid>
  );
}
```

## 필수 API

### Clipboard

```typescript
import { Clipboard, showHUD } from "@raycast/api";

await Clipboard.copy("텍스트");                    // 복사
await Clipboard.copy("secret", { concealed: true }); // 히스토리 미기록
const text = await Clipboard.readText();           // 읽기
await Clipboard.paste("텍스트");                   // 붙여넣기
```

### Toast & HUD

```typescript
import { showToast, showHUD, Toast } from "@raycast/api";

await showHUD("완료! ✅");

await showToast({
  style: Toast.Style.Success,  // Success, Failure, Animated
  title: "성공",
  message: "작업 완료",
});
```

### Navigation

```typescript
import { useNavigation, Action } from "@raycast/api";

const { push, pop } = useNavigation();

<Action.Push title="상세" target={<DetailView />} />
<Action title="뒤로" onAction={pop} />
```

**상세 API 참조**: `references/actions-navigation.md`, `references/hooks-utilities.md` 확인

## 데이터 로딩 패턴

```typescript
import { useState, useEffect } from "react";
import { List, showToast, Toast } from "@raycast/api";

export default function Command() {
  const [items, setItems] = useState<string[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    async function fetchData() {
      try {
        const response = await fetch("https://api.example.com/items");
        const data = await response.json();
        setItems(data);
      } catch (error) {
        showToast({ style: Toast.Style.Failure, title: "로드 실패" });
      } finally {
        setIsLoading(false);
      }
    }
    fetchData();
  }, []);

  return (
    <List isLoading={isLoading}>
      {items.map((item, i) => (
        <List.Item key={i} title={item} />
      ))}
    </List>
  );
}
```

## 클립보드 연속 복사 패턴

Race condition 방지를 위해 딜레이 필요:

```typescript
import { Clipboard, showHUD } from "@raycast/api";

const TEXTS = ["첫번째", "두번째", "세번째"];
const DELAY_MS = 500;

function delay(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

export default async function Command() {
  for (const text of TEXTS) {
    await Clipboard.copy(text);
    await delay(DELAY_MS);
  }
  await showHUD(`📋 ${TEXTS.length}개 복사됨`);
}
```

## 주의사항

1. **딜레이 필수**: 연속 클립보드 복사 시 최소 300-500ms 딜레이 필요
2. **no-view 모드**: UI 없는 명령은 반드시 `showHUD`로 피드백 제공
3. **isLoading**: 데이터 로딩 중에는 `isLoading={true}` 설정
4. **npm run dev**: 개발 중 Raycast에 자동 등록
5. **빌드 필수**: 코드 수정 후 `npm run build` 실행

## References

상세 API 참조:
- `references/ui-components.md` - List, Grid, Detail, Form 상세 사용법
- `references/actions-navigation.md` - Actions, ActionPanel, Navigation 패턴
- `references/hooks-utilities.md` - React Hooks, Utilities, LocalStorage
