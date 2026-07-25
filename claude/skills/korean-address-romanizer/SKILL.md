---
name: korean-address-romanizer
description: 한국어 주소를 영문(로마자)으로 변환하는 스킬. 엑셀 파일 경로를 제공하면 주소 컬럼을 찾아 영문으로 변환하여 새 컬럼으로 추가. "주소 영문 변환", "address romanize", "영문주소" 등의 키워드와 함께 사용.
---

# Korean Address Romanizer

한국어 주소를 영문으로 변환. **규칙을 기본으로 하되, 유연하게 판단하여 자연스러운 영문 주소 생성.**

## 변환 원칙

1. **규칙 우선**: 아래 변환 규칙을 기본으로 따름
2. **유연한 판단**: 배송 메모, 특수 문자, 비정형 주소도 적절히 처리
3. **자연스러움**: 기계적 변환보다 실제 사용 가능한 영문 주소 목표

## 변환 규칙

### 행정구역 영문명 (공식)

#### 광역시/도
| 한글 | 영문 |
|------|------|
| 서울특별시 | Seoul |
| 부산광역시 | Busan |
| 대구광역시 | Daegu |
| 인천광역시 | Incheon |
| 광주광역시 | Gwangju |
| 대전광역시 | Daejeon |
| 울산광역시 | Ulsan |
| 세종특별자치시 | Sejong |
| 경기도 | Gyeonggi-do |
| 강원도/강원특별자치도 | Gangwon-do |
| 충청북도 | Chungcheongbuk-do |
| 충청남도 | Chungcheongnam-do |
| 전라북도/전북특별자치도 | Jeonrabuk-do |
| 전라남도 | Jeonranam-do |
| 경상북도 | Gyeongsangbuk-do |
| 경상남도 | Gyeongsangnam-do |
| 제주특별자치도 | Jeju |

#### 시/군/구 접미사
| 한글 | 영문 |
|------|------|
| ~시 | ~-si |
| ~군 | ~-gun |
| ~구 | ~-gu |
| ~읍 | ~-eup |
| ~면 | ~-myeon |

### 도로명 접미사
| 한글 | 영문 |
|------|------|
| ~대로 | ~-daero |
| ~로 | ~-ro |
| ~길 | ~-gil |

### 상세주소
| 한글 | 영문 |
|------|------|
| 830동 802호 | 830-802 |
| 105동1502호 | 105-1502 |
| 지하1층 | B1 |
| 3층 | 3F |
| 다동 303호 | D-dong 303 |

### 출력 순서 (서양식 역순)
```
상세주소, 번지 도로명, 구/군, 시, 도, Korea
```

## 변환 예시

### 표준 아파트 주소
```
입력: 충청남도 아산시 모종로22번길 7 (모종동, 모종캐슬어울림1단지) 105동 1503호
출력: 105-1503, 7 Mojong-ro 22beon-gil, Asan-si, Chungcheongnam-do, Korea
```

### 배송 메모 포함
```
입력: 서울특별시 마포구 삼개로 9 (도화동) 지하1층.AS간판(생활맥주 옆가게)입구 배너안쪽에 숨겨놔주세요~!
출력: B1, 9 Samgae-ro, Mapo-gu, Seoul, Korea
```

### 빌라/건물
```
입력: 경기도 의정부시 범골로38번길 19-5 (호원동, 영진빌라) 다동 303호
출력: D-dong 303, 19-5 Beomgol-ro 38beon-gil, Uijeongbu-si, Gyeonggi-do, Korea
```

### 읍/면 주소
```
입력: 경기도 광주시 퇴촌면 거먹골길 47-15 (퇴촌면) 1층
출력: 1F, 47-15 Geomeokgol-gil, Toechon-myeon, Gwangju-si, Gyeonggi-do, Korea
```

## 스크립트

- `scripts/convert_address.py`: 스크립트 기반 변환 (규칙만 적용)
- `scripts/insert_column.py`: 원본 엑셀에 영문주소 컬럼 삽입

### 원본 파일에 컬럼 삽입
```python
from openpyxl import load_workbook

wb = load_workbook("파일경로.xlsx")
ws = wb.active

# 주소 컬럼(예: J열) 옆에 새 컬럼 삽입
ws.insert_cols(11)  # K열에 삽입
ws.cell(row=2, column=11, value="영문주소 (English Address)")

# 영문 주소 채우기
for i, eng_addr in enumerate(english_addresses):
    ws.cell(row=3+i, column=11, value=eng_addr)

wb.save("파일경로.xlsx")  # 원본 덮어쓰기
```

## 참조 데이터

- `references/region_mapping.json`: 시/도, 시/군/구 공식 영문명 + 로마자 규칙
