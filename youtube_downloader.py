import sys
import os

# ==========================================
# ★ [중요] 이 코드가 반드시 가장 먼저 실행되어야 합니다 ★
import PyQt5
plugin_path = os.path.join(os.path.dirname(PyQt5.__file__), 'Qt5', 'plugins')
os.environ['QT_QPA_PLATFORM_PLUGIN_PATH'] = plugin_path
# ==========================================

import requests
import yt_dlp
from PyQt5.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout, 
                             QLineEdit, QPushButton, QLabel, QMessageBox, QProgressBar)
from PyQt5.QtGui import QPixmap, QFont
from PyQt5.QtCore import Qt, QThread, pyqtSignal
# ---------------------------------------------------------
# 1. 정보 조회용 쓰레드 (화면 멈춤 방지)
# ---------------------------------------------------------
class SearchThread(QThread):
    data_signal = pyqtSignal(dict) # 데이터를 메인 화면으로 보내는 신호
    error_signal = pyqtSignal(str) # 에러 메시지를 보내는 신호

    def __init__(self, url):
        super().__init__()
        self.url = url

    def run(self):
        ydl_opts = {'quiet': True} # 불필요한 로그 숨김
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                # download=False는 영상은 안 받고 정보만 가져온다는 뜻
                info = ydl.extract_info(self.url, download=False)
                
                # 필요한 정보만 딕셔너리로 정리
                video_data = {
                    'title': info.get('title', '제목 없음'),
                    'thumbnail_url': info.get('thumbnail', ''),
                    'view_count': info.get('view_count', 0),
                    'like_count': info.get('like_count', 0),
                    'url': self.url
                }
                self.data_signal.emit(video_data)
        except Exception as e:
            self.error_signal.emit(str(e))

# ---------------------------------------------------------
# 2. 다운로드용 쓰레드 (화면 멈춤 방지)
# ---------------------------------------------------------
class DownloadThread(QThread):
    finished_signal = pyqtSignal()
    error_signal = pyqtSignal(str)

    def __init__(self, url):
        super().__init__()
        self.url = url

    def run(self):
        # 영상 저장 설정
        ydl_opts = {
            'format': 'best',  # 화질 좋은거 (보통 mp4)
            'outtmpl': '%(title)s.%(ext)s', # 파일명 저장 형식
            'quiet': True,
        }
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([self.url])
            self.finished_signal.emit()
        except Exception as e:
            self.error_signal.emit(str(e))

# ---------------------------------------------------------
# 3. 메인 윈도우 (GUI)
# ---------------------------------------------------------
class YoutubeDownloader(QWidget):
    def __init__(self):
        super().__init__()
        self.initUI()
        self.current_url = "" # 현재 조회된 URL 저장용

    def initUI(self):
        # 1. 창 설정
        self.setWindowTitle('나만의 유튜브 다운로더')
        self.setGeometry(300, 300, 500, 600) # x, y, width, height

        # 2. 레이아웃 생성
        layout = QVBoxLayout()
        layout.setSpacing(15)

        # 3. 입력창 & 조회 버튼
        input_layout = QHBoxLayout()
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("유튜브 링크를 여기에 붙여넣으세요")
        self.search_btn = QPushButton("조회")
        self.search_btn.clicked.connect(self.start_search)
        
        input_layout.addWidget(self.url_input)
        input_layout.addWidget(self.search_btn)
        layout.addLayout(input_layout)

        # 4. 정보 표시 영역 (썸네일, 제목 등)
        self.img_label = QLabel()
        self.img_label.setAlignment(Qt.AlignCenter)
        self.img_label.setMinimumHeight(200)
        self.img_label.setStyleSheet("background-color: #f0f0f0; border: 1px solid #ccc;")
        self.img_label.setText("썸네일이 여기에 표시됩니다")
        layout.addWidget(self.img_label)

        # 제목
        self.title_label = QLabel("-")
        self.title_label.setFont(QFont("Arial", 12, QFont.Bold))
        self.title_label.setWordWrap(True) # 제목 길면 줄바꿈
        layout.addWidget(self.title_label)

        # 조회수 및 좋아요
        self.stats_label = QLabel("조회수: - | 좋아요: -")
        layout.addWidget(self.stats_label)

        # 빈 공간(스페이서) 대신 라벨로 밀어주기 (디자인)
        layout.addStretch(1)

        # 5. 다운로드 버튼
        self.download_btn = QPushButton("영상 다운로드")
        self.download_btn.setFont(QFont("Arial", 11, QFont.Bold))
        self.download_btn.setStyleSheet("background-color: #ff0000; color: white; padding: 10px;")
        self.download_btn.setEnabled(False) # 조회 전에는 비활성화
        self.download_btn.clicked.connect(self.start_download)
        layout.addWidget(self.download_btn)
        
        # 상태 메시지
        self.status_label = QLabel("준비됨")
        self.status_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.status_label)

        self.setLayout(layout)

    # --- 조회 기능 ---
    def start_search(self):
        url = self.url_input.text().strip()
        if not url:
            QMessageBox.warning(self, "경고", "주소를 입력해주세요!")
            return

        self.status_label.setText("정보를 가져오는 중...")
        self.search_btn.setEnabled(False)
        
        # 쓰레드 시작
        self.search_thread = SearchThread(url)
        self.search_thread.data_signal.connect(self.update_info)
        self.search_thread.error_signal.connect(self.show_error)
        self.search_thread.start()

    def update_info(self, data):
        self.status_label.setText("조회 완료")
        self.search_btn.setEnabled(True)
        self.current_url = data['url']

        # 텍스트 정보 업데이트
        self.title_label.setText(data['title'])
        # 숫자 3자리마다 콤마 찍기
        views = f"{data['view_count']:,}" if data['view_count'] else "0"
        likes = f"{data['like_count']:,}" if data['like_count'] else "0"
        self.stats_label.setText(f"조회수: {views}회 | 좋아요: {likes}개")

        # 썸네일 이미지 다운로드 및 표시
        if data['thumbnail_url']:
            try:
                image_data = requests.get(data['thumbnail_url']).content
                pixmap = QPixmap()
                pixmap.loadFromData(image_data)
                # 이미지 크기 조정 (너비에 맞춤)
                scaled_pixmap = pixmap.scaledToWidth(450, Qt.SmoothTransformation)
                self.img_label.setPixmap(scaled_pixmap)
            except:
                self.img_label.setText("이미지 로드 실패")
        
        # 다운로드 버튼 활성화
        self.download_btn.setEnabled(True)
        self.download_btn.setStyleSheet("background-color: #cc0000; color: white; padding: 10px;")

    # --- 다운로드 기능 ---
    def start_download(self):
        if not self.current_url:
            return

        self.status_label.setText("다운로드 중... (잠시만 기다려주세요)")
        self.download_btn.setEnabled(False) # 중복 클릭 방지
        self.url_input.setEnabled(False)

        # 쓰레드 시작
        self.download_thread = DownloadThread(self.current_url)
        self.download_thread.finished_signal.connect(self.download_finished)
        self.download_thread.error_signal.connect(self.show_error)
        self.download_thread.start()

    def download_finished(self):
        self.status_label.setText("다운로드 완료! (파일 폴더를 확인하세요)")
        self.download_btn.setEnabled(True)
        self.url_input.setEnabled(True)
        QMessageBox.information(self, "알림", "다운로드가 완료되었습니다.")

    def show_error(self, message):
        self.status_label.setText("오류 발생")
        self.search_btn.setEnabled(True)
        self.download_btn.setEnabled(True)
        self.url_input.setEnabled(True)
        QMessageBox.critical(self, "에러", f"작업 중 오류가 발생했습니다:\n{message}")

if __name__ == '__main__':
    app = QApplication(sys.argv)
    ex = YoutubeDownloader()
    ex.show()
    sys.exit(app.exec_())