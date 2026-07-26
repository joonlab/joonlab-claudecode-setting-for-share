#!/bin/bash

# UserPromptSubmit hook — 스킬 강제 평가
#
# 목적: 만들어둔 스킬을 Claude가 "쓸 생각조차 안 하는" 문제를 없앤다.
#       매 프롬프트마다 "쓸 스킬을 먼저 평가하고 활성화하라"를 주입해 발동률을 크게 끌어올린다.
# 비용: 매 턴 수십 토큰 + 응답 서두가 조금 길어짐. 스킬이 5개 미만이면 굳이 안 켜도 된다.
# 끄기: settings.json 의 UserPromptSubmit 목록에서 이 줄을 빼면 된다.
#
# 근거: 스킬을 먼저 평가하게 하면 발동률이 20% → 84% 로 올라간다는 Scott Spence 의 조사.
#       그 자료를 그대로 AI 에게 주고 내 환경용으로 만들게 한 것이 이 훅이다.

cat <<'EOF'
INSTRUCTION: MANDATORY SKILL ACTIVATION SEQUENCE

Step 1 - EVALUATE (do this in your response):
For each skill in <available_skills>, state: [skill-name] - YES/NO - [reason]

Step 2 - ACTIVATE (do this immediately after Step 1):
IF any skills are YES → Use Skill(skill-name) tool for EACH relevant skill NOW
IF no skills are YES → State "No skills needed" and proceed

Step 3 - IMPLEMENT:
Only after Step 2 is complete, proceed with implementation.

CRITICAL: You MUST call Skill() tool in Step 2. Do NOT skip to implementation.
The evaluation (Step 1) is WORTHLESS unless you ACTIVATE (Step 2) the skills.

Example of correct sequence:
- research: NO - not a research task
- svelte5-runes: YES - need reactive state
- sveltekit-structure: YES - creating routes

[Then IMMEDIATELY use Skill() tool:]
> Skill(svelte5-runes)
> Skill(sveltekit-structure)

[THEN and ONLY THEN start implementation]
EOF
