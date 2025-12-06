# 🔑 API 키 설정 가이드

이 가이드는 로컬 개발과 Streamlit Cloud 배포 시 API 키를 설정하는 방법을 안내합니다.

## 📋 필요한 API 키 3개

1. **GITHUB_TOKEN** - GitHub 저장소 접근용 토큰
2. **REPO_NAME** - GitHub 리포지토리 이름 (예: "username/repo-name")
3. **GEMINI_API_KEY** - Google Gemini AI API 키

---

## 🏠 로컬 개발 환경 설정

### 1단계: secrets.toml 파일 생성

프로젝트 폴더에서 다음 명령어를 실행하세요:

**Windows (PowerShell):**
```powershell
copy .streamlit\secrets.toml.example .streamlit\secrets.toml
```

**Mac/Linux:**
```bash
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
```

또는 직접 `.streamlit/secrets.toml` 파일을 생성하세요.

### 2단계: API 키 발급 및 입력

#### 🔵 GitHub Token 발급 방법

1. GitHub에 로그인
2. 우측 상단 프로필 클릭 → **Settings**
3. 왼쪽 메뉴에서 **Developer settings** 클릭
4. **Personal access tokens** → **Tokens (classic)** 클릭
5. **Generate new token** → **Generate new token (classic)** 클릭
6. Note에 토큰 설명 입력 (예: "Streamlit Newsroom")
7. **Expiration** 설정 (90 days 또는 원하는 기간)
8. **Select scopes**에서 **`repo`** 체크박스 선택 (모든 하위 항목 자동 선택됨)
9. 맨 아래 **Generate token** 클릭
10. **생성된 토큰을 복사** (한 번만 보여줌! 잃어버리면 재생성 필요)
11. `ghp_`로 시작하는 토큰을 복사

#### 🟢 Gemini API Key 발급 방법

1. [Google AI Studio](https://makersuite.google.com/app/apikey) 접속
2. Google 계정으로 로그인
3. **Get API key** 또는 **Create API key** 클릭
4. 프로젝트 선택 또는 새 프로젝트 생성
5. 생성된 API 키 복사

#### 📝 secrets.toml 파일 편집

`.streamlit/secrets.toml` 파일을 열고 아래 형식으로 입력하세요:

```toml
[secrets]
GITHUB_TOKEN = "ghp_여기에실제토큰붙여넣기"
REPO_NAME = "본인GitHub아이디/리포지토리이름"
GEMINI_API_KEY = "여기에GeminiAPI키붙여넣기"
```

**예시:**
```toml
[secrets]
GITHUB_TOKEN = "ghp_1234567890abcdefghijklmnopqrstuvwxyz"
REPO_NAME = "myusername/cursor_web"
GEMINI_API_KEY = "AIzaSyAbCdEfGhIjKlMnOpQrStUvWxYz1234567"
```

⚠️ **중요:** 
- 따옴표 안에 값만 입력하세요
- 공백이나 줄바꿈이 없어야 합니다
- `.gitignore`에 의해 이 파일은 Git에 커밋되지 않습니다

### 3단계: 확인

```bash
streamlit run app.py
```

앱이 정상적으로 실행되면 설정이 완료된 것입니다!

---

## ☁️ Streamlit Cloud 배포 시 설정

### 1단계: GitHub에 코드 푸시

먼저 코드를 GitHub에 푸시하세요 (secrets.toml은 제외됩니다).

### 2단계: Streamlit Cloud에서 앱 생성

1. [Streamlit Cloud](https://streamlit.io/cloud) 접속 및 로그인
2. **New app** 클릭
3. GitHub 리포지토리 선택
4. **Main file path**: `app.py` 입력
5. **Deploy!** 클릭

### 3단계: Secrets 설정

1. 앱 대시보드에서 **Settings** (⚙️) 클릭
2. 왼쪽 메뉴에서 **Secrets** 클릭
3. 아래 내용을 그대로 복사해서 붙여넣기:

```toml
[secrets]
GITHUB_TOKEN = "ghp_여기에실제토큰붙여넣기"
REPO_NAME = "본인GitHub아이디/리포지토리이름"
GEMINI_API_KEY = "여기에GeminiAPI키붙여넣기"
```

4. 실제 값으로 교체
5. **Save** 클릭
6. 앱이 자동으로 재배포됩니다

---

## ✅ 설정 확인 체크리스트

- [ ] GitHub Token이 `ghp_`로 시작하는지 확인
- [ ] REPO_NAME이 `username/repo-name` 형식인지 확인 (슬래시 포함)
- [ ] Gemini API Key가 올바르게 복사되었는지 확인
- [ ] secrets.toml 파일에 따옴표가 올바르게 있는지 확인
- [ ] 로컬 테스트 시 에러가 없는지 확인

---

## 🆘 문제 해결

### "GitHub 설정이 누락되었습니다" 오류
→ secrets.toml 파일이 `.streamlit/` 폴더에 있는지 확인
→ 파일 내용이 올바른지 확인

### "GitHub 연결 실패" 오류
→ GitHub Token이 올바른지 확인
→ Token에 `repo` 권한이 있는지 확인
→ REPO_NAME이 정확한지 확인

### "Gemini API 키 오류" 오류
→ API 키가 올바르게 복사되었는지 확인
→ Google AI Studio에서 키가 활성화되어 있는지 확인

---

## 🔒 보안 주의사항

- ⚠️ **절대 secrets.toml 파일을 GitHub에 커밋하지 마세요!**
- ✅ `.gitignore`에 이미 포함되어 있지만, 다시 한 번 확인하세요
- ✅ API 키를 다른 사람과 공유하지 마세요
- ✅ 토큰이 유출되면 즉시 GitHub에서 토큰을 삭제하고 새로 생성하세요

