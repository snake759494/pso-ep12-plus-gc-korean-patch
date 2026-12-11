# 판타지 스타 온라인 에피소드 1&2 플러스 GameCube 한글패치

GameCube 일본판 **판타지 스타 온라인 에피소드 1&2 플러스(PHANTASY STAR ONLINE EPISODE I&II Plus, GPOJ8P)**용 비공식 한국어 패치입니다. 일본어로 나오던 게임 안 문장과 그림 글자를 한국어로 바꾸고, 오프닝 동영상에 한국어 자막을 넣었습니다.

- **대사·문장:** 메뉴, 아이템, 몬스터, 테크닉, 시스템 메시지, 상점·NPC·마을/필드 대사, 오프라인 퀘스트 전체 대사와 제목·설명, 실행 파일(PsoV3.dol) 시스템 메시지, 메모리 카드 메시지 등 고유 문장 약 9,750개를 직접 번역했습니다.
- **글꼴:** 게임 18x18 글꼴의 한자 영역에 완성형 한글 2,350자를 넣었습니다(나눔스퀘어네오 Bold).
- **그림 글자:** 타이틀 메뉴, 화면 제목, 캐릭터 선택·생성, 슬롯, 플레이어 표시, 결정/취소 버튼, 로비 표지 등. 텍스처 3,143장을 전수 검사했고, 원본 글자 영역을 픽셀 단위로 측정해 같은 높이·위치·외곽선 색으로 다시 그렸습니다.
- **동영상:** 오프닝 동영상의 일본어 자막 7장면을 지우고 한국어 자막을 같은 위치·크기·페이드 타이밍으로 입혔습니다(서울한강체).
- **로고:** 타이틀·엔딩·동영상의 로고는 원본(가타카나 포함)을 그대로 두고, 아래 빈 공간에 작은 한국어 부제 "판타지 스타 온라인"을 넣었습니다.

현재 배포판은 **v1.6 (2026-12-11)**입니다.

[패치 다운로드](https://github.com/snake759494/pso-ep12-plus-gc-korean-patch/releases/latest) · [기술 설명](docs/TECHNICAL.md) · [재빌드](docs/BUILD.md) · [변경 기록](CHANGELOG.md) · [권리 안내](RIGHTS.md)

![오프닝 동영상 자막](docs/images/01_movie.png)

릴리즈에 첨부한 파일은 한글패치 **PSO_EP12Plus_KR_v1.6.xdelta** 하나입니다.

저장소에는 제작 소스와 한국어 번역만 공개합니다. 다음 파일은 넣지 않았습니다.
- 원본 디스크 이미지와 패치를 적용한 디스크 이미지
- 게임에서 추출한 파일
- 일본어 원문
- 글꼴 파일과 외부 실행 파일

GitHub가 자동으로 만드는 Source code ZIP/TAR는 저장소 소스를 압축한 것이며, 게임 파일이 아닙니다.

## 게임 소개 및 대상 버전

『판타지 스타 온라인 에피소드 1&2 플러스』는 소닉팀이 개발하고 세가가 2003년에 발매한 GameCube용 액션 RPG입니다. 모성의 쇠퇴로 이민을 떠난 이민선 「파이오니아 2」가 행성 「라그올」에 도착한 직후, 먼저 와 있던 「센트럴 돔」이 정체불명의 대폭발로 연락이 끊깁니다. 헌터가 되어 숲·동굴·갱도·유적(에피소드 1)과 가르 다 발 섬의 연구 시설(에피소드 2)을 탐사하며 진상을 쫓습니다. 플러스판은 에피소드 1&2에 오프라인 퀘스트가 더해진 판입니다.

이 패치는 **일본판 GPOJ8P (Rev 5)**에만 적용됩니다. 파일 이름보다 아래 표의 크기와 해시가 맞는지가 중요합니다.

## 적용할 원본

| 항목 | 값 |
| --- | --- |
| 게임 ID | GPOJ8P (Rev 5) |
| 원본 형식 | 수정되지 않은 일본판 GameCube 디스크 ISO (1,459,978,240 바이트) |
| **원본 ISO MD5** | `23384e9d3dd6e28dba39231660d1fcad` |
| (참고) RVZ로 받은 경우 RVZ MD5 | `d7e1ac6ecaeea57dc1b3c8bfcc886348` |
| xdelta 파일 크기 | 140,691,806 바이트 |
| xdelta SHA-256 | `f3a6d6454f865a70e76c4565b525c859080242f7e807585bba9fcc36e8fff5e2` |
| 적용 결과 ISO 크기 | 1,459,978,240 바이트 |
| 적용 결과 ISO MD5 | `72224636bf196ef93867cb83810f63d9` |
| 적용 결과 ISO SHA-1 | `7cbff2679d5d581424cafc6bee4bfe77b59f32ef` |
| 적용 결과 ISO SHA-256 | `b8d64405a5a744fd5d315e73a40b295e6cafefca77b8208ecd00666a420e777e` |

원본 게임 파일은 사용자가 직접 준비해야 합니다.

## 패치 적용 방법

### 1. RVZ·GCZ·CISO를 ISO로 바꾸기

xdelta는 **압축하지 않은 ISO**에만 적용됩니다. 원본이 RVZ 등 압축 형식이면 먼저 Dolphin에서 ISO로 바꿉니다.

1. Dolphin 게임 목록에서 게임을 우클릭하고 **파일 변환**을 고릅니다.
2. 형식을 **ISO**로 정하고 변환합니다. 이때 "쓰레기 데이터 제거"는 끄세요. 켜면 해시가 달라집니다.

```powershell
.\DolphinTool.exe convert -i '.\Phantasy Star Online Episode I & II Plus (Japan) (En,Ja,Fr,De,Es) (Rev 5).rvz' -o '.\Phantasy Star Online Episode I & II Plus (Japan).iso' -f iso
```

### 2. 해시 확인

```powershell
Get-FileHash -Algorithm MD5 -LiteralPath '.\Phantasy Star Online Episode I & II Plus (Japan).iso'
```

위 표와 다르면 적용을 중단하세요.

### 3. xdelta UI로 적용

1. 릴리즈에서 `PSO_EP12Plus_KR_v1.6.xdelta`를 받습니다.
2. xdelta3 패치를 지원하는 도구에서 **Apply Patch** 기능을 엽니다.
3. **Patch**에는 xdelta 파일을, **Source File**에는 해시가 일치하는 원본 `.iso`를 선택합니다.
4. **Output File**에는 새 파일 이름을 지정합니다(예: `Phantasy Star Online Episode I & II Plus (Japan) (Korean).iso`).

xdelta는 호환성을 위해 압축 없이 만들었습니다. xdelta 자체는 [공식 프로젝트](https://github.com/jmacd/xdelta)를 참고하세요.

### 명령줄로 적용

```powershell
.\xdelta3.exe -d -s '.\Phantasy Star Online Episode I & II Plus (Japan).iso' '.\PSO_EP12Plus_KR_v1.6.xdelta' '.\Phantasy Star Online Episode I & II Plus (Japan) (Korean).iso'
```

### 4. 게임 실행

Dolphin에서 바로 실행하면 됩니다. 메뉴의 **오프라인 게임**으로 혼자 또는 화면 분할로 플레이할 수 있습니다.

## 스크린샷

| | |
| --- | --- |
| ![오프닝 동영상 자막](docs/images/01_movie.png) | ![타이틀 메뉴](docs/images/02_title.png) |
| ![게임 모드 선택](docs/images/03_mode.png) | ![캐릭터 선택](docs/images/04_character.png) |
| ![에피소드 선택](docs/images/05_episode.png) | ![총독 대화](docs/images/06_dialog.png) |

## 번역하지 않은 부분

- 음성
- 로고 이미지 속 가타카나(아래에 한국어 부제만 추가)
- 이름 입력 키보드(원본 방식인 영문/가나 그대로, 캐릭터 이름은 영문으로 입력)
- 일부 내부 데이터 문자열, 장식용 모니터 화면 속 깨알 글씨
- 게임에서 쓰이지 않는 체험판 엔딩 이미지

## 알려진 한계

- Dolphin에서 타이틀, 모드·캐릭터·에피소드 선택, 마을·총독실·체크룸·헌터즈 길드, 라그올 숲 지역 1 전투, 무기점·도구점·감정사, 옵션, 에피소드 2 라보를 확인했습니다. 처음부터 끝까지 이어서 플레이하지는 않았습니다.
- 오프닝 동영상 자막은 영상 프레임을 디코딩해 확인했습니다. 에뮬레이터 화면 캡처로는 동영상 재생 화면이 찍히지 않아 자막이 나오는 장면 자체는 캡처하지 못했고, 동영상이 끝까지 재생된 뒤 타이틀로 돌아와 게임이 정상 진행되는 것은 확인했습니다.
- 공식 온라인 서버는 종료되었습니다. 온라인 관련 문구도 번역했지만 접속 동작은 확인하지 않았습니다.
- 실기 GameCube에서의 동작은 확인하지 못했습니다.

진행이 멈추거나 글자가 깨지는 곳이 있으면 이슈로 알려 주세요. 스크린샷과 장소를 함께 올려 주시면 빨리 고칠 수 있습니다.

## 재빌드

[docs/BUILD.md](docs/BUILD.md)를 참고하세요.
