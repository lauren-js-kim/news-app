**Cursor AI**를 활용해서 개발하신다니 정말 훌륭한 선택입니다!

사용자님이 원하시는 **"Streamlit Cloud + GitHub 저장소(JSON) + Gemini API"** 구조는 **서버리스(Serverless)**와 유사한 형태로, 별도의 데이터베이스 비용 없이 무료로 운영할 수 있는 아주 효율적인 아키텍처입니다.

다만, Streamlit Cloud는 앱이 재부팅되면 로컬 파일이 초기화되므로, **`PyGithub` 라이브러리를 사용해 JSON 파일을 GitHub 리포지토리에 직접 쓰고 읽는 방식**으로 구현해야 데이터가 영구 보존됩니다.

Cursor에 복사해서 넣으면 바로 작동할 수 있도록 3개의 핵심 파일과 설정법을 정리해 드립니다.

---

### 📥 1. 필수 라이브러리 설정 (`requirements.txt`)

프로젝트 폴더 최상단에 이 파일을 만드세요.

```text
streamlit>=1.28.0
feedparser>=6.0.10
google-generativeai>=0.3.0
PyGithub>=1.59.0
```

---

### 💾 2. GitHub 저장소 관리자 (`github_db.py`)

이 파일이 **데이터베이스 역할**을 합니다. 로컬 디스크 대신 GitHub 리포지토리의 JSON 파일을 직접 읽고 씁니다.

```python
import json
import os
from github import Github
from github.GithubException import GithubException, UnknownObjectException
import streamlit as st

# Streamlit Secrets에서 설정값 가져오기
# 로컬 개발 시에는 .streamlit/secrets.toml 파일이 필요하고,
# 배포 시에는 Streamlit Cloud 설정 메뉴에 등록해야 합니다.
try:
    GITHUB_TOKEN = st.secrets.get("GITHUB_TOKEN", "")
    REPO_NAME = st.secrets.get("REPO_NAME", "")
    if not GITHUB_TOKEN or not REPO_NAME:
        st.error("⚠️ GitHub 설정이 누락되었습니다. Secrets를 확인해주세요.")
        st.stop()
except Exception as e:
    st.error(f"⚠️ Secrets 로드 실패: {e}")
    st.stop()

# GitHub API 호출 최적화를 위한 캐시 (세션 상태 활용)
@st.cache_data(ttl=60)  # 60초 캐시
def get_repo():
    """GitHub 리포지토리 객체를 반환합니다."""
    try:
        g = Github(GITHUB_TOKEN)
        return g.get_repo(REPO_NAME)
    except GithubException as e:
        st.error(f"⚠️ GitHub 연결 실패: {e}")
        st.stop()
        return None

def load_json(filename, default_data):
    """GitHub에서 JSON 파일을 읽어옵니다."""
    try:
        repo = get_repo()
        contents = repo.get_contents(filename)
        return json.loads(contents.decoded_content.decode())
    except UnknownObjectException:
        # 파일이 없으면 기본값 반환
        return default_data
    except json.JSONDecodeError as e:
        st.warning(f"⚠️ {filename} 파싱 오류: {e}. 기본값을 사용합니다.")
        return default_data
    except GithubException as e:
        st.error(f"⚠️ GitHub API 오류 ({filename}): {e}")
        return default_data
    except Exception as e:
        st.error(f"⚠️ 예상치 못한 오류 ({filename}): {e}")
        return default_data

def save_json(filename, data, commit_message):
    """GitHub에 JSON 파일을 저장(커밋)합니다."""
    try:
        repo = get_repo()
        json_content = json.dumps(data, indent=4, ensure_ascii=False)
        
        try:
            # 기존 파일이 있으면 업데이트 (SHA 필요)
            contents = repo.get_contents(filename)
            repo.update_file(contents.path, commit_message, json_content, contents.sha)
        except UnknownObjectException:
            # 파일이 없으면 새로 생성
            repo.create_file(filename, commit_message, json_content)
        
        # 캐시 무효화 (다음 로드 시 최신 데이터 가져오기)
        get_repo.clear()
        return True
    except GithubException as e:
        st.error(f"⚠️ GitHub 저장 실패 ({filename}): {e}")
        return False
    except Exception as e:
        st.error(f"⚠️ 저장 중 오류 발생 ({filename}): {e}")
        return False
```

---

### 🧠 3. 뉴스 수집 및 AI 분석 로직 (`news_logic.py`)

RSS를 긁어오고 Gemini에게 요약을 요청하는 두뇌 역할을 하는 파일입니다.

```python
import feedparser
import google.generativeai as genai
from datetime import datetime
import streamlit as st
import hashlib

# Gemini API 설정
try:
    GEMINI_API_KEY = st.secrets.get("GEMINI_API_KEY", "")
    if not GEMINI_API_KEY:
        st.error("⚠️ Gemini API 키가 설정되지 않았습니다.")
    else:
        genai.configure(api_key=GEMINI_API_KEY)
except Exception as e:
    st.error(f"⚠️ Gemini API 설정 실패: {e}")

def fetch_rss_feeds(feed_urls):
    """RSS 피드 목록에서 뉴스를 수집합니다."""
    all_entries = []
    seen_links = set()  # 중복 제거용
    
    for url in feed_urls:
        if not url or not url.strip():
            continue
            
        try:
            feed = feedparser.parse(url)
            
            # 피드 파싱 오류 체크
            if feed.bozo and feed.bozo_exception:
                st.warning(f"⚠️ RSS 피드 파싱 오류 ({url}): {feed.bozo_exception}")
                continue
            
            for entry in feed.entries[:5]:  # 피드당 최신글 5개만 (속도 및 토큰 절약)
                link = entry.get("link", "")
                
                # 중복 체크 (동일 링크 제거)
                if link and link not in seen_links:
                    seen_links.add(link)
                    all_entries.append({
                        "title": entry.get("title", "제목 없음"),
                        "link": link,
                        "published": entry.get("published", datetime.now().strftime("%Y-%m-%d")),
                        "summary": entry.get("summary", entry.get("description", "내용 없음")),
                        "source": feed.feed.get("title", "Unknown")
                    })
        except Exception as e:
            st.warning(f"⚠️ RSS 피드 수집 실패 ({url}): {e}")
    
    return all_entries

def analyze_with_gemini(news_items):
    """수집된 뉴스를 Gemini에게 보내 브리핑을 작성하게 합니다."""
    if not news_items:
        return "수집된 뉴스가 없습니다."

    # 프롬프트 구성을 위해 뉴스 리스트를 텍스트로 변환
    news_text = ""
    for idx, item in enumerate(news_items[:20]):  # 최대 20개까지만 분석
        news_text += f"{idx+1}. [{item.get('source', 'Unknown')}] {item.get('title', '제목 없음')}\n"

    today = datetime.now().strftime('%Y-%m-%d')
    prompt = f"""
당신은 IT 전문 뉴스 앵커입니다. 아래 수집된 오늘자 IT 뉴스 리스트를 보고 '일일 브리핑 리포트'를 작성해주세요.

[작성 형식]
# 📅 오늘의 IT 뉴스 브리핑 ({today})

## 🔥 오늘의 핵심 키워드 3
1. **키워드1**: 설명
2. **키워드2**: 설명
3. **키워드3**: 설명

## 📰 주요 이슈 요약
(뉴스 내용들을 종합하여 3~4개의 주요 토픽으로 묶어서 요약 서술, 각 항목 끝에 관련 뉴스 출처 괄호로 표기)

## 💡 인사이트
(오늘 뉴스들의 전반적인 흐름과 앞으로 주목해야 할 점 1줄 평)

---
[뉴스 데이터]
{news_text}
"""
    
    try:
        if not GEMINI_API_KEY:
            return "⚠️ Gemini API 키가 설정되지 않았습니다."
        
        model = genai.GenerativeModel('gemini-1.5-flash')
        response = model.generate_content(prompt)
        
        if not response or not response.text:
            return "⚠️ AI 응답이 비어있습니다."
        
        return response.text
    except Exception as e:
        error_msg = str(e)
        if "API_KEY" in error_msg or "api_key" in error_msg.lower():
            return f"⚠️ Gemini API 키 오류: API 키를 확인해주세요."
        elif "quota" in error_msg.lower() or "limit" in error_msg.lower():
            return f"⚠️ API 할당량 초과: 잠시 후 다시 시도해주세요."
        else:
            return f"⚠️ AI 분석 중 오류 발생: {error_msg}"
```

---

### 🖥️ 4. 메인 앱 (`app.py`)

UI를 담당하는 메인 파일입니다.

```python
import streamlit as st
from datetime import datetime
import github_db
import news_logic

# 페이지 설정
st.set_page_config(page_title="나만의 IT 뉴스룸", page_icon="📰", layout="wide")

# ------------------------------------------------------------------
# 데이터 로드 (GitHub에서 불러오기)
# ------------------------------------------------------------------
# 1. RSS 피드 목록
default_feeds = [
    "https://news.google.com/rss/search?q=IT+technology+Korea&hl=ko&gl=KR&ceid=KR:ko",
    "https://feeds.feedburner.com/zdkorea"  # 지디넷코리아 예시
]
feeds_data = github_db.load_json("feeds.json", {"urls": default_feeds})

# 2. 뉴스 데이터 (날짜별 저장)
news_archive = github_db.load_json("news_data.json", {})

# 3. 방문자 통계 (성능 최적화: 세션당 1회만 GitHub에 쓰기)
if 'visited' not in st.session_state:
    stats_data = github_db.load_json("stats.json", {"visits": 0, "last_visit": ""})
    stats_data['visits'] += 1
    stats_data['last_visit'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    if github_db.save_json("stats.json", stats_data, "Update visitor stats"):
        st.session_state['visited'] = True
        st.session_state['stats'] = stats_data
else:
    # 이미 방문한 경우 캐시된 데이터 사용
    stats_data = st.session_state.get('stats', github_db.load_json("stats.json", {"visits": 0, "last_visit": ""}))

# ------------------------------------------------------------------
# 사이드바 메뉴
# ------------------------------------------------------------------
menu = st.sidebar.radio("메뉴 선택", ["🏠 뉴스룸 (Newsroom)", "⚙️ 대시보드 (Dashboard)"])

# ------------------------------------------------------------------
# 1. 메인 화면: 뉴스룸
# ------------------------------------------------------------------
if menu == "🏠 뉴스룸 (Newsroom)":
    st.title("📰 Daily IT Newsroom")
    
    # 날짜 선택
    dates = sorted(news_archive.keys(), reverse=True)
    if not dates:
        st.info("아직 생성된 뉴스 브리핑이 없습니다. 대시보드에서 수집을 시작해주세요!")
    else:
        selected_date = st.selectbox("날짜 선택", dates)
        
        # 선택된 날짜의 데이터 표시
        if selected_date in news_archive:
            data = news_archive[selected_date]
            
            if 'briefing' in data:
                st.markdown(data['briefing'])  # AI 요약본 출력
            else:
                st.warning("⚠️ 브리핑 데이터가 없습니다.")
            
            if 'articles' in data and data['articles']:
                with st.expander("🔗 참고한 원본 뉴스 기사 목록"):
                    for item in data['articles']:
                        source = item.get('source', 'Unknown')
                        title = item.get('title', '제목 없음')
                        link = item.get('link', '#')
                        st.write(f"- [{source}] [{title}]({link})")
            else:
                st.info("원본 뉴스 기사 목록이 없습니다.")
        else:
            st.error("선택한 날짜의 데이터를 찾을 수 없습니다.")

# ------------------------------------------------------------------
# 2. 대시보드: 관리 및 통계
# ------------------------------------------------------------------
elif menu == "⚙️ 대시보드 (Dashboard)":
    st.title("⚙️ 관리자 대시보드")
    
    # 탭 나누기
    tab1, tab2, tab3 = st.tabs(["📡 RSS 관리", "🤖 수집 및 분석", "📊 접속 통계"])
    
    # [Tab 1] RSS 피드 관리
    with tab1:
        st.subheader("등록된 RSS 피드 URL")
        
        # 추가
        new_url = st.text_input("새로운 RSS 주소 입력", placeholder="https://example.com/rss")
        if st.button("피드 추가"):
            if not new_url or not new_url.strip():
                st.warning("⚠️ RSS 주소를 입력해주세요.")
            elif new_url in feeds_data.get('urls', []):
                st.warning("⚠️ 이미 등록된 RSS 주소입니다.")
            else:
                if 'urls' not in feeds_data:
                    feeds_data['urls'] = []
                feeds_data['urls'].append(new_url.strip())
                if github_db.save_json("feeds.json", feeds_data, "Add RSS feed"):
                    st.success("✅ 추가되었습니다!")
                    st.rerun()
        
        # 삭제
        st.write("---")
        if feeds_data.get('urls'):
            for idx, url in enumerate(feeds_data['urls']):
                col1, col2 = st.columns([0.8, 0.2])
                col1.write(url)
                if col2.button("삭제", key=f"delete_{idx}"):
                    feeds_data['urls'].remove(url)
                    if github_db.save_json("feeds.json", feeds_data, "Delete RSS feed"):
                        st.success("✅ 삭제되었습니다!")
                        st.rerun()
        else:
            st.info("등록된 RSS 피드가 없습니다.")

    # [Tab 2] 수집 및 분석 트리거
    with tab2:
        st.subheader("뉴스 데이터 업데이트")
        st.write("버튼을 누르면 등록된 RSS에서 뉴스를 긁어오고 Gemini가 분석합니다.")
        
        if st.button("🚀 뉴스 수집 및 AI 분석 시작", type="primary"):
            with st.status("작업 진행 중...", expanded=True) as status:
                # 1. 수집
                st.write("📡 RSS 피드에서 뉴스 수집 중...")
                collected_news = news_logic.fetch_rss_feeds(feeds_data['urls'])
                st.write(f"✅ 총 {len(collected_news)}개의 뉴스 수집 완료")
                
                # 2. 분석
                st.write("🤖 Gemini AI가 분석 리포트 작성 중...")
                ai_briefing = news_logic.analyze_with_gemini(collected_news)
                st.write("✅ 분석 완료")
                
                # 3. 저장
                st.write("💾 GitHub에 저장 중...")
                today = datetime.now().strftime("%Y-%m-%d")
                news_archive[today] = {
                    "briefing": ai_briefing,
                    "articles": collected_news,
                    "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "article_count": len(collected_news)
                }
                if github_db.save_json("news_data.json", news_archive, f"Update news for {today}"):
                    status.update(label="모든 작업이 완료되었습니다!", state="complete", expanded=False)
                    st.success("✅ 오늘의 뉴스가 업데이트되었습니다! 뉴스룸 탭에서 확인하세요.")
                    st.balloons()  # 축하 애니메이션
                else:
                    status.update(label="저장 실패", state="error", expanded=False)
                    st.error("⚠️ GitHub 저장에 실패했습니다. 다시 시도해주세요.")

    # [Tab 3] 접속 통계
    with tab3:
        st.subheader("📈 방문자 현황")
        st.metric(label="누적 방문자 수", value=f"{stats_data['visits']}명")
        st.caption(f"마지막 방문 시간: {stats_data['last_visit']}")
        
        if st.button("통계 초기화", type="secondary"):
            if st.session_state.get('confirm_reset', False):
                stats_data['visits'] = 0
                stats_data['last_visit'] = ""
                if github_db.save_json("stats.json", stats_data, "Reset stats"):
                    st.session_state['stats'] = stats_data
                    st.session_state['confirm_reset'] = False
                    st.success("✅ 통계가 초기화되었습니다!")
                    st.rerun()
            else:
                st.session_state['confirm_reset'] = True
                st.warning("⚠️ 다시 클릭하면 통계가 초기화됩니다.")
```

---

### 🚀 5. 배포 및 설정 방법 (가장 중요!)

코드는 다 준비되었습니다. 이제 **Streamlit Cloud**에 올리고 비밀번호(키)들을 설정해줘야 작동합니다.

#### 1) GitHub에 업로드
위 코드들을 커밋하고 푸시합니다. (`feeds.json`, `news_data.json` 등은 자동으로 생성되므로 굳이 안 올려도 됩니다.)

**⚠️ 중요:** `.gitignore` 파일을 만들어서 민감한 정보가 커밋되지 않도록 하세요:
```
.streamlit/secrets.toml
__pycache__/
*.pyc
.DS_Store
```

**로컬 개발 시:** `.streamlit/secrets.toml` 파일을 생성하고 위의 Secrets 내용을 동일하게 입력하세요.

#### 2) Streamlit Cloud 접속
Streamlit Cloud에 로그인하고 리포지토리를 연결하여 앱을 생성합니다.

#### 3) Secrets(비밀변수) 설정 **(★필수)**
Streamlit Cloud 대시보드에서 해당 앱의 **Settings -> Secrets** 메뉴로 가서 아래 내용을 복사해 붙여넣습니다.

```toml
[secrets]
GITHUB_TOKEN = "ghp_xxxxxxxxxxxx"  # 본인의 깃허브 토큰 (Repo 권한 필수)
REPO_NAME = "본인아이디/리포지토리이름" 
GEMINI_API_KEY = "AI스튜디오에서받은키"
```

*   **GITHUB_TOKEN 발급법:** GitHub Settings -> Developer settings -> Personal access tokens (Tokens (classic)) -> Generate new token -> **`repo` 체크박스 전체 선택** 후 생성.

---

### 💡 작동 원리 요약

1.  앱을 켜면 `github_db.py`가 깃허브에 있는 `feeds.json`을 몰래 읽어옵니다.
2.  대시보드에서 **[수집 시작]** 버튼을 누르면:
    *   `feeds.json`에 있는 주소로 뉴스를 긁어옵니다.
    *   Gemini가 "앵커처럼 요약해줘"라는 명령을 수행합니다.
    *   결과를 `news_data.json`이라는 파일로 만들어서 **깃허브에 자동으로 커밋(저장)**합니다.
3.  메인 화면에서는 저장된 `news_data.json`을 읽어서 보여줍니다.

이 방식이면 DB 비용 0원으로 나만의 영구적인 뉴스룸을 가질 수 있습니다!

---

## 🔍 검토 및 개선 사항

### ✅ 개선된 부분

1. **에러 처리 강화**
   - 구체적인 예외 타입 처리 (`UnknownObjectException`, `GithubException` 등)
   - 사용자 친화적인 에러 메시지
   - Secrets 누락 시 명확한 안내

2. **성능 최적화**
   - `@st.cache_data`를 활용한 GitHub API 호출 캐싱 (60초)
   - 방문자 통계를 세션 상태에 캐싱하여 불필요한 GitHub 쓰기 방지
   - 중복 뉴스 제거 로직 추가

3. **코드 품질 향상**
   - 사용하지 않는 `pandas` import 제거
   - RSS 피드 유효성 검증 추가
   - 빈 값 체크 및 안전한 딕셔너리 접근

4. **사용자 경험 개선**
   - 통계 초기화 시 확인 단계 추가
   - 성공 시 축하 애니메이션
   - 데이터 없을 때 명확한 안내 메시지

5. **보안 및 안정성**
   - `.gitignore` 파일 생성 가이드 추가
   - 로컬 개발 환경 설정 방법 명시
   - API 키 검증 로직 추가

### ⚠️ 추가 고려 사항

1. **GitHub API Rate Limit**
   - GitHub API는 시간당 5,000회 요청 제한이 있습니다
   - 캐싱을 통해 호출 횟수를 최소화했습니다
   - 대량 사용 시 모니터링 필요

2. **Gemini API 비용**
   - `gemini-1.5-flash`는 무료 티어가 있지만, 사용량에 따라 제한될 수 있습니다
   - 프로덕션 환경에서는 사용량 모니터링 권장

3. **RSS 피드 신뢰성**
   - 일부 RSS 피드는 불안정할 수 있습니다
   - 피드 추가 시 유효성 검증을 권장합니다

4. **데이터 백업**
   - GitHub에 저장되므로 자동 백업 효과가 있지만
   - 중요한 데이터는 별도 백업을 고려하세요

### 🚀 추가 기능 제안 (선택사항)

- **뉴스 필터링**: 키워드 기반 필터링 기능
- **알림 기능**: 새로운 뉴스 수집 시 알림
- **통계 대시보드**: 수집된 뉴스 통계 시각화
- **다국어 지원**: 영어/한국어 전환 기능