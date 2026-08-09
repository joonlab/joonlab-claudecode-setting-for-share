---
name: elevenlabs-stt
description: ElevenLabs Scribe API로 오디오/비디오를 텍스트로 변환한 뒤, 사용자의 memory·프로젝트·노트 맥락을 동적으로 참고해 오인식·고유명사·기술용어·문맥오류를 자동 교정하는 스킬. 단순 전사에서 끝나지 않고 후처리 교정 단계가 항상 뒤에서 돌아간다. 사용자가 오디오/비디오 파일 경로와 함께 "Eleven stt", "ElevenLabs STT", "일레븐 stt", "스크라이브", "Scribe", "전사", "받아쓰기", "녹취", "회의록 정리", "전사 교정" 등을 언급하면 이 스킬을 사용한다. 특히 강의·회의·인터뷰 녹음을 전사할 때 기관명(예: 우리회사)·인명(예: 사용자)·제품명(cmux, 제품명 등)이 잘못 받아적히는 걸 방지한다. 90개 이상 언어, 화자 분리, 타임스탬프, keyterms 업스트림 바이어싱 지원.
---

# ElevenLabs Speech-to-Text (Scribe) + 맥락 교정

오디오/비디오를 텍스트로 변환하고, **원본 전사가 끝나면 자동으로 교정 단계가 뒤에서 돌아간다.** STT는 소리만 듣기 때문에 고유명사·기술용어·동음이의어를 자주 틀린다(예: "우리회사"→"이나원(오인식 예)"). 이 스킬은 사용자의 memory·프로젝트·노트 맥락을 동적으로 끌어와 그런 오류를 잡아, 검수 없이 그대로 쓸 수 있는 전사본을 만든다.

## 파이프라인 개요

```
오디오 ──▶ [1] 전사(transcribe.py)      ──▶  <name>.raw.txt   (API 원본, 무손실 보존)
                    │  (+ keyterms 업스트림 바이어싱)
                    ▼
          [2] 맥락 라우팅(context-hints)  ──▶  관련 memory/project/노트 파일 선별
                    ▼
          [3] 교정 서브에이전트(Claude)   ──▶  <name>.txt        (교정본, 1차 산출물)
                    │  (correction-guide + 맥락 + 용어집)    <name>.corrections.md (변경 로그)
                    ▼
          [4] 안전망(glossary-apply + verify) ──▶ 알려진 오류 강제 + 구조 무결성 검증
                    ▼
          [5] 학습(glossary-add) ──▶ 반복 확인된 매핑을 용어집에 누적
                    ▼
          [6] 사용자 보고
```

**교정은 기본으로 켜져 있다.** 사용자가 "교정 빼고 전사만"이라고 하면 [1]만 실행한다.

## 전제 조건

- 환경 변수 `ELEVENLABS_API_KEY` 설정됨
- 지원 형식: mp3, wav, m4a, mp4, webm, flac, ogg 등 / 최대 3GB
- 교정 서브에이전트는 `references/correction-guide.md`와 `assets/glossary.json`을 읽는다

---

## [1] 전사

원본 API 출력을 `<name>.raw.txt`로 보존한다(교정본과 분리해 나중에 대조·검증 가능하게). `--suffix raw`가 이걸 담당한다.

```bash
python3 ~/.claude/skills/elevenlabs-stt/scripts/transcribe.py "<파일>" --suffix raw [옵션]
```

**정확도 향상 — keyterms 업스트림 바이어싱(권장):** 용어집의 정답 표기를 미리 API에 주입하면 오인식을 *원천에서* 줄인다("이나원(오인식 예)"이 애초에 안 나오게). 전사 전에 keyterms 파일을 만들어 넘긴다:

```bash
# 사용자가 도메인 힌트를 줬으면 --domains 로 좁히고, 없으면 전체 canonical 사용
python3 ~/.claude/skills/elevenlabs-stt/scripts/postprocess.py keyterms \
  [--domains "사내교육"] [--extra "추가용어1,추가용어2"] \
  --out /tmp/keyterms.txt
python3 ~/.claude/skills/elevenlabs-stt/scripts/transcribe.py "<파일>" --suffix raw \
  --keyterms-file /tmp/keyterms.txt --language ko
```

- keyterms 사용 시 **+20% 과금**이 붙는다. 비용에 민감하거나 사용자가 "keyterms 빼줘"라고 하면 생략한다(사후 교정이 상당수 잡아준다).
- 화자가 여럿이면 `--diarize --num-speakers <N>`으로 화자 분리 정확도를 높인다.
- 결정적 출력이 필요하면 `--temperature 0`.

전사 옵션(언어/화자분리/SRT 등)은 아래 "옵션" 절 참고. 이 단계가 끝나면 `<name>.raw.txt`(+옵션 `.srt`)가 생긴다.

## [2] 맥락 라우팅

무엇이 올바른 표기인지 알아야 교정할 수 있다. 전사본에 어떤 도메인이 걸려 있는지 스캔한다:

```bash
python3 ~/.claude/skills/elevenlabs-stt/scripts/postprocess.py context-hints "<name>.raw.txt"
```

이 출력(감지된 도메인, 매칭된 용어)과 **당신이 세션에 이미 로드하고 있는 MEMORY.md 인덱스**를 함께 보고, 이 전사본 교정에 도움이 될 맥락 파일을 3~6개 골라라:

- **항상 포함:** `assets/glossary.json`, 그리고 표기 교정 피드백 메모리 (`.../memory/feedback_<표기규칙>.md`, `feedback_<이름표기>.md`)
- **도메인별:** 전사 주제에 맞는 `project_*.md` (예: 우리회사 강의면 `project_<도메인>_*`, 다른 도메인이면 `project_<도메인>.md`), 관련 `<노트폴더>/*/llms.txt`
- **사용자 힌트:** "이건 ○○ 강의야" 또는 `--context <파일>`을 주면 그 맥락을 최우선으로 넘긴다

메모리 디렉토리 경로: `~/.claude/projects/<프로젝트-폴더명>/memory/` (프로젝트 폴더명은 작업 경로를 인코딩한 것이라 환경마다 다릅니다 — `ls ~/.claude/projects/` 로 확인하세요).
관련 파일명이 애매하면 `MEMORY.md` 인덱스에서 훅(hook) 설명을 보고 고른다. 과하게 많이 넣지 말 것 — 서브에이전트가 실제로 읽을 3~6개만.

## [3] 교정 서브에이전트

무거운 전사본이 메인 대화 context를 오염시키지 않도록, 교정은 **서브에이전트**가 맡는다. Agent 도구(general-purpose)로 아래 템플릿을 채워 스폰한다:

```
너는 STT 전사본 교정 전문가다. 아래 지침과 맥락을 읽고, 원본 전사본을 맥락에 맞게 교정하라.

1. 먼저 이 규칙서를 읽어라(교정 원칙·강도·출력형식·타임스탬프 보존 규칙이 여기 있다):
   ~/.claude/skills/elevenlabs-stt/references/correction-guide.md
2. 용어집(정답 표기)을 읽어라:
   ~/.claude/skills/elevenlabs-stt/assets/glossary.json
3. 맥락 파일을 읽어라(이 화자·주제의 고유명사/기술용어 정답 근거):
   <선별한 맥락 파일 경로들, 한 줄에 하나씩>
4. 교정할 원본 전사본:
   <name>.raw.txt
5. 교정 강도: <conservative | moderate | aggressive>   (기본 conservative)
6. 도메인 힌트: <사용자가 준 힌트, 없으면 "없음">

작업:
- 규칙서의 원칙을 지켜 교정하라. 특히: 타임스탬프 [MM:SS]와 화자 라벨 [speaker_x], 세그먼트 구조는 절대 바꾸지 말고 그 안의 텍스트만 교정. 내용을 요약/삭제/창작하지 말 것. 확신 없으면 원문 유지 후 플래그.
- 교정본을 여기에 써라: <name>.txt
- 변경 로그(규칙서의 형식)를 여기에 써라: <name>.corrections.md
- 최종 메시지로: 주요 교정 건수, 플래그 건수, 용어집 추가 제안(있으면 canonical←variants 형식), 두 파일 경로를 간결히 요약해 돌려줘라. 전사본 전문은 되돌리지 마라.
```

긴 전사본(수천 단어+)이면 서브에이전트에게 섹션 단위 처리 + 결정 일관성 유지를 상기시켜라(규칙서에 있음).

## [4] 안전망

서브에이전트가 놓쳤거나 구조를 훼손했을 가능성을 결정적으로 점검한다:

```bash
# 알려진 오류(safe_replace) 강제 — 서브에이전트가 혹시 놓쳤어도 보장
python3 ~/.claude/skills/elevenlabs-stt/scripts/postprocess.py glossary-apply "<name>.txt"

# 구조 무결성: 타임스탬프/화자라벨 시퀀스 보존 + 분량 급변 감지(요약/환각 방지)
python3 ~/.claude/skills/elevenlabs-stt/scripts/postprocess.py verify "<name>.raw.txt" "<name>.txt"
```

`verify`가 ❌(exit 2)면 서브에이전트가 시간축을 바꾸거나 내용을 누락했을 수 있다 — 로그를 보고 재교정하거나 사용자에게 알려라.

## [5] 학습

서브에이전트가 "용어집 추가 제안"을 냈고, 그게 앞으로도 반복될 법한 명백한 매핑이면 용어집에 누적한다(다음부터 [4] 안전망이 즉시 결정적으로 교정):

```bash
python3 ~/.claude/skills/elevenlabs-stt/scripts/postprocess.py glossary-add \
  --canonical "임베딩" --variants "임 베딩,임베팅" --domain "기술용어" \
  --note "STT가 자주 분절" [--safe]
```

- `--safe`는 오탐 위험이 전혀 없는 명백한 오인식에만(그 variant가 정상 단어일 리 없을 때). 애매하면 붙이지 마라(맥락 힌트로만 남는다).
- 사용자 이름·기관명처럼 **중요하고 반복되는** 교정이 새로 발견되면, CLAUDE.md의 memory 습관대로 feedback 메모리로도 저장할지 사용자에게 제안하라(용어집은 이 스킬 전용, 메모리는 전 세션 공용).

## [6] 보고

사용자에게 간결히: 교정본 경로(`<name>.txt`), 원본(`<name>.raw.txt`), 변경 로그(`<name>.corrections.md`), 주요 교정 요약(예: "이나원(오인식 예)→우리회사 3건, 재미나이→Gemini 2건 등 총 N건"), 플래그된 불확실 항목(있으면 사용자 확인 요청).

---

## 옵션

### 교정 강도 (기본: conservative)
- **conservative** — 고유명사·기술용어·명백한 오인식만. 말투·구어체 보존. (회의록·인터뷰·강의 녹취)
- **moderate** — + 문장부호·띄어쓰기·문법·필러 정돈.
- **aggressive** — 읽기 좋은 문어체로 정리. (블로그·콘텐츠·요약 초안)

사용자 표현으로 매핑: "그대로 살려서"/"녹취 정확히"→conservative, "읽기 좋게 정리"→moderate, "글로 다듬어"/"블로그용"→aggressive.

### 교정 없이 전사만
사용자가 "교정 빼고 전사만", "raw만" 요청 시 [1]만 실행하고 `<name>.txt`로 저장(suffix 없이). 예전 동작과 동일.

### 전사 옵션 (transcribe.py)
| 옵션 | 설명 |
|------|------|
| `--language ko` | 언어 코드 지정 (미지정 시 자동 감지) |
| `--diarize` | 화자 분리 |
| `--num-speakers N` | 최대 화자 수(1-32), 화자 분리 정확도↑ |
| `--srt` | SRT 자막 파일 생성 |
| `--keyterms-file` | 업스트림 바이어싱 용어 파일 (+20% 과금) |
| `--temperature 0` | 결정적 출력 |
| `--no-verbatim` | 필러/말더듬 업스트림 제거 (scribe_v2) |
| `--suffix raw` | `<name>.raw.txt`로 저장 (파이프라인용) |

## 출력물

| 파일 | 내용 |
|------|------|
| `<name>.raw.txt` | ElevenLabs API 원본 전사 (무손실, 감사·대조용) |
| `<name>.txt` | **교정본 — 1차 산출물** |
| `<name>.corrections.md` | 변경 로그 (무엇을 왜 바꿨는지 + 불확실 플래그) |
| `<name>.srt` | (옵션) SRT 자막 |

## 리소스

- `scripts/transcribe.py` — ElevenLabs Scribe 전사 (keyterms/화자/언어 옵션)
- `scripts/postprocess.py` — 결정적 후처리: `glossary-apply`(safe 치환) / `context-hints`(라우팅) / `keyterms`(바이어싱 목록) / `verify`(구조검증) / `glossary-add`(학습)
- `references/correction-guide.md` — 교정 서브에이전트용 규칙서 (원칙·강도·출력형식). 서브에이전트가 항상 먼저 읽는다
- `assets/glossary.json` — 정답 표기 용어집 (memory 시드 + 지속 학습)

## 모델

**scribe_v2** — 최신 SOTA, 90+ 언어, 워드레벨 타임스탬프, 최대 32화자 분리, keyterms 바이어싱 지원.
