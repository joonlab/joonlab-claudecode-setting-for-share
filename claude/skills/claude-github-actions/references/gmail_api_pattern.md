# Gmail API 통합 패턴

## GitHub Secrets 설정

다음 Secrets를 GitHub repo에 등록한다:

| Secret 이름 | 내용 | 생성 방법 |
|-------------|------|-----------|
| `GMAIL_CREDENTIALS_JSON` | OAuth 클라이언트 정보 | Google Cloud Console에서 다운로드한 credentials.json 내용 |
| `GMAIL_TOKEN_JSON` | 인증 토큰 | 로컬에서 첫 인증 후 생성된 token.json 내용 |

## 워크플로우에서 파일 복원

```yaml
- name: Setup Gmail credentials
  run: |
    echo '${{ secrets.GMAIL_CREDENTIALS_JSON }}' > credentials.json
    echo '${{ secrets.GMAIL_TOKEN_JSON }}' > token.json
```

**주의**: JSON에 작은따옴표가 포함된 경우 치환 오류 발생 가능. base64 인코딩 방식 권장:

```yaml
- name: Setup Gmail credentials (base64)
  run: |
    echo '${{ secrets.GMAIL_CREDENTIALS_B64 }}' | base64 -d > credentials.json
    echo '${{ secrets.GMAIL_TOKEN_B64 }}' | base64 -d > token.json
```

## Python 의존성

```yaml
- name: Install Gmail dependencies
  run: |
    pip install google-auth google-auth-oauthlib google-api-python-client
```

## 메일 전송 스크립트 (첨부파일 포함)

```python
import base64
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials

def send_email_with_attachment(to, subject, body_html, attachment_path=None):
    creds = Credentials.from_authorized_user_file('token.json')
    service = build('gmail', 'v1', credentials=creds)

    message = MIMEMultipart('mixed')
    message['to'] = to
    message['subject'] = subject
    message.attach(MIMEText(body_html, 'html'))

    if attachment_path:
        with open(attachment_path, 'rb') as f:
            part = MIMEBase('application', 'octet-stream')
            part.set_payload(f.read())
        encoders.encode_base64(part)
        part.add_header('Content-Disposition', f'attachment; filename="{attachment_path.split("/")[-1]}"')
        message.attach(part)

    raw = base64.urlsafe_b64encode(message.as_bytes()).decode()
    service.users().messages().send(userId='me', body={'raw': raw}).execute()
```

## 프롬프트에서 Gmail 사용 예시

```
STEP 3 - 메일 전송 (MANDATORY):
Run the following Python script to send the email:
```bash
python3 << 'PYEOF'
# ... Gmail API 코드 ...
PYEOF
```
```
