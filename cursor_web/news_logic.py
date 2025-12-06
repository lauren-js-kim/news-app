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

