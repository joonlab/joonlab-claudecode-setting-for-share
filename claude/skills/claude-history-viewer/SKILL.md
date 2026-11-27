---
name: claude-history-viewer
description: Install and run Claude History Viewer, a local web app for browsing, searching (keyword / semantic / hybrid), tagging, foldering and resuming Claude Code sessions. Use when the user wants to view or search past Claude Code conversations in a browser, set up a history viewer or session manager, or asks to install "claude-history-viewer".
---

# Claude History Viewer

코드는 단독 저장소에서 관리합니다: **https://github.com/joonlab/claude-history-viewer**
(이 폴더에 있던 옛 사본은 2026-11-27에 정리했습니다. 기능·옵션·보안 설명은 그 저장소 README가 정본입니다.)

## 설치

```bash
git clone https://github.com/joonlab/claude-history-viewer.git ~/src/claude-history-viewer
cd ~/src/claude-history-viewer
python3 -m pip install -r requirements.txt
python3 history-server.py            # → http://127.0.0.1:8080
```

- 이미 받아 두었다면 `git -C ~/src/claude-history-viewer pull` 로 최신화합니다.
- 데이터는 `~/.claude`(또는 `CLAUDE_CONFIG_DIR`)에서 읽습니다. 다른 폴더는 `--claude-dir` 로 지정합니다.
- 의미·하이브리드 검색은 선택 기능입니다. `GEMINI_API_KEY` 가 있을 때만 켜집니다.
- 계속 켜 두는 방법(pm2·launchd)과 폰에서 여는 방법은 README의 «Keep it running»·«Security» 절을 따릅니다. `--host 0.0.0.0` 은 Tailscale 같은 믿을 수 있는 네트워크에서만 씁니다.

## 설치 후 확인

```bash
curl -s http://127.0.0.1:8080/api/capabilities   # 쓸 수 있는 터미널 앱·의미 검색 여부
```

브라우저로 열어 세션 목록이 보이면 끝입니다. 내 데이터 없이 먼저 보려면 `python3 tools/make-demo-data.py /tmp/hv-demo` 후 `--claude-dir /tmp/hv-demo` 로 띄웁니다.
