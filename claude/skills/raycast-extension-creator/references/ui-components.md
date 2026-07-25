# Raycast UI Components Reference

## List 컴포넌트

다중 항목을 표시하는 기본 UI. 검색, 필터링, 섹션 그룹화 지원.

### 기본 예시

```typescript
import { List } from "@raycast/api";

export default function Command() {
  return (
    <List>
      <List.Item title="항목 1" />
      <List.Item title="항목 2" subtitle="부제목" />
    </List>
  );
}
```

### Props

| Props | 타입 | 설명 |
|-------|------|------|
| `isLoading` | boolean | 로딩 표시줄 |
| `isShowingDetail` | boolean | 우측 상세 패널 |
| `filtering` | boolean | 기본 필터링 (기본: true) |
| `searchText` | string | 검색창 텍스트 |
| `onSearchTextChange` | (text: string) => void | 검색 변경 콜백 |
| `navigationTitle` | string | 네비게이션 제목 |
| `searchBarPlaceholder` | string | 검색창 플레이스홀더 |
| `searchBarAccessory` | ReactNode | 검색창 우측 드롭다운 |

### List.Item Props

| Props | 타입 | 설명 |
|-------|------|------|
| `title` | string | 필수. 항목 제목 |
| `subtitle` | string | 부제목 |
| `icon` | Icon \| string | 좌측 아이콘 |
| `accessories` | Accessory[] | 우측 액세서리 배열 |
| `keywords` | string[] | 검색용 키워드 |
| `actions` | ActionPanel | 액션 패널 |
| `detail` | List.Item.Detail | 상세 뷰 |

### 섹션 사용

```typescript
<List>
  <List.Section title="최근 항목" subtitle="3개">
    <List.Item title="파일 1" icon={Icon.Document} />
    <List.Item title="파일 2" icon={Icon.Document} />
  </List.Section>
  <List.Section title="즐겨찾기">
    <List.Item title="폴더 1" icon={Icon.Folder} />
  </List.Section>
</List>
```

### 상세 뷰 (Split View)

```typescript
<List isShowingDetail>
  <List.Item
    title="항목"
    detail={
      <List.Item.Detail
        markdown="# 상세 내용\n\n마크다운 지원"
        metadata={
          <List.Item.Detail.Metadata>
            <List.Item.Detail.Metadata.Label title="상태" text="활성" />
            <List.Item.Detail.Metadata.Separator />
            <List.Item.Detail.Metadata.Link
              title="링크"
              target="https://example.com"
              text="바로가기"
            />
          </List.Item.Detail.Metadata>
        }
      />
    }
  />
</List>
```

### Accessories 예시

```typescript
<List.Item
  title="작업"
  accessories={[
    { text: "진행중", icon: Icon.Circle },
    { date: new Date(), tooltip: "마감일" },
    { tag: { value: "긴급", color: Color.Red } },
  ]}
/>
```

---

## Grid 컴포넌트

이미지 중심 항목 표시. 갤러리, 아이콘 선택 등에 적합.

### 기본 예시

```typescript
import { Grid } from "@raycast/api";

export default function Command() {
  return (
    <Grid columns={4} inset={Grid.Inset.Medium}>
      <Grid.Item content="🎉" title="파티" />
      <Grid.Item content={{ source: "image.png" }} title="이미지" />
    </Grid>
  );
}
```

### Props

| Props | 타입 | 설명 |
|-------|------|------|
| `columns` | 1-8 | 열 개수 |
| `aspectRatio` | string | 항목 비율 (기본: "1") |
| `inset` | Grid.Inset | 내부 여백 |
| `fit` | Grid.Fit | Contain \| Fill |
| `isLoading` | boolean | 로딩 상태 |
| `filtering` | boolean | 필터링 활성화 |

### Grid.Item Props

| Props | 타입 | 설명 |
|-------|------|------|
| `content` | Image \| Color | 필수. 표시할 콘텐츠 |
| `title` | string | 제목 |
| `subtitle` | string | 부제목 |
| `keywords` | string[] | 검색 키워드 |
| `actions` | ActionPanel | 액션 패널 |

---

## Detail 컴포넌트

마크다운 콘텐츠와 메타데이터 표시. 상세 정보 페이지에 적합.

### 기본 예시

```typescript
import { Detail } from "@raycast/api";

export default function Command() {
  const markdown = `
# 제목

**굵은 글씨**와 *이탤릭*

\`\`\`typescript
const hello = "world";
\`\`\`

![이미지](https://example.com/image.png)
  `;

  return <Detail markdown={markdown} />;
}
```

### Props

| Props | 타입 | 설명 |
|-------|------|------|
| `markdown` | string | CommonMark 문자열 |
| `metadata` | Detail.Metadata | 우측 메타데이터 패널 |
| `isLoading` | boolean | 로딩 상태 |
| `navigationTitle` | string | 네비게이션 제목 |
| `actions` | ActionPanel | 액션 패널 |

### 메타데이터 패널

```typescript
<Detail
  markdown="# 콘텐츠"
  metadata={
    <Detail.Metadata>
      <Detail.Metadata.Label title="작성자" text="홍길동" icon={Icon.Person} />
      <Detail.Metadata.Link
        title="GitHub"
        target="https://github.com"
        text="저장소"
      />
      <Detail.Metadata.TagList title="태그">
        <Detail.Metadata.TagList.Item text="React" color={Color.Blue} />
        <Detail.Metadata.TagList.Item text="TypeScript" color={Color.Green} />
      </Detail.Metadata.TagList>
      <Detail.Metadata.Separator />
      <Detail.Metadata.Label title="생성일" text="2024-01-01" />
    </Detail.Metadata>
  }
/>
```

---

## Form 컴포넌트

사용자 입력 수집. 설정, 데이터 생성 등에 사용.

### 기본 예시

```typescript
import { Form, Action, ActionPanel } from "@raycast/api";

export default function Command() {
  return (
    <Form
      actions={
        <ActionPanel>
          <Action.SubmitForm
            title="저장"
            onSubmit={(values) => console.log(values)}
          />
        </ActionPanel>
      }
    >
      <Form.TextField id="name" title="이름" placeholder="이름 입력" />
      <Form.TextArea id="description" title="설명" />
      <Form.Checkbox id="active" label="활성화" />
    </Form>
  );
}
```

### Form Props

| Props | 타입 | 설명 |
|-------|------|------|
| `isLoading` | boolean | 로딩 상태 |
| `enableDrafts` | boolean | 임시 저장 활성화 |
| `navigationTitle` | string | 네비게이션 제목 |
| `actions` | ActionPanel | 액션 패널 |

### Form 아이템 종류

| 컴포넌트 | 용도 |
|---------|------|
| `Form.TextField` | 한 줄 텍스트 |
| `Form.PasswordField` | 비밀번호 (마스킹) |
| `Form.TextArea` | 여러 줄 텍스트 |
| `Form.Checkbox` | 체크박스 |
| `Form.DatePicker` | 날짜/시간 선택 |
| `Form.Dropdown` | 드롭다운 선택 |
| `Form.TagPicker` | 다중 태그 선택 |
| `Form.FilePicker` | 파일/폴더 선택 |
| `Form.Separator` | 구분선 |
| `Form.Description` | 설명 텍스트 |

### Form 아이템 공통 Props

| Props | 타입 | 설명 |
|-------|------|------|
| `id` | string | 필수. 고유 식별자 |
| `title` | string | 라벨 |
| `placeholder` | string | 플레이스홀더 |
| `defaultValue` | any | 기본값 (비제어) |
| `value` | any | 값 (제어) |
| `onChange` | (value) => void | 변경 콜백 |
| `error` | string | 에러 메시지 |
| `info` | string | 정보 툴팁 |

### Dropdown 예시

```typescript
<Form.Dropdown id="priority" title="우선순위" defaultValue="medium">
  <Form.Dropdown.Item value="high" title="높음" icon={Icon.ExclamationMark} />
  <Form.Dropdown.Item value="medium" title="중간" />
  <Form.Dropdown.Item value="low" title="낮음" />
</Form.Dropdown>
```

### TagPicker 예시

```typescript
<Form.TagPicker id="tags" title="태그">
  <Form.TagPicker.Item value="bug" title="버그" icon={Icon.Bug} />
  <Form.TagPicker.Item value="feature" title="기능" icon={Icon.Star} />
  <Form.TagPicker.Item value="docs" title="문서" icon={Icon.Document} />
</Form.TagPicker>
```

### useForm 훅 (권장)

```typescript
import { Form, Action, ActionPanel, useForm } from "@raycast/api";

interface FormValues {
  name: string;
  email: string;
}

export default function Command() {
  const { handleSubmit, itemProps } = useForm<FormValues>({
    onSubmit(values) {
      console.log(values);
    },
    validation: {
      name: (value) => {
        if (!value) return "이름은 필수입니다";
      },
      email: (value) => {
        if (!value?.includes("@")) return "올바른 이메일을 입력하세요";
      },
    },
  });

  return (
    <Form
      actions={
        <ActionPanel>
          <Action.SubmitForm title="제출" onSubmit={handleSubmit} />
        </ActionPanel>
      }
    >
      <Form.TextField title="이름" {...itemProps.name} />
      <Form.TextField title="이메일" {...itemProps.email} />
    </Form>
  );
}
```
