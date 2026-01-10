파이썬 버전 3.11의 가상환경 생성하고 실행하기
py -3.11 –m venv 가상환경이름
가상환경이름\Scripts\Activate.ps1

패키지 설치
pip install -r requirements.txt --user
(pip install 설치시 --user를 붙혀 관리자 권한으로 설치할 것 (혹은 Anaconda Prompt 관리자 권한으로 실행))

IoT 서버에 나의 ae와 cnt를 생성하기 => 실습 제외, 응용하여 나의 프로젝트 진행 시 수정
IoT Server 폴더의 conf.js 코드 내용 수정 => 코드 내부의 주석 확인

수정 후 서버 실행
node thyme.js

AI 모델 실행
python facial_recognition.py