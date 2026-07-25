# Raycast Hooks & Utilities Reference

## React Hooks

### useState / useEffect

표준 React 훅 사용 가능.

```typescript
import { useState, useEffect } from "react";
import { List, showToast, Toast } from "@raycast/api";

export default function Command() {
  const [items, setItems] = useState<string[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    async function fetchData() {
      try {
        const data = await fetch("https://api.example.com/items");
        const json = await data.json();
        setItems(json);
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

### useCachedState

로컬에 상태 저장 (세션 간 유지).

```typescript
import { useCachedState } from "@raycast/utils";

export default function Command() {
  const [favorites, setFavorites] = useCachedState<string[]>("favorites", []);

  const addFavorite = (item: string) => {
    setFavorites([...favorites, item]);
  };

  return <List>{/* ... */}</List>;
}
```

### useCachedPromise

API 호출 결과 캐싱.

```typescript
import { useCachedPromise } from "@raycast/utils";
import { List } from "@raycast/api";

async function fetchItems() {
  const response = await fetch("https://api.example.com/items");
  return response.json();
}

export default function Command() {
  const { data, isLoading, revalidate } = useCachedPromise(fetchItems);

  return (
    <List isLoading={isLoading}>
      {data?.map((item) => (
        <List.Item key={item.id} title={item.name} />
      ))}
    </List>
  );
}
```

### useNavigation

네비게이션 제어.

```typescript
import { useNavigation } from "@raycast/api";

function MyComponent() {
  const { push, pop } = useNavigation();

  const goToDetail = () => {
    push(<DetailView />);
  };

  const goBack = () => {
    pop();
  };
}
```

### useForm

폼 상태 관리 및 검증.

```typescript
import { useForm, FormValidation } from "@raycast/utils";

interface FormValues {
  title: string;
  description: string;
}

export default function Command() {
  const { handleSubmit, itemProps, reset } = useForm<FormValues>({
    onSubmit(values) {
      console.log(values);
    },
    initialValues: {
      title: "",
      description: "",
    },
    validation: {
      title: FormValidation.Required,
      description: (value) => {
        if (value && value.length < 10) {
          return "최소 10자 이상 입력하세요";
        }
      },
    },
  });

  return (
    <Form
      actions={
        <ActionPanel>
          <Action.SubmitForm onSubmit={handleSubmit} />
          <Action title="초기화" onAction={reset} />
        </ActionPanel>
      }
    >
      <Form.TextField title="제목" {...itemProps.title} />
      <Form.TextArea title="설명" {...itemProps.description} />
    </Form>
  );
}
```

## Utilities

### showToast

알림 토스트 표시.

```typescript
import { showToast, Toast } from "@raycast/api";

// 성공
await showToast({
  style: Toast.Style.Success,
  title: "저장 완료",
  message: "파일이 저장되었습니다",
});

// 실패
await showToast({
  style: Toast.Style.Failure,
  title: "오류 발생",
  message: error.message,
});

// 로딩 (애니메이션)
const toast = await showToast({
  style: Toast.Style.Animated,
  title: "처리 중...",
});

// 나중에 업데이트
toast.style = Toast.Style.Success;
toast.title = "완료!";
```

### showHUD

간단한 HUD 메시지.

```typescript
import { showHUD } from "@raycast/api";

await showHUD("복사됨! 📋");
```

### confirmAlert

확인 다이얼로그.

```typescript
import { confirmAlert, Alert } from "@raycast/api";

const confirmed = await confirmAlert({
  title: "삭제하시겠습니까?",
  message: "이 작업은 되돌릴 수 없습니다.",
  primaryAction: {
    title: "삭제",
    style: Alert.ActionStyle.Destructive,
  },
});

if (confirmed) {
  // 삭제 로직
}
```

### getPreferenceValues

Extension 설정값 가져오기.

```typescript
import { getPreferenceValues } from "@raycast/api";

interface Preferences {
  apiKey: string;
  defaultFolder: string;
}

export default function Command() {
  const preferences = getPreferenceValues<Preferences>();
  console.log(preferences.apiKey);
}
```

### environment

환경 정보.

```typescript
import { environment } from "@raycast/api";

console.log(environment.extensionName);
console.log(environment.commandName);
console.log(environment.assetsPath);  // assets 폴더 경로
console.log(environment.supportPath); // 지원 파일 저장 경로
```

### getSelectedText

선택된 텍스트 가져오기.

```typescript
import { getSelectedText } from "@raycast/api";

export default async function Command() {
  try {
    const text = await getSelectedText();
    console.log("선택된 텍스트:", text);
  } catch {
    console.log("선택된 텍스트 없음");
  }
}
```

### getSelectedFinderItems

Finder에서 선택된 항목.

```typescript
import { getSelectedFinderItems } from "@raycast/api";

export default async function Command() {
  const items = await getSelectedFinderItems();
  items.forEach((item) => {
    console.log(item.path);
  });
}
```

## LocalStorage

데이터 영구 저장.

```typescript
import { LocalStorage } from "@raycast/api";

// 저장
await LocalStorage.setItem("key", "value");
await LocalStorage.setItem("data", JSON.stringify({ foo: "bar" }));

// 읽기
const value = await LocalStorage.getItem<string>("key");
const data = JSON.parse(await LocalStorage.getItem("data") || "{}");

// 삭제
await LocalStorage.removeItem("key");

// 전체 삭제
await LocalStorage.clear();

// 모든 항목
const allItems = await LocalStorage.allItems();
```

## OAuth

OAuth 인증 지원.

```typescript
import { OAuth } from "@raycast/api";

const client = new OAuth.PKCEClient({
  redirectMethod: OAuth.RedirectMethod.Web,
  providerName: "GitHub",
  providerIcon: "github-icon.png",
  description: "GitHub 계정에 연결합니다",
});

export default function Command() {
  // OAuth 플로우 구현
}
```

## AI (Pro 기능)

```typescript
import { AI } from "@raycast/api";

const answer = await AI.ask("한국의 수도는?");
console.log(answer);

// 스트리밍
const stream = AI.ask("긴 설명을 해주세요", { stream: true });
for await (const chunk of stream) {
  console.log(chunk);
}
```
