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

