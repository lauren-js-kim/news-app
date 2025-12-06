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

