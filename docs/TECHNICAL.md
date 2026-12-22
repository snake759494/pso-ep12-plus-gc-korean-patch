# 기술 설명

- **ISO:** `tools/py/iso.py`. 파일이 커지면 디스크 빈 공간으로 옮기고 FST를 고칩니다.
- **텍스트:** TextJapanese(unitxt), 맵·퀘스트 스크립트(qscript/BML/PRS), GSL 아카이브 안 사본, PsoV3.dol 문자열(`prc.py`, `rel.py`, `unitxt.py`, `qscript.py`, `gsl.py`). 원문은 Shift-JIS이며, 한글은 글꼴의 한자 영역 코드에 대응시켜 씁니다(`work/charmap.json`).
- **글꼴:** `kfont.py`. 18x18 게임 글꼴의 JIS 한자 영역에 완성형 2,350자를 그려 넣습니다.
- **줄바꿈:** `rewrap.py`. 창 폭(반각 단위)에 맞춰 단어 단위로 다시 나눕니다.
- **그림 글자:** `tex2.py`. GVR(CMPR/RGB5A3/ARGB8 등) 디코딩·재인코딩(`texlib.py`, `gvr.py`). 원본 글자 영역을 밝기·색으로 측정해 글자 핵심 높이와 중심을 구하고, 그 높이에 맞도록 글꼴 크기를 반복 조정해 같은 위치에 그립니다. 원본 글자는 행 보간·inpaint로 지운 뒤, 바뀐 블록만 다시 인코딩합니다.
- **동영상:** `.sfd`는 MPEG-1 비디오 기본 스트림(640x480, 29.97fps)입니다. `mvsub.py`가 FFmpeg로 프레임을 받아 자막 영역을 측정·inpaint하고, 한국어 줄을 원본 줄 높이에 맞춰 합성한 뒤 같은 형식으로 다시 인코딩합니다.
- **선택형 조정판:** `build.py`의 `tweak_dol`과 `tweak_judge`(`TWEAK=1`일 때만). PsoV3.dol에서 (1) 직업 12종의 시작 소지품 표(0x80448C3C부터 0x8C 간격)와 마그 기본 생성자(0x8011451C, 0x80114530)의 DEF 500/POW 0을 DEF 0/POW 500으로, (2) 몬스터 초기화에서 난수와 비교하는 확률 상수 5개(0x805DA2D8, 0x805DA68C, 0x805DA6F4, 0x805DAE4C, 0x805DEE48)를 0.002에서 0.1로, (3) 마그 먹이 횟수 상한(0x805DDD60)과 불러온 직후의 횟수(0x805DB2B0)를 2.0에서 6.0으로 바꾸고, (4) 에피소드 1 엔딩(TEnding, 0x8008C6A4)이 여는 파일을 ending.adx에서 ENDING_LALA.adx로 돌립니다. 새 파일 이름은 쓰이지 않는 디버그 문자열 자리(0x804388FC)에 넣습니다. (5) JudgeItem.rel의 감정 증감 확률 표(0x12C, 섹션 ID 10종 × 5단계)는 +10%만 100으로, 나머지는 0으로 바꿉니다.
