# 📰 나만의 IT 뉴스룸

Streamlit Cloud + GitHub 저장소(JSON) + Gemini API를 활용한 무료 IT 뉴스 수집 및 AI 분석 시스템입니다.

## ✨ 주요 기능

- 📡 **RSS 피드 수집**: 여러 RSS 피드에서 IT 뉴스를 자동으로 수집
- 🤖 **AI 분석**: Google Gemini AI를 활용한 일일 브리핑 리포트 자동 생성
- 💾 **GitHub 저장**: 별도 데이터베이스 없이 GitHub를 데이터 저장소로 활용
- 📊 **통계 대시보드**: 방문자 통계 및 RSS 피드 관리

## 🚀 빠른 시작

### 1. 저장소 클론 및 의존성 설치

```bash
git clone <your-repo-url>
cd cursor_web
pip install -r requirements.txt
```

### 2. Secrets 설정

`.streamlit/secrets.toml.example` 파일을 `.streamlit/secrets.toml`로 복사하고 실제 값으로 채워주세요:

```toml
[secrets]
GITHUB_TOKEN = "ghp_xxxxxxxxxxxx"
REPO_NAME = "본인아이디/리포지토리이름"
GEMINI_API_KEY = "AI스튜디오에서받은키"
```

#### API 키 발급 방법

- **GitHub Token**: GitHub Settings → Developer settings → Personal access tokens (Tokens (classic)) → Generate new token → `repo` 권한 선택
- **Gemini API Key**: [Google AI Studio](https://makersuite.google.com/app/apikey)에서 발급

### 3. 로컬 실행

```bash
streamlit run app.py
```

### 4. Streamlit Cloud 배포

1. GitHub에 코드 푸시
2. [Streamlit Cloud](https://streamlit.io/cloud)에 로그인
3. 새 앱 생성 및 리포지토리 연결
4. Settings → Secrets에서 위의 Secrets 내용 입력
5. 배포 완료!

## 📁 프로젝트 구조

```
cursor_web/
├── app.py                 # 메인 Streamlit 앱
├── github_db.py           # GitHub 저장소 관리 모듈
├── news_logic.py          # RSS 수집 및 AI 분석 로직
├── requirements.txt       # Python 의존성
├── .gitignore            # Git 제외 파일
├── .streamlit/
│   └── secrets.toml      # 로컬 개발용 Secrets (Git 제외)
└── README.md             # 이 파일
```

## 🔧 사용 방법

1. **뉴스룸**: 수집된 뉴스 브리핑을 날짜별로 확인
2. **대시보드 → RSS 관리**: RSS 피드 추가/삭제
3. **대시보드 → 수집 및 분석**: 뉴스 수집 및 AI 분석 실행
4. **대시보드 → 접속 통계**: 방문자 통계 확인

## ⚠️ 주의사항

- GitHub API는 시간당 5,000회 요청 제한이 있습니다
- Gemini API는 무료 티어가 있지만 사용량 제한이 있을 수 있습니다
- RSS 피드의 안정성은 제공자에 따라 다를 수 있습니다

## 📝 라이선스

이 프로젝트는 자유롭게 사용 가능합니다.

## 🤝 기여

버그 리포트나 기능 제안은 이슈로 등록해주세요!

