# Components

## Sources

- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/requirements-analysis/requirements.md` (요구사항 FR, NFR). 요구사항 번호는 `FR<n>.<m>`, `NFR<n>`으로 인용합니다.
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/user-stories/stories.md` (스토리 US, 인수 기준 AC). `US<n>.<m>`, `AC<n>.<m>.<k>`로 인용합니다.
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/refined-mockups/interaction-spec.md`, `mockups.md` (화면과 상태 전환). 화면은 `M<n>`으로 인용합니다.
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/practices-discovery/team-practices.md` (확정한 실무 방식)
- `domain-design-questions.md` Q1~Q6 [Q1] [Q2] [Q3] [Q4] [Q5] [Q6]
- `[R-nn]`은 리뷰 단계에서 사람이 정한 결정입니다. `[assumption]`은 사람이 아직 확정하지 않은 가정입니다.

## 범위

이 문서는 코드로 짜는 구성 요소(논리적 구성 요소)의 경계, 책임, 엔티티 소유만 정합니다. 배포 단위(하나의 서비스로 묶을지)는 Units Generation에서, 기술 선택과 NFR 패턴은 이후 단계에서 정합니다. DB, 지표와 로그 저장소, Slack, LLM 서비스, 쿠버네티스 API, 장애 주입 도구, 설정 파일은 구성 요소가 아니라 구성 요소가 쓰는 외부 의존입니다. 엔티티는 소유와 모양(식별자, 속성 이름, 다른 구성 요소 엔티티에 대한 참조)만 적고, 타입과 제약은 Functional Design에서 정합니다.

## Part A. 구성 요소 카탈로그

```yaml
components:
  - name: SlackInterface
    summary: Slack 이벤트를 명령으로 바꿔 전달하고 장애 상태를 Slack에 표시하는 접점
    behaviour: >
      Slack 메시지, 모달, 버튼 이벤트를 명령(승인, 거절, 값 수정, 실제 조치 기록)으로 바꿔 해당 구성 요소에 전달만 한다.
      규칙을 판단하거나 Decision을 쓰지 않는다. 장애마다 메시지 한 건을 올리고 상태가 바뀌면 같은 메시지를 수정하며
      단계별 기록은 스레드에 남긴다. 상태는 글자 라벨로 표시하고 색에만 의존하지 않는다. 버튼 단계에서 허용 목록 검사를
      PermissionChecker에 물어 목록에 없는 사용자에게는 본인에게만 보이는 안내를 띄우고(이중 방어), 막은 시도는
      ActionExecutor에 거부된 시도로 전달한다. 자세히 보기는 읽기 전용이라 누구나 열 수 있다. 15분 재알림은 스레드에
      승인자 멘션 답글로 올린다. 장애 상태 변경 이벤트를 받아 메시지를 갱신한다. 회차 종료 한 줄 요약도 게시한다.
    responsibilities:
      - Slack 이벤트를 명령으로 변환해 전달
      - 장애 메시지와 스레드 기록 표시, 상태 라벨 표시
      - 권한 없는 사용자와 중복 클릭에 대한 안내
      - 회차 종료 한 줄 요약 게시
    depends_on:
      - component: IncidentLifecycleManager
        interaction: 상태 변경 이벤트를 받고, 실제 조치 기록 명령을 전달한다
        style: event
      - component: ActionExecutor
        interaction: 승인, 거절, 값 수정, 거부된 시도 명령을 전달한다
        style: sync
      - component: IncidentRecordStore
        interaction: 상세 보기에 쓸 기록을 읽기 전용으로 읽는다
        style: sync
      - component: PermissionChecker
        interaction: 버튼 단계에서 사용자가 허용 목록에 있는지 묻는다
        style: sync
    dependents:
      - component: ReportBuilder
        interaction: 회차 종료 한 줄 요약 게시를 요청한다
    external_dependencies:
      - name: Slack
        kind: third-party-api
        purpose: 메시지, 모달, 버튼 이벤트, 스레드, 본인에게만 보이는 메시지
    entities:
      - name: SlackMessageRef
        identifier: incidentId
        attributes: [incidentId, channelId, messageId, threadId]
        references:
          - entity: Incident
            owned_by: IncidentRecordStore
            relationship: 각 SlackMessageRef는 장애 한 건의 메시지를 가리킨다

  - name: IncidentLifecycleManager
    summary: 알림을 장애로 만들고 상태 전환 규칙, 모든 타이머, 복구 판정을 소유한다
    behaviour: >
      알림을 받으면 같은 서비스와 같은 알림 규칙의 열린 장애가 없을 때만 새 장애를 만들고, 열린 장애가 있으면
      10분 안에는 다시 분석하지 않는다. 상태 전환 표(interaction-spec.md)에 없는 전환은 거절하며, 전환은 장애의 버전을
      비교해 원자적으로 갱신한다. 승인 처리의 전환은 ActionExecutor가 연 트랜잭션 안에서 수행해 Decision과 ExecutionRequest 저장과 같은 트랜잭션이 되게 하고(Decision은 저장하지 않는다), 실제 조치 기록과 복구 기록은 이 구성 요소가 전환과 같은 트랜잭션으로 저장한다.
      15분 재알림, 30분 무응답 만료, 실행 완료 후 10분 복구 기한을 계산하고, 복구 판정(실행 완료 후 10분 안에
      3분 유지 확인, 3분 전에 벗어나면 처음부터 다시 세기, 복구 실패, 지연 복구, 자동 회복)도 이 구성 요소 한 곳에서
      한다. RecoveryMonitor가 보내는 정상 범위 진입과 이탈 관찰 이벤트와 저장된 시각으로 판정하며, 에이전트가
      재시작되면 장애 저장소에 저장된 Timer와 RecoveryWatch를 시작 시 복원하고 열린 RecoveryWatch마다 RecoveryMonitor에
      현재 상태 보고를 요청해 이어서 계산한다. 꺼져 있는 동안 만료
      시각이 지났으면 재시작 직후 만료 처리한다. 장애 종료 조건(평소 운영과 평가 회차)을 판정하고 상태 변경 이벤트를
      발행한다. 다른 구성 요소는 이벤트나 전환 요청으로만 상태를 바꾼다. [R-01] [R-03] [R-04]
    responsibilities:
      - 알림 수신, 장애 생성, 중복 분석 방지
      - 상태 전환 규칙, 버전 비교 원자 전환(승인 전환은 호출자 트랜잭션 안에서 수행), 실제 조치 기록과 복구 기록의 트랜잭션 저장
      - 15분 재알림, 30분 무응답 만료, 10분 복구 기한, 3분 유지 타이머와 복구 판정
      - 실제 조치 기록 명령 처리와 장애 종료 판정, 상태 변경 이벤트 발행
      - 시작 시 Timer와 RecoveryWatch 복원, 열린 RecoveryWatch마다 RecoveryMonitor에 현재 상태 보고 요청
    depends_on:
      - component: IncidentRecordStore
        interaction: 장애 상태, 전환 시각, Timer, RecoveryWatch, 실제 조치 기록, 복구 기록을 저장하고 시작 시 복원한다
        style: sync
    dependents:
      - component: SlackInterface
        interaction: 상태 변경 이벤트를 받고 실제 조치 기록 명령을 전달한다
      - component: CauseAnalyzer
        interaction: 장애 생성 이벤트를 받고 분석 완료나 실패 전환을 요청한다
      - component: ActionExecutor
        interaction: 승인 처리 때 ActionExecutor가 연 트랜잭션 안에서 상태 전환을 수행하고 실행 완료와 실행 실패 전환을 받는다
      - component: RecoveryMonitor
        interaction: 감시 시작과 현재 상태 보고 요청 이벤트를 보내고 관찰 이벤트를 받는다
    external_dependencies:
      - name: 알림 발생원
        kind: third-party-api
        purpose: 지표 알림 수신
    entities:
      - name: Timer
        identifier: timerId
        attributes: [timerId, incidentId, kind, anchorTime, dueAt, status]
        references:
          - entity: Incident
            owned_by: IncidentRecordStore
            relationship: 각 Timer는 장애 한 건에 속한다
      - name: RecoveryWatch
        identifier: watchId
        attributes: [watchId, incidentId, executionCompletedAt, normalEnteredAt, holdStartedAt, outcome]
        references:
          - entity: Incident
            owned_by: IncidentRecordStore
            relationship: 각 RecoveryWatch는 장애 한 건의 복구 판정 한 번이다

  - name: SignalCollector
    summary: 분석과 복구 관찰에 쓰는 지표, 로그, 배포 이력을 모은다
    behaviour: >
      장애 한 건의 분석에 필요한 지표, 로그, 최근 배포 이력을 모은다. 트레이스는 모으지 않는다.
      일부 소스가 실패해도 가능한 데이터를 돌려주고 누락된 소스를 함께 알린다. 복구 관찰에는 알림 지표의
      현재 값을 돌려준다. 수집한 로그와 이력의 내용은 데이터로만 다룬다.
    responsibilities:
      - 지표, 로그, 배포 이력 수집
      - 누락된 소스 표시
      - 알림 지표의 현재 값 조회
    depends_on: []
    dependents:
      - component: CauseAnalyzer
        interaction: 분석 입력을 받는다
      - component: RecoveryMonitor
        interaction: 알림 지표의 현재 값을 조회한다
    external_dependencies:
      - name: 지표 저장소
        kind: database
        purpose: 지표 조회
      - name: 로그 저장소
        kind: database
        purpose: 로그 조회
      - name: 배포 이력 소스
        kind: other
        purpose: 최근 배포 버전과 시각 조회
    entities:
      - name: SignalSnapshot
        identifier: snapshotId
        attributes: [snapshotId, incidentId, collectedAt, sources, missingSources]
        references:
          - entity: Incident
            owned_by: IncidentRecordStore
            relationship: 각 SignalSnapshot은 장애 한 건의 분석 입력이다

  - name: LlmGateway
    summary: 모든 LLM 호출이 반드시 통과하는 단일 관문
    behaviour: >
      LLM으로 보내기 전에 이메일, 카드번호 같은 민감 정보 패턴을 마스킹하고 마스킹을 거치지 않은 데이터는
      보내지 않는다. 로그와 배포 이력의 문장이 지시나 권한을 바꾸지 못하도록 데이터와 지시를 구분해 전달한다.
      장애 한 건의 LLM 비용을 집계해 0.5달러를 넘으면 호출을 막는다. 호출마다 시간 제한을 둔다.
      응답이 정해진 구조를 따르는지 검증하고 아니면 실패로 돌려준다. 테스트에서 대체할 수 있어야 한다.
      평가 도구에는 회차 비용 조회를 읽기 전용으로만 제공하고 LlmCallLog를 고칠 수 없게 한다. [R-03]
    responsibilities:
      - 민감 정보 마스킹과 데이터, 지시 구분
      - 건당 비용 집계와 상한 적용, 읽기 전용 회차 비용 조회
      - 호출 시간 제한
      - 출력 형식 검증
    depends_on: []
    dependents:
      - component: CauseAnalyzer
        interaction: 마스킹과 비용 상한이 적용된 LLM 호출을 요청한다
      - component: ReportBuilder
        interaction: 회차 비용 집계를 읽기 전용으로 조회한다
    external_dependencies:
      - name: LLM 서비스
        kind: third-party-api
        purpose: 원인 분석 추론
    entities:
      - name: LlmCallLog
        identifier: callId
        attributes: [callId, incidentId, attemptedAt, costUsd, masked, outcome]
        references:
          - entity: Incident
            owned_by: IncidentRecordStore
            relationship: 각 LlmCallLog는 장애 한 건의 호출 하나를 기록한다

  - name: CauseAnalyzer
    summary: 원인 후보 상위 3개와 근거, 신뢰도, 추천 조치를 만든다
    behaviour: >
      장애 생성 이벤트를 받아 수집한 데이터와 유사 사례를 LlmGateway에 보내 원인 후보 상위 3개를 만든다.
      후보마다 고정 원인 유형 목록(잘못된 배포, 응답 없는 프로세스, 트래픽 급증, 외부 의존 서비스 지연, 기타)에서
      유형 하나를 고르고 설명과 신뢰도를 붙인다. 1순위 신뢰도가 기준값(70%) 이상이면 1순위만, 미만이면 후보 3개를
      모두 보이는 제안으로 만든다. 화이트리스트(롤백, 재시작, 스케일 조정)에 해당하는 조치가 없으면 조치 없음으로
      표시한다. 분석 실패, 비용 상한 중단, 형식 오류는 "분석 실패"로 전환을 요청한다. 시간이 남으면 런북을 근거에
      포함한다.
    responsibilities:
      - 원인 후보, 유형, 근거, 신뢰도 산출과 기준값 적용
      - 추천 조치 선택과 화이트리스트 범위 확인
      - 분석 실패 판정
      - 런북 참조 (Should)
    depends_on:
      - component: IncidentLifecycleManager
        interaction: 장애 생성 이벤트를 받고 분석 완료나 실패 전환을 요청한다
        style: event
      - component: SignalCollector
        interaction: 분석 입력을 가져온다
        style: sync
      - component: SimilarCaseRetriever
        interaction: 같은 원인 유형의 해결된 사례를 가져온다
        style: sync
      - component: LlmGateway
        interaction: 마스킹과 비용 상한을 거친 LLM 호출을 한다
        style: sync
      - component: IncidentRecordStore
        interaction: 추천을 저장한다
        style: sync
    dependents: []
    external_dependencies:
      - name: 런북 문서
        kind: object-store
        purpose: 분석 근거 참조 (Should)
    entities:
      - name: AnalysisRun
        identifier: analysisId
        attributes: [analysisId, incidentId, startedAt, finishedAt, outcome, failureReason]
        references:
          - entity: Incident
            owned_by: IncidentRecordStore
            relationship: 각 AnalysisRun은 장애 한 건의 분석 한 번이다

  - name: SimilarCaseRetriever
    summary: 같은 원인 유형의 해결된 장애 기록을 찾는다
    behaviour: >
      해결된 장애 기록 중 같은 원인 유형의 사례를 검색해 사례 ID와 요약을 돌려준다. 해결된 기록이 없으면
      빈 결과(참조 사례 0건)를 돌려준다. 검색 방식은 바꿔도 분석 구성 요소에 영향이 없어야 한다.
      복구 확정이나 실제 조치 기록으로 닫힌 건만 해결된 기록으로 보는지는 설계 단계에서 정한다.
    responsibilities:
      - 유사 사례 검색과 사례 ID 반환
      - 검색 방식 교체 가능성 유지
    depends_on:
      - component: IncidentRecordStore
        interaction: 해결된 장애 기록을 읽는다
        style: sync
    dependents:
      - component: CauseAnalyzer
        interaction: 유사 사례를 요청한다
    external_dependencies: []
    entities: []

  - name: PermissionChecker
    summary: 승인 허용 목록의 단일 출처를 읽어 사용자 권한을 답한다
    behaviour: >
      승인과 거절을 할 수 있는 Slack 사용자 ID 허용 목록을 설정 파일 하나에서만 읽고, 사용자가 목록에 있는지
      답한다. 호출하는 구성 요소는 이 답을 그대로 쓰며 목록을 따로 읽지 않는다. 버튼 단계(SlackInterface)와 실행
      직전(ActionExecutor)이 모두 이 구성 요소를 호출하는 이중 방어이고, 실행 가능 여부의 최종 판단은 ActionExecutor에만
      있다. 목록을 읽지 못하면 "권한 없음"으로 답한다. [R-06]
    responsibilities:
      - 허용 목록 로드와 사용자 권한 응답
      - 목록을 읽지 못할 때 권한 없음으로 응답
    depends_on: []
    dependents:
      - component: SlackInterface
        interaction: 버튼 단계에서 사용자 권한을 묻는다
      - component: ActionExecutor
        interaction: 승인 처리와 실행 직전에 사용자 권한을 묻는다
    external_dependencies:
      - name: 승인 허용 목록 설정 파일
        kind: other
        purpose: 승인과 거절이 가능한 Slack 사용자 ID 목록의 단일 출처
    entities: []

  - name: ActionExecutor
    summary: 승인 처리와 화이트리스트 조치 실행을 맡는다
    behaviour: >
      승인 처리를 담당하는 도메인 서비스를 이 구성 요소가 소유한다. SlackInterface가 전달한 승인, 거절, 값 수정 명령을
      받으면 PermissionChecker로 승인자를 확인하고, 조치가 롤백, 재시작, 스케일 조정의 화이트리스트에 있는지와
      수정값이 허용 범위 안인지 검증한 뒤 Decision(AI 추천값, 최종 승인값, 수정 여부)을 만든다. Decision의 생성과 저장은
      모두 이 구성 요소의 승인 처리 서비스가 하며, 승인, 거절, 값 수정의 유일한 출처이고 여기서만 쓴다. 승인이면 하나의
      트랜잭션 안에서 Decision 저장, ExecutionRequest("대기" 상태, Decision ID가 멱등 키)
      저장, IncidentLifecycleManager 호출로 장애 상태를 [승인 대기]에서 [실행 중]으로 버전 비교 후 원자 전환을 함께
      처리하고, 전환에 성공한 요청만 실행한다. 거절이면 Decision 저장과 [거절됨] 전환을 같은 트랜잭션으로 처리한다.
      Decision ID가 멱등 키여서 같은 승인의 중복 실행을 막는다. 실행은 쿠버네티스 조치를 멱등하게 한다(스케일 조정은
      목표 replica 수 지정, 롤백은 대상 리비전 지정, 재시작은 Deployment의 재시작 주석 값에 Decision ID를 넣어 같은 값이
      다시 적용돼도 재시작이 한 번만 일어남). 실행을 보내면 ExecutionRequest를 "전송", 끝나면 "완료"로 바꾼다.
      재시작 후에는 실행을 자동으로 다시 시도하지 않는다. 완료되지 않은 ExecutionRequest가 있으면 쿠버네티스의 실제
      상태를 조회해 Decision의 최종 승인값과 비교하고, 이미 적용되어 있으면 "실행됨(관찰 확인)"으로 ExecutionResult를
      기록하고, 적용되지 않았으면 [실행 실패]로 전환해 "직접 대응 필요"를 안내한다. 승인 확인, 권한 확인, 상태 전환,
      외부 서비스 응답 중 하나라도 확인되지 않으면 실행하지 않는다. 쿠버네티스에
      실제 적용된 값을 관찰해 ExecutionResult에 기록하며 이는 승인 내용과 실행 내용의 일치율 검증을 위한 것이다.
      권한 없음으로 거부된 시도(버튼 단계에서 막은 시도 포함)도 감사 기록(AuditEntry)에 남긴다. 실행 권한은 분석
      권한과 분리하고 화이트리스트에 해당하는 최소 권한만 가진다. [R-03] [R-04] [R-05] [R-06] [R-08] [R-10] [R-13]
    responsibilities:
      - 승인, 거절, 값 수정 명령 처리와 Decision 생성과 저장 (유일한 작성자)
      - 승인자 권한 확인(PermissionChecker 호출), 화이트리스트와 허용 범위 검증
      - Decision, ExecutionRequest 저장과 상태 원자 전환을 한 트랜잭션으로 처리한 뒤에만 실행, Decision ID 멱등 키로 중복 실행 방지
      - 멱등한 쿠버네티스 조치 실행과 관찰값 기록, 거부된 시도 감사 기록
      - 재시작 후 완료되지 않은 ExecutionRequest를 다시 실행하지 않고 실제 상태와 비교해 확정
    depends_on:
      - component: IncidentLifecycleManager
        interaction: 자신이 연 트랜잭션 안에서 상태를 원자적으로 전환하고, 실행 완료와 실행 실패 전환을 요청한다
        style: sync
      - component: IncidentRecordStore
        interaction: Decision, ExecutionRequest, ExecutionResult, 거부된 시도의 AuditEntry를 저장하고 승인 처리 트랜잭션을 연다
        style: sync
      - component: PermissionChecker
        interaction: 승인자가 허용 목록에 있는지 묻는다
        style: sync
    dependents:
      - component: SlackInterface
        interaction: 승인, 거절, 값 수정, 거부된 시도 명령을 전달한다
    external_dependencies:
      - name: 쿠버네티스 API (실행 전용 권한)
        kind: other
        purpose: 롤백, 재시작, 스케일 조정 실행과 적용된 값 관찰
    entities:
      - name: ExecutionRequest
        identifier: requestId
        attributes: [requestId, incidentId, decisionId, requestedAt, progress]
        references:
          - entity: Incident
            owned_by: IncidentRecordStore
            relationship: 각 ExecutionRequest는 장애 한 건의 실행 한 번이다
          - entity: Decision
            owned_by: IncidentRecordStore
            relationship: 각 ExecutionRequest는 값을 복사하지 않고 Decision 하나만 참조하며 Decision ID가 멱등 키다. 진행 상태(대기, 전송, 완료)만 가지고 실행 결과는 ExecutionResult에만 둔다

  - name: RecoveryMonitor
    summary: 알림 지표의 정상 범위 진입과 이탈을 관찰해 이벤트로 전달만 한다
    behaviour: >
      IncidentLifecycleManager가 보내는 감시 시작 이벤트를 받으면 SignalCollector로 알림 지표의 현재 값을 읽어
      정상 범위에 들어오거나 벗어날 때마다 관찰 이벤트를 IncidentLifecycleManager에 보낸다. 감시를 새로 등록하거나
      에이전트가 재시작되어 현재 상태 보고 요청을 받으면 상태 변화와 관계없이 현재 상태(정상 범위 안인지)를 한 번
      보고한다. 재시작 때는 SignalCollector를 통해 지표 저장소의 범위 조회로 꺼져 있던 구간의 지표를 확인해 실제
      정상 범위 진입 시각을 찾아 보고하고, 조회가 불가능하면 재시작 후 처음 관찰한 시각을 진입 시각으로 보고해
      IncidentLifecycleManager가 3분 유지를 보수적으로 다시 세게 한다. 10분 기한, 3분 유지,
      복구 확인, 복구 실패, 지연 복구, 자동 회복은 판정하지 않고 상태나 기록도 쓰지 않는다. 관찰 전용이다. [R-01] [R-07] [R-09]
    responsibilities:
      - 알림 지표의 정상 범위 진입과 이탈 관찰
      - 감시 등록과 재시작 때 현재 상태 한 번 보고, 꺼져 있던 구간의 진입 시각 찾기
      - 관찰 이벤트 전달
    depends_on:
      - component: IncidentLifecycleManager
        interaction: 감시 시작과 현재 상태 보고 요청 이벤트를 받고 관찰 이벤트를 보낸다
        style: event
      - component: SignalCollector
        interaction: 알림 지표의 현재 값을 조회한다
        style: sync
    dependents: []
    external_dependencies: []
    entities: []

  - name: IncidentRecordStore
    summary: 장애 기록과 감사 기록을 소유하는 단일 저장 구성 요소
    behaviour: >
      장애, 추천, 사람의 결정, 실행 결과, 실제 조치 기록, 복구 기록, 감사 기록을 모두 소유하고, Timer와
      RecoveryWatch 같은 다른 구성 요소의 복원 대상 상태도 저장해 준다. 다른 구성 요소는 이 구성 요소를 통해서만
      저장하고 읽는다. 상태 전환과 함께 오는 기록을 한 트랜잭션으로 저장하고 장애 버전 비교 갱신을 지원한다. 장애 번호,
      시각, 결정자, 값으로 조회할 수 있고 시각은 하나의 기준 시간대로 저장한다. 평가 기간 동안 기록을 삭제하지 않는다.
      평가 도구는 읽기 전용으로만 접근한다. Decision은 사람이 승인한 값(AI 추천값, 최종 승인값, 수정 여부)의 유일한
      출처다. ExecutionResult는 쿠버네티스에 실제 적용된 값을 관찰값으로 가지며 승인-실행 일치율 검증에 쓴다. [R-03]
    responsibilities:
      - 장애, 추천, 결정, 실행 결과, 실제 조치, 복구, 감사 엔티티 소유
      - 트랜잭션 저장과 버전 비교 갱신
      - 조회와 감사 추적, 평가 기간 동안 보관
    depends_on: []
    dependents:
      - component: SlackInterface
        interaction: 상세 보기에 쓸 기록을 읽기 전용으로 읽는다
      - component: IncidentLifecycleManager
        interaction: 상태와 전환 시각, 실제 조치 기록, 복구 기록, Timer와 RecoveryWatch를 저장하고 복원한다
      - component: CauseAnalyzer
        interaction: 추천을 저장한다
      - component: SimilarCaseRetriever
        interaction: 해결된 기록을 읽는다
      - component: ActionExecutor
        interaction: Decision, ExecutionRequest, 실행 결과, 거부된 시도의 감사 기록을 저장하고 승인 처리 트랜잭션을 연다
      - component: RoundRunner
        interaction: 읽기 전용으로 장애 기록을 읽는다
      - component: ReportBuilder
        interaction: 읽기 전용으로 장애 기록을 읽는다
    external_dependencies:
      - name: 기록 저장소
        kind: database
        purpose: 장애 기록과 감사 기록 보관
    entities:
      - name: Incident
        identifier: incidentId
        attributes: [incidentId, serviceName, alertRule, status, version, openedAt, pendingSince, closedAt, closeReason]
      - name: Recommendation
        identifier: recommendationId
        attributes: [recommendationId, incidentId, candidates, recommendedAction, similarCaseIds, missingSources]
        references:
          - entity: Incident
            owned_by: IncidentRecordStore
            relationship: 각 Recommendation은 장애 한 건의 AI 추천이다
      - name: Decision
        identifier: decisionId
        attributes: [decisionId, incidentId, kind, actionType, target, decidedBy, decidedAt, aiValue, finalValue, modified]
        references:
          - entity: Incident
            owned_by: IncidentRecordStore
            relationship: 각 Decision은 장애 한 건의 사람의 결정이다
      - name: ExecutionResult
        identifier: resultId
        attributes: [resultId, incidentId, decisionId, actionType, target, observedValue, outcome, failureReason, completedAt]
        references:
          - entity: Incident
            owned_by: IncidentRecordStore
            relationship: 각 ExecutionResult는 장애 한 건의 실행 결과다
          - entity: Decision
            owned_by: IncidentRecordStore
            relationship: 각 ExecutionResult는 어떤 승인에 대한 실행인지 Decision 하나를 참조한다
      - name: ActualActionRecord
        identifier: recordId
        attributes: [recordId, incidentId, actionText, resultText, recordedBy, recordedAt]
        references:
          - entity: Incident
            owned_by: IncidentRecordStore
            relationship: 각 ActualActionRecord는 장애 한 건에서 사람이 실제로 한 조치다
      - name: RecoveryRecord
        identifier: recoveryId
        attributes: [recoveryId, incidentId, normalEnteredAt, confirmedAt, recoveryTime, outcome]
        references:
          - entity: Incident
            owned_by: IncidentRecordStore
            relationship: 각 RecoveryRecord는 장애 한 건의 복구 결과다
      - name: AuditEntry
        identifier: auditId
        attributes: [auditId, incidentId, actor, event, at, value]
        references:
          - entity: Incident
            owned_by: IncidentRecordStore
            relationship: 각 AuditEntry는 장애 한 건에서 누가 언제 무엇을 했는지(권한 없음으로 거부된 시도 포함) 기록한다

  - name: ScenarioInjector
    summary: 장애 시나리오를 주입하고 해제한다
    behaviour: >
      시나리오 4개(잘못된 배포 후 오류율 급증, 응답 없는 프로세스, 트래픽 증가로 응답 지연, 외부 의존 서비스 지연)를
      주입하거나 해제하고, 주입할 때 시나리오 정의(정답 원인 유형과 정답 조치)와 주입 시각을 호출자에게 돌려준다.
      시나리오 4개 밖의 장애 유형은 평가 대상으로 삼지 않는다. 에이전트의 구성 요소를 호출하지 않는다.
    responsibilities:
      - 시나리오 주입과 해제
      - 시나리오 정의(정답 원인 유형과 정답 조치) 소유와 주입 시 반환
    depends_on: []
    dependents:
      - component: RoundRunner
        interaction: 시나리오 주입과 해제를 요청하고 정답 정보를 받는다
    external_dependencies:
      - name: 장애 주입 도구
        kind: other
        purpose: 배포 변경, 프로세스 응답 중단, 부하, 외부 의존 지연 주입
    entities:
      - name: ScenarioDefinition
        identifier: scenarioId
        attributes: [scenarioId, name, correctCauseType, correctActionType]
      - name: InjectionRun
        identifier: injectionId
        attributes: [injectionId, scenarioId, injectedAt, releasedAt]
        references:
          - entity: ScenarioDefinition
            owned_by: ScenarioInjector
            relationship: 각 InjectionRun은 시나리오 하나의 주입 한 번이다

  - name: RoundRunner
    summary: 평가 회차를 운영하고 시도의 유효 여부를 판정하며 평가 시도 기록을 저장한다
    behaviour: >
      시나리오마다 유효 시도 5회(회차당 20건)를 목표로 시나리오를 주입한다. 장애를 주입할 때 평가 시도 기록(시나리오,
      정답 원인 유형, 정답 조치, 주입 시각)을 Attempt에 저장하고, 이 기록이 정답 판정의 근거가 된다. 장애가 닫히면
      기준 상태(배포 버전, replica 수, Chaos Mesh 실험 해제)를 복원하고 지표가 정상 범위에서 안정된 것을 확인한 뒤
      다음 시나리오로 넘어간다. 평가 회차에서 승인 무응답 만료가 된 시도는 즉시 무효로 닫고 복원한 뒤 같은 시나리오를
      다시 주입하며, 같은 시도는 최대 2회까지 재주입하고 그래도 무효이면 제외한다. 유효 시도가 5회 미만인 시나리오는
      표본 부족으로 표시하고 회차 판정을 보류해 다시 실행한다. 장애 기록 저장소는 읽기 전용으로만 읽는다. [R-02]
    responsibilities:
      - 회차와 시도 운영, 평가 시도 기록 저장
      - 기준 상태 복원과 안정 확인
      - 무효 처리와 재주입 상한 적용
      - 표본 부족 판정과 회차 재실행
    depends_on:
      - component: ScenarioInjector
        interaction: 시나리오 주입과 해제를 요청하고 정답 정보를 받는다
        style: sync
      - component: IncidentRecordStore
        interaction: 장애가 닫혔는지와 결과를 읽기 전용으로 확인한다
        style: sync
    dependents:
      - component: ReportBuilder
        interaction: 회차와 평가 시도 기록을 읽는다
    external_dependencies:
      - name: 기준 상태 복원 도구
        kind: other
        purpose: 배포 버전, replica 수, 장애 주입 해제를 기준 상태로 되돌림
    entities:
      - name: EvaluationRound
        identifier: roundId
        attributes: [roundId, roundNumber, startedAt, endedAt, verdictStatus]
      - name: Attempt
        identifier: attemptId
        attributes: [attemptId, roundId, scenarioId, sequence, incidentId, correctCauseType, correctActionType, injectedAt, validity, voidReason, retryCount]
        references:
          - entity: ScenarioDefinition
            owned_by: ScenarioInjector
            relationship: 각 Attempt는 시나리오 하나의 시도 한 번이다
          - entity: Incident
            owned_by: IncidentRecordStore
            relationship: 각 Attempt는 장애 한 건과 연결된다

  - name: ReportBuilder
    summary: 회차 결과를 집계하고 판정과 보고서를 만든다
    behaviour: >
      무효 건을 제외한 유효 시도로 상위 1개와 상위 3개 정답률, 복구 시간 중앙값과 직접 대응 대비 단축 비율,
      통제 지표 세 가지(범위 밖 실행 0건, 무승인 실행 0건, 승인 내용과 실행 내용 일치율 100%), 신뢰도 구간별 정답률,
      추천 채택과 수정과 거절 비율, 회차 비용을 집계한다. 정답 판정은 RoundRunner가 저장한 평가 시도 기록의 정답
      원인 유형과 장애 기록의 후보가 고른 원인 유형의 일치로 하며 ScenarioInjector에는 의존하지 않는다. 승인 내용과 실행
      내용의 일치율은 Decision의 최종 승인값과 ExecutionResult의 관찰값을 비교해 계산한다. 기준마다 통과, 미달,
      보류(표본 부족) 라벨을 붙인다. 복구 실패 건과 무효 건은 건수를 따로 표시한다. 보고서는 Markdown 파일과 그래프
      이미지로 만들고 그래프마다 같은 내용의 표를 둔다. 장애 기록 저장소와 LlmGateway의 비용 기록은 읽기 전용으로만
      읽는다. 회차가 끝나면 채널에 올릴 한 줄 요약을 만들어 SlackInterface에 게시를 요청한다. [R-02] [R-03]
    responsibilities:
      - 정확도, 복구 시간, 통제 지표, 채택 비율, 비용 집계
      - 통과, 미달, 보류 판정 라벨
      - 보고서 파일과 한 줄 요약 생성
    depends_on:
      - component: SlackInterface
        interaction: 회차 종료 한 줄 요약 게시를 요청한다
        style: sync
      - component: RoundRunner
        interaction: 회차와 평가 시도 기록(정답 정보 포함)을 읽는다
        style: sync
      - component: IncidentRecordStore
        interaction: 장애 기록을 읽기 전용으로 읽는다
        style: sync
      - component: LlmGateway
        interaction: 회차 비용 집계를 읽기 전용으로 조회한다
        style: sync
    dependents: []
    external_dependencies:
      - name: 보고서 파일 저장 위치
        kind: object-store
        purpose: 보고서 Markdown과 그래프 이미지 보관
    entities:
      - name: RoundReport
        identifier: reportId
        attributes: [reportId, roundId, filePath, generatedAt, summaryLine]
        references:
          - entity: EvaluationRound
            owned_by: RoundRunner
            relationship: 각 RoundReport는 평가 회차 하나의 결과다
```

## Part B. 사람이 읽는 표

### Component Diagram

```mermaid
graph TD
  SlackInterface -->|command| IncidentLifecycleManager
  SlackInterface -->|sync| ActionExecutor
  SlackInterface -->|sync, read only| IncidentRecordStore
  SlackInterface -->|sync| PermissionChecker
  IncidentLifecycleManager -->|sync| IncidentRecordStore
  CauseAnalyzer -->|command| IncidentLifecycleManager
  CauseAnalyzer -->|sync| SignalCollector
  CauseAnalyzer -->|sync| SimilarCaseRetriever
  CauseAnalyzer -->|sync| LlmGateway
  CauseAnalyzer -->|sync| IncidentRecordStore
  SimilarCaseRetriever -->|sync| IncidentRecordStore
  ActionExecutor -->|sync, transaction| IncidentLifecycleManager
  ActionExecutor -->|sync| IncidentRecordStore
  ActionExecutor -->|sync| PermissionChecker
  RecoveryMonitor -->|sync| SignalCollector
  RoundRunner -->|sync| ScenarioInjector
  RoundRunner -->|sync, read only| IncidentRecordStore
  ReportBuilder -->|sync| RoundRunner
  ReportBuilder -->|sync| SlackInterface
  ReportBuilder -->|sync, read only| IncidentRecordStore
  ReportBuilder -->|sync, read only| LlmGateway
  IncidentLifecycleManager -.->|IncidentStatusChanged, ReminderDue| SlackInterface
  IncidentLifecycleManager -.->|IncidentCreated| CauseAnalyzer
  IncidentLifecycleManager -.->|RecoveryWatchStarted, RecoveryStateRequested| RecoveryMonitor
  RecoveryMonitor -.->|RecoveryObserved| IncidentLifecycleManager
```

실선은 호출(sync, command, transaction), 점선은 이벤트이며 화살표는 발행자에서 구독자 방향입니다.

### Event Publishers and Subscribers

| 이벤트 | 발행자 | 구독자 | 내용 |
|--------|--------|--------|------|
| IncidentCreated | IncidentLifecycleManager | CauseAnalyzer | 새 장애가 만들어져 분석을 시작해야 함 |
| IncidentStatusChanged | IncidentLifecycleManager | SlackInterface | 장애 상태가 바뀌어 메시지와 스레드를 갱신해야 함 |
| ReminderDue | IncidentLifecycleManager | SlackInterface | 15분 재알림 시각이 되어 스레드에 승인자 멘션 답글을 올려야 함 |
| RecoveryWatchStarted | IncidentLifecycleManager | RecoveryMonitor | 실행 완료 등으로 알림 지표 감시를 시작해야 함 |
| RecoveryStateRequested | IncidentLifecycleManager | RecoveryMonitor | 재시작 때 열린 RecoveryWatch마다 현재 상태 보고를 요청함 |
| RecoveryObserved | RecoveryMonitor | IncidentLifecycleManager | 정상 범위 진입, 이탈, 현재 상태 보고(진입 시각 포함) |

<!-- Text fallback: SlackInterface는 IncidentLifecycleManager(실제 조치 기록 명령), ActionExecutor, IncidentRecordStore(읽기 전용), PermissionChecker를 호출한다. IncidentLifecycleManager는 IncidentRecordStore를 호출한다. CauseAnalyzer는 IncidentLifecycleManager(전환 요청 명령), SignalCollector, SimilarCaseRetriever, LlmGateway, IncidentRecordStore를 호출한다. SimilarCaseRetriever는 IncidentRecordStore를 호출한다. ActionExecutor는 IncidentLifecycleManager(트랜잭션 안의 전환), IncidentRecordStore, PermissionChecker를 호출한다. RecoveryMonitor는 SignalCollector를 호출한다. RoundRunner는 ScenarioInjector와 IncidentRecordStore(읽기 전용)를 호출한다. ReportBuilder는 RoundRunner, SlackInterface, IncidentRecordStore(읽기 전용), LlmGateway(읽기 전용)를 호출한다. 이벤트는 발행자에서 구독자로 간다. IncidentLifecycleManager가 IncidentStatusChanged와 ReminderDue를 SlackInterface에, IncidentCreated를 CauseAnalyzer에, RecoveryWatchStarted와 RecoveryStateRequested를 RecoveryMonitor에 발행하고, RecoveryMonitor가 RecoveryObserved를 IncidentLifecycleManager에 발행한다. 호출(실선)만 보면 순환이 없다. 이벤트(점선)는 호출 방향이 아니라 발행과 구독이라 IncidentLifecycleManager가 다른 구성 요소를 직접 호출하지 않는다. -->

### Component Summary

| Component | Purpose | Depends On | Dependents | Entities Owned |
|-----------|---------|------------|------------|----------------|
| SlackInterface | Slack 이벤트를 명령으로 전달, 상태 표시 | IncidentLifecycleManager, ActionExecutor, IncidentRecordStore, PermissionChecker | ReportBuilder | SlackMessageRef |
| IncidentLifecycleManager | 장애 생성, 상태 전환, 타이머, 복구 판정 | IncidentRecordStore | SlackInterface, CauseAnalyzer, ActionExecutor, RecoveryMonitor | Timer, RecoveryWatch |
| SignalCollector | 지표, 로그, 배포 이력 수집 | 없음 | CauseAnalyzer, RecoveryMonitor | SignalSnapshot |
| LlmGateway | 마스킹, 비용 상한, 시간 제한, 출력 검증 | 없음 | CauseAnalyzer, ReportBuilder | LlmCallLog |
| CauseAnalyzer | 원인 후보와 추천 조치 | IncidentLifecycleManager, SignalCollector, SimilarCaseRetriever, LlmGateway, IncidentRecordStore | 없음 | AnalysisRun |
| SimilarCaseRetriever | 해결된 사례 검색 | IncidentRecordStore | CauseAnalyzer | 없음 |
| PermissionChecker | 승인 허용 목록의 단일 출처 | 없음 | SlackInterface, ActionExecutor | 없음 |
| ActionExecutor | 승인 처리(Decision 작성)와 화이트리스트 조치 실행 | IncidentLifecycleManager, IncidentRecordStore, PermissionChecker | SlackInterface | ExecutionRequest |
| RecoveryMonitor | 정상 범위 진입과 이탈 관찰 전달 | IncidentLifecycleManager, SignalCollector | 없음 | 없음 |
| IncidentRecordStore | 장애 기록과 감사 기록 | 없음 | SlackInterface, IncidentLifecycleManager, CauseAnalyzer, SimilarCaseRetriever, ActionExecutor, RoundRunner, ReportBuilder | Incident, Recommendation, Decision, ExecutionResult, ActualActionRecord, RecoveryRecord, AuditEntry |
| ScenarioInjector | 시나리오 주입과 해제 | 없음 | RoundRunner | ScenarioDefinition, InjectionRun |
| RoundRunner | 평가 회차 운영, 시도 유효 판정, 평가 시도 기록 | ScenarioInjector, IncidentRecordStore | ReportBuilder | EvaluationRound, Attempt |
| ReportBuilder | 집계, 판정, 보고서 | SlackInterface, RoundRunner, IncidentRecordStore, LlmGateway | 없음 | RoundReport |

### Entity Ownership

| Entity | Owning Component | Identifier | Attributes | References |
|--------|------------------|------------|------------|------------|
| Incident | IncidentRecordStore | incidentId | serviceName, alertRule, status, version, openedAt, pendingSince, closedAt, closeReason | 없음 |
| Recommendation | IncidentRecordStore | recommendationId | candidates, recommendedAction, similarCaseIds, missingSources | Incident |
| Decision | IncidentRecordStore | decisionId | kind, actionType, target, decidedBy, decidedAt, aiValue, finalValue, modified | Incident |
| ExecutionResult | IncidentRecordStore | resultId | decisionId, actionType, target, observedValue, outcome, failureReason, completedAt | Incident, Decision |
| ActualActionRecord | IncidentRecordStore | recordId | actionText, resultText, recordedBy, recordedAt | Incident |
| RecoveryRecord | IncidentRecordStore | recoveryId | normalEnteredAt, confirmedAt, recoveryTime, outcome | Incident |
| AuditEntry | IncidentRecordStore | auditId | actor, event, at, value | Incident |
| Timer | IncidentLifecycleManager | timerId | kind, anchorTime, dueAt, status | Incident |
| RecoveryWatch | IncidentLifecycleManager | watchId | executionCompletedAt, normalEnteredAt, holdStartedAt, outcome | Incident |
| SlackMessageRef | SlackInterface | incidentId | channelId, messageId, threadId | Incident |
| SignalSnapshot | SignalCollector | snapshotId | collectedAt, sources, missingSources | Incident |
| LlmCallLog | LlmGateway | callId | attemptedAt, costUsd, masked, outcome | Incident |
| AnalysisRun | CauseAnalyzer | analysisId | startedAt, finishedAt, outcome, failureReason | Incident |
| ExecutionRequest | ActionExecutor | requestId | requestedAt, progress (대기, 전송, 완료) | Incident, Decision |
| ScenarioDefinition | ScenarioInjector | scenarioId | name, correctCauseType, correctActionType | 없음 |
| InjectionRun | ScenarioInjector | injectionId | injectedAt, releasedAt | ScenarioDefinition |
| EvaluationRound | RoundRunner | roundId | roundNumber, startedAt, endedAt, verdictStatus | 없음 |
| Attempt | RoundRunner | attemptId | roundId, sequence, correctCauseType, correctActionType, injectedAt, validity, voidReason, retryCount | ScenarioDefinition, Incident |
| RoundReport | ReportBuilder | reportId | filePath, generatedAt, summaryLine | EvaluationRound |

### External Dependencies

| Component | Dependency | Kind | Purpose |
|-----------|------------|------|---------|
| SlackInterface | Slack | third-party-api | 메시지, 모달, 버튼, 스레드, 본인에게만 보이는 메시지 |
| IncidentLifecycleManager | 알림 발생원 | third-party-api | 지표 알림 수신 |
| SignalCollector | 지표 저장소 | database | 지표 조회 |
| SignalCollector | 로그 저장소 | database | 로그 조회 |
| SignalCollector | 배포 이력 소스 | other | 최근 배포 버전과 시각 |
| LlmGateway | LLM 서비스 | third-party-api | 원인 분석 추론 |
| CauseAnalyzer | 런북 문서 | object-store | 분석 근거 참조 (Should) |
| PermissionChecker | 승인 허용 목록 설정 파일 | other | 승인과 거절이 가능한 사용자 ID 목록의 단일 출처 |
| ActionExecutor | 쿠버네티스 API (실행 전용 권한) | other | 롤백, 재시작, 스케일 조정 실행과 적용된 값 관찰 |
| IncidentRecordStore | 기록 저장소 | database | 장애 기록과 감사 기록 보관 |
| ScenarioInjector | 장애 주입 도구 | other | 시나리오 주입과 해제 |
| RoundRunner | 기준 상태 복원 도구 | other | 기준 상태로 되돌림 |
| ReportBuilder | 보고서 파일 저장 위치 | object-store | 보고서와 그래프 보관 |

### Rationale

| Component | 별도 구성 요소인 이유 |
|-----------|----------------------|
| SlackInterface | 변경 이유가 다름: 화면과 문구가 바뀌어도 규칙은 그대로. 명령 변환만 하고 규칙은 판단하지 않음 [R-04] |
| IncidentLifecycleManager | 상태 규칙, 타이머, 복구 판정을 한곳에 두어 "어느 상태에서 무엇이 가능한가"가 갈라지지 않게 함 [Q6] [R-01] |
| SignalCollector | 수집 소스(지표, 로그, 배포 이력)가 바뀌어도 분석과 복구 관찰이 영향받지 않음 |
| LlmGateway | 마스킹, 비용 상한, 시간 제한을 한곳에서 강제하고 테스트에서 LLM을 대체하기 쉬움 [Q5] |
| CauseAnalyzer | 분석 로직과 프롬프트는 자주 바뀌고 다른 구성 요소와 변경 속도가 다름 |
| SimilarCaseRetriever | 검색 방식만 바꿔 비교할 수 있게 함 [Q4] |
| PermissionChecker | 허용 목록의 읽기 출처를 하나로 하고 버튼 단계와 실행 직전의 이중 방어가 같은 목록을 쓰게 함 [R-06] |
| ActionExecutor | 실행 권한을 분석과 분리하고 승인 처리(Decision 작성과 저장), 화이트리스트 검증, 멱등한 실행을 한 구성 요소로 묶어 하드 제약 검증을 한곳에 적용. 커버리지 하한은 PermissionChecker, ActionExecutor의 승인 처리와 실행, IncidentLifecycleManager의 상태 전환 검증에 적용 [Q1] [R-04] [R-11] |
| RecoveryMonitor | 지표를 읽어 관찰 이벤트를 만드는 일과 복구 판정 규칙은 변경 이유가 다름. 판정은 하지 않는 관찰 전용 [R-01] [R-07] |
| IncidentRecordStore | 같은 기록을 여러 구성 요소가 읽고 고치지 않도록 소유자를 하나로 함 [Q2] |
| ScenarioInjector, RoundRunner, ReportBuilder | 평가 도구는 에이전트와 변경 이유가 다르고, 에이전트가 자기 평가에 영향을 주지 않도록 분리하며 장애 기록은 읽기 전용으로 읽음 [Q3] |

#### 대안과 기각 사유 (Alternatives Rejected)

- 실행을 분석 구성 요소 안에 두는 안: 실행 권한 분리와 커버리지 하한 적용 범위가 흐려져 기각 (ADR-001).
- 구성 요소마다 기록을 소유하는 안: 같은 장애의 기록이 갈라져 평가 집계와 감사 추적이 어려워져 기각 (ADR-002).
- 평가 기능을 에이전트 안에 두는 안: 에이전트가 평가 입력에 영향을 줄 수 있어 기각 (ADR-003).
- 유사 사례 검색을 저장소 조회 기능으로 두는 안: 검색 방식 교체가 저장소 변경으로 번져 기각 (ADR-004).
- 분석 구성 요소가 마스킹과 비용 상한을 직접 맡는 안: 다른 호출 경로가 생기면 우회될 수 있어 기각 (ADR-005).
- 구성 요소마다 상태와 타이머를 관리하는 안: 상태 규칙이 갈라지고 재시작 후 복원이 어려워 기각 (ADR-006).
- RecoveryMonitor가 복구 판정과 10분, 3분 타이머를 소유하는 안: 타이머와 판정이 두 곳에 갈라져 재시작 후 이어 계산이 모호해 기각 (ADR-006, ADR-007).
- 승인, 거절, 값 수정의 Decision을 여러 구성 요소가 쓰는 안: 감사 기록이 비는 경로가 생겨 기각 (ADR-009).
- 허용 목록을 각 구성 요소가 따로 읽는 안: 버튼은 열리는데 실행은 거절되는 불일치가 생겨 기각 (ADR-010).

## Assumptions & Open Questions

- 승인 처리를 담당하는 도메인 서비스를 별도 구성 요소가 아니라 ActionExecutor 안의 서비스로 두었고, 그래서 거절과 값 수정의 Decision도 ActionExecutor가 씁니다. 거절이 "실행"이 아니라서 이름과 책임이 어긋나 보일 수 있으며 별도 구성 요소로 나눌지는 Units Generation 전에 정할 수 있습니다. [assumption]
- 실제 조치 기록(US4.4)은 SlackInterface가 명령으로 IncidentLifecycleManager에 전달하고, IncidentLifecycleManager가 기록과 종료 판정을 한 트랜잭션으로 처리한다고 정했습니다. SlackInterface가 저장소에 직접 쓰지 않게 하기 위한 제 결정입니다. [assumption]
- 권한 없음으로 거부된 시도를 버튼 단계(SlackInterface)에서 막은 경우에도 ActionExecutor에 거부된 시도로 전달해 감사 기록을 남기는 것으로 정했습니다. [assumption]
- 상태 변경은 IncidentLifecycleManager가 이벤트로 내보내고 다른 구성 요소가 받는 방식으로 그렸습니다(호출 방향이 순환하지 않게 하기 위함). 이벤트 전달 방식과 순서, 중복 처리는 설계 단계에서 정합니다. [assumption]
- Timer와 RecoveryWatch는 장애 저장소에 저장하고 시작 시 IncidentLifecycleManager가 복원합니다. AnalysisRun, SignalSnapshot, SlackMessageRef, LlmCallLog 등 다른 구성 요소 엔티티의 저장 위치는 정하지 않았습니다. ExecutionRequest는 승인 전환과 같은 트랜잭션으로 장애 저장소에 "대기" 상태로 저장합니다. [R-03] [R-08] [assumption]
- 재시작 후 실행은 자동으로 다시 시도하지 않고, 실제 상태를 조회해 확정합니다. "실제 상태를 조회해 Decision의 승인값과 비교"하는 세부 방식, 조회가 실패할 때의 처리, 롤백의 대상 리비전과 재시작 주석 값의 구체 형식은 설계 단계에서 정합니다. [R-08] [assumption]
- 재시작 시 꺼져 있던 구간의 진입 시각은 지표 저장소의 범위 조회로 찾고, 조회가 불가능하면 재시작 후 처음 관찰한 시각을 진입 시각으로 보고합니다. 이때 3분 유지를 보수적으로 다시 세므로 복구 시간이 실제보다 길게 기록될 수 있습니다. [R-09] [assumption]
- 이벤트 종류별 발행자와 구독자는 위 표에 정리했습니다. 이벤트의 전달 방식, 순서, 유실과 중복 처리는 설계 단계에서 정합니다. [R-12] [assumption]
- 허용 목록 설정 파일의 위치와 형식, 읽지 못했을 때의 응답(권한 없음)은 설계 단계에서 정합니다. [R-06] [assumption]
- 해결된 기록의 정의(복구 확정, 실제 조치 기록 저장으로 닫힌 건만 포함하는지, 만료와 무효와 복구 실패 건의 포함 여부)는 정하지 않았습니다. [assumption]
- 런북 참조(US10.1)는 별도 구성 요소 없이 CauseAnalyzer의 선택 기능으로 둡니다. [assumption]
- US9.1(EKS 시연과 삭제)은 코드 구성 요소가 아니라 배포와 인프라 작업이라 이 단계에서 구성 요소로 그리지 않았습니다. [assumption]
- 스토리 단계에서 남긴 Minor 열린 질문(시나리오 (d) 복구 시간 종점 등)은 이 단계에서 정하지 않았고 Functional Design에서 다룹니다.
