# Raycast Actions & Navigation Reference

## ActionPanel

액션들을 그룹화하는 컨테이너. 모든 뷰에서 사용.

### 기본 구조

```typescript
import { ActionPanel, Action, List } from "@raycast/api";

<List.Item
  title="항목"
  actions={
    <ActionPanel>
      <ActionPanel.Section title="기본 액션">
        <Action title="실행" onAction={() => console.log("실행!")} />
        <Action.OpenInBrowser url="https://example.com" />
      </ActionPanel.Section>
      <ActionPanel.Section title="기타">
        <Action.CopyToClipboard content="복사할 내용" />
      </ActionPanel.Section>
    </ActionPanel>
  }
/>
```

## 주요 Built-in Actions

### Action (기본)

```typescript
<Action
  title="실행"
  icon={Icon.Play}
  shortcut={{ modifiers: ["cmd"], key: "r" }}
  onAction={() => {
    // 실행 로직
  }}
/>
```

### Action.OpenInBrowser

```typescript
<Action.OpenInBrowser
  title="브라우저에서 열기"
  url="https://raycast.com"
  shortcut={{ modifiers: ["cmd"], key: "o" }}
/>
```

### Action.CopyToClipboard

```typescript
<Action.CopyToClipboard
  title="복사"
  content="복사할 텍스트"
  shortcut={{ modifiers: ["cmd"], key: "c" }}
/>

// 민감 정보 (히스토리 미기록)
<Action.CopyToClipboard
  content="secret-token"
  concealed={true}
/>
```

### Action.Paste

```typescript
<Action.Paste
  title="붙여넣기"
  content="붙여넣을 내용"
  shortcut={{ modifiers: ["cmd", "shift"], key: "v" }}
/>
```

### Action.Push (네비게이션)

```typescript
<Action.Push
  title="상세 보기"
  icon={Icon.Eye}
  target={<DetailView item={item} />}
/>
```

### Action.Pop

```typescript
// 이전 화면으로 돌아가기
<Action.Pop title="뒤로" />
```

### Action.ShowInFinder

```typescript
<Action.ShowInFinder
  title="Finder에서 보기"
  path="/Users/user/Documents/file.txt"
/>
```

### Action.Open

```typescript
<Action.Open
  title="열기"
  target="/path/to/file.pdf"
  application="Preview"
/>
```

### Action.Trash

```typescript
<Action.Trash
  title="휴지통으로 이동"
  paths={["/path/to/file.txt"]}
  onTrash={() => console.log("삭제됨")}
/>
```

### Action.SubmitForm

```typescript
<Action.SubmitForm
  title="저장"
  onSubmit={(values) => {
    console.log(values);
  }}
/>
```

### Action.PickDate

```typescript
<Action.PickDate
  title="날짜 선택"
  type={Action.PickDate.Type.DateTime}
  onChange={(date) => console.log(date)}
/>
```

## 키보드 단축키

### Modifiers

- `cmd` - Command (⌘)
- `ctrl` - Control (⌃)
- `opt` - Option (⌥)
- `shift` - Shift (⇧)

### 예시

```typescript
// ⌘ + R
shortcut={{ modifiers: ["cmd"], key: "r" }}

// ⌘ + ⇧ + C
shortcut={{ modifiers: ["cmd", "shift"], key: "c" }}

// ⌥ + Enter
shortcut={{ modifiers: ["opt"], key: "return" }}
```

## 네비게이션 패턴

### Push/Pop 패턴

```typescript
import { List, Action, ActionPanel, Detail, useNavigation } from "@raycast/api";

function MainList() {
  const items = ["항목 1", "항목 2", "항목 3"];

  return (
    <List>
      {items.map((item, index) => (
        <List.Item
          key={index}
          title={item}
          actions={
            <ActionPanel>
              <Action.Push
                title="상세 보기"
                target={<ItemDetail title={item} />}
              />
            </ActionPanel>
          }
        />
      ))}
    </List>
  );
}

function ItemDetail({ title }: { title: string }) {
  const { pop } = useNavigation();

  return (
    <Detail
      markdown={`# ${title}\n\n상세 내용입니다.`}
      actions={
        <ActionPanel>
          <Action title="뒤로가기" onAction={pop} />
        </ActionPanel>
      }
    />
  );
}
```

### useNavigation 훅

```typescript
import { useNavigation } from "@raycast/api";

function MyComponent() {
  const { push, pop } = useNavigation();

  return (
    <ActionPanel>
      <Action
        title="새 화면으로"
        onAction={() => push(<NewScreen />)}
      />
      <Action
        title="뒤로"
        onAction={pop}
      />
    </ActionPanel>
  );
}
```

## 스타일

### Action Style

```typescript
import { Action, ActionPanel } from "@raycast/api";

<Action
  title="삭제"
  style={Action.Style.Destructive}  // 빨간색
  onAction={() => {}}
/>

// 기본 스타일
<Action
  title="실행"
  style={Action.Style.Regular}  // 기본
  onAction={() => {}}
/>
```

## 아이콘 사용

```typescript
import { Icon, Color } from "@raycast/api";

<Action
  title="새로고침"
  icon={Icon.ArrowClockwise}
  onAction={() => {}}
/>

<Action
  title="경고"
  icon={{ source: Icon.ExclamationMark, tintColor: Color.Red }}
  onAction={() => {}}
/>
```

## 자주 사용되는 아이콘

| Icon | 용도 |
|------|------|
| `Icon.Plus` | 추가 |
| `Icon.Minus` | 제거 |
| `Icon.Trash` | 삭제 |
| `Icon.Pencil` | 편집 |
| `Icon.Eye` | 보기 |
| `Icon.Clipboard` | 클립보드 |
| `Icon.Globe` | 웹/링크 |
| `Icon.Folder` | 폴더 |
| `Icon.Document` | 문서 |
| `Icon.ArrowClockwise` | 새로고침 |
| `Icon.MagnifyingGlass` | 검색 |
| `Icon.Gear` | 설정 |
| `Icon.Star` | 즐겨찾기 |
| `Icon.CheckCircle` | 완료 |
| `Icon.XMarkCircle` | 실패/취소 |
