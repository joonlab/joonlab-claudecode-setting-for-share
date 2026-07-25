# 다이어그램 설계 철학

## 핵심 원칙: 기계적 변환이 아닌 의미적 재설계

**다이어그램을 형식 간에 변환하지 마세요. 재설계하세요.**

각 다이어그램 플랫폼(Mermaid, PlantUML, Excalidraw)은 **시각적 사고**의 다른 방식을 나타냅니다. 멀티 플랫폼 다이어그램을 만들 때, 슬라이드의 핵심 개념을 분석하고 각 도구의 고유한 장점을 활용하는 플랫폼별 다이어그램을 설계하세요.

## 플랫폼 비교

| 플랫폼 | 최적 용도 | 시각적 패러다임 | 핵심 장점 | 사용 시점 |
|--------|----------|----------------|----------|----------|
| **Mermaid** | 흐름, 프로세스, 시퀀스 | 선형, 구조적 | 깔끔한 문법, 실시간 렌더링, 개발자 친화적 | 워크플로우, 파이프라인, 상태 머신, API 흐름 |
| **PlantUML** | 아키텍처, UML, 공식 모델 | 계층적, 관계적 | 풍부한 UML 표기법, 컴포넌트 경계, 배포 컨텍스트 | 시스템 아키텍처, 클래스 관계, 배포 다이어그램 |
| **Excalidraw** | 스케치, 브레인스토밍, 비공식 | 공간적, 자유형 | 손으로 그린 스타일, 유연한 위치 지정, 주석 | 화이트보드 세션, 개념적 사고, 비공식 설명 |

## 설계 프로세스

### 1단계: 슬라이드 의미 분석

자문하세요:
- 이 슬라이드의 **핵심 개념**은 무엇인가?
- 다음 중 무엇에 관한 것인가:
  - **프로세스/흐름?** (A→B→C 진행)
  - **구조/아키텍처?** (컴포넌트와 관계)
  - **개념/아이디어?** (추상적 사고, 브레인스토밍)
  - **상태/생명주기?** (전환과 조건)
  - **비교?** (나란히 옵션)

### 2단계: 플랫폼 장점 매칭

| 슬라이드 의미 | 최적 플랫폼 | 이유 |
|--------------|-------------|------|
| 프로세스/워크플로우 | **Mermaid flowchart** | 방향성 흐름, 명확한 진입/출구 |
| API 상호작용 | **Mermaid sequence** | 시간 기반 메시지 전달 |
| 시스템 아키텍처 | **PlantUML component** | 컴포넌트 경계, 인터페이스 |
| 배포 토폴로지 | **PlantUML deployment** | 물리적 노드 배치 |
| 클래스 설계 | **PlantUML class** | 상속, 관계, 메서드 |
| 브레인스토밍 | **Excalidraw sketch** | 비공식적, 유연, 주석 가능 |
| 개념적 관계 | **Excalidraw spatial** | 근접성, 그룹화, 컨테이너 |

### 3단계: 플랫폼에 맞게 설계 (변환 아님)

**이렇게 생각하지 마세요:** "이 다이어그램을 어떻게 변환하지?"

**이렇게 생각하세요:**
- **Mermaid:** "여기서 흐름이나 시퀀스는 무엇인가?"
- **PlantUML:** "컴포넌트와 그들의 관계는 무엇인가?"
- **Excalidraw:** "이것을 더 명확하게 스케치하려면?"

## 플랫폼별 가이드라인

### Mermaid: 흐름과 방향

**시각적 사고:** "이것이 어떻게 이동/변환/진행되는가?"

**설계 질문:**
1. 진입점과 출구점은 무엇인가?
2. 변환 단계는 무엇인가?
3. 결정 지점이나 분기가 있는가?
4. 플로우차트, 시퀀스, 상태 다이어그램 중 어느 것이 더 적합한가?

**예시:**
"Device plugins이 GPU를 스케줄 가능한 Kubernetes 리소스로 변환"이라는 슬라이드:

```mermaid
flowchart LR
    GPU[GPU 하드웨어] -->|발견| DP[Device Plugin]
    DP -->|등록| Kubelet
    Kubelet -->|광고| Scheduler
    Scheduler -->|할당| Pod
```

**왜 Mermaid?** 하드웨어에서 오케스트레이션을 거쳐 워크로드까지 **정보의 흐름** 강조.

**Mermaid 기능 활용:**
- 논리적 그룹화를 위한 서브그래프
- 다양한 화살표 유형 (실선, 점선, 굵은선)
- 노드 형태 (사각형, 원, 결정용 다이아몬드)
- 엣지 라벨
- 다양한 다이어그램 유형 (flowchart, sequence, state, class, ER, gantt)

### PlantUML: 구조와 관계

**시각적 사고:** "이 컴포넌트들은 어떻게 연결되고 상호작용하는가?"

**설계 질문:**
1. 아키텍처 컴포넌트는 무엇인가?
2. 경계(패키지, 레이어, 노드)는 무엇인가?
3. 어떤 인터페이스나 계약이 존재하는가?
4. 컴포넌트, 배포, 클래스, 액티비티 다이어그램 중 어느 것이 더 적합한가?

**예시:**
같은 슬라이드, 아키텍처 강조:

```plantuml
@startuml
!theme plain

package "Node" {
    component [Device Plugin] as DP
    component [Kubelet] as K
    database "GPU Hardware" as GPU
}

package "Control Plane" {
    component [Scheduler] as S
    component [API Server] as API
}

GPU -down-> DP: Discovery
DP -right-> K: gRPC\nRegistration
K -up-> API: Advertise\nResources
API <-down-> S: Resource\nTracking

note right of DP
  Implements Device
  Plugin API v1beta1
end note

@enduml
```

**왜 PlantUML?** **컴포넌트 경계**, 패키지, 공식적인 관계 표시. 흐름보다 아키텍처 구조 강조.

**PlantUML 기능 활용:**
- 패키지와 네임스페이스
- 스테레오타입 (<<service>>, <<database>>)
- 인터페이스 정의
- 노트와 주석
- 배포 노드와 아티팩트
- 풍부한 UML 표기법

### Excalidraw: 공간적이고 비공식적

**시각적 사고:** "이것을 접근하기 쉽고 명확하게 스케치하려면?"

**설계 질문:**
1. 어떤 공간적 관계가 중요한가 (근접성, 포함, 분리)?
2. 어떤 주석이 통찰을 더하는가?
3. 비공식적 스타일이 어떻게 이것을 더 접근하기 쉽게 만드는가?
4. 어떤 그룹화나 컨테이너가 컨텍스트를 제공하는가?

**예시:**
같은 슬라이드, 공간적/개념적 관계 강조:

**시각적 레이아웃:**
```
┌──────────────────────────────────────────────────┐
│  Worker Node (손으로 그린 컨테이너)              │
│                                                  │
│  ┌────────────┐                                  │
│  │   GPU 0    │ ←─────┐                          │
│  │   GPU 1    │       │                          │
│  └────────────┘       │                          │
│                       │                          │
│  ┌───────────────────┴──────┐                    │
│  │   Device Plugin          │                    │
│  │  "발견 & 노출"           │                    │
│  └───────────┬──────────────┘                    │
│              │ gRPC                               │
│              ↓                                    │
│  ┌────────────────────────┐                      │
│  │      Kubelet           │                      │
│  │  "용량 광고"           │                      │
│  └────────────┬───────────┘                      │
└───────────────┼──────────────────────────────────┘
                │ HTTPS
                ↓
        ┌───────────────┐
        │   Scheduler   │ ← "이제 GPU 인식!"
        │ (Control Plane) │
        └───────────────┘
```

**왜 Excalidraw?**
- 비공식적 스타일이 아키텍처를 접근하기 쉽게 만듦
- 공간 위치가 "노드 내부" vs "컨트롤 플레인" 표시
- 주석이 내러티브 추가
- 워크샵/협업에서 편집 가능

**Excalidraw 기능 활용:**
- 손으로 그린 미학 (자동)
- 유연한 위치 지정 (픽셀 정밀 배치)
- 그룹화와 컨테이너
- 라벨 부착된 화살표
- 색상 코딩된 영역
- 자유형 주석

## 베스트 프랙티스

### 1. 슬라이드 의미로 시작
항상 질문: "이 슬라이드가 전달하려는 것은?" 플랫폼 선택 전에.

### 2. 하나의 플랫폼이 주력
슬라이드의 핵심 개념에 가장 적합한 플랫폼 선택. Slidev에 인라인 임베드.

### 3. 나머지는 선택사항
다른 플랫폼은 가치를 더하거나 사용자가 멀티 플랫폼 내보내기를 요청할 때만.

### 4. 재설계, 변환 아님
각 플랫폼은 그 장점에 맞게 설계된 다이어그램을 받아야 함, 기계적 변환 아님.

### 5. 플랫폼 기능 활용
- **Mermaid:** 적절한 다이어그램 유형 사용 (flowchart vs sequence vs state)
- **PlantUML:** 스테레오타입, 패키지, 적절한 UML 표기법 사용
- **Excalidraw:** 공간 위치, 주석, 그룹화 사용

### 6. 단순하게 유지
모든 플랫폼은 인지 부하 제한의 혜택 (다이어그램당 ≤6-7개 요소).

## 멀티 플랫폼 워크플로우

여러 플랫폼용 다이어그램 생성 시:

**옵션 1: 단일 플랫폼**
- 슬라이드 의미 분석
- 최적 플랫폼 선택
- 플랫폼 장점 활용하여 다이어그램 설계
- 인라인 임베드 (Mermaid) 또는 이미지 참조

**옵션 2: 모든 플랫폼 (의미적 재설계)**
- 슬라이드 의미 한 번 분석
- **세 개의 다른 다이어그램** 설계 - 각각 해당 플랫폼에 최적화
- 사용자가 같은 개념에 대한 세 가지 다른 시각적 관점 획득
- 모든 소스는 `diagrams/`에, 렌더는 `public/images/`에 저장

## 파일 구성

**소스** (`diagrams/`):
- 버전 관리됨, 편집 가능
- `diagram-name.mmd` (Mermaid)
- `diagram-name.puml` (PlantUML)
- `diagram-name.excalidraw` (Excalidraw JSON)

**렌더** (`public/images/diagram-name/`):
- 생성된 아티팩트, 재생성 가능
- `diagram.svg` (Mermaid 렌더)
- `diagram-plantuml.svg` (PlantUML 렌더)
- `diagram-excalidraw.svg` (Excalidraw 렌더)

## 예시: 같은 개념, 세 플랫폼

### 슬라이드: "Kubernetes Device Plugin 워크플로우"

#### Mermaid 설계 (흐름)
```mermaid
flowchart TD
    Start([플러그인 시작]) --> Discover[GPU 발견]
    Discover --> Register[Kubelet에 등록]
    Register --> Watch[할당 요청 대기]
    Watch --> Allocate{할당 요청?}
    Allocate -->|예| Configure[디바이스 구성]
    Configure --> Watch
    Allocate -->|아니오| Watch
```
**강조:** 단계별 프로세스 흐름.

#### PlantUML 설계 (아키텍처)
```plantuml
@startuml
package "Device Plugin Framework" {
    interface "Registration" as Reg
    interface "DevicePlugin" as DP

    component [Plugin Implementation] as PI
    component [Kubelet] as K

    PI .up.|> DP: implements
    PI -right-> Reg: calls
    K -left-> Reg: provides
    K -down-> DP: invokes
}

node "Worker Node" {
    artifact "GPU Device" as GPU
}

PI -down-> GPU: manages

@enduml
```
**강조:** 컴포넌트 관계와 인터페이스.

#### Excalidraw 설계 (개념)
손으로 그린 스케치:
- GPU 하드웨어가 있는 Worker Node 컨테이너
- "Your code" 라벨이 붙은 Device Plugin
- "K8s agent" 라벨이 붙은 Kubelet
- 노드 외부에 "Control Plane" 라벨이 붙은 Scheduler
- 주석: "Hardware", "discovers", "registers via gRPC", "reports capacity", "이제 GPU 인식!"

**강조:** 비공식적, 주석 달림, "코드가 어디에 있는지" 표시.

## 요약

**이전 접근:** 한 형식에서 생성, 다른 형식으로 기계적 변환
**새 접근:** 슬라이드 의미 분석, 각 플랫폼 장점에 맞게 다이어그램 설계

**핵심 원칙:** 각 다이어그램 플랫폼은 시각적으로 **생각하는 다른 방식**. 올바른 개념에 올바른 사고 사용.

**결과:** 각 도구의 고유한 기능을 활용하는 플랫폼에 적합한 다이어그램, 최소 공통 분모 변환이 아님.
